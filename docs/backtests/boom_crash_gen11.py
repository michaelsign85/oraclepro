"""Gen 1.1: offline Boom/Crash 500 weekend tests using private MT5 archives."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, brier_score_loss
from xgboost import XGBClassifier

import boom_crash_gen1 as base

PREFIX = Path(__file__).with_name("2026-12-19-boom-crash-gen11")
WEEK = 604800
PERIODS = ("train", "jul_aug", "aug_oct", "oct_dec")
START = base.FIRST - 24 * WEEK
HORIZON = 420
COSTS = {"demo": (1., 2), "no_slip": (1., 0), "stress": (1.5, 8)}


@dataclass(frozen=True)
class Rule:
    code: str
    signal: str = "drift"
    seconds: int = HORIZON
    lots: float = 1.
    reverse: bool = False


RULES = (
    Rule("control"),
    Rule("A15", seconds=15), Rule("A30", seconds=30), Rule("A60", seconds=60),
    Rule("B", "post_tick"), Rule("C", "accel"),
    Rule("D", lots=.2), Rule("E", "xgb"), Rule("F", reverse=True),
)


def days(k):
    dates = []
    for filename in ("pre-gen11.txt", "validation.txt", "ticks.txt"):
        for _, start, t, bid, spread in base.read_days(k, base.DATA / filename):
            index = len(dates)
            expected = START + (index // 2) * WEEK + (index % 2) * 86400
            assert start == expected
            assert start*1000 <= t[0] <= t[-1] < (start+86400)*1000
            dates.append(start)
            yield index, start, t, bid + spread / 2
    assert len(dates) == 64


def after_spike(t, delta, start):
    # Two favorable ticks confirm a jump. Trade on the next tick only.
    idx = np.flatnonzero(delta < -.02)
    idx = idx[idx + 3 < len(t)]
    arrival = idx + 3
    gaps = np.r_[0, np.flatnonzero(np.diff(t) > 10000) + 1]
    last = gaps[gaps.searchsorted(arrival, side="right") - 1]
    valid = ((delta[idx+1] > 0) & (delta[idx+2] > 0)
             & (t[arrival] - t[idx] <= 5000)
             & (t[arrival] - t[last] >= 1800000)
             & (t[arrival] >= start*1000 + 1800000))
    return arrival[valid]


def features(t, changes, ids):
    # Use only ticks strictly before the minute that triggers the order.
    decision = (t[ids] // 60000) * 60000
    last = t.searchsorted(decision) - 1
    jumps = changes < -.02
    prev = np.maximum.accumulate(np.where(jumps, np.arange(len(t)), -1))[last]
    cols = {"age": np.where(prev >= 0, decision-t[prev], 1800000).clip(max=1800000)/1000,
            "size": np.where(prev >= 0, -changes[prev], 0.)}
    total = changes.cumsum()
    squares = (changes**2).cumsum()
    count = jumps.cumsum()
    for n in (5, 10, 20, 60, 180, 500):
        cols[f"move{n}"] = total[last] - total[last-n]
        cols[f"power{n}"] = squares[last] - squares[last-n]
        cols[f"jumps{n}"] = count[last] - count[last-n]
    return pd.DataFrame(cols)


def labels(t, changes, ids):
    # Retain complete seven-minute labels only. Never feed them to features.
    deadline = t[ids]+HORIZON*1000
    end = t.searchsorted(deadline, side="right") - 1
    count = np.cumsum(changes < -.02)
    gaps = np.cumsum(np.diff(t, prepend=t[0]) > 10000)
    valid = (deadline <= t[-1]) & (gaps[ids] == gaps[end])
    return valid, (count[end] > count[ids]).astype(int)


def train(samples):
    def join(part):
        return pd.concat([s[0] for s in part]), np.concatenate([s[1] for s in part])

    # First six weekends for learning. Freeze the low-risk quartile on the next two.
    x, y = join(samples[:12])
    cal, _ = join(samples[12:])
    model = XGBClassifier(n_estimators=80, max_depth=3, learning_rate=.05,
                          min_child_weight=30, n_jobs=2, random_state=11, tree_method="hist")
    model.fit(x, y)
    threshold = np.quantile(model.predict_proba(cal)[:, 1], .25)
    return model, threshold


def replay(t, mid, delta, ids, rule, spec, scenario):
    _, drift, snap, spacing, point, swap = spec
    factor, points = COSTS[scenario]
    spread = snap * factor
    slip = points * point
    side = -drift if rule.reverse else drift
    # Dollar target and cutoff both scale with the lot. Same price distance.
    target = cut = 2.
    hard = max(cut, spread + slip + spacing + point)
    until = losses = 0
    rows = []
    for i in ids:
        if losses >= 2 or len(rows) >= 10:
            break
        if t[i] < until or spread + 2*slip >= cut:
            continue
        end = t.searchsorted(t[i]+rule.seconds*1000)
        if end+1 >= len(t):
            break
        window = slice(i+1, end+1)
        path = (mid[window]-mid[i])*side - spread - 2*slip
        spike = delta[window] < -.02
        hit = np.flatnonzero((path >= target) | (path <= -cut) | spike)
        offset = hit[0] if len(hit) else len(path)-1
        k = i + 1 + offset
        if path[offset]+slip <= -hard:
            reason, j = "stop", k
        else:
            j = k+1
            reason = ("spike" if spike[offset] else "target" if path[offset] >= target
                      else "cut" if path[offset] <= -cut else "time")
        rollover = (t[i] // base.DAY)*base.DAY + 22*3600000
        if rollover <= t[i]:
            rollover += base.DAY
        fee = mid[i]*(-swap)/36000 if t[j] >= rollover else 0.
        gross = (mid[j]-mid[i])*side*rule.lots
        costs = (spread + 2*slip + fee)*rule.lots
        net = gross-costs
        rows.append(dict(entry=t[i], exit=t[j], gross=gross, costs=costs, net=net,
                         seconds=(t[j]-t[i])/1000, swap=fee*rule.lots, reason=reason,
                         spike=bool((delta[i+1:j+1] < -.02).any()),
                         gap=bool((np.diff(t[i:j+1]) > 10000).any())))
        losses += int(net < 0)
        until = t[j] + 3600000
    return rows

def metrics(d):
    d = d.sort_values("entry")
    assert (d.exit.values[:-1] < d.entry.values[1:]).all()
    balance = np.r_[0, d.net.cumsum()]
    dd = np.maximum.accumulate(balance)-balance
    weekly = d.groupby("week").net.sum()
    return dict(n=len(d), win_pct=(d.net > 0).mean()*100, gross=d.gross.sum(),
                costs=d.costs.sum(), net=d.net.sum(), dd=dd.max(), worst=d.net.min(),
                pnl_per_trade=d.net.mean(), avg_seconds=d.seconds.mean(), gaps=d.gap.sum(),
                swap=d.swap.sum(), spikes=d.spike.sum(), green_weeks=(weekly > 0).sum(),
                best_week=weekly.max(), without_best_week=d.net.sum()-weekly.max())


def opportunity_scan(t, mid, ids, spec):
    """Upper bound with perfect exit timing, even ignoring the emergency cut."""
    _, side, spread, _, point, _ = spec
    ids = ids[ids < t.searchsorted(t[-1]-70000)]
    gaps = np.cumsum(np.diff(t, prepend=t[0]) > 10000)
    # This descriptive scan has a strict clock deadline. Exclude incomplete
    # windows for all three horizons. Never apply this future mask to trades.
    ids = ids[gaps[ids] == gaps[t.searchsorted(t[ids]+60000)]]
    results = []
    for seconds in (15, 30, 60):
        ends = t.searchsorted(t[ids]+seconds*1000, side="right") - 1
        prices = mid * side
        peaks = np.array([prices[i+1:j+1].max()-prices[i] for i, j in zip(ids, ends)])
        results.append(dict(seconds=seconds, signals=len(ids),
                            cover_spread=int((peaks > spread).sum()),
                            cover_cost=int((peaks > spread+4*point).sum()),
                            reach_target=int((peaks >= spread+4*point+2).sum())))
    return results


def evaluate(k):
    spec = base.SPECS[k]
    name, side = spec[:2]
    trades, samples, scores, scans = [], [], [], []
    for ix, start, t, mid in days(k):
        period = PERIODS[ix//16]
        ids, delta = base.setup(t, mid, side, start)
        drift = ids["drift"]
        x = features(t, delta, drift)
        valid, y = labels(t, delta, drift)
        if ix < 16:
            samples.append((x[valid], y[valid]))
            continue
        if ix == 16:
            model, threshold = train(samples)
        for row in opportunity_scan(t, mid, drift, spec):
            scans.append(dict(symbol=name, period=period, **row))
        prob = model.predict_proba(x)[:, 1]
        low = prob <= threshold
        scores.append(pd.DataFrame(dict(symbol=name, period=period, y=y[valid],
                                        probability=prob[valid], selected=low[valid],
                                        threshold=threshold)))
        ids["post_tick"] = after_spike(t, delta, start)
        ids["accel"] = drift[(x.move10 > 0) & (2*x.move10 > x.move20)]
        ids["xgb"] = drift[low]
        for rule in RULES:
            for scenario in COSTS:
                rows = replay(t, mid, delta, ids[rule.signal], rule, spec, scenario)
                for row in rows:
                    trades.append(dict(symbol=name, period=period, week=ix//2,
                                       rule=rule.code, cost=scenario, lots=rule.lots, **row))
    return pd.DataFrame(trades), pd.concat(scores), pd.DataFrame(scans)


def main():
    parts = [evaluate(k) for k in (2, 3)]
    trades = pd.concat([p[0] for p in parts], ignore_index=True)
    scores = pd.concat([p[1] for p in parts], ignore_index=True)
    scans = pd.concat([p[2] for p in parts], ignore_index=True)
    scans.groupby(["symbol", "period", "seconds"], sort=False).sum().to_csv(f"{PREFIX}-scan.csv")
    out, ai = [], []
    for (name, period), d in scores.groupby(["symbol", "period"], sort=False):
        ai.append(dict(symbol=name, period=period, n=len(d), selected=d.selected.sum(),
                       cutoff=d.threshold.iloc[0], observed=d.y.mean(),
                       selected_rate=d.y[d.selected].mean(),
                       auc=roc_auc_score(d.y, d.probability),
                       brier=brier_score_loss(d.y, d.probability)))
    keys = ["symbol", "rule", "cost"]
    for (name, rule, cost), d in trades.groupby(keys, sort=False):
        for period in PERIODS[1:] + ("all",):
            part = d if period == "all" else d[d.period == period]
            out.append(dict(symbol=name, rule=rule, cost=cost, period=period, **metrics(part)))
    result = pd.DataFrame(out)
    assert len(out) == len(RULES)*len(COSTS)*2*4
    assert np.allclose(result.gross - result.costs, result.net)
    result.to_csv(f"{PREFIX}.csv", index=False, float_format="%.9f")
    pd.DataFrame(ai).to_csv(f"{PREFIX}-xgb.csv", index=False, float_format="%.6f")
    trades.to_csv(base.DATA/"gen11-trades.csv", index=False)
    print(result.query("cost == 'demo' and period == 'all'")[
        ["symbol","rule","n","costs","net","dd"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
