"""Offline QuantLab Gen 5: BTCUSD Deriv CFD, no gateway or order methods."""
from dataclasses import dataclass
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent/'deployed/pilot/engine'))
from quantlab import expected, independent as sim, meta, robustness

CAPITAL = 10000.
FAMILIES = sim.RULES
DIRECTIONS = ('BUY', 'SELL', 'BOTH')
COLS = (*meta.PRICE, *meta.VOLUME, 'short_side')
HOUR = 3600
MAX_AGE = 48
CUTOFF = 1.0


def utc(day):
    return int(pd.Timestamp(day, tz='UTC').timestamp())


def read_frame(pack, seconds):
    frame = pd.DataFrame(pack['rows'], columns=pack['columns']).set_index('time')
    if (frame.empty or not frame.index.is_monotonic_increasing or not frame.index.is_unique
            or (frame.index % seconds).any() or not np.isfinite(frame.to_numpy()).all()
            or (frame.low <= 0).any() or (frame.spread < 0).any()
            or (frame.high < frame[['open','close','low']].max(axis=1)).any()
            or (frame.low > frame[['open','close','high']].min(axis=1)).any()):
        raise ValueError('Invalid quote archive')
    frame.index = pd.to_datetime(frame.index, unit='s', utc=True)
    return frame.rename(columns={'tick_volume':'volume'}).asfreq(f'{seconds}s')


def signals(bars):
    """Mirror the Gen 4 conditions on the negative price, never log a negative price."""
    frame = meta.design(bars)
    negative = bars.assign(open=-bars.open, high=-bars.low, low=-bars.high, close=-bars.close)
    inverse = sim.features(negative)
    parts = []
    for side in (1, -1):
        f = frame.copy()
        f['side'] = side
        f['short_side'] = int(side < 0)
        if side < 0:
            for rule in FAMILIES:
                f[rule] = inverse[rule].shift(1, fill_value=False)
            for field in ('r3','r12','r48','volume_pressure'):
                f[field] = -f[field]
            for field in ('range_pos','wick'):
                f[field] = 1 - f[field]
        for rule in FAMILIES:
            p = f.loc[f[rule]].copy()
            p['rule'] = rule
            p['is_break'] = int(rule == 'BREAKOUT')
            p['is_revert'] = int(rule == 'REVERSION')
            parts.append(p)
    rows = pd.concat(parts).sort_index(kind='stable')
    rows = rows.loc[np.isfinite(rows[list(COLS)]).all(axis=1) & (rows.atr > 0)]
    if rows.reset_index().duplicated(['time','rule']).any():
        raise ValueError('Conflicting directions')
    return rows


@dataclass
class Market:
    times: np.ndarray
    quotes: np.ndarray
    seconds: int
    spec: dict
    slip: float
    fee: float
    risk_rate: float = .003
    exposure_limit: float = .25
    reserved: float = 0.

    @classmethod
    def make(cls, frame, spec, seconds, stress):
        if (spec['trade_contract_size'] != 1 or spec['currency_profit'] != 'USD' or
                spec['swap_mode'] != 5 or spec['trade_tick_size'] != .001 or spec['point'] != .001
                or spec['volume_step'] != .01 or spec['volume_min'] != .01):
            raise ValueError('Unexpected BTCUSD specification')
        # The current candle minimum spread is not known when the candle opens.
        quotes = frame[['open','high','low','close']].copy()
        quotes['spread'] = frame.spread.where(frame.spread > 0).ffill().shift() * spec['point']
        if stress:
            quotes['spread'] = quotes.spread.clip(lower=25.)
        times = frame.index.as_unit('s').asi8
        return cls(times, quotes.to_numpy(), seconds, spec, 2. if stress else .002,
                   6. if stress else 0.)

    def bracket(self, price, side, spread, atr, balance):
        tick = self.spec['point']
        entry = price + (spread if side == 1 else 0.) + side*self.slip
        distance = math.ceil(2*atr/tick)*tick
        target = math.ceil(3*atr/tick)*tick
        minimum = max(self.spec['trade_stops_level'], self.spec['trade_freeze_level'])*tick
        if distance - spread - self.slip < minimum:
            return None
        per_unit = distance + self.slip + self.fee
        available = max(0., balance*self.exposure_limit - self.reserved)
        lots = min(balance*self.risk_rate/per_unit, available/entry, self.spec['volume_max'])
        lots = math.floor(lots*100+1e-9)/100
        if lots < self.spec['volume_min']:
            return None
        return entry, round(entry-side*distance,3), round(entry+side*target,3), lots, lots*per_unit

    def trade(self, at, side, atr, balance, end):
        """One position. End is exclusive. Gap stops pay the worse open, limits never improve."""
        i = int(np.searchsorted(self.times, at))
        if i >= len(self.times) or self.times[i] != at or at >= end:
            return None
        p, _, _, _, spr = self.quotes[i]
        if not math.isfinite(p+spr):
            return None
        order = self.bracket(p, side, spr, atr, balance)
        if not order:
            return None
        entry, stop, target, qty, planned = order
        deadline = min(end, at + MAX_AGE*HOUR)
        marks = []
        swap = 0.
        fee = qty*self.fee
        gap = False
        rate = self.spec['swap_long' if side == 1 else 'swap_short']
        last = None
        for j in range(i, len(self.times)):
            t = int(self.times[j])
            if t >= deadline:
                break
            opening, high, low, close, spread = self.quotes[j]
            if not math.isfinite(opening):
                gap = True
                continue
            if last is not None:
                swap += rollover(last[0], t, last[1], qty, rate, self.spec)
            last = (t, close, spread)
            offset = spread if side < 0 else 0.
            first = opening + offset
            worst = (low if side > 0 else high) + offset
            best = (high if side > 0 else low) + offset
            marks.append(side*(first-entry)*qty + swap - fee)
            if side*(first-target) >= -1e-8:
                price, reason = target, 'TP'
            elif side*(worst-stop) <= 1e-8:
                price, reason = (min(first,stop) if side > 0 else max(first,stop)), 'SL'
            elif side*(best-target) >= -1e-8:
                price, reason = target, 'TP'
            else:
                marks.append(side*(close+offset-entry)*qty + swap - fee)
                continue
            break
        else:
            t = deadline
        if t >= deadline:
            t, close, spread = last
            price = close + (spread if side < 0 else 0.)
            reason = 'TIME' if deadline == at + MAX_AGE*HOUR else 'END'
            if t+self.seconds < deadline:
                gap = True
        exit_slip = 0. if reason == 'TP' else self.slip
        price -= side*exit_slip
        net = side*(price-entry)*qty + swap - fee
        marks.append(net)
        return dict(at=int(at), close_at=t, side=side, entry=entry, exit=price, stop=stop,
                    target=target, qty=qty, risk=planned, reason=reason, net=net, gap=gap,
                    spread=(spr+spread)*qty/2, slippage=(self.slip+exit_slip)*qty,
                    commission=fee, swap=swap, marks=marks)


def rollover(previous, now, price, qty, rate, spec):
    # Same historical approximation as replay_pair. MT5 uses Sunday=0.
    total = 0.
    start = ((previous-79200)//86400 + 1)*86400 + 79200
    for close in range(start, now+1, 86400):
        weekday = (close//86400 + 4) % 7
        factor = 3 if weekday == spec['swap_rollover3days'] else 1
        total += rate/36000 * price * qty * factor
    return total


def labels(rows, market, start, end):
    sub = rows[(rows.at_s >= start) & (rows.at_s + MAX_AGE*HOUR < end)].copy()
    net = []
    for r in sub.itertuples():
        trade = market.trade(r.at_s, r.side, r.atr, CAPITAL, end)
        net.append(trade['net'] if trade and not trade['gap'] else np.nan)
    sub['net'] = net
    sub = sub.dropna(subset=['net'])
    # Give simultaneous/overlapping opportunities less weight.
    times = sub.at_s.to_numpy()
    count = np.searchsorted(times, times+MAX_AGE*HOUR) - np.searchsorted(times, times-MAX_AGE*HOUR, 'right')
    sub['weight'] = 1./count
    return sub


def replay(rows, market, start, end, rule, direction, arm):
    mask = (rows.at_s >= start) & (rows.at_s < end) & (rows.rule == rule)
    if direction != 'BOTH':
        mask &= rows.side == (1 if direction == 'BUY' else -1)
    if arm == 'EV':
        mask &= rows.ev >= CUTOFF
    selected = rows[mask]
    ledger, equity = [], [CAPITAL]
    balance, free = CAPITAL, start
    rejected = 0
    daily = np.zeros((end-start)//86400)
    for r in selected.itertuples():
        if r.at_s < free:
            continue
        trade = market.trade(r.at_s, r.side, r.atr, balance, end)
        if trade is None:
            rejected += 1
            continue
        equity.extend(balance+m for m in trade.pop('marks'))
        balance += trade['net']
        daily[(trade['close_at']-start)//86400] += trade['net']
        free = trade['close_at'] + market.seconds
        trade['ev'] = float(r.ev)
        ledger.append(trade)
    values = np.array(equity)
    peak = np.maximum.accumulate(values)
    total = lambda key: sum(float(t[key]) for t in ledger)
    assert abs(total('net')-daily.sum()) < 1e-6
    assert abs(values[-1]-CAPITAL-daily.sum()) < 1e-6
    cost = total('spread') + total('commission') + total('slippage') - total('swap')
    stats = dict(n=len(ledger), signals=len(selected), skipped=rejected,
                 buy=sum(t['side']==1 for t in ledger), wins=sum(t['net']>0 for t in ledger),
                 gaps=sum(t['gap'] for t in ledger), dd=round(float((peak-values).max()),2),
                 dd_pct=round(float(((peak-values)/peak).max()*100),3),
                 net=round(total('net'),2), cost=round(cost,2),
                 **{k:round(total(k),2) for k in ('spread','commission','slippage','swap')})
    return stats, daily, ledger


def evaluate(rows, markets, start, end, out, name):
    samples = robustness.blocks((end-start)//86400)
    results = {}
    trades = {}
    for costs, market in markets.items():
        for rule in FAMILIES:
            for direction in DIRECTIONS:
                prev = None
                for arm in ('CONTROL','EV'):
                    key = '/'.join((rule, direction, arm, costs))
                    stats, daily, ledger = replay(rows, market, start, end, rule, direction, arm)
                    if stats['n']:
                        pnl = daily[samples].sum(axis=1)
                        stats['p05'] = round(float(np.quantile(pnl,.05)),2)
                        if prev is not None:
                            stats['delta05'] = round(float(np.quantile(pnl-prev,.05)),2)
                        prev = pnl
                    else:
                        prev = np.zeros(len(samples))
                    results[key] = stats
                    trades[key] = ledger
    save(out/f'{name}-trades.json', trades)
    return results


def choose(stats):
    # One decision before opening the test set. No retuning on the test.
    eligible = []
    for rule in FAMILIES:
        for side in DIRECTIONS:
            key = rule+'/'+side
            for cost in ('base','stress'):
                ev = stats[key+'/EV/'+cost]
                ref = stats[key+'/CONTROL/'+cost]
                if not (ev['n'] >= 30 and not ev['gaps'] and ev['dd'] <= 500
                        and ev['net'] > max(0,ref['net']) and ev['p05'] > 0
                        and ev['delta05'] > 0):
                    break
            else:
                eligible.append(key)
    return max(eligible, key=lambda k:stats[k+'/EV/stress']['net'], default='CASH')


def save(path, obj):
    data = json.dumps(obj, allow_nan=False, sort_keys=True, separators=(',',':'),
                      default=lambda x:x.item()).encode()
    path.write_bytes(data+b'\n')
    return sha256(data+b'\n').hexdigest()


def main(archive, out):
    raw = json.loads(gzip.decompress(archive.read_bytes()))
    if raw['symbol'] != 'BTCUSD':
        raise ValueError('Expected BTCUSD')
    out.mkdir(parents=True,exist_ok=False)
    h = read_frame(raw['H1'], HOUR)
    m = read_frame(raw['M15'], 900)
    matched = h.open.dropna().index.intersection(m.open.dropna().index)
    if len(matched)<8000 or not np.allclose(h.open.loc[matched],m.open.loc[matched],rtol=0,atol=.001):
        raise ValueError('History mismatch')
    train, cal, valid, test, end = map(utc, ['2022-01-01','2024-01-01','2025-01-01',
                                            '2026-01-01','2026-12-15'])
    if h.index[0].timestamp()>train-144*HOUR or m.index[0].timestamp()>test-900 or min(
            f.index[-1].timestamp()+seconds for f,seconds in ((h,HOUR),(m,900))) < end:
        raise ValueError('Incomplete window')
    def markets(f, step):
        return {k:Market.make(f,raw['specs'],step,k=='stress') for k in ('base','stress')}
    def proposals(frame):
        r = signals(frame)
        r['at_s'] = r.index.as_unit('s').asi8
        return r
    history = h[h.index < pd.Timestamp(test,unit='s',tz='UTC')]
    old = proposals(history)
    train_tapes = markets(history,HOUR)
    training = labels(old, train_tapes['stress'], train, cal)
    calibration = labels(old, train_tapes['stress'], cal, valid)
    model = expected.fit_one(training, calibration, COLS)
    def score(rows):
        rows['ev'] = model['offset'] + model['slope']*expected.raw_predict(rows,model)
        if not np.isfinite(rows.ev).all():
            raise ValueError('Invalid prediction')
        return rows
    model_hash = save(out/'model.json',model)
    v = evaluate(score(old), train_tapes, valid, test, out, 'validation')
    selected = choose(v)
    frozen = dict(version='gen5-deriv-v1', choice=selected, model=model_hash, validation=v,
                  n_train=len(training), n_cal=len(calibration), slope=model['slope'],
                  offset=model['offset'], cutoff=CUTOFF)
    gate_hash = save(out/'gate.json',frozen)
    print('Frozen', selected, len(training), len(calibration),model['slope'],flush=True)
    full = score(proposals(h))
    check = full[full.at_s < test]
    assert np.array_equal(check.at_s,old.at_s) and np.allclose(check.ev,old.ev)
    current = full[(full.at_s>=test)&(full.at_s<end)]
    final = evaluate(current, markets(m,900), test, end, out, 'test')
    sensitivity = evaluate(current, markets(h,HOUR), test, end, out, 'test-h1')
    report = dict(**frozen, gate_sha=gate_hash, archive_sha=sha256(archive.read_bytes()).hexdigest(),
                  test=final, hourly=sensitivity, matched=len(matched), specs=raw['specs'],
                  n_signals=len(current), min_ev=current.ev.min(), max_ev=current.ev.max(),
                  missing={k:int(f.close.isna().sum()) for k,f in [('H1',h),('M15',m)]})
    save(out/'report.json',report)
    print('Signals',len(current),current.ev.min(),current.ev.max())
    for k,s in final.items():
        if k.endswith('/base'):
            other = final[k[:-4]+'stress']
            print(k[:-5],s['n'],s['cost'],s['net'],s['dd'],'|',
                  other['n'],other['cost'],other['net'],other['dd'])


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
