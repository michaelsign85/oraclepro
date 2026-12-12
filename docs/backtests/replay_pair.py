"""Replay of two pre-specified changes using Deriv history and the restored engine."""

import argparse
import base64
import gzip
import hashlib
import json
import logging
import math
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace


PERIODS = {'XAUUSD': ('2026-09-07', '2026-10-01'), 'BTCUSD': ('2026-10-05', '2026-10-29')}
INITIAL_BALANCE = 10_000.0
LOCK_FRACTION = 0.10


def utc(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())


def read_bundle(path):
    with gzip.open(path, 'rt', encoding='utf-8') as source:
        return json.load(source)


def net_summary(rows):
    wins = [row['net'] for row in rows if row['net'] > 0]
    losses = [row['net'] for row in rows if row['net'] < 0]
    return dict(trades=len(rows), wins=len(wins), losses=len(losses),
                win_pct=round(100 * len(wins) / len(rows), 2) if rows else None,
                average_loss=round(sum(losses) / len(losses), 2) if losses else None,
                profit_factor=round(sum(wins) / -sum(losses), 3) if losses else None,
                net=round(sum(row['net'] for row in rows), 2),
                commission=round(sum(row['commission'] for row in rows), 2),
                swap=round(sum(row['swap'] for row in rows), 2),
                slippage=round(sum(row['slippage'] for row in rows), 2),
                spread_at_entry=round(sum(row['spread_at_entry'] for row in rows), 2),
                exit_reasons=dict(Counter(row['reason'] for row in rows)))


def replay(settings, market, symbol, model_path, start, end, *, costs, variant):
    import numpy as np
    import pandas as pd
    from backtest import mt5, read_bars, inference_sequences, session_allowed, stop_or_target
    from main import TradingEngine
    from modules import automatic_gold as gold_module
    from modules.ai_brain import AIBrain
    from modules.data_collector import DataPipeline
    from modules.risk_manager import RiskManager
    from tensorflow.keras.models import load_model

    bars = {int(key[1:]) * 60 if key.startswith('M') else 3600: read_bars(value)
            for key, value in market['bars'].items()}
    minutes = bars[60].loc[(bars[60].index >= start) & (bars[60].index < end)]
    if len(minutes) < 10_000 or minutes.index[0] != start or minutes.index[-1] < end - 3600:
        raise ValueError(f'Insufficient M1 coverage for {symbol}: {len(minutes)} minutes')
    records = {seconds: frame.to_records() for seconds, frame in bars.items()}
    closes = {seconds: frame.index.to_numpy() + seconds for seconds, frame in bars.items()}
    pipe = DataPipeline(settings)
    brain = AIBrain(settings)
    enriched = pipe.add_indicators(pipe.clean(bars[300]))
    moments, sequences = inference_sequences(enriched, settings.ai.lstm.features,
                                             settings.ai.lstm.sequence_length)
    mask = (moments + 300 >= start) & (moments + 300 < end)
    if not mask.any():
        raise ValueError(f'Missing closed M5 signals for {symbol}')
    outputs = load_model(model_path, compile=False).predict(sequences[mask], batch_size=512, verbose=0)
    if outputs.shape[1:] == (3,):
        from modules.gold_direction import direction_score

        scores = [direction_score(row)[0] for row in outputs]
    elif outputs.shape[1:] == (1,):
        scores = outputs[:, 0]
    else:
        raise ValueError(f'Unexpected direction model output {outputs.shape}')
    probabilities = dict(zip(moments[mask] + 300, scores))

    balance = peak = INITIAL_BALANCE
    worst = 0.0
    now = start
    active = {}
    rows = []
    counters = Counter()
    quote = None
    real_time = time.time
    real_gold_datetime = gold_module.datetime
    spec = SimpleNamespace(**market['specs'])
    spec.trade_tick_value = spec.trade_contract_size * spec.trade_tick_size
    spread_sample = minutes.loc[minutes['spread'] > 0, 'spread']
    median = float(spread_sample.median())
    if not math.isfinite(median):
        raise ValueError(f'No historical spread for {symbol}')
    slip = max(2 * spec.point, 2.0 if costs == 'stress' and symbol == 'BTCUSD' else 0)
    if costs == 'stress' and symbol == 'XAUUSD':
        slip = max(slip, 0.05)
    commission_per_lot = 6.0 if costs == 'stress' else 0.0
    minimum_distance = max(spec.trade_stops_level, spec.trade_freeze_level) * spec.point
    reason = 'BREAKEVEN'
    last_order = -3600
    last_direction = None
    last_result = 0
    consecutive_losses = 0
    prior_day = None
    day_balance = balance

    class PlaybackDatetime(datetime):
        @classmethod
        def utcnow(cls):
            return cls.fromtimestamp(now, timezone.utc).replace(tzinfo=None)

    def spread_price(points):
        value = (points or median) * spec.point
        if costs == 'stress':
            return max(value, 25.0) if symbol == 'BTCUSD' else 1.5 * value
        return value

    def set_quote(bid, spread):
        nonlocal quote
        spec.spread = round(spread / spec.point)
        quote = SimpleNamespace(bid=bid, ask=bid + spread)

    def rates_as_of(_symbol, period, offset, count):
        seconds = period * 60
        end_index = int(np.searchsorted(closes[seconds], now, side='right')) - offset
        return records[seconds][max(0, end_index - count):end_index]

    def fetch_ohlcv(_symbol=None, timeframe='M5', bars=500, **kwargs):
        seconds = {'M5': 300, 'H1': 3600}[timeframe]
        end_index = int(np.searchsorted(closes[seconds], now, side='right'))
        return frames[seconds].iloc[max(0, end_index - bars):end_index]

    frames = bars
    mt5.copy_rates_from_pos = rates_as_of
    mt5.symbol_info = lambda _: spec
    mt5.symbol_info_tick = lambda _: quote
    mt5.account_info = lambda: SimpleNamespace(balance=balance)

    def mark(position):
        return quote.bid if position['sign'] == 1 else quote.ask

    def size(position):
        return position['volume'] * spec.trade_contract_size

    def positions():
        return [SimpleNamespace(ticket=key, symbol=symbol, price_open=p['entry'],
                                type=0 if p['sign'] == 1 else 1, sl=p['sl'], tp=p['tp'],
                                time=p['entry_at'], volume=p['volume'],
                                profit=p['sign'] * (mark(p) - p['entry']) * size(p))
                for key, p in active.items()]

    def close(key, price, label, exit_slip):
        nonlocal balance, last_result, consecutive_losses
        p = active.pop(key)
        fee = p['volume'] * commission_per_lot
        net = p['sign'] * (price - p['entry']) * size(p) + p['swap'] - fee
        balance += net
        last_result = net
        consecutive_losses = consecutive_losses + 1 if net < 0 else 0
        rows.append(dict(p, exit_at=now, exit=price, reason=label, net=net, commission=fee,
                         slippage=(slip + exit_slip) * size(p)))
        return True

    def market_close(key, *args):
        p = active.get(key)
        return bool(p and close(key, mark(p) - p['sign'] * slip, reason, slip))

    def modify(key, sl, tp):
        p = active.get(key)
        if p is None or tp != p['tp']:
            return False
        if reason == 'BREAKEVEN' and variant and symbol == 'BTCUSD':
            direction = p['sign']
            locked = p['entry'] + direction * abs(p['entry'] - p['initial_sl']) * LOCK_FRACTION
            locked = direction * math.ceil(direction * locked / spec.trade_tick_size - 1e-8) * spec.trade_tick_size
            if direction * (mark(p) - locked) >= minimum_distance - 1e-8:
                sl = round(locked, spec.digits)
                label = 'BREAKEVEN_PLUS'
            else:
                label = reason
        else:
            label = reason
        if p['sign'] * (sl - p['sl']) <= 0 or p['sign'] * (mark(p) - sl) < minimum_distance - 1e-8:
            return False
        p['sl'] = sl
        p['stop_source'] = label
        counters[label] += 1
        return True

    executor = SimpleNamespace(get_open_positions=positions, modify_position=modify, close_position=market_close)
    risk = RiskManager(settings, executor)
    collector = SimpleNamespace(fetch_ohlcv=fetch_ohlcv)
    automatic_gold = gold_module.AutomaticGoldEngine(settings, collector, risk)
    overview = SimpleNamespace(_settings=settings, executor=executor, collector=collector, pipeline=pipe,
                               brain=brain, _smart_profit_guard=None, _last_trade_time={},
                               orchestrator=SimpleNamespace(on_error=lambda *_: None))
    overview._smart_profit_guard = TradingEngine._smart_profit_guard.__get__(overview)
    profile = settings.get_symbol_strategy(symbol)
    brain.lstm.predict = lambda *args, **kwargs: (probability, abs(probability - 0.5) * 2)

    def try_open():
        nonlocal last_order, last_direction, probability
        cooldown = 3600 if consecutive_losses >= 3 else 1800 if last_result < 0 else 900
        if now - last_order < cooldown or len(active) >= settings.trading.max_positions_per_symbol:
            return
        end_index = int(enriched.index.searchsorted(now - 300, side='right'))
        frame = enriched.iloc[end_index - 481:end_index]
        if len(frame) < 60 or frame.index[-1] != now - 300:
            return
        probability = float(probabilities[now])
        signal = brain.generate_signal(frame, None, symbol=symbol)
        direction = signal.direction
        strategy = 'ORACLE'
        if symbol == 'XAUUSD':
            old_trade_time = automatic_gold._last_trade_time
            decision = automatic_gold.generate_decision(signal.confidence, direction if direction != 'NEUTRAL' else None)
            if not decision.allowed:
                return
            direction = decision.direction
            strategy = decision.selectedStrategy
            technical, _ = brain._technical_signal(frame, profile)
            if variant and strategy == 'AI_CONFIRMED' and technical != direction:
                counters['GOLD_FILTERED'] += 1
                automatic_gold._last_trade_time = old_trade_time
                return
            sl, tp, volume = decision.stopLoss, decision.takeProfit, decision.recommendedLot
        else:
            if direction not in ('BUY', 'SELL'):
                return
            sign = 1 if direction == 'BUY' else -1
            if any(p['sign'] != sign or sign * (mark(p) - p['entry']) < 0 for p in active.values()):
                return
            if sign * frame['macd_hist'].iloc[-1] < 0 or (last_direction and last_direction != direction and signal.confidence < 0.18):
                return
            if TradingEngine._signal_quality_filter(overview, direction, frame, symbol) == 'BLOCK':
                return
            adapted = dict(signal.metadata)
            adapted['atr_sl_mult'] = max(adapted['atr_sl_mult'], 2.8)
            adapted['atr_tp_mult'] = max(adapted['atr_tp_mult'], 3.5)
            reference = quote.ask if sign == 1 else quote.bid
            levels = risk.calculate_levels_atr(direction, reference, frame['atr'].iloc[-1], adapted,
                                               symbol, signal.strength)
            if levels.risk_reward_ratio < settings.ai.signal_thresholds.min_rr:
                return
            sl, tp, volume = levels.stop_loss, levels.take_profit, levels.position_size
            if abs(reference - sl) < 1.5 * (quote.ask - quote.bid):
                return
        sign = 1 if direction == 'BUY' else -1
        if symbol == 'XAUUSD':
            last_order = now
        correct_side = (sl < quote.bid < quote.ask < tp if sign == 1 else tp < quote.bid < quote.ask < sl)
        if not correct_side or not spec.volume_min <= volume <= settings.trading.lot_size + 1e-8:
            return
        if any(p['sign'] != sign for p in active.values()):
            return
        if (sign * ((quote.bid if sign == 1 else quote.ask) - sl) < minimum_distance - 1e-8
                or sign * (tp - (quote.bid if sign == 1 else quote.ask)) < minimum_distance - 1e-8):
            return
        entry = (quote.ask if sign == 1 else quote.bid) + sign * slip
        counters['OPENED'] += 1
        active[counters['OPENED']] = dict(entry=entry, entry_at=now, direction=direction, sign=sign,
                                         initial_sl=sl, sl=sl, tp=tp, volume=volume, swap=0.0,
                                         spread_at_entry=(quote.ask - quote.bid) * volume * spec.trade_contract_size,
                                         strategy=strategy, stop_source='SL')
        last_order = now
        last_direction = direction

    def apply_rollover(previous, current):
        # Rollover at 22:00 UTC is an explicit approximation for historical charges.
        for day_end in range(((previous.Index - 79200) // 86400 + 1) * 86400 + 79200,
                             current + 1, 86400):
            weekday = (datetime.fromtimestamp(day_end, timezone.utc).weekday() + 1) % 7
            if symbol == 'XAUUSD' and weekday in (0, 6):
                continue
            multiplier = 3 if weekday == spec.swap_rollover3days else 1
            for p in active.values():
                rate = spec.swap_long if p['sign'] == 1 else spec.swap_short
                per_unit = rate * spec.point if spec.swap_mode == 1 else rate / 100 / 360 * previous.close
                p['swap'] += size(p) * per_unit * multiplier

    previous = None
    probability = 0.5
    time.time = lambda: now
    gold_module.datetime = PlaybackDatetime
    try:
        for candle in minutes.itertuples():
            now = candle.Index
            day = (now - 14_400) // 86_400
            if day != prior_day:
                day_balance, prior_day = balance, day
            if previous and active:
                apply_rollover(previous, now)
            if (now in probabilities and previous and previous.Index + 60 == now and session_allowed(now, settings)
                    and balance > day_balance * (1 - settings.risk.max_daily_loss_pct / 100)):
                set_quote(candle.open, spread_price(previous.spread))
                try_open()
            spread = spread_price(candle.spread)
            for key, p in list(active.items()):
                hit = stop_or_target(p, candle, spread, slip)
                if hit:
                    price, label = hit
                    close(key, price, label, 0 if label == 'TP' else slip)
            now += 60
            set_quote(candle.close, spread)
            equity = balance + sum(p['sign'] * (mark(p) - p['entry']) * size(p) + p['swap']
                                   - p['volume'] * commission_per_lot for p in active.values())
            peak, worst = max(peak, equity), max(worst, peak - equity)
            if active:
                reason = 'BREAKEVEN'
                risk.apply_breakeven()
                reason = 'TRAILING'
                risk.apply_trailing_stop()
                reason = 'SPM'
                risk.smart_position_monitor()
                if now in probabilities:
                    probability = float(probabilities[now])
                    reason = 'AIRA'
                    TradingEngine._ai_position_reanalyze(overview)
                reason = 'EARLY_EXIT'
                TradingEngine._check_early_exit(overview)
                last_order = max(last_order, overview._last_trade_time.get(symbol, last_order))
            previous = candle
        for key in list(active):
            reason = 'END_OF_SAMPLE'
            market_close(key)
        worst = max(worst, peak - balance)
    finally:
        time.time = real_time
        gold_module.datetime = real_gold_datetime
    return dict(net_summary(rows), max_drawdown=round(worst, 2),
                m1_bars=len(minutes), entry_signal_bars=len(probabilities),
                median_spread=round(median * spec.point, spec.digits),
                spread_distinct=int(spread_sample.nunique()), spread_missing=int((minutes['spread'] <= 0).sum()),
                changes=dict(counters)), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot-dir', required=True, type=Path)
    parser.add_argument('--gold-bundle', required=True, type=Path)
    parser.add_argument('--btc-bars', required=True, type=Path)
    parser.add_argument('--gold-bars', type=Path)
    parser.add_argument('--gold-model', type=Path)
    parser.add_argument('--gold-macd', action='store_true')
    parser.add_argument('--period', nargs=2, metavar=('START_UTC', 'END_UTC'))
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--symbol', required=True, choices=PERIODS)
    parser.add_argument('--case', nargs=2, metavar=('COSTS', 'RULE'), required=True)
    args = parser.parse_args()
    costs, rule = args.case
    if costs not in ('base', 'stress') or rule not in ('current', 'candidate'):
        parser.error('Valid cases use base/stress and current/candidate')
    if args.symbol != 'XAUUSD' and (args.gold_bars or args.gold_model or args.gold_macd):
        parser.error('Gold model, bars and MACD confirmation are specific to XAUUSD')
    sys.path.insert(0, str(args.pilot_dir.resolve() / 'backtest-btc'))
    from backtest import load_settings

    symbol = args.symbol
    start_day, end_day = args.period or PERIODS[symbol]
    bundle = read_bundle(args.gold_bundle)
    market = bundle['markets'][symbol]
    if symbol == 'BTCUSD':
        market['bars'] = read_bundle(args.btc_bars)
    elif args.gold_bars:
        market['bars'] = read_bundle(args.gold_bars)
    weights = args.gold_model.read_bytes() if args.gold_model else base64.b64decode(bundle['models'][symbol])
    model_hash = hashlib.sha256(weights).hexdigest()
    scenario = dict(symbol=symbol, costs=costs, rule=rule, start=start_day, end_exclusive=end_day,
                    model_sha256=model_hash)
    if args.out.is_file():
        previous = json.loads(args.out.read_text(encoding='utf-8'))
        if any(previous.get(key) != value for key, value in scenario.items()) or previous.get('gold_macd', False) != args.gold_macd:
            parser.error('Output path already contains a different scenario')
    with tempfile.TemporaryDirectory() as temporary:
        model_path = Path(temporary, 'model.keras')
        model_path.write_bytes(weights)
        settings_path = Path(temporary, 'settings.json')
        if args.gold_macd:
            bundle['settings']['automatic_gold']['requireMacdForAiConfirmed'] = True
        settings_path.write_text(json.dumps(bundle['settings']), encoding='utf-8')
        logging.basicConfig(level=logging.ERROR)
        settings = load_settings(settings_path)
        print(f'{symbol} {costs} {rule} {start_day}..{end_day} UTC', flush=True)
        metrics, trades = replay(settings, market, symbol, model_path,
                                 utc(start_day), utc(end_day), costs=costs, variant=rule == 'candidate')
    result = dict(scenario, gold_macd=args.gold_macd, metrics=metrics, trades=trades)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(metrics, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    main()
