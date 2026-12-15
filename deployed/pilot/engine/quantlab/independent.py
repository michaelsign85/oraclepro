"""BTC/USDT spot research. No engine, trading platform, leverage, shorting or external calls."""
from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from .robustness import blocks, bootstrap

RULES = ('BREAKOUT', 'REVERSION', 'TREND_4H')
CASH = 'CASH'
INITIAL = 10_000.
HOUR = 3600
WARMUP = 144
MAX_AGE = 48


@dataclass(frozen=True)
class Costs:
    fee: float
    slippage: float


# Hypotheses per fill, not a fee quote for a particular account.
COSTS = {'base': Costs(.001, .0002), 'stress': Costs(.0015, .0008)}


def features(bars):
    """Index is opening time. All values in row T are known at its OPEN."""
    if bars.index.tz is None or str(bars.index.tz) != 'UTC' or not bars.index.equals(
            pd.date_range(bars.index[0], periods=len(bars), freq='h', tz='UTC')):
        raise ValueError('Need a continuous UTC hourly index; represent gaps explicitly')
    close, high, low = bars.close, bars.high, bars.low
    prev = close.shift()
    tr = pd.concat([high-low, (high-prev).abs(), (low-prev).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    center, sigma = close.rolling(24).mean(), close.rolling(24).std(ddof=0)
    z = (close - center) / sigma.replace(0, np.nan)
    short = close.rolling(12).mean()
    conditions = {
        'BREAKOUT': (close > high.shift().rolling(48).max()) & (atr > atr.rolling(48).mean()),
        'REVERSION': (z.shift() < -2) & (z >= -2) & (z < -.5) & (close > prev),
    }
    # Each group [00:00,04:00) becomes observable at 04:00. Never use an unfinished H4.
    group = close.resample('4h', closed='left', label='right')
    four = group.last().where(group.count() == 4)
    up = (four.rolling(6).mean() > four.rolling(30).mean()).reindex(close.index, method='ffill')
    valid = close.rolling(WARMUP).count().shift().eq(WARMUP)
    result = pd.DataFrame({'atr':atr.shift()}, index=bars.index)
    for name, condition in conditions.items():
        result[name] = valid & condition.shift(fill_value=False)
    cross = (close > short) & (prev <= short.shift())
    result['TREND_4H'] = valid & up.eq(True) & cross.shift(fill_value=False)
    return result


def bracket(opening, atr, balance, costs):
    """Round down quantity; budget includes the drag at entry and estimated stop fill."""
    if not all(math.isfinite(v) and v > 0 for v in (opening, atr, balance)):
        return None
    entry = opening * (1 + costs.slippage)
    stop, target = entry - 2 * atr, entry + 3 * atr
    if not 0 < stop < opening or not math.isfinite(target):
        return None
    un = entry * (1 + costs.fee)
    per_unit = un - stop * (1 - costs.slippage) * (1 - costs.fee)
    quantity = math.floor(min(balance * .003 / per_unit, balance * .25 / un) * 1e5) / 1e5
    if quantity * entry < 10:
        return None
    return dict(entry=entry, stop=stop, target=target, units=quantity, risk=quantity*per_unit)


def trigger(p, t, opening, high, low):
    if opening <= p['stop']:
        return opening, 'STOP_GAP'
    if opening >= p['target']:
        return p['target'], 'TARGET_OPEN'
    if t - p['opened'] >= MAX_AGE * HOUR:
        return opening, 'TIME'
    if low <= p['stop']:
        return p['stop'], 'STOP'
    if high >= p['target']:
        return p['target'], 'TARGET'
    return None


def run(bars, signals, rule, costs):
    if rule not in (*RULES, CASH) or not bars.index.equals(signals.index):
        raise ValueError('Unexpected rule or unaligned signals')
    if bars.empty or pd.isna(bars.close.iloc[-1]):
        raise ValueError('Missing last closed hour')
    balance = peak = INITIAL
    drawdown = 0.
    position = None
    trades = []
    daily = {}
    missing = 0
    gap = False
    columns = bars[['open','high','low','close']].assign(atr=signals.atr,
              buy=signals[rule] if rule != CASH else False)
    for i, (stamp, opening, high, low, price, atr, buy) in enumerate(columns.itertuples(name=None)):
        t = int(stamp.timestamp())
        day = t // 86400
        daily.setdefault(day, 0.)
        if not math.isfinite(opening):
            missing += 1
            if position:
                gap = True
            continue
        if buy and position is None and i < len(columns)-1:
            position = bracket(opening, atr, balance, costs)
            if position:
                position['opened'] = t
                gap = False
        if position is None:
            continue
        p = position
        exit_event = trigger(p, t, opening, high, low)
        if exit_event is None and i == len(columns)-1:
            exit_event = (price, 'END')
        # Liquidation value at close for open trades. A gap stop may exceed the initial budget.
        exit_price = (exit_event[0] if exit_event else price) * (1-costs.slippage)
        commission = costs.fee * (exit_price+p['entry']) * p['units']
        net = (exit_price-p['entry']) * p['units'] - commission
        equity = balance + net
        peak = max(peak, equity)
        drawdown = max(drawdown, peak-equity)
        if exit_event:
            trades.append(dict(**p, closed_bar=t, exit=exit_price, reason=exit_event[1],
                               crossed_gap=gap, net=net, commission=commission))
            balance = equity
            daily[day] += net
            position = None
    if not math.isclose(sum(daily.values()), balance - INITIAL, abs_tol=1e-6):
        raise ValueError('Ledger mismatch')
    return dict(rule=rule, trades=trades, days=list(daily.values()), drawdown=round(drawdown, 2), missing=missing)


def summary(result):
    rows = result['trades']
    wins = [t['net'] for t in rows if t['net'] > 0]
    losses = [-t['net'] for t in rows if t['net'] < 0]
    n = len(rows)
    days = np.asarray(result['days'])
    risk = bootstrap(days, np.zeros_like(days), blocks(len(days)), n)
    low = high = None
    if n:
        rate, z = len(wins)/n, 1.96
        center = (rate + z*z/(2*n))/(1+z*z/n)
        half = z * math.sqrt(rate*(1-rate)/n + z*z/(4*n*n))/(1+z*z/n)
        low, high = round(100*(center-half), 2), round(100*(center+half), 2)
    return dict(n=n, net=round(float(days.sum()), 2), wins=len(wins), dd=result['drawdown'],
                avg=round(float(days.sum())/n, 3) if n else None,
                pf=round(sum(wins)/sum(losses), 3) if losses else None,
                win_interval=[low, high], risk=risk, fees=round(sum(t['commission'] for t in rows), 2),
                missing=result['missing'], gap_trades=sum(t['crossed_gap'] for t in rows))
