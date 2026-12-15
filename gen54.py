"""QuantLab 5.4: one independent condition at a time on SELL trailing activation."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from gen52 import replay
from gen53 import main as study, PRIOR as GEN52

PRIOR = GEN52.with_name('quantlab-gen53-saidas.json')
FILTERS = {
    'TREND': 'EMA20 < EMA50',
    'VOL': 'ATR14/close > prior 720h median (min 600)',
    'STRENGTH': 'ADX14 >= 25',
}
EXITS = {'ORIGINAL': ('ORIGINAL', 'ORIGINAL'), 'SELL_TRAIL': ('ORIGINAL', 'TRAIL'),
         **{name: ('ORIGINAL', 'TRAIL') for name in FILTERS}}


def smooth(series, n, alpha):
    """SMA seed, then exponential recursion. Restart warm-up after a gap."""
    result = np.full(len(series), np.nan)
    size = total = 0
    for i, value in enumerate(series.to_numpy(dtype=float)):
        if not np.isfinite(value):
            size = total = 0
        elif size < n:
            total += value
            size += 1
            if size == n:
                result[i] = total / n
        else:
            result[i] = result[i-1] + alpha * (value - result[i-1])
    return pd.Series(result, index=series.index)


def indicators(hourly):
    """Input rows use UTC open times. Output index is the first observable close time."""
    if not hourly.index.equals(pd.date_range(hourly.index[0], periods=len(hourly), freq='h', tz='UTC')):
        raise ValueError('Require regular H1 UTC with explicit gaps')
    h, l, c = hourly.high, hourly.low, hourly.close
    prev = c.shift()
    tr = pd.concat([h-l, (h-prev).abs(), (l-prev).abs()], axis=1).max(axis=1, skipna=False)
    up, down = h.diff(), -l.diff()
    plus = up.where((up > down) & (up > 0), 0.).where(tr.notna())
    minus = down.where((down > up) & (down > 0), 0.).where(tr.notna())
    pos, neg = smooth(plus, 14, 1/14), smooth(minus, 14, 1/14)
    # Common ATR denominator of the two directional indicators cancels in DX.
    dx = (100 * (pos-neg).abs() / (pos+neg)).mask(pos+neg == 0, 0.)
    relative = smooth(tr, 14, 1/14) / c
    result = pd.DataFrame(dict(
        fast=smooth(c, 20, 2/21), slow=smooth(c, 50, 2/51), relative=relative,
        median=relative.shift().rolling(720, min_periods=600).median(),
        adx=smooth(dx, 14, 1/14)))
    result.index += pd.Timedelta(hours=1)
    return result


def conditions(values):
    return pd.DataFrame({
        'TREND': values.fast < values.slow,
        'VOL': values.relative > values['median'],
        'STRENGTH': values.adx >= 25,
    })


def gates(hourly):
    flags = conditions(indicators(hourly))
    times = flags.index.as_unit('s').asi8
    def lookup(allowed):
        return lambda close: (close // 3600 * 3600) in allowed
    return {name: lookup(set(times[flags[name].to_numpy()])) for name in FILTERS}


def make_run(hourly):
    active = gates(hourly)

    def run(rows, tape, end, name):
        buy, sell = EXITS[name]
        gate = active.get(name)
        stats, trades = replay(rows, tape, end, buy, sell_arm=sell, sell_gate=gate)
        for t in trades:
            if t['updates']:
                if t['side'] != -1 or sell != 'TRAIL':
                    raise ValueError('Unexpected trailing stop')
                if gate is not None and not gate(t['updates'][0][0] + tape.seconds):
                    raise ValueError('Unconfirmed activation')
        return stats, trades

    return run


if __name__ == '__main__':
    study(*(Path(p) for p in sys.argv[1:]), version='5.4', prior=PRIOR,
          exits=EXITS, make_run=make_run, filters=FILTERS)
