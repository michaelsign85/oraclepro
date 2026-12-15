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


def reuse_identical_window(transform):
    """Cache the latest immutable bar window of each size within one replay."""
    recent = {}

    def cached(frame):
        key = len(frame)
        hit = recent.get(key)
        if hit is not None and frame.equals(hit[0]):
            return hit[1].copy()
        result = transform(frame)
        if len(recent) >= 4 and key not in recent:
            recent.clear()
        recent[key] = frame.copy(), result.copy()
        return result
    return cached


def replay(settings, market, symbol, model_path, start, end, *, costs, variant, review=None, local_engine=False,
           exit_rule=None, gold_m5_recovery=False, gold_early_emergency=None, gold_m15_regime=False,
           neutral_network=False, gold_day_cap=False, gold_entries=None, gold_shadow=False,
           gold_exit_model=None, forex=None):
    fx = forex is not None
    tape = forex.get('tape') if fx else None
    opening = forex.get('opening') if fx else None
    proposals = forex.get('proposals') if fx else None
    if proposals is not None and opening is not None:
        raise ValueError('Alternative FX entries need closed candles')
    entry_seconds = forex.get('entry_seconds',300) if fx else 300
    if entry_seconds not in (300,900,1800) or (opening is not None and entry_seconds!=300):
        raise ValueError('Unsupported entry timeframe')
    if fx and (symbol not in ('EURUSD','GBPUSD','USDJPY') or not local_engine or variant
               or gold_shadow or gold_exit_model or model_path or review):
        raise ValueError('Forex replays require the isolated local FX configuration')
    if gold_exit_model is not None and not gold_shadow:
        raise ValueError('Gold exit model requires offline shadow observations')
    if (neutral_network or gold_day_cap or gold_shadow) and (not local_engine or symbol != 'XAUUSD'):
        raise ValueError('Offline gold study only')
    technical_only = model_path is None and not neutral_network and not fx
    if gold_entries is not None and not (technical_only and local_engine and symbol == 'XAUUSD'):
        raise ValueError('Alternative gold entries are for offline technical studies only')
    if (technical_only or gold_m5_recovery) and (symbol != 'XAUUSD' or variant):
        raise ValueError('The gold comparison requires XAUUSD and the reference strategy')
    if technical_only and gold_m5_recovery:
        raise ValueError('Test the M5 filter with the reference model')
    if gold_early_emergency is not None and (symbol != 'XAUUSD' or not local_engine):
        raise ValueError('The early emergency comparison requires the local gold engine')
    if gold_m15_regime and symbol != 'XAUUSD':
        raise ValueError('The M15 regime comparison requires XAUUSD')
    if exit_rule is not None:
        import exit_study
        if not local_engine or variant or symbol != 'BTCUSD' or exit_rule not in exit_study.ARMS:
            raise ValueError('Exit study requires offline BTCUSD reference engine')
    import numpy as np
    import pandas as pd
    if local_engine:
        from market_history import mt5, read_bars, inference_sequences, session_allowed, stop_or_target
    else:
        from backtest import mt5, read_bars, inference_sequences, session_allowed, stop_or_target
    from main import TradingEngine
    from modules import automatic_gold as gold_module
    from modules.ai_brain import AIBrain
    from modules.data_collector import DataPipeline
    from modules.risk_manager import RiskManager

    bars = {int(key[1:]) * 60 if key.startswith('M') else 3600: read_bars(value)
            for key, value in market['bars'].items()}
    minutes = bars[60].loc[(bars[60].index >= start) & (bars[60].index < end)]
    # Short shadow checks must still cover at least 95% of every requested minute.
    min_bars = 10_000
    if gold_shadow and end-start < 10_000*60:
        min_bars = max(3000, math.ceil(.95*(end-start)/60))
    if len(minutes) < min_bars or minutes.index[0] != start or minutes.index[-1] < end - 3600:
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
    signal_times = moments[mask] + 300
    if fx:
        probabilities = {t:forex['scores'][t] if forex['scores'] is not None else .5 for t in signal_times}
    elif technical_only or neutral_network:
        probabilities = dict.fromkeys(signal_times, 0.5)
    else:
        from tensorflow.keras.models import load_model

        predictions = load_model(model_path, compile=False).predict(sequences[mask], batch_size=512, verbose=0)
        probabilities = dict(zip(signal_times, predictions.reshape(-1)))

    # Isolate the entry horizon from the M5 re-analysis of existing positions.
    entry_frame, entry_probabilities = enriched, probabilities
    if entry_seconds!=300:
        entry_frame = pipe.add_indicators(pipe.clean(bars[entry_seconds]))
        entry_probabilities = forex['entry_scores']

    if proposals is not None:
        # Minute reviews often ask for exactly the same 60 closed M5 candles.
        pipe.clean = reuse_identical_window(pipe.clean)
        pipe.add_indicators = reuse_identical_window(pipe.add_indicators)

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
    if fx and costs == 'measured':
        slip = 0.0
    if tape is not None and costs == 'quotes':
        slip = 0.0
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

    known_spread = bars[60]['spread'].where(bars[60]['spread'] > 0).ffill()

    def spread_price(points):
        value = points * spec.point
        if fx and costs == 'measured':
            return value + 6 * spec.point
        if costs == 'stress':
            return max(value, 25.0) if symbol == 'BTCUSD' else 1.5 * value
        return value

    def set_quote(bid, spread):
        nonlocal quote
        spec.spread = round(spread / spec.point)
        quote = SimpleNamespace(bid=bid, ask=bid + spread)
        if symbol == 'USDJPY':
            spec.trade_tick_value = spec.trade_contract_size * spec.trade_tick_size / bid

    def rates_as_of(_symbol, period, offset, count):
        seconds = period * 60
        end_index = int(np.searchsorted(closes[seconds], now, side='right')) - offset
        if opening is not None and seconds in (900,3600) and offset==0:
            # Only the close is used in the live M15/H1 trend check.
            past = records[seconds][end_index-count:end_index].copy()
            past[:-1] = past[1:].copy()
            past[-1]['close'] = quote.bid
            return past
        return records[seconds][max(0, end_index - count):end_index]

    def fetch_ohlcv(_symbol=None, timeframe='M5', bars=500, **kwargs):
        seconds = {'M5': 300, 'H1': 900 if gold_m15_regime else 3600}[timeframe]
        end_index = int(np.searchsorted(closes[seconds], now, side='right'))
        return frames[seconds].iloc[max(0, end_index - bars):end_index]

    frames = bars
    mt5.copy_rates_from_pos = rates_as_of
    mt5.symbol_info = lambda _: spec
    mt5.symbol_info_tick = lambda _: quote
    mt5.account_info = lambda: SimpleNamespace(balance=balance)

    def mark(position):
        return quote.bid if position['sign'] == 1 else quote.ask

    def size(position, price=None):
        conversion = (price or quote.bid) if symbol == 'USDJPY' else 1
        return position['volume'] * spec.trade_contract_size / conversion

    def positions():
        return [SimpleNamespace(ticket=key, symbol=symbol, price_open=p['entry'],
                                type=0 if p['sign'] == 1 else 1, sl=p['sl'], tp=p['tp'],
                                time=p['entry_at'], volume=p['volume'],
                                profit=p['sign'] * (mark(p) - p['entry']) * size(p))
                for key, p in active.items()]

    def close(key, price, label, exit_slip, hit_spread=None):
        nonlocal balance, last_result, consecutive_losses
        p = active.pop(key)
        if tape is not None:
            closing_spread = quote.ask-quote.bid if hit_spread is None else hit_spread
            p['spread_cost'] = (p['spread_at_entry'] + closing_spread * size(p,price))/2
            tape.release(now,p['sign'],hit_spread is not None)
        fee = p['volume'] * commission_per_lot
        net = p['sign'] * (price - p['entry']) * size(p, price) + p['swap'] - fee
        if exit_rule is not None:
            exit_study.settle(p, net)
        balance += net
        last_result = net
        consecutive_losses = consecutive_losses + 1 if net < 0 else 0
        rows.append(dict(p, exit_at=now, exit=price, reason=label, net=net, commission=fee,
                         slippage=slip * size(p,p['entry']) + exit_slip * size(p,price)))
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
    if gold_entries is not None:
        # Keep the same sizing, stop and position management as the technical arm.
        def select(regime, ind, ai_direction):
            strategy, side = gold_entries[now]
            if regime != ('TREND_UP' if side == 'BUY' else 'TREND_DOWN'):
                return 'NO_TRADE', None, 'H1'
            return strategy, side, 'M5/H1'
        automatic_gold._select_strategy = select
    overview = SimpleNamespace(_settings=settings, executor=executor, collector=collector, pipeline=pipe,
                               brain=brain, _smart_profit_guard=None, _last_trade_time={},
                               orchestrator=SimpleNamespace(on_error=lambda *_: None))
    overview._smart_profit_guard = TradingEngine._smart_profit_guard.__get__(overview)
    profile = settings.get_symbol_strategy(symbol)
    brain.lstm.predict = lambda *args, **kwargs: (probability, abs(probability - 0.5) * 2)

    def try_open():
        nonlocal last_order, last_direction, probability
        if proposals is not None and now not in proposals:
            return
        if gold_entries is not None and now not in gold_entries:
            return
        if gold_day_cap:
            floating = sum(p['sign'] * (mark(p) - p['entry']) * size(p) + p['swap']
                           for p in active.values())
            if balance + floating <= day_balance * (1 - settings.automatic_gold.dailyLossLimitPct / 100):
                counters['DAILY_LIMIT'] += 1
                return
        cooldown = 3600 if consecutive_losses >= 3 else 1800 if last_result < 0 else 900
        fixed = fx and forex.get('fixed_entries') and proposals is not None
        if (not fixed and now - last_order < cooldown) or len(active) >= settings.trading.max_positions_per_symbol:
            return
        end_index = int(entry_frame.index.searchsorted(now - entry_seconds, side='right'))
        frame = entry_frame.iloc[end_index - 481:end_index]
        if len(frame) < 60 or frame.index[-1] != now - entry_seconds:
            return
        probability = float(entry_probabilities[now])
        if opening is not None:
            if now not in opening.index:
                return
            frame = pd.concat([frame.iloc[1:],opening.loc[[now],frame.columns]])
            probability = float(opening.at[now,'prob'])
        if proposals is not None:
            strategy,side=proposals[now]
            if side not in (-1,1):
                raise ValueError('Invalid alternative entry side')
            direction='BUY' if side==1 else 'SELL'
            signal=SimpleNamespace(metadata={'network_vote':'NEUTRAL','technical_vote':direction},
                                   strength=.5)
        elif technical_only:
            direction = 'NEUTRAL'
            confidence = settings.automatic_gold.minConfidenceScore
        else:
            signal = brain.generate_signal(frame, None, symbol=symbol)
            direction, confidence = signal.direction, signal.confidence
        if proposals is None:
            strategy = 'ORACLE'
        if symbol == 'XAUUSD':
            old_trade_time = automatic_gold._last_trade_time
            decision = automatic_gold.generate_decision(confidence, direction if direction != 'NEUTRAL' else None)
            if not decision.allowed:
                return
            direction = decision.direction
            strategy = decision.selectedStrategy
            technical, _ = brain._technical_signal(frame, profile)
            if variant and strategy in ('AI_CONFIRMED', 'COMBINED') and technical != direction:
                counters['GOLD_FILTERED'] += 1
                automatic_gold._last_trade_time = old_trade_time
                return
            if gold_m5_recovery and strategy in ('AI_CONFIRMED', 'COMBINED'):
                indicators = automatic_gold._compute_indicators(fetch_ohlcv(symbol, 'M5', bars=200))
                hist, previous = indicators['macd_hist'], indicators['macd_hist_prev']
                against = (hist > 0 and hist > previous) if direction == 'SELL' else (hist < 0 and hist < previous)
                if against:
                    counters['GOLD_M5_RECOVERY_FILTERED'] += 1
                    automatic_gold._last_trade_time = old_trade_time
                    return
            sl, tp, volume = decision.stopLoss, decision.takeProfit, decision.recommendedLot
        else:
            if direction not in ('BUY', 'SELL'):
                return
            sign = 1 if direction == 'BUY' else -1
            if any(p['sign'] != sign or sign * (mark(p) - p['entry']) < 0 for p in active.values()):
                return
            if proposals is None:
                if sign * frame['macd_hist'].iloc[-1] < 0 or (last_direction and last_direction != direction and signal.confidence < 0.18):
                    return
                if TradingEngine._signal_quality_filter(overview, direction, frame, symbol) == 'BLOCK':
                    return
            adapted = dict(signal.metadata)
            if not fx:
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
        correct_side = (sl < quote.bid < quote.ask < tp if sign == 1 else tp < quote.bid < quote.ask < sl)
        if not correct_side or not spec.volume_min <= volume <= settings.trading.lot_size + 1e-8:
            return
        if any(p['sign'] != sign for p in active.values()):
            return
        if (sign * ((quote.bid if sign == 1 else quote.ask) - sl) < minimum_distance - 1e-8
                or sign * (tp - (quote.bid if sign == 1 else quote.ask)) < minimum_distance - 1e-8):
            return
        entry = (quote.ask if sign == 1 else quote.bid) + sign * slip
        if fx:
            spread = quote.ask - quote.bid
            risk_usd = abs(entry-sl) * size({'volume':volume},entry)
            if not forex['allow'](now, sign, abs(entry-sl), spread):
                counters['FX_FILTERED'] += 1
                return
        if review is not None:
            loss = (abs(entry - sl) + slip) * volume * spec.trade_contract_size + volume * commission_per_lot
            equity = balance + sum(p['sign'] * (mark(p) - p['entry']) * size(p) + p['swap']
                                   - p['volume'] * commission_per_lot for p in active.values())
            if not review(now, symbol, strategy, direction, entry, sl, tp, quote.ask - quote.bid,
                          loss, equity, frame['close'].tail(13)):
                counters['REVIEW_FILTERED'] += 1
                if symbol == 'XAUUSD':
                    automatic_gold._last_trade_time = old_trade_time
                return
        if symbol == 'XAUUSD' and hasattr(automatic_gold, 'record_open'):
            automatic_gold.record_open(decision)
        counters['OPENED'] += 1
        active[counters['OPENED']] = dict(entry=entry, entry_at=now, direction=direction, sign=sign,
                                         initial_sl=sl, sl=sl, tp=tp, volume=volume, swap=0.0,
                                         spread_at_entry=(quote.ask - quote.bid) * volume * spec.trade_contract_size,
                                         strategy=strategy, stop_source='SL')
        if fx:
            active[counters['OPENED']].update(risk_usd=risk_usd,spread=spread,
                spread_at_entry=spread * size({'volume':volume},entry),
                vote=signal.metadata['network_vote'],technical=signal.metadata['technical_vote'])
        last_order = now
        last_direction = direction

    def apply_rollover(previous, current):
        # Rollover at 22:00 UTC is an explicit approximation for historical charges.
        for day_end in range(((previous.Index - 79200) // 86400 + 1) * 86400 + 79200,
                             current + 1, 86400):
            weekday = (datetime.fromtimestamp(day_end, timezone.utc).weekday() + 1) % 7
            if fx and weekday in (0,6):
                continue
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
            if not math.isfinite(known_spread.at[now]):
                continue
            if tape is not None:
                tape.begin(now)
            if (now in entry_probabilities and previous and previous.Index + 60 == now and session_allowed(now, settings)
                    and balance > day_balance * (1 - settings.risk.max_daily_loss_pct / 100)):
                set_quote(candle.open, spread_price(known_spread.at[previous.Index]))
                if tape is None or tape.available:
                    if tape is not None:
                        set_quote(*tape.quote(first=True))
                    try_open()
            spread = spread_price(known_spread.at[now])
            for key, p in list(active.items()):
                if tape is not None and tape.available:
                    hit = tape.hit(p,slip)
                    if hit:
                        price,label,hit_spread = hit
                        close(key,price,label,0 if label=='TP' else slip,hit_spread)
                    continue
                hit = stop_or_target(p, candle, spread, slip)
                if exit_rule is not None:
                    gap = previous is not None and previous.Index + 60 != now
                    exit_study.observe(p, candle, spread, slip, size(p), p['volume'] * commission_per_lot,
                                       hit, bool(gap))
                if hit:
                    price, label = hit
                    if tape is not None:
                        tape.fallbacks += 1
                    close(key, price, label, 0 if label == 'TP' else slip,spread if tape is not None else None)
            now += 60
            set_quote(candle.close, spread)
            if tape is not None and tape.available:
                set_quote(*tape.quote(first=False))
            equity = balance + sum(p['sign'] * (mark(p) - p['entry']) * size(p) + p['swap']
                                   - p['volume'] * commission_per_lot for p in active.values())
            peak, worst = max(peak, equity), max(worst, peak - equity)
            if tape is not None:
                tape.curve.append((now,equity-INITIAL_BALANCE))
            if active:
                reason = 'BREAKEVEN'
                risk.apply_breakeven()
                reason = 'TRAILING'
                risk.apply_trailing_stop()
                reason = 'SPM'
                if gold_early_emergency is None:
                    risk.smart_position_monitor()
                else:
                    risk.smart_position_monitor(gold_early_emergency=gold_early_emergency)
                if not technical_only and now in probabilities:
                    probability = float(probabilities[now])
                    reason = 'AIRA'
                    TradingEngine._ai_position_reanalyze(overview)
                reason = 'EARLY_EXIT'
                TradingEngine._check_early_exit(overview)
                if gold_shadow or fx:
                    # One decision per position at the first losing minute from 3 to 9.
                    # Earlier protective exits keep priority. No change to orders.
                    for key, p in list(active.items()):
                        age = now - p['entry_at']
                        if 180 <= age < 600 and 'shadow' not in p:
                            net_now = ((p['sign'] * (mark(p) - p['entry']) - slip) * size(p)
                                       + p['swap'] - p['volume'] * commission_per_lot)
                            if net_now < 0:
                                p['shadow'] = dict(at=now, net=net_now)
                                if fx and forex['cut'](p,now,net_now):
                                    reason = 'FX_MODEL_EXIT'
                                    market_close(key)
                                if gold_exit_model is not None and gold_exit_model(p, now, net_now):
                                    reason = 'GOLD_MODEL_EXIT'
                                    market_close(key)
                if fx and forex.get('exit_check') is not None:
                    for key, p in list(active.items()):
                        price = mark(p) - p['sign'] * slip
                        net = (p['sign'] * (price - p['entry']) * size(p, price)
                               + p['swap'] - p['volume'] * commission_per_lot)
                        action = forex['exit_check'](p, now, net)
                        if action:
                            reason = action
                            market_close(key)
                # Existing exits take precedence. A new stop can only trigger next minute.
                if exit_rule is not None and exit_rule != 'PULLBACK':
                    reason = exit_rule
                    for key, p in list(active.items()):
                        action = exit_study.action(exit_rule, p, now, mark(p), slip, size(p),
                                                   p['volume'] * commission_per_lot, spec.trade_tick_size,
                                                   minimum_distance)
                        if action == 'close':
                            market_close(key)
                            counters[exit_rule] += 1
                        elif action is not None:
                            modify(key, round(action, spec.digits), p['tp'])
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
                m1_bars=len(minutes), entry_signal_bars=len(entry_probabilities),
                median_spread=round(median * spec.point, spec.digits),
                spread_distinct=int(spread_sample.nunique()), spread_missing=int((minutes['spread'] <= 0).sum()),
                changes=dict(counters)), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot-dir', required=True, type=Path)
    parser.add_argument('--gold-bundle', required=True, type=Path)
    parser.add_argument('--btc-bars', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--symbol', required=True, choices=PERIODS)
    parser.add_argument('--case', nargs=2, metavar=('COSTS', 'RULE'), required=True)
    args = parser.parse_args()
    costs, rule = args.case
    if costs not in ('base', 'stress') or rule not in ('current', 'candidate'):
        parser.error('Valid cases use base/stress and current/candidate')
    if args.out.is_file():
        previous = json.loads(args.out.read_text(encoding='utf-8'))
        if (previous['symbol'], previous['costs'], previous['rule']) != (args.symbol, costs, rule):
            parser.error('Output path already contains a different symbol or scenario')
    sys.path.insert(0, str(args.pilot_dir.resolve() / 'backtest-btc'))
    from backtest import load_settings

    symbol = args.symbol
    start_day, end_day = PERIODS[symbol]
    bundle = read_bundle(args.gold_bundle)
    market = bundle['markets'][symbol]
    if symbol == 'BTCUSD':
        market['bars'] = read_bundle(args.btc_bars)
    weights = base64.b64decode(bundle['models'][symbol])
    with tempfile.TemporaryDirectory() as temporary:
        model_path = Path(temporary, 'model.keras')
        model_path.write_bytes(weights)
        settings_path = Path(temporary, 'settings.json')
        settings_path.write_text(json.dumps(bundle['settings']), encoding='utf-8')
        logging.basicConfig(level=logging.ERROR)
        settings = load_settings(settings_path)
        print(f'{symbol} {costs} {rule} {start_day}..{end_day} UTC', flush=True)
        metrics, trades = replay(settings, market, symbol, model_path,
                                 utc(start_day), utc(end_day), costs=costs, variant=rule == 'candidate')
    result = dict(symbol=symbol, costs=costs, rule=rule, start=start_day, end_exclusive=end_day,
                  model_sha256=hashlib.sha256(weights).hexdigest(), metrics=metrics, trades=trades)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(metrics, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    main()
