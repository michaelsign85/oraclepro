"""Offline spike-capture tests. Use the Gen 1.1 fills and unchanged cost scenarios."""
from pathlib import Path

import numpy as np
import pandas as pd

import boom_crash_gen11 as prior

base = prior.base
PREFIX = Path(__file__).with_name("2026-12-19-boom-crash-gen12")
HOLDOUT = base.DATA / "holdout-gen12.txt"
RULES = [prior.Rule(code, signal=code, reverse=True) for code in "ABCDE"]
# Seven minutes is both the control (Gen 1.1 F) and one point on the time grid.
RULES += [prior.Rule(f"F{m}", seconds=60*m, reverse=True) for m in range(2, 11)]


def minute_bars(t, mid, drift, start):
    # Orient both instruments as a buy. Negating Crash mirrors highs into lows.
    minute = (t-start*1000)//60000
    bars = pd.Series(-drift*mid).groupby(minute).agg(["min", "max", "last"])
    return bars.reindex(range(1440))


def filters(bars):
    """Only completed M1 bars, with the current bar at the right edge."""
    low, high, close = bars["min"], bars["max"], bars["last"]
    prev = close.shift()
    tr = pd.concat([high-low, (high-prev).abs(), (low-prev).abs()], axis=1).max(axis=1)

    def smooth(s):
        return s.ewm(alpha=1/14, adjust=False, min_periods=14).mean()

    atr = smooth(tr)
    diff = close.diff()
    gain, loss = smooth(diff.clip(lower=0)), smooth(-diff.clip(upper=0))
    rsi = 100*gain/(gain+loss)
    levels = low.shift().rolling(20).min()
    band = close.rolling(20)
    ema = close.ewm(span=50, adjust=False, min_periods=50).mean()
    # Compare today's latest price with the previous 10-bar extreme, never
    # looking to the right of the close for confirmation.
    momentum = close.diff(5).to_numpy()
    windows = np.lib.stride_tricks.sliding_window_view(close.to_numpy(), 11)
    previous = windows[:, :-1]
    at = np.arange(len(previous)) + previous.argmin(axis=1)
    divergence = np.zeros(len(close), dtype=bool)
    divergence[10:] = ((windows[:, -1] < previous.min(axis=1))
                       & (momentum[10:] > momentum[at]))
    return pd.DataFrame({
        "A": (close-levels).abs() <= .25*atr,
        "B": rsi <= 30,
        "C": close <= band.mean()-2*band.std(ddof=0),
        "D": (ema-close) >= 1.5*atr,
        "E": divergence,
    })


def signal_sets(t, mid, drift, start):
    signals, delta = base.setup(t, mid, drift, start)
    ids = signals["drift"]
    minute = (t[ids]-start*1000)//60000 - 1
    mask = filters(minute_bars(t, mid, drift, start))
    selected = {code: ids[mask[code].to_numpy()[minute]] for code in mask.columns}
    return {**selected, "drift": ids}, delta


def history(k):
    first = prior.START - 16*prior.WEEK
    days = 0
    for _, start, t, bid, spread in base.read_days(k, HOLDOUT):
        assert start == first + days//2*prior.WEEK + days%2*86400
        assert start*1000 <= t[0] <= t[-1] < (start+86400)*1000
        yield "validation", days//2, start, t, bid+spread/2
        days += 1
    assert days == 32
    for ix, start, t, mid in prior.days(k):
        if ix >= 16:
            yield prior.PERIODS[ix//16], 16+ix//2, start, t, mid


def simulate(k):
    spec = base.SPECS[k]
    symbol, drift = spec[:2]
    trades, counts = [], []
    for period, week, start, t, mid in history(k):
        signals, delta = signal_sets(t, mid, drift, start)
        counts.append(dict(symbol=symbol, period=period, week=week, start=start, ticks=len(t),
                           **{code: len(ids) for code, ids in signals.items()}))
        for rule in RULES:
            for cost in prior.COSTS:
                rows = prior.replay(t, mid, delta, signals[rule.signal], rule, spec, cost)
                for row in rows:
                    trades.append(dict(symbol=symbol, period=period, week=week,
                                       rule=rule.code, cost=cost, **row))
    return pd.DataFrame(trades), pd.DataFrame(counts)

def verify_control(summary):
    old = pd.read_csv(f"{prior.PREFIX}.csv")
    old = old[(old.rule == "F") & (old.period != "all")].copy()
    new = summary[summary.rule == "F7"]
    keys = ["symbol", "period", "cost"]
    fields = ["n", "net", "dd", "costs", "spikes"]
    ref = old.set_index(keys)[fields].sort_index()
    repeated = new.set_index(keys).loc[ref.index, fields]
    np.testing.assert_allclose(ref.values, repeated.values, atol=1e-7, rtol=0)


def summarize(trades, counts):
    out = []
    for (symbol, rule, cost), group in trades.groupby(["symbol", "rule", "cost"], sort=False):
        for p in (*prior.PERIODS[1:], "main", "validation", "total"):
            subsets = {"main": prior.PERIODS[1:], "total": (*prior.PERIODS[1:], "validation")}
            periods = subsets.get(p, [p])
            d = group[group.period.isin(periods)]
            c = counts[(counts.symbol == symbol) & counts.period.isin(periods)]
            signals = c["drift" if rule.startswith("F") else rule].sum()
            stats = prior.metrics(d) if len(d) else dict(n=0)
            out.append(dict(symbol=symbol, rule=rule, cost=cost, period=p, signals=signals,
                            weekends=c.week.nunique(), time_exits=(d.reason == "time").sum(),
                            profitable_spikes=(d.spike & (d.net > 0)).sum(), **stats))
    result = pd.DataFrame(out)
    assert len(result) == 2*len(RULES)*len(prior.COSTS)*6
    active = result[result.n > 0]
    np.testing.assert_allclose(active.gross-active.costs, active.net, atol=1e-7)
    verify_control(result)
    return result


def main():
    parts = [simulate(k) for k in (2, 3)]
    trades = pd.concat([part[0] for part in parts], ignore_index=True)
    counts = pd.concat([part[1] for part in parts], ignore_index=True)
    result = summarize(trades, counts)
    result.to_csv(f"{PREFIX}.csv", index=False, float_format="%.9f")
    counts.to_csv(f"{PREFIX}-signals.csv", index=False)
    trades.to_csv(base.DATA / "gen12-trades.csv", index=False)
    d = result.query("cost == 'demo' and period in ('main', 'validation', 'total')")
    print(d.pivot(index=["symbol", "rule"], columns="period",
                  values=["n", "net", "costs", "dd"]).round(2).to_string())


if __name__ == "__main__":
    main()
