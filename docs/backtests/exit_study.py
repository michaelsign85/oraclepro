"""Offline BTC exit experiments; no broker or model imports."""
import math
from statistics import median

ARMS = ('PULLBACK', 'NET_BE', 'TRAIL_R', 'TIME_15')


def observe(position, candle, spread, slip, units, fee, hit, gap):
    """Net liquidation estimates. Do not assume which extremum came before a fill."""
    p = position
    p['crossed_gap'] = p.get('crossed_gap', False) or gap
    if hit:
        p['censored_exit'] = True
        return  # The confirmed fill will be included in settle().
    sign = p['sign']
    # The feed is bid OHLC. Closing a short requires crossing the spread.
    offset = (spread if sign < 0 else 0) - sign * slip
    def value(price):
        return sign * (price + offset - p['entry']) * units + p['swap'] - fee
    low, high = value(candle.low), value(candle.high)
    p['mfe'] = max(p.get('mfe', 0.), high, low)
    p['mae'] = max(p.get('mae', 0.), -high, -low)


def settle(p, net):
    p['mfe'] = max(p.get('mfe', 0.), net)
    p['mae'] = max(p.get('mae', 0.), -net)
    p.setdefault('censored_exit', False)
    p.setdefault('crossed_gap', False)


def action(rule, p, now, mark, slip, units, fee, tick, minimum):
    """Return an action for the M1 close, never a retroactive intrabar stop."""
    if rule not in ARMS:
        raise ValueError('Unknown exit rule')
    if rule == 'PULLBACK':
        return None
    side = p['sign']
    entry = p['entry']
    risk = side * (entry - p['initial_sl'])
    if min(risk, units, tick) <= 0 or now <= p['entry_at']:
        return None
    move = side * (mark - entry)
    friction = slip + (fee - p['swap']) / units
    if rule == 'TIME_15':
        return 'close' if now - p['entry_at'] >= 900 and move < friction else None
    if rule == 'NET_BE':
        if move < .35 * risk:
            return None
        protected = max(0., friction)
    else:  # TRAIL_R: ratchet by closed quotes, never by a candle high or low.
        if move < .50 * risk:
            return None
        protected = move - .30 * risk
    # Round toward the protected side, then check broker spacing and old stop.
    level = side * math.ceil((side * entry + protected) / tick - 1e-9) * tick
    if (side * (level - p['sl']) <= 1e-9 or side * (mark - level) <= 0
            or side * (mark - level) < minimum - 1e-9 or side * (p['tp'] - level) <= 0):
        return None
    return level


def summarize(trades):
    losses = [t for t in trades if t['net'] < 0]
    return {
        'median_mfe': round(median(t['mfe'] for t in trades), 2) if trades else None,
        'median_mae': round(median(t['mae'] for t in trades), 2) if trades else None,
        'losses': len(losses),
        'positive_then_lost': sum(int(t['mfe'] > 0) for t in losses),
        'censored': sum(int(t['censored_exit']) for t in trades),
        'gap_trades': sum(int(t['crossed_gap']) for t in trades),
    }
