"""Offline replay of the Oracle Pro synthetic indices using closed historical candles."""

import argparse
from collections import Counter
from dataclasses import replace
from datetime import date, datetime, timezone
from functools import lru_cache
import gzip
import hashlib
import json
import logging
from pathlib import Path
import sys
import time
from types import SimpleNamespace

import numpy as np
import pandas as pd


PERIOD = ('2026-11-27', '2026-12-04')
SYMBOLS = ('Volatility 75 Index', 'Volatility 100 Index', 'Boom 1000 Index')
INITIAL = 10_000.0
PERIOD_MINUTES = {'M1': 1, 'M5': 5, 'M15': 15, 'M30': 30, 'H1': 60,
                  'H4': 240, 'D1': 1440, 'W1': 10080, 'MN1': 43200}


# The engine imports MT5 at module scope. Keep one offline object across arms,
# replacing all its quote/account callbacks on each fresh simulation.
_OFFLINE = SimpleNamespace()


def cache_closed_signal(evaluate):
    """One immutable indicator window per symbol. Never cache risk, fills or quotes."""
    previous = None
    result = None

    def current(symbol, df):
        nonlocal previous, result
        if previous is None or previous[0] != symbol or previous[1] is not df:
            result = evaluate(symbol, df)
            previous = symbol, df
        return result

    return current


def epoch(date):
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp())


def simulate(data, settings, symbol, *, cooldown, stress, period=PERIOD, boom_trend_3_of_4=False,
             allow_m1_gaps=False, boom_allow_opposing_htf=None, boom_require_bearish_h1_low_rsi=False,
             review=None, cache_volatility=False, experiment=None):
    # Import the real decision and risk code only after installing an offline MT5 stub.
    mt5 = _OFFLINE
    if sys.modules.get('MetaTrader5', mt5) is not mt5:
        raise RuntimeError('Run this replay in its own offline process')
    vars(mt5).clear()
    vars(mt5).update(ORDER_TYPE_BUY=0, ORDER_TYPE_SELL=1, **{
        f'TIMEFRAME_{label}': value for label, value in PERIOD_MINUTES.items()})
    sys.modules['MetaTrader5'] = mt5
    from main import TradingEngine
    from modules import automatic_synthetics as synthetic
    from modules.ai_brain import AIBrain
    from modules.data_collector import DataPipeline
    from modules.risk_manager import RiskManager

    frames = {PERIOD_MINUTES[tf]: pd.DataFrame(v['rows'], columns=v['columns']).set_index('time')
              for tf, v in data['bars'].items()}
    start, finish = map(epoch, period)
    minutes = frames[1].loc[start:finish - 60]
    steps = np.diff(minutes.index)
    missing_m1 = (finish - start) // 60 - len(minutes)
    if minutes.empty or (steps <= 0).any() or (minutes.index % 60 != 0).any():
        raise ValueError(f'Invalid M1 timestamps for {symbol}')
    if missing_m1 and not allow_m1_gaps:
        raise ValueError(f'Incomplete M1 replay for {symbol}')
    ends = {tf: frame.index.to_numpy() + tf * 60 for tf, frame in frames.items()}
    records = {tf: frame.to_records() for tf, frame in frames.items()}
    indicator_frames = {tf: frame.set_axis(pd.to_datetime(frame.index, unit='s')).rename(columns={'real_volume': 'volume'})
                        for tf, frame in frames.items()}
    spec = SimpleNamespace(**data['specs'])
    quote = None
    now = start
    balance = top = day_start_balance = INITIAL
    dd = 0.0
    day = None
    position = None
    ticket = 0
    completed = []
    reasons = Counter()
    trend_checks_failed = Counter()
    phase = 'ENTRY'
    point = spec.point
    spacing = max(spec.trade_stops_level, spec.trade_freeze_level) * point
    slips = (8 if stress else 2) * point
    commission_rate = 6.0 if stress else 0.0
    if experiment is not None:
        commission_rate = experiment.fee
    observed = minutes.loc[minutes['spread'] > 0, 'spread']
    if observed.empty:
        raise ValueError(f'No historical spread for {symbol}')
    median = float(observed.median())
    spec.trade_mode = 4
    spec.margin_initial = 0.0  # Verified for the three Deriv Demo contracts in this bundle.
    mt5.symbol_info = lambda _: spec
    mt5.symbol_info_tick = lambda _: quote
    mt5.order_calc_profit = lambda side, _symbol, volume, opening, closing: (
        (closing - opening) * volume * spec.trade_contract_size * (1 if side == mt5.ORDER_TYPE_BUY else -1))

    def spread(points):
        return points * point * (1.5 if stress else 1)

    def mark(bid, gap):
        nonlocal quote
        quote = SimpleNamespace(bid=bid, ask=bid + gap, time=now)
        spec.bid, spec.ask, spec.last = quote.bid, quote.ask, quote.bid
        spec.spread = round(gap / point)
        if position:
            price = quote.bid if position.type == mt5.ORDER_TYPE_BUY else quote.ask
            position.profit = mt5.order_calc_profit(position.type, symbol, position.volume, position.price_open, price)

    @lru_cache(maxsize=24)
    def closed_window(tf, end, count):
        return indicator_frames[tf].iloc[max(end - count, 0):end]

    def bars(_symbol=None, timeframe='M5', bars=1000, **_):
        tf = PERIOD_MINUTES[timeframe]
        end = int(np.searchsorted(ends[tf], now, side='right'))
        return closed_window(tf, end, bars)

    def rates(_symbol, tf, offset, count):
        end = max(0, int(np.searchsorted(ends[tf], now, side='right')) - offset)
        return records[tf][max(0, end - count):end]

    mt5.copy_rates_from_pos = rates
    mt5.account_info = lambda: SimpleNamespace(balance=balance, equity=balance + (
        position.profit + position.swap if position else 0))

    def open_positions(*_):
        return [position] if position else []

    def close(fill, reason):
        nonlocal position, balance
        p = position
        gross = mt5.order_calc_profit(p.type, symbol, p.volume, p.price_open, fill)
        fee = p.volume * commission_rate
        net = gross + p.swap - fee
        balance += net
        completed.append(dict(ticket=p.ticket, opened=p.time, closed=now,
                              side='BUY' if p.type == 0 else 'SELL', strategy=p.strategy,
                              volume=p.volume, net=net, gross=gross, swap=p.swap, commission=fee,
                              risk=p.initial_risk, reason=reason))
        if experiment is not None:
            size = p.volume * spec.trade_contract_size
            spread_cost = size * (p.entry_gap + quote.ask - quote.bid) / 2
            slip_cost = size * slips * (1 if reason == 'TP' else 2)
            completed[-1].update(spread=spread_cost, slippage=slip_cost,
                                 costs=spread_cost+slip_cost+fee-p.swap,
                                 contra=p.contra, entry=p.price_open, exit_price=fill)
        position = None
        if cooldown:
            opening_deal = SimpleNamespace(position_id=p.ticket, symbol=symbol, order=p.ticket,
                                            entry=0, type=p.type, magic=settings.trading.magic_number,
                                            profit=0.0, swap=0.0, commission=0.0, fee=0.0,
                                            time=p.time, ticket=2 * p.ticket - 1)
            exit_deal = SimpleNamespace(position_id=p.ticket, symbol=symbol,
                                        entry=1, type=1 - p.type, magic=settings.trading.magic_number,
                                        profit=gross, swap=p.swap, commission=-fee, fee=0,
                                        time=now, ticket=2 * p.ticket)
            if not engine.sync_closed_positions([opening_deal, exit_deal], set(), settings.trading.magic_number):
                raise RuntimeError('Synthetic close could not be matched to its entry')
        elif reason == 'SYNTH_MONITOR':
            # Only the explicit synthetic monitor called the legacy cooldown hook.
            engine.record_trade_result(symbol, 'win' if net > 0 else 'loss')
        return True

    def market_close(ticket_, *_):
        if position is None or position.ticket != ticket_:
            return False
        fill = quote.bid - slips if position.type == 0 else quote.ask + slips
        return close(fill, phase)

    def modify(ticket_, sl, tp):
        if position is None or position.ticket != ticket_ or tp != position.tp:
            return False
        if position.type == 0:
            valid = sl > position.sl and quote.bid - sl >= spacing - point / 10
        else:
            valid = sl < position.sl and sl - quote.ask >= spacing - point / 10
        if valid:
            position.sl = sl
            position.stop_reason = phase
        return valid

    executor = SimpleNamespace(get_open_positions=open_positions, modify_position=modify, close_position=market_close)
    collector = SimpleNamespace(fetch_ohlcv=bars)
    risk = RiskManager(settings, executor)
    engine = synthetic.AutomaticSyntheticsEngine(settings, collector, risk)
    if cache_volatility and symbol in SYMBOLS[:2]:
        engine.volatility.evaluate = cache_closed_signal(engine.volatility.evaluate)
    if symbol == SYMBOLS[2]:
        boom = engine.boom_crash
        evaluate = boom.evaluate
        last_windows, last_evaluation = None, None

        def evaluate_closed_bars(symbol, df, *, df_m15, df_h1, ai_confidence, ai_direction):
            nonlocal last_windows, last_evaluation
            windows = (df, df_m15, df_h1)
            # Replay supplies fixed AI inputs. Broker spread and risk still run every minute.
            if last_windows is None or any(a is not b for a, b in zip(windows, last_windows)):
                last_evaluation = evaluate(symbol, df, df_m15=df_m15, df_h1=df_h1,
                                           ai_confidence=ai_confidence, ai_direction=ai_direction)
                if boom_require_bearish_h1_low_rsi and last_evaluation[1] == 'SELL':
                    rsi = boom.last_context.rsi
                    if (boom.strat.boom_rsi_block_low <= rsi < boom.strat.boom_rsi_entry_min
                            and synthetic._classify_trend_context(df_h1, boom.strat) != 'DOWN'):
                        last_evaluation = ('NO_TRADE', None, 'RSI baixo sem H1 de baixa', last_evaluation[3])
                last_windows = windows
            return last_evaluation

        boom.evaluate = evaluate_closed_bars

    if boom_trend_3_of_4:
        trend = engine.boom_crash._trend_shift
        confirm = trend.confirm

        def confirm_partial_trend(ctx, m15, h1):
            if not (ctx.price < ctx.ema20 and ctx.rsi < 50):
                return confirm(ctx, m15, h1)
            slope_down, averages_bearish = ctx.ema20_slope < 0, ctx.ema20 < ctx.ema50
            if slope_down == averages_bearish:
                return confirm(ctx, m15, h1)
            # Supply the optional check only inside TrendShift. Downstream rules receive the original context.
            if slope_down:
                candidate = replace(ctx, ema50=np.nextafter(ctx.ema20, np.inf))
                waived = 'EMA20<EMA50'
            else:
                candidate = replace(ctx, ema20_slope=-1.0)
                waived = 'slope EMA20 negativo'
            allowed, reason, confidence = confirm(candidate, m15, h1)
            return allowed, reason.replace(waived, f'{waived} dispensado no replay'), confidence

        trend.confirm = confirm_partial_trend

    if boom_allow_opposing_htf == 'M15':
        trend = engine.boom_crash._trend_shift
        confirm = trend.confirm

        def confirm_without_opposing_veto(ctx, m15, h1):
            # Neutralize only the selected opposition. Bearish confidence bonuses remain intact.
            if m15 == 'UP':
                m15 = 'NEUTRAL'
            return confirm(ctx, m15, h1)

        trend.confirm = confirm_without_opposing_veto

    worker = TradingEngine.__new__(TradingEngine)
    worker._settings, worker.executor = settings, executor
    worker.collector, worker.risk = collector, risk
    worker.pipeline, worker.auto_synth_engine = DataPipeline(settings), engine
    worker.brain = AIBrain.__new__(AIBrain)
    worker.brain._settings = settings
    worker._entry_atr, worker._last_trade_time = {}, {}
    worker.orchestrator = SimpleNamespace(on_error=lambda *_: None)
    management = (('BREAKEVEN', risk.apply_breakeven), ('TRAILING', risk.apply_trailing_stop),
                  ('SPM', risk.smart_position_monitor), ('EARLY_EXIT', worker._check_early_exit),
                  ('SYNTH_MONITOR', worker._monitor_synthetic_positions))
    if experiment is not None:
        experiment.install(worker, bars, market_close, modify)
        management = (management[-1], *management[:2], ('SPM', risk.smart_position_monitor), management[3])

    class PlaybackClock(datetime):
        @classmethod
        def utcnow(cls):
            return cls.fromtimestamp(now, timezone.utc).replace(tzinfo=None)

    def enter(decision):
        nonlocal ticket, position
        side = mt5.ORDER_TYPE_BUY if decision.direction == 'BUY' else mt5.ORDER_TYPE_SELL
        buy = side == mt5.ORDER_TYPE_BUY
        price = quote.ask if buy else quote.bid
        sl, tp = decision.stopLoss, decision.takeProfit
        exit_side = quote.bid if buy else quote.ask
        sign = 1 if buy else -1
        if sign * (exit_side - sl) < spacing - point / 10 or sign * (tp - exit_side) < spacing - point / 10:
            reasons['broker_stop_rejected'] += 1
            return
        fill = price + slips * sign
        volume = decision.recommendedLot
        if not (volume > 0 and sign * (fill - sl) > 0 and sign * (tp - fill) > 0):
            reasons['invalid_fill'] += 1
            return
        if review is not None:
            loss = (abs(fill - sl) + slips) * volume * spec.trade_contract_size + volume * commission_rate
            if not review(now, symbol, decision.selectedStrategy, decision.direction, fill, sl, tp,
                          quote.ask - quote.bid, loss, balance, bars(timeframe='M5', bars=13)['close']):
                reasons['review_filtered'] += 1
                return
        if hasattr(engine, 'record_open'):
            engine.record_open(decision)
        ticket += 1
        position = SimpleNamespace(ticket=ticket, type=side, volume=volume, symbol=symbol,
                                   time=now, price_open=fill, sl=sl, tp=tp, profit=0., swap=0.,
                                   stop_reason='SL', comment='Synth_' + decision.selectedStrategy + '_' + decision.direction,
                                   strategy=decision.selectedStrategy,
                                   initial_risk=abs(mt5.order_calc_profit(side, symbol, volume, fill, sl)))
        worker._entry_atr[symbol] = decision.entryATR
        if experiment is not None:
            position.magic = settings.trading.magic_number
            position.entry_gap = quote.ask - quote.bid
            position.contra = experiment.contra

    # Never seed the first quote with a median containing future observations.
    warmup = frames[1].loc[frames[1].index < start, 'spread']
    valid = warmup[warmup > 0]
    last_gap = spread(float(valid.iloc[-1])) if not valid.empty else None
    clock_original = synthetic.datetime
    time_original = time.time
    synthetic.datetime = PlaybackClock
    time.time = lambda: now
    try:
        for candle in minutes.itertuples():
            follows_gap = candle.Index != now
            if follows_gap:
                if position:
                    raise ValueError(f'Open position spans an M1 gap at Unix time {now}')
                reasons['entry_skipped_after_M1_gap'] += 1
            now = candle.Index
            local_day = (now - 14_400) // 86400
            if day != local_day:
                day, day_start_balance = local_day, balance
            if last_gap is None:
                # No opening quote available; wait for a closed minute with valid spread.
                if candle.spread > 0:
                    last_gap = spread(candle.spread)
                now += 60
                continue
            gap = spread(candle.spread) if candle.spread > 0 else last_gap
            mark(candle.open, last_gap)
            if position and now % 86400 == 22 * 3600:
                rate = spec.swap_long if position.type == 0 else spec.swap_short
                if spec.swap_mode == 5:
                    position.swap += rate / 100 / 360 * candle.open * position.volume * spec.trade_contract_size
                elif spec.swap_mode == 1:
                    position.swap += rate * point * position.volume * spec.trade_contract_size
            eligible = position is None and not follows_gap and now < finish - 60
            if eligible and experiment is not None:
                eligible = experiment.allowed(now, completed)
            if eligible and balance > day_start_balance * (1 - settings.risk.max_daily_loss_pct / 100):
                decision = engine.generate_decision(symbol, ai_confidence=0.5)
                if decision.allowed:
                    enter(decision)
                else:
                    reason = decision.blockReason or 'Sem decisão'
                    reasons[reason.split(':',1)[0].split(' (',1)[0]] += 1
                    if reason.startswith('TrendShift falhou: '):
                        trend_checks_failed.update(reason.partition(': ')[2].split(', '))
            now += 60
            if position:
                p = position
                if p.type == 0:
                    stopped, targeted = candle.low <= p.sl, candle.high >= p.tp
                    stop_fill = min(candle.open, p.sl) - slips
                else:
                    stopped, targeted = candle.high + gap >= p.sl, candle.low + gap <= p.tp
                    stop_fill = max(candle.open + gap, p.sl) + slips
                if stopped:
                    close(stop_fill, p.stop_reason)
                elif targeted:
                    close(p.tp, 'TP')
            mark(candle.close, gap)
            for phase, manage in management:
                if position is None:
                    break
                manage()
            equity = mt5.account_info().equity
            top, dd = max(top, equity), max(dd, top - equity)
            last_gap = gap
        if position:
            if now != finish:
                raise ValueError(f'Open position spans the final M1 gap at Unix time {now}')
            phase = 'END_OF_SAMPLE'
            market_close(position.ticket)
            dd = max(dd, top - balance)
    finally:
        synthetic.datetime = clock_original
        time.time = time_original
    wins = [p['net'] for p in completed if p['net'] > 0]
    losses = [p['net'] for p in completed if p['net'] < 0]
    return dict(trades=len(completed), wins=len(wins), losses=len(losses),
                net=round(balance - INITIAL, 2), drawdown=round(dd, 2),
                avg_win=round(sum(wins) / len(wins), 2) if wins else None,
                avg_loss=round(sum(losses) / len(losses), 2) if losses else None,
                commission=round(sum(p['commission'] for p in completed), 2),
                swap=round(sum(p['swap'] for p in completed), 2), median_spread=median * point,
                initial_risk_avg=round(sum(p['risk'] for p in completed) / len(completed), 2) if completed else None,
                bars_m1=len(minutes), missing_m1=missing_m1,
                trend_checks_failed=dict(trend_checks_failed),
                exits=dict(Counter(p['reason'] for p in completed)),
                blocked=reasons.most_common(16)), completed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--engine', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--symbol', choices=SYMBOLS, required=True)
    parser.add_argument('--start', type=date.fromisoformat, default=date.fromisoformat(PERIOD[0]))
    parser.add_argument('--end', type=date.fromisoformat, default=date.fromisoformat(PERIOD[1]))
    parser.add_argument('--allow-m1-gaps', action='store_true')
    parser.add_argument('--cooldown', action='store_true')
    parser.add_argument('--vol-confirm', action='store_true')
    parser.add_argument('--boom-adjust', action='store_true')
    boom_filter = parser.add_mutually_exclusive_group()
    boom_filter.add_argument('--boom-trend-3-of-4', action='store_true')
    boom_filter.add_argument('--boom-trend-adx-min', type=float, choices=(10.0,))
    boom_filter.add_argument('--boom-allow-opposing-htf', choices=('M15', 'H1'))
    parser.add_argument('--boom-relax-entry-rsi', action='store_true')
    parser.add_argument('--boom-require-bearish-h1-low-rsi', action='store_true')
    parser.add_argument('--stress', action='store_true')
    args = parser.parse_args()
    boom_variant = (args.boom_adjust or args.boom_trend_3_of_4 or args.boom_trend_adx_min is not None
                    or args.boom_allow_opposing_htf or args.boom_relax_entry_rsi)
    if (args.vol_confirm and args.symbol != SYMBOLS[0]) or (boom_variant and args.symbol != SYMBOLS[2]):
        parser.error('The strategy switches are specific to their symbols')
    if args.boom_require_bearish_h1_low_rsi and (args.symbol != SYMBOLS[2] or not args.boom_relax_entry_rsi):
        parser.error('--boom-require-bearish-h1-low-rsi requires the Boom 1000 RSI variant')
    if args.start >= args.end:
        parser.error('--end must be later than --start')
    period = args.start.isoformat(), args.end.isoformat()
    sys.path.insert(0, str(args.engine.resolve()))
    from config.config import load_settings
    import tempfile

    with gzip.open(args.bundle, 'rt', encoding='utf-8') as source:
        bundle = json.load(source)
    synthetic_cfg = bundle['settings']['automatic_synthetics']
    synthetic_cfg['active_symbols'] = [args.symbol]
    synthetic_cfg.setdefault('volatility_strategy', {})['vol75_confirm_reversal_macd_sign'] = args.vol_confirm
    boom_cfg = synthetic_cfg.setdefault('boom_crash_strategy', {})
    boom_cfg['boom1000_allow_stoch_continuation'] = args.boom_adjust
    boom_cfg['boom1000_relax_entry_rsi'] = args.boom_relax_entry_rsi
    boom_cfg['boom1000_allow_opposing_h1'] = args.boom_allow_opposing_htf == 'H1'
    if args.boom_trend_adx_min is not None:
        boom_cfg['trend_shift_adx_min'] = args.boom_trend_adx_min
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp, 'settings.json')
        cfg.write_text(json.dumps(bundle['settings']), encoding='utf-8')
        settings = load_settings(cfg)
        logging.basicConfig(level=logging.ERROR)
        scenario = dict(cooldown=args.cooldown, vol_confirm=args.vol_confirm, boom_adjust=args.boom_adjust,
                        boom_trend_3_of_4=args.boom_trend_3_of_4, boom_trend_adx_min=args.boom_trend_adx_min,
                        boom_allow_opposing_htf=args.boom_allow_opposing_htf, boom_relax_entry_rsi=args.boom_relax_entry_rsi,
                        boom_require_bearish_h1_low_rsi=args.boom_require_bearish_h1_low_rsi,
                        stress=args.stress)
        print(args.symbol, period, scenario, flush=True)
        metrics, operations = simulate(bundle['markets'][args.symbol], settings, args.symbol,
                                       cooldown=args.cooldown, stress=args.stress, period=period,
                                       boom_trend_3_of_4=args.boom_trend_3_of_4, allow_m1_gaps=args.allow_m1_gaps,
                                       boom_allow_opposing_htf=args.boom_allow_opposing_htf,
                                       boom_require_bearish_h1_low_rsi=args.boom_require_bearish_h1_low_rsi)
    result = dict(symbol=args.symbol, start=period[0], end_exclusive=period[1], **scenario, metrics=metrics,
                  input_sha256=hashlib.sha256(args.bundle.read_bytes()).hexdigest(), operations=operations)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(metrics, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    main()
