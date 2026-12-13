"""Treina candidatos com velas M5 fechadas do terminal demo."""

import argparse
import gzip
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
from gold_models import write_json
from oracle_runtime import FOREX_SYMBOLS


ENGINE = Path('/pilot/engine')
DIRECTORY = Path('/state/training')
STATE = DIRECTORY / 'status.json'
BAR_COUNT = 12000
WINDOW = 481  # 500 candles used by the bot, after indicator warmup


def status_update(state, **fields):
    report = {'state': state, **fields}
    if state == 'complete' and fields.get('symbol') == 'XAUUSD':
        write_json(DIRECTORY / 'latest-XAUUSD.json', report)
    if state == 'complete' and fields.get('symbol') == 'FOREX':
        write_json(DIRECTORY / 'latest-FOREX.json', report)
    write_json(STATE, report)


def history(symbol):
    def rpc(method, *args):
        request = Request('http://127.0.0.1:18743/mt5', json.dumps({'method': method, 'args': args}).encode())
        with urlopen(request, timeout=8) as response:
            payload = json.load(response)
        if 'error' in payload:
            raise RuntimeError(payload['error'])
        return payload['result']

    timeframe = rpc('constants')['TIMEFRAME_M5']
    rows = {}
    anchor = None
    for offset in range(1, BAR_COUNT + 1, 740):
        batch = rpc('copy_rates_from_pos', symbol, timeframe, offset, 750)
        if not batch or not batch['rows']:
            break
        columns = batch['columns']
        if anchor is None:
            anchor = batch['rows'][-1][0]
        rows.update((row[0], row) for row in batch['rows'] if row[0] <= anchor)
    if len(rows) < 4000:
        raise RuntimeError('Histórico M5 insuficiente')
    frame = pd.DataFrame(sorted(rows.values())[-BAR_COUNT:], columns=columns).set_index('time')
    return frame.rename(columns={'real_volume': 'volume'})


def samples(data, features, size, cost, *, exclude_flat=False):
    feature_values = data[features].astype(np.float32)
    values = feature_values.to_numpy()
    prices = data['close'].to_numpy()
    minima = feature_values.rolling(WINDOW).min().to_numpy(dtype=np.float32)[WINDOW - 1:-1]
    span = feature_values.rolling(WINDOW).max().to_numpy(dtype=np.float32)[WINDOW - 1:-1] - minima
    windows = np.lib.stride_tricks.sliding_window_view(values, size, axis=0).transpose(0, 2, 1)
    windows = windows[WINDOW - size:-1]
    normalized = np.zeros(windows.shape, dtype=np.float32)
    np.subtract(windows, minima[:, None, :], out=normalized)
    np.divide(normalized, span[:, None, :], out=normalized, where=span[:, None, :] != 0)
    at = data.index.to_numpy()
    contiguous_target = np.diff(at)[WINDOW - 1:] == 300
    if exclude_flat:
        contiguous_target &= prices[WINDOW:] != prices[WINDOW - 1:-1]
    target = prices[WINDOW:] > prices[WINDOW - 1:-1] * (1 + cost)
    return normalized[contiguous_target], target[contiguous_target].astype(np.float32), at[WINDOW:][contiguous_target]


def run(job, symbol):
    status_update('running', stage='history', job=job, symbol=symbol)
    bars = history(symbol)
    sys.path.insert(0, str(ENGINE))
    os.chdir(ENGINE)
    import tensorflow as tf
    from config.config import load_settings
    from modules.data_collector import DataPipeline

    tf.keras.utils.set_random_seed(202603)
    settings = load_settings(ENGINE / 'settings-demo.json')
    pipeline = DataPipeline(settings)
    data = pipeline.add_indicators(pipeline.clean(bars))
    cost = settings.simulation.slippage_points * 0.00001 + settings.simulation.commission_per_lot / 10000
    x, y, dates = samples(data, settings.ai.lstm.features, settings.ai.lstm.sequence_length, cost)
    test_at = int(len(x) * 0.8)
    validate_at = int(test_at * 0.85)
    gap = WINDOW  # Purge shared lookback windows at each split.
    train = slice(None, validate_at - gap)
    validation = slice(validate_at, test_at - gap)
    test = slice(test_at, None)
    if validate_at <= gap or test_at - validate_at <= gap:
        raise RuntimeError('Histórico insuficiente para separar treino, validação e teste')

    status_update('running', stage='training', job=job, candles=len(bars), symbol=symbol)
    strategy = settings.get_symbol_strategy(symbol)
    active_path = ENGINE / (strategy.lstm_model if strategy else settings.ai.lstm.model_path)
    model = tf.keras.models.load_model(active_path, compile=False)
    head = model.layers[-1]
    encoder = tf.keras.Model(model.inputs, head.input)
    # Reuse the learned features and retrain the classification head only.
    embeddings = encoder.predict(x, batch_size=64, verbose=0)
    held_out = y[test]
    balanced = lambda scores: float(np.mean([np.mean((scores[held_out == label] >= 0.5) == label)
                                             for label in (0, 1)]))
    evaluate = lambda scores: {
        'accuracy': float(np.mean((scores >= 0.5) == held_out)),
        'balanced_accuracy': balanced(scores),
        'log_loss': float(tf.reduce_mean(tf.keras.losses.binary_crossentropy(held_out[:, None], scores[:, None]))),
    }
    if len(np.unique(held_out)) != 2:
        raise RuntimeError('A janela de teste precisa conter as duas classes')
    base = evaluate(head(embeddings[test]).numpy().reshape(-1))
    inputs = tf.keras.Input(shape=embeddings.shape[1:])
    classifier = tf.keras.Model(inputs, head(inputs))
    classifier.compile(optimizer=tf.keras.optimizers.Adam(0.001), loss='binary_crossentropy')
    classifier.fit(embeddings[train], y[train], validation_data=(embeddings[validation], y[validation]),
                   epochs=5, batch_size=128, shuffle=False, verbose=0,
                   callbacks=[tf.keras.callbacks.EarlyStopping(patience=2, restore_best_weights=True)])
    candidate = evaluate(head(embeddings[test]).numpy().reshape(-1))
    temporary = DIRECTORY / f'candidate-{job}.tmp.keras'
    model.save(temporary)
    temporary.replace(DIRECTORY / f'candidate-{job}.keras')
    status_update('complete', job=job, candles=len(bars), test_samples=len(held_out), symbol=symbol,
                  test_start=datetime.fromtimestamp(int(dates[test_at]), timezone.utc).isoformat(),
                  baseline=base, candidate=candidate)


def evaluate_direction(target, scores):
    values = np.clip(np.asarray(scores, dtype=np.float64).reshape(-1), 1e-7, 1 - 1e-7)
    upward = target == 1
    if not upward.any() or upward.all():
        raise RuntimeError('A janela de teste precisa conter as duas direções')
    predicted = values >= 0.5
    return {
        'accuracy': float(np.mean(predicted == upward)),
        'balanced_accuracy': float((np.mean(predicted[upward]) + np.mean(~predicted[~upward])) / 2),
        'log_loss': float(-np.mean(np.where(upward, np.log(values), np.log1p(-values)))),
        'actual_up': float(upward.mean()),
        'predicted_up': float(predicted.mean()),
    }


def balanced_examples(datasets, masks):
    features, labels, weights = [], [], []
    for symbol, (x, y, _) in datasets.items():
        choose = masks[symbol]
        target = y[choose]
        counts = np.bincount(target.astype(int), minlength=2)
        if counts.min() == 0:
            raise RuntimeError(f'{symbol}: janela sem exemplos suficientes nas duas direções')
        features.append(x[choose])
        labels.append(target)
        weights.append(1 / counts[target.astype(int)])
    weight = np.concatenate(weights)
    return np.concatenate(features), np.concatenate(labels), weight / weight.mean()


def run_forex(job, exported_bars=None):
    status_update('running', stage='history', job=job, symbol='FOREX', symbols=FOREX_SYMBOLS)
    sys.path.insert(0, str(ENGINE))
    os.chdir(ENGINE)
    import tensorflow as tf
    from config.config import load_settings
    from modules.data_collector import DataPipeline

    tf.keras.utils.set_random_seed(202603)
    settings = load_settings(ENGINE / 'settings-demo.json')
    pipeline = DataPipeline(settings)
    paths = {settings.get_symbol_strategy(s).lstm_model for s in FOREX_SYMBOLS}
    if len(paths) != 1:
        raise RuntimeError('Os pares Forex precisam compartilhar o mesmo modelo de referência')
    model = tf.keras.models.load_model(ENGINE / paths.pop(), compile=False)
    head = model.layers[-1]
    encoder = tf.keras.Model(model.inputs, head.input)
    datasets, counts, lookbacks = {}, {}, {}
    for symbol in FOREX_SYMBOLS:
        status_update('running', stage='history', job=job, symbol='FOREX', symbols=FOREX_SYMBOLS, working_symbol=symbol)
        if exported_bars is None:
            bars = history(symbol)
        else:
            raw = exported_bars[symbol]
            bars = pd.DataFrame(raw['rows'], columns=raw['columns']).set_index('time')
            bars = bars.rename(columns={'real_volume': 'volume'})
            if not bars.index.is_unique or not bars.index.is_monotonic_increasing:
                raise RuntimeError(f'{symbol}: histórico duplicado ou fora de ordem')
        data = pipeline.add_indicators(pipeline.clean(bars))
        # Forex aprende a direção. Custos de uma entrada/saída pertencem à simulação da estratégia.
        x, y, dates = samples(data, settings.ai.lstm.features, settings.ai.lstm.sequence_length, 0, exclude_flat=True)
        if len(y) < 3000:
            raise RuntimeError(f'{symbol}: histórico insuficiente para as três janelas')
        counts[symbol] = len(bars)
        timestamps = data.index.to_numpy()
        lookbacks[symbol] = timestamps[np.searchsorted(timestamps, dates) - WINDOW]
        status_update('running', stage='training', job=job, symbol='FOREX', symbols=FOREX_SYMBOLS,
                      working_symbol=symbol, candles=sum(counts.values()))
        datasets[symbol] = encoder.predict(x, batch_size=64, verbose=0), y, dates
        del x, bars, data

    validation_start = max(dates[int(len(dates) * 0.68)] for _, _, dates in datasets.values())
    test_start = max(dates[int(len(dates) * 0.8)] for _, _, dates in datasets.values())
    # Nunca reutilizar velas da janela futura, inclusive quando ela atravessa um fim de semana.
    def purge_before(future):
        return min(lookbacks[s][np.searchsorted(dates, future)] for s, (_, _, dates) in datasets.items())

    train_end = purge_before(validation_start)
    validation_end = purge_before(test_start)
    train_masks = {s: dates < train_end for s, (_, _, dates) in datasets.items()}
    validation_masks = {s: (dates >= validation_start) & (dates < validation_end)
                        for s, (_, _, dates) in datasets.items()}
    test_masks = {s: dates >= test_start for s, (_, _, dates) in datasets.items()}
    train = balanced_examples(datasets, train_masks)
    validation = balanced_examples(datasets, validation_masks)
    before = {s: evaluate_direction(y[test_masks[s]], head(x[test_masks[s]]).numpy())
              for s, (x, y, _) in datasets.items()}

    status_update('running', stage='training', job=job, symbol='FOREX', symbols=FOREX_SYMBOLS, candles=sum(counts.values()))
    inputs = tf.keras.Input(shape=train[0].shape[1:])
    classifier = tf.keras.Model(inputs, head(inputs))
    classifier.compile(optimizer=tf.keras.optimizers.Adam(0.001), loss='binary_crossentropy')
    classifier.fit(train[0], train[1], sample_weight=train[2], validation_data=validation,
                   epochs=10, batch_size=128, shuffle=True, verbose=0,
                   callbacks=[tf.keras.callbacks.EarlyStopping(patience=2, restore_best_weights=True)])
    pairs = {s: {'candles': counts[s], 'test_samples': int(test_masks[s].sum()), 'baseline': before[s],
                 'candidate': evaluate_direction(y[test_masks[s]], head(x[test_masks[s]]).numpy())}
             for s, (x, y, _) in datasets.items()}

    def average(model):
        return {metric: float(np.mean([pair[model][metric] for pair in pairs.values()]))
                for metric in ('accuracy', 'balanced_accuracy', 'log_loss')}

    temporary = DIRECTORY / f'candidate-{job}.tmp.keras'
    model.save(temporary)
    temporary.replace(DIRECTORY / f'candidate-{job}.keras')
    status_update('complete', job=job, symbol='FOREX', symbols=FOREX_SYMBOLS, candles=sum(counts.values()),
                  test_samples=sum(pair['test_samples'] for pair in pairs.values()), pairs=pairs,
                  test_start=datetime.fromtimestamp(int(test_start), timezone.utc).isoformat(),
                  baseline=average('baseline'), candidate=average('candidate'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('job')
    parser.add_argument('symbol', nargs='?', default='BTCUSD')
    parser.add_argument('--history', type=Path)
    parser.add_argument('--engine', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    job, symbol = args.job, args.symbol
    exported_bars = None
    if args.history:
        if symbol != 'FOREX' or not (args.engine and args.output):
            parser.error('Histórico exportado exige FOREX, --engine e --output.')
        ENGINE = args.engine.resolve()
        DIRECTORY = args.output.resolve()
        DIRECTORY.mkdir(parents=True, exist_ok=True)
        STATE = DIRECTORY / 'status.json'
        with gzip.open(args.history, 'rt', encoding='utf-8') as source:
            exported_bars = json.load(source)
        names = ('M1', 'M5', 'M15', 'M30', 'H1', 'H4', 'D1', 'W1', 'MN1')
        sys.modules['MetaTrader5'] = SimpleNamespace(**{f'TIMEFRAME_{name}': count
                                                       for count, name in enumerate(names)})
    try:
        if symbol == 'FOREX':
            run_forex(job, exported_bars)
        else:
            run(job, symbol)
    except Exception:
        status_update('failed', job=job, symbol=symbol)
        raise
