"""Local, order-free replacement for the external pilot backtest helper used by replay_pair."""
from datetime import datetime, timedelta, timezone
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

mt5 = SimpleNamespace(TIMEFRAME_M1=1, TIMEFRAME_M5=5, TIMEFRAME_M15=15, TIMEFRAME_M30=30,
                      TIMEFRAME_H1=60, TIMEFRAME_H4=240, TIMEFRAME_D1=1440, TIMEFRAME_W1=10080,
                      TIMEFRAME_MN1=43200, ORDER_TYPE_BUY=0, ORDER_TYPE_SELL=1)
sys.modules['MetaTrader5'] = mt5


def read_bars(payload):
    bars = pd.DataFrame(payload['rows'], columns=payload['columns']).set_index('time')
    if not bars.index.is_unique or not bars.index.is_monotonic_increasing:
        raise ValueError('Candle timestamps must be unique and increasing')
    return bars.rename(columns={'real_volume': 'volume'})


def inference_sequences(enriched, features, length):
    # As in the original pilot: 500 bars less 19 used for indicator warm-up.
    values = enriched[features].astype(np.float64)
    width = 481
    if not 1 <= length <= width or len(values) < width:
        raise ValueError('Invalid LSTM window')
    past = values.rolling(width)
    low = past.min().to_numpy()[width-1:]
    span = past.max().to_numpy()[width-1:] - low
    sequences = np.lib.stride_tricks.sliding_window_view(values.to_numpy(), length, axis=0)
    sequences = sequences.transpose(0, 2, 1)[width-length:]
    scaled = np.divide(sequences - low[:, None, :], span[:, None, :],
                       out=np.zeros(sequences.shape, dtype=np.float32), where=span[:, None, :] != 0)
    return values.index[width-1:].to_numpy(), scaled


def session_allowed(timestamp, settings):
    hours = settings.trading.allowed_hours
    clock = datetime.fromtimestamp(timestamp, timezone(timedelta(hours=-4))).strftime('%H:%M')
    start, end = hours['start'], hours['end']
    return start <= clock <= end if start < end else clock >= start or clock <= end


def stop_or_target(position, candle, spread, slip):
    sl, tp = position['sl'], position['tp']
    if position['direction'] == 'BUY':
        stop, target, fill = candle.low <= sl, candle.high >= tp, min(candle.open, sl) - slip
    else:
        stop, target = candle.high + spread >= sl, candle.low + spread <= tp
        fill = max(candle.open + spread, sl) + slip
    if stop:
        return fill, position.get('stop_source', 'SL')
    if target:
        return tp, 'TP'
    return None
