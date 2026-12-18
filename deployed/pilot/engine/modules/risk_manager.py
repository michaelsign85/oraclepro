"""
Oracle Pro — Módulo de Gestão de Risco Proativa
SL/TP dinâmicos (ATR + Fibonacci), Trailing Stop avançado,
controle de exposição diária.
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, time
from math import isfinite
from typing import Optional

import numpy as np
import pandas as pd

from config.config import Settings
from modules.execution import OrderExecutor

logger = logging.getLogger("oracle_pro.risk_manager")


# ═══════════════════════════ Data-classes ═════════════════════════════════════

@dataclass
class RiskLevels:
    """Níveis calculados pela IA para uma operação."""
    stop_loss: float
    take_profit: float
    position_size: float
    risk_reward_ratio: float
    method: str  # "ATR" | "FIBONACCI"


# ═══════════════════════════ Risk Manager ════════════════════════════════════

class RiskManager:
    """Gestão de risco proativa: cálculos dinâmicos + trailing stop."""

    # Categorias com ativos de alta volatilidade que usam BB Profit Lock
    _VOLATILE_CATEGORIES = {"metals", "crypto"}
    btc_managed = None
    gold_managed = None
    forex_trial_symbols = frozenset()

    def __init__(self, settings: Settings, executor: OrderExecutor) -> None:
        self._cfg = settings.risk
        self._trading_cfg = settings.trading
        self._settings = settings          # para resolve_broker_symbol()
        self._executor = executor
        self._daily_pnl: float = 0.0

        # ── BB Profit Lock — estado por ticket ──────────────────────
        # Rastreia interação do preço com Bollinger Bands para ativos voláteis
        # {ticket: {"touched": bool, "beyond": bool, "touch_candle_idx": int}}
        self._early_seen = set()
        self.forex_audit = None
        self._bb_state: dict[int, dict] = {}

    def _forex_window(self, pos, age, reason=None):
        """At most one simulated cut per window. Never borrow a later quote."""
        for minute in (3, 5):
            start = 60 * minute
            key = (pos.ticket, minute)
            if key in self._early_seen or age < start:
                continue
            missed = age >= start + 60
            if not missed and not reason:
                continue
            profit = None if missed else pos.profit
            if self.forex_audit is not None:
                try:
                    with closing(sqlite3.connect(self.forex_audit, timeout=.1)) as db, db:
                        db.execute("""CREATE TABLE IF NOT EXISTS windows(
                            ticket INTEGER, symbol TEXT, opened INTEGER, minute INTEGER,
                            age REAL, status TEXT, pnl REAL, reason TEXT,
                            PRIMARY KEY(ticket,minute))""")
                        added = db.execute("INSERT OR IGNORE INTO windows VALUES(?,?,?,?,?,?,?,?)",
                            (pos.ticket,pos.symbol,pos.time,minute,age,
                             'unobserved' if missed else 'simulated',profit,None if missed else reason)).rowcount
                except sqlite3.Error:
                    logger.exception("[%s] Falha ao registrar janela Forex #%d",pos.symbol,pos.ticket)
                    continue
                if not added:
                    self._early_seen.add(key)
                    continue
            self._early_seen.add(key)
            if missed:
                logger.info("[%s] SPM LOSS #%d | janela %d min sem corte observado | sem valor",
                            pos.symbol,pos.ticket,minute)
            else:
                logger.info("[%s] SPM LOSS simulado %d min | #%d | idade %.1fs | US$ %.2f | %s | sem fechar",
                            pos.symbol,minute,pos.ticket,age,profit,reason)

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _get_symbol_trail_params(self, symbol: str) -> tuple:
        """Retorna (breakeven_mult, trailing_activation_mult, trail_step_mult) para o símbolo.
        Usa overrides do symbol_strategy se disponíveis, senão global."""
        strat = self._settings.get_symbol_strategy(symbol)
        be = (strat.breakeven_activation_pct if strat and strat.breakeven_activation_pct is not None
              else self._cfg.breakeven_activation_pct)
        ta = (strat.trailing_activation_pct if strat and strat.trailing_activation_pct is not None
              else self._cfg.trailing_stop.activation_pct)
        ts = (strat.trailing_step_pct if strat and strat.trailing_step_pct is not None
              else self._cfg.trailing_stop.step_pct)
        return be, ta, ts

    def _get_symbol_category(self, symbol: str) -> str:
        """Retorna a categoria do símbolo (metals, crypto, forex, etc.)."""
        strat = self._settings.get_symbol_strategy(symbol)
        return getattr(strat, 'category', 'forex') if strat else 'forex'

    def _is_volatile_asset(self, symbol: str) -> bool:
        """True se o ativo é de alta volatilidade (metals ou crypto)."""
        return self._get_symbol_category(symbol) in self._VOLATILE_CATEGORIES

    def _get_mt5_timeframe(self):
        """Retorna o timeframe MT5 correspondente à configuração ativa."""
        import MetaTrader5 as mt5
        _map = {
            "M1": mt5.TIMEFRAME_M1, "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15, "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1, "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        return _map.get(self._trading_cfg.timeframe, mt5.TIMEFRAME_M5)

    # ── Cálculo Dinâmico de SL/TP (ATR) ─────────────────────────────────────

    def _enforce_min_stops(self, direction: str, price: float,
                            sl: float, tp: float, symbol: str) -> tuple[float, float]:
        """
        Garante que SL/TP respeitem o trade_stops_level mínimo do broker.

        IMPORTANTE: O broker (Deriv/MT5) valida stops contra o preço de
        FECHAMENTO da posição:
          - BUY  → posição fecha no BID → SL e TP medidos a partir do BID
          - SELL → posição fecha no ASK → SL e TP medidos a partir do ASK

        Portanto, para BUY usamos BID como referência (não ASK),
        e para SELL usamos ASK (não BID).
        """
        import MetaTrader5 as mt5
        # Usa nome do broker para consulta MT5; símbolo lógico vindo do bot
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        info = mt5.symbol_info(broker_sym)
        tick = mt5.symbol_info_tick(broker_sym)
        if info is None or tick is None:
            return sl, tp

        min_dist = info.trade_stops_level * info.point
        # Adicionar buffer de segurança (2 points) para evitar rejeições limítrofes
        buffer = 2 * info.point
        safe_dist = min_dist + buffer
        digits = info.digits

        if direction.upper() == "BUY":
            # BUY fecha no BID — broker valida SL/TP contra BID
            ref = tick.bid
            if ref - sl < safe_dist:
                sl = ref - safe_dist
                logger.debug("SL BUY ajustado (ref=bid): %.{0}f (dist mín: %.{0}f)".format(digits), sl, safe_dist)
            if tp - ref < safe_dist:
                tp = ref + safe_dist
                logger.debug("TP BUY ajustado (ref=bid): %.{0}f".format(digits), tp)
        else:
            # SELL fecha no ASK — broker valida SL/TP contra ASK
            ref = tick.ask
            if sl - ref < safe_dist:
                sl = ref + safe_dist
                logger.debug("SL SELL ajustado (ref=ask): %.{0}f".format(digits), sl)
            if ref - tp < safe_dist:
                tp = ref - safe_dist
                logger.debug("TP SELL ajustado (ref=ask): %.{0}f".format(digits), tp)

        return round(sl, digits), round(tp, digits)

    def calculate_levels_atr(
        self,
        direction: str,
        current_price: float,
        atr: float,
        adapted_params: Optional[dict] = None,
        symbol: Optional[str] = None,
        signal_strength: float = 0.5,
    ) -> RiskLevels:
        """
        Calcula SL e TP com base no ATR.
        TP é adaptativo: sinais mais fortes recebem TP mais ambicioso.
        """
        import MetaTrader5 as mt5
        symbol = symbol or self._trading_cfg.symbol

        sl_mult = (
            adapted_params.get("atr_sl_mult", self._cfg.atr_sl_multiplier)
            if adapted_params else self._cfg.atr_sl_multiplier
        )
        base_tp_mult = (
            adapted_params.get("atr_tp_mult", self._cfg.atr_tp_multiplier)
            if adapted_params else self._cfg.atr_tp_multiplier
        )

        # ── TP Adaptativo: sinais fortes → TP mais amplo ───────────────────
        # signal_strength varia de 0.0 a 1.0
        # Escala: strength 0.05 → tp_mult × 0.9 | strength 0.5 → tp_mult × 1.05 | strength 1.0 → tp_mult × 1.2
        # Fator mais conservador para evitar TPs inalcançáveis
        strength_factor = 0.9 + (signal_strength * 0.3)  # range [0.9 .. 1.2]
        tp_mult = base_tp_mult * strength_factor

        sl_distance = atr * sl_mult
        tp_distance = atr * tp_mult

        # Obter digits do símbolo para arredondamento correto
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        info = mt5.symbol_info(broker_sym)
        digits = info.digits if info else 5

        if direction.upper() == "BUY":
            sl = current_price - sl_distance
            tp = current_price + tp_distance
        else:
            sl = current_price + sl_distance
            tp = current_price - tp_distance

        # Garantir distância mínima do broker
        sl, tp = self._enforce_min_stops(direction, current_price, sl, tp, symbol)

        rr = tp_distance / sl_distance if sl_distance > 0 else 0.0

        return RiskLevels(
            stop_loss=round(sl, digits),
            take_profit=round(tp, digits),
            position_size=self._calculate_position_size(sl_distance, symbol),
            risk_reward_ratio=round(rr, 2),
            method="ATR",
        )

    # ── Cálculo Dinâmico de SL/TP (Fibonacci) ───────────────────────────────

    def calculate_levels_fibonacci(
        self,
        direction: str,
        df: pd.DataFrame,
        current_price: float,
        symbol: Optional[str] = None,
    ) -> RiskLevels:
        """
        Calcula SL/TP usando retrações de Fibonacci do swing recente.
        """
        import MetaTrader5 as mt5
        symbol = symbol or self._trading_cfg.symbol

        broker_sym = self._settings.resolve_broker_symbol(symbol)
        info = mt5.symbol_info(broker_sym)
        digits = info.digits if info else 5

        lookback = min(50, len(df))
        recent = df.tail(lookback)
        swing_high = recent["high"].max()
        swing_low = recent["low"].min()
        swing_range = swing_high - swing_low

        fib_levels = {
            lvl: swing_high - (swing_range * lvl)
            for lvl in self._cfg.fibonacci_levels
        }

        if direction.upper() == "BUY":
            supports = {k: v for k, v in fib_levels.items() if v < current_price}
            sl = max(supports.values()) if supports else current_price - swing_range * 0.382
            resistances = {k: v for k, v in fib_levels.items() if v > current_price}
            tp = min(resistances.values()) if resistances else current_price + swing_range * 0.618
        else:
            resistances = {k: v for k, v in fib_levels.items() if v > current_price}
            sl = min(resistances.values()) if resistances else current_price + swing_range * 0.382
            supports = {k: v for k, v in fib_levels.items() if v < current_price}
            tp = max(supports.values()) if supports else current_price - swing_range * 0.618

        # Garantir distância mínima do broker
        sl, tp = self._enforce_min_stops(direction, current_price, sl, tp, symbol)

        sl_dist = abs(current_price - sl)
        tp_dist = abs(current_price - tp)
        rr = tp_dist / sl_dist if sl_dist > 0 else 0.0

        return RiskLevels(
            stop_loss=round(sl, digits),
            take_profit=round(tp, digits),
            position_size=self._calculate_position_size(sl_dist, symbol),
            risk_reward_ratio=round(rr, 2),
            method="FIBONACCI",
        )

    # ── Position Sizing ──────────────────────────────────────────────────────

    def _calculate_position_size(self, sl_distance: float, symbol: Optional[str] = None) -> float:
        """
        Tamanho da posição baseado no % de risco por trade.
        Limitado pelo lot_size configurado e pelos limites do símbolo.
        volume_min do broker é SEMPRE respeitado (ex: US Oil volume_min=1.0).
        """
        import MetaTrader5 as mt5

        symbol = symbol or self._trading_cfg.symbol
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        symbol_info = mt5.symbol_info(broker_sym)

        def _clamp_volume(raw: float) -> float:
            """Aplica volume_min/max/step do símbolo."""
            if symbol_info is None:
                return round(raw, 2)
            vol = max(symbol_info.volume_min, min(raw, symbol_info.volume_max))
            step = symbol_info.volume_step
            vol = round(vol / step) * step
            return round(vol, 2)

        if sl_distance <= 0:
            return _clamp_volume(self._trading_cfg.lot_size)

        account = mt5.account_info()
        if account is None or symbol_info is None:
            return _clamp_volume(self._trading_cfg.lot_size)

        risk_amount = account.balance * (self._cfg.max_risk_per_trade_pct / 100)

        point_value = symbol_info.trade_tick_value
        sl_points = sl_distance / symbol_info.point
        cost_per_lot = sl_points * point_value

        if cost_per_lot <= 0:
            return _clamp_volume(self._trading_cfg.lot_size)

        size = risk_amount / cost_per_lot

        # Limitar ao lot_size configurado pelo usuário como TETO
        max_lot = self._trading_cfg.lot_size
        if max_lot > 0:
            size = min(size, max_lot)

        final = _clamp_volume(size)

        # ── SEGURANÇA: se volume_min do broker é muito grande, verificar risco ──
        if symbol_info and final > size * 3:
            # volume_min forçou um tamanho 3× maior que o desejado → risco excessivo
            min_cost = symbol_info.volume_min * cost_per_lot
            if min_cost > risk_amount * 2:
                logger.warning(
                    "[%s] volume_min=%.2f excede orçamento de risco ($%.2f vs $%.2f). "
                    "Retornando 0 para rejeitar trade.",
                    symbol, symbol_info.volume_min, min_cost, risk_amount,
                )
                return 0.0

        return final

    # ── Breakeven (Move SL para preço de entrada quando em lucro) ─────────

    def _stop_gap(self, symbol, info):
        if symbol in self.forex_trial_symbols:
            # Leave three extra quote points for price moves during the MT5 round trip.
            return (max(info.trade_stops_level, info.trade_freeze_level) + 3) * info.point
        return info.trade_stops_level * info.point

    def apply_breakeven(self) -> None:
        """
        Quando a posição atinge lucro suficiente, move o SL para o preço de
        entrada, garantindo perda zero (ou mínima).

        Usa ATR para ativação, mas garante que:
        1. O lucro cobre spread + min_dist (senão be_sl fica no lado errado)
        2. O SL respeita trade_stops_level do broker
        3. Funciona em TODOS os instrumentos (forex, ouro, crypto, oil)

        breakeven_activation_pct = multiplicador de ATR.
        Ex: 0.5 → ativa breakeven quando lucro ≥ 0.5 × ATR.
        """
        if not self._cfg.breakeven_enabled:
            return

        import MetaTrader5 as mt5
        positions = self._executor.get_open_positions()

        for pos in positions:
            if (self.btc_managed and self.btc_managed(pos)) or (self.gold_managed and self.gold_managed(pos)):
                continue
            activation_mult, _, _ = self._get_symbol_trail_params(pos.symbol)

            info = mt5.symbol_info(pos.symbol)
            tick = mt5.symbol_info_tick(pos.symbol)
            if tick is None or info is None:
                continue

            digits = info.digits
            spread_price = info.spread * info.point
            min_dist = self._stop_gap(pos.symbol, info)

            # ATR do timeframe configurado (não M1 hardcoded)
            tf = self._get_mt5_timeframe()
            rates = mt5.copy_rates_from_pos(pos.symbol, tf, 0, 25)
            if rates is None or len(rates) < 5:
                continue
            atr = np.mean([r['high'] - r['low'] for r in rates[-20:]])

            # Ativação: max(ATR × mult, min_dist + buffer)
            # NÃO usa spread no floor — profit_dist já desconta spread implicitamente
            # (BUY: profit = bid - ask_entry, spread já pago)
            buffer = 2 * info.point
            activation_dist = max(atr * activation_mult, min_dist + buffer)

            if pos.type == mt5.ORDER_TYPE_BUY:
                current = tick.bid
                profit_dist = current - pos.price_open

                dollar_profit = getattr(pos, 'profit', 0.0)
                if profit_dist < activation_dist:
                    continue

                # Breakeven = preço de entrada (sem adicionar spread)
                be_sl = round(pos.price_open, digits)

                # Garantir que SL respeita min_dist do broker
                max_allowed_sl = round(current - min_dist, digits) if min_dist > 0 else current
                if be_sl > max_allowed_sl:
                    continue  # Preço ainda muito perto da entrada

                # Só modifica se be_sl é DIFERENTE do SL atual (evita erros 'No changes')
                if pos.sl < be_sl and round(be_sl, digits) != round(pos.sl, digits):
                    if not self._executor.modify_position(pos.ticket, sl=be_sl, tp=pos.tp):
                        continue
                    logger.info(
                        "BREAKEVEN BUY #%d %s — SL: %.{0}f → %.{0}f (lucro dist: %.{0}f, lucro $: %.2f)".format(digits),
                        pos.ticket, pos.symbol, pos.sl, be_sl, profit_dist, dollar_profit,
                    )
                elif pos.sl >= be_sl:
                    logger.debug("BREAKEVEN BUY #%d %s — SL já está em breakeven (%.{0}f). Skip.".format(digits), pos.ticket, pos.symbol, pos.sl)

            else:  # SELL
                current = tick.ask
                profit_dist = pos.price_open - current

                dollar_profit = getattr(pos, 'profit', 0.0)
                if profit_dist < activation_dist:
                    continue

                be_sl = round(pos.price_open, digits)

                # Garantir que SL respeita min_dist do broker
                min_allowed_sl = round(current + min_dist, digits) if min_dist > 0 else current
                if be_sl < min_allowed_sl:
                    continue  # Preço ainda muito perto da entrada

                # Só modifica se be_sl é diferente do SL atual (evita erros 'No changes')
                if (pos.sl > be_sl or pos.sl == 0) and round(be_sl, digits) != round(pos.sl, digits):
                    if not self._executor.modify_position(pos.ticket, sl=be_sl, tp=pos.tp):
                        continue
                    logger.info(
                        "BREAKEVEN SELL #%d %s — SL: %.{0}f → %.{0}f (lucro dist: %.{0}f, lucro $: %.2f)".format(digits),
                        pos.ticket, pos.symbol, pos.sl, be_sl, profit_dist, dollar_profit,
                    )
                elif pos.sl <= be_sl and pos.sl != 0:
                    logger.debug("BREAKEVEN SELL #%d %s — SL já está em breakeven (%.{0}f). Skip.".format(digits), pos.ticket, pos.symbol, pos.sl)

    # ── Trailing Stop Progressivo ────────────────────────────────────────────

    def apply_trailing_stop(self, adapted_params: Optional[dict] = None) -> None:
        """
        Trailing stop PROGRESSIVO — quanto mais lucro, mais apertado o trail:

        1. Ativação: lucro >= activation_mult × ATR
        2. Trail base: step_pct × ATR (distância do preço atual)
        3. Progressivo: conforme lucro cresce, trail aperta (50% → 70% → 100% do base)
        4. Lock-in mínimo: garante travar % crescente do lucro (30% → 60%)
        5. SL nunca volta — só avança a favor do trade
        6. Usa ATR do timeframe configurado (M5, H1, etc.)
        """
        enabled = (
            adapted_params.get("trailing_enabled", self._cfg.trailing_stop.enabled)
            if adapted_params else self._cfg.trailing_stop.enabled
        )
        if not enabled:
            return

        import MetaTrader5 as mt5
        positions = self._executor.get_open_positions()
        tf = self._get_mt5_timeframe()

        for pos in positions:
            if (self.btc_managed and self.btc_managed(pos)) or (self.gold_managed and self.gold_managed(pos)):
                continue
            # Per-symbol overrides (ou global)
            _, activation_mult_sym, trail_atr_mult_sym = self._get_symbol_trail_params(pos.symbol)
            activation_mult = (
                adapted_params.get("trailing_activation", activation_mult_sym)
                if adapted_params else activation_mult_sym
            )
            trail_atr_mult = trail_atr_mult_sym

            info = mt5.symbol_info(pos.symbol)
            tick = mt5.symbol_info_tick(pos.symbol)
            if tick is None or info is None:
                continue

            digits = info.digits
            min_dist = self._stop_gap(pos.symbol, info)

            # ATR do timeframe configurado (M5, H1, etc.)
            rates = mt5.copy_rates_from_pos(pos.symbol, tf, 0, 25)
            if rates is None or len(rates) < 5:
                continue

            atr = np.mean([r['high'] - r['low'] for r in rates[-20:]])
            base_trail = max(atr * trail_atr_mult, min_dist)
            activation_dist = max(atr * activation_mult, min_dist + base_trail)

            if pos.type == mt5.ORDER_TYPE_BUY:
                current = tick.bid
                profit_dist = current - pos.price_open

                if profit_dist < activation_dist:
                    continue

                # ── Trail Progressivo ──────────────────────────────────────
                profit_ratio = profit_dist / activation_dist  # 1.0 = acabou de ativar

                # Quanto mais lucro, trail mais apertado
                if profit_ratio >= 2.5:
                    effective_trail = max(base_trail * 0.5, min_dist)  # muito apertado
                elif profit_ratio >= 1.5:
                    effective_trail = max(base_trail * 0.7, min_dist)  # médio
                else:
                    effective_trail = base_trail  # normal

                trail_based_sl = round(current - effective_trail, digits)

                # Lock-in mínimo: travar % crescente do lucro
                lock_pct = min(0.85, 0.40 + (profit_ratio - 1.0) * 0.15)
                lock_based_sl = round(pos.price_open + profit_dist * lock_pct, digits)

                # Usar o mais agressivo (maior SL para BUY)
                new_sl = max(trail_based_sl, lock_based_sl)

                # Validar: SL deve respeitar min_dist do broker
                max_allowed = round(current - min_dist, digits) if min_dist > 0 else current
                if new_sl > max_allowed:
                    new_sl = max_allowed

                # Só move se ACIMA do SL atual e acima da entrada
                if new_sl > pos.sl and new_sl > pos.price_open:
                    # Evitar "No changes" — só envia se diferença > point
                    if round(new_sl, digits) == round(pos.sl, digits):
                        continue
                    locked_profit = new_sl - pos.price_open
                    if not self._executor.modify_position(pos.ticket, sl=new_sl, tp=pos.tp):
                        continue
                    logger.info(
                        "TRAILING BUY #%d %s — SL: %.{0}f → %.{0}f | Travado: %.{0}f (%.0f%%) | Lucro: %.{0}f | ATR: %.{0}f | Ratio: %.1f".format(digits),
                        pos.ticket, pos.symbol, pos.sl, new_sl, locked_profit,
                        (locked_profit / profit_dist * 100) if profit_dist > 0 else 0,
                        profit_dist, atr, profit_ratio,
                    )

            else:  # SELL
                current = tick.ask
                profit_dist = pos.price_open - current

                if profit_dist < activation_dist:
                    continue

                # ── Trail Progressivo ──────────────────────────────────────
                profit_ratio = profit_dist / activation_dist

                if profit_ratio >= 2.5:
                    effective_trail = max(base_trail * 0.5, min_dist)
                elif profit_ratio >= 1.5:
                    effective_trail = max(base_trail * 0.7, min_dist)
                else:
                    effective_trail = base_trail

                trail_based_sl = round(current + effective_trail, digits)

                lock_pct = min(0.85, 0.40 + (profit_ratio - 1.0) * 0.15)
                lock_based_sl = round(pos.price_open - profit_dist * lock_pct, digits)

                # Usar o mais agressivo (menor SL para SELL)
                new_sl = min(trail_based_sl, lock_based_sl)

                # Validar: SL deve respeitar min_dist do broker
                min_allowed = round(current + min_dist, digits) if min_dist > 0 else current
                if new_sl < min_allowed:
                    new_sl = min_allowed

                # Só move se ABAIXO do SL atual e abaixo da entrada
                if (new_sl < pos.sl or pos.sl == 0) and new_sl < pos.price_open:
                    # Evitar "No changes" — só envia se diferença > point
                    if round(new_sl, digits) == round(pos.sl, digits):
                        continue
                    locked_profit = pos.price_open - new_sl
                    if not self._executor.modify_position(pos.ticket, sl=new_sl, tp=pos.tp):
                        continue
                    logger.info(
                        "TRAILING SELL #%d %s — SL: %.{0}f → %.{0}f | Travado: %.{0}f (%.0f%%) | Lucro: %.{0}f | ATR: %.{0}f | Ratio: %.1f".format(digits),
                        pos.ticket, pos.symbol, pos.sl, new_sl, locked_profit,
                        (locked_profit / profit_dist * 100) if profit_dist > 0 else 0,
                        profit_dist, atr, profit_ratio,
                    )

    # ── Controle de Perda Diária ─────────────────────────────────────────────

    def check_daily_loss_limit(self, *, symbol: Optional[str] = None, limit_pct: Optional[float] = None) -> bool:
        """Bloqueia novas entradas ao atingir o limite diário da conta ou do ativo."""
        import MetaTrader5 as mt5

        now = datetime.now().astimezone()
        start = datetime.combine(now.date(), time.min).astimezone()
        broker_symbol = self._settings.resolve_broker_symbol(symbol) if symbol else None
        scope = symbol or "conta"
        try:
            deals = mt5.history_deals_get(start, now)
            account = mt5.account_info()
            positions = mt5.positions_get(symbol=broker_symbol) if broker_symbol is not None else ()
        except (OSError, RuntimeError) as error:
            logger.warning("[%s] Limite diário indisponível: %s. Bloqueando novas entradas.", scope, error)
            return False
        if deals is None or account is None or positions is None:
            logger.warning("[%s] Histórico, saldo ou posições indisponíveis. Bloqueando novas entradas.", scope)
            return False

        funding_types = {mt5.DEAL_TYPE_BALANCE, mt5.DEAL_TYPE_CREDIT,
                         mt5.DEAL_TYPE_CORRECTION, mt5.DEAL_TYPE_BONUS}
        trading_deals = [deal for deal in deals if deal.type not in funding_types]
        realized = sum(deal.profit + deal.swap + deal.commission + deal.fee for deal in trading_deals)
        # Saldo antes do resultado das operações, ajustado por aportes e retiradas.
        reference_balance = account.balance - realized
        floating = account.profit
        if broker_symbol is None:
            self._daily_pnl = realized + floating
        else:
            magic = self._trading_cfg.magic_number
            realized = sum(deal.profit + deal.swap + deal.commission + deal.fee for deal in trading_deals
                           if deal.symbol == broker_symbol and deal.magic == magic)
            floating = sum(position.profit + position.swap for position in positions if position.magic == magic)
        pnl = realized + floating
        if not isfinite(pnl) or not isfinite(reference_balance) or reference_balance <= 0:
            logger.warning("Resultado ou saldo de referência inválido. Bloqueando novas entradas.")
            return False
        max_loss = reference_balance * (self._cfg.max_daily_loss_pct if limit_pct is None else limit_pct) / 100
        if not isfinite(max_loss) or max_loss <= 0:
            logger.warning("[%s] Valor inválido para o limite diário. Bloqueando novas entradas.", scope)
            return False

        if pnl <= -max_loss:
            logger.warning(
                "LIMITE DIÁRIO ATINGIDO [%s] — realizado: %.2f | flutuante: %.2f | limite: -%.2f",
                scope, realized, floating, max_loss,
            )
            return False
        return True

    # ── Resumo de Risco ──────────────────────────────────────────────────────

    def risk_summary(self) -> dict:
        """Retorna dicionário com status atual do risco."""
        import MetaTrader5 as mt5
        account = mt5.account_info()
        positions = self._executor.get_open_positions()
        return {
            "daily_pnl": self._daily_pnl,
            "open_positions": len(positions),
            "max_positions": self._trading_cfg.max_positions_total,
            "balance": account.balance if account else 0,
            "equity": account.equity if account else 0,
            "can_trade": self.check_daily_loss_limit(),
            "timestamp": datetime.utcnow().isoformat(),
        }

    # ── BB Profit Lock — Fechamento por toque na Bollinger Band ───────────

    def _bb_profit_lock(self, positions: list) -> set:
        """
        Para ativos VOLÁTEIS (metals, crypto): monitora toque na Bollinger Band
        e fecha posição quando preço retrocede da BB para garantir lucro.

        Lógica:
        1. Preço toca BB extrema → marca "touched"
        2. Preço retrocede da BB → FECHA (lucro garantido no extremo)
        3. Preço ULTRAPASSA BB → marca "beyond", NÃO fecha
        4. Preço retorna à BB depois de ultrapassar → FECHA
        5. Preço fica além da BB → trailing normal continua acompanhando

        Aplica-se apenas a posições em lucro (>= 0.5× ATR) de metals/crypto.
        Retorna set de tickets fechados (para o SPM não processar de novo).
        """
        import MetaTrader5 as mt5
        import time as _time

        closed_tickets: set = set()
        open_tickets: set = set()
        tf = self._get_mt5_timeframe()

        for pos in positions:
            try:
                if not self._is_volatile_asset(pos.symbol):
                    continue

                # Cooldown: ignorar posições < 10 min
                if (_time.time() - pos.time) < 600:
                    continue

                open_tickets.add(pos.ticket)
                is_buy = pos.type == mt5.ORDER_TYPE_BUY

                info = mt5.symbol_info(pos.symbol)
                tick = mt5.symbol_info_tick(pos.symbol)
                if tick is None or info is None:
                    continue

                digits = info.digits
                current = tick.bid if is_buy else tick.ask
                profit_dist = (current - pos.price_open) if is_buy else (pos.price_open - current)

                # Buscar dados para BB + ATR
                rates = mt5.copy_rates_from_pos(pos.symbol, tf, 0, 30)
                if rates is None or len(rates) < 22:
                    continue

                df = pd.DataFrame(rates)
                close = df["close"]
                high = df["high"]
                low = df["low"]

                atr = float((high - low).rolling(14).mean().iloc[-1])
                if atr <= 0:
                    continue

                # Exigir lucro mínimo de 0.5×ATR para ativar BB logic
                if profit_dist < atr * 0.5:
                    continue

                # ── Calcular Bollinger Bands (20, 2) ─────────────────────
                sma20 = close.rolling(20).mean()
                std20 = close.rolling(20).std()
                bb_upper = float(sma20.iloc[-1] + 2 * std20.iloc[-1])
                bb_lower = float(sma20.iloc[-1] - 2 * std20.iloc[-1])
                current_close = float(close.iloc[-1])
                current_high = float(high.iloc[-1])
                current_low = float(low.iloc[-1])

                # Inicializar estado se necessário
                if pos.ticket not in self._bb_state:
                    self._bb_state[pos.ticket] = {"touched": False, "beyond": False}

                state = self._bb_state[pos.ticket]
                should_close = False
                bb_reason = ""

                if is_buy:
                    # BUY → alvo é BB superior
                    if current_high >= bb_upper:
                        if not state["touched"]:
                            state["touched"] = True
                            logger.info(
                                "🎯 BB LOCK BUY #%d %s — Preço tocou BB superior (%.{0}f >= %.{0}f)".format(digits),
                                pos.ticket, pos.symbol, current_high, bb_upper,
                            )

                        # Passou além da BB? (close acima)
                        if current_close > bb_upper:
                            state["beyond"] = True
                            logger.info(
                                "🚀 BB LOCK BUY #%d %s — Preço ULTRAPASSOU BB superior (close %.{0}f > %.{0}f) — trailing continua".format(digits),
                                pos.ticket, pos.symbol, current_close, bb_upper,
                            )

                    # Decisão de fechamento
                    if state["touched"] and not state["beyond"]:
                        # Tocou e NÃO ultrapassou → se retraiu, fechar
                        if current_close < bb_upper:
                            should_close = True
                            bb_reason = f"Tocou BB superior e retraiu (close {current_close:.{digits}f} < BB {bb_upper:.{digits}f})"
                    elif state["beyond"]:
                        # Ultrapassou e voltou para dentro da BB → fechar
                        if current_close <= bb_upper:
                            should_close = True
                            bb_reason = f"Voltou de além da BB superior (close {current_close:.{digits}f} <= BB {bb_upper:.{digits}f})"

                else:
                    # SELL → alvo é BB inferior
                    if current_low <= bb_lower:
                        if not state["touched"]:
                            state["touched"] = True
                            logger.info(
                                "🎯 BB LOCK SELL #%d %s — Preço tocou BB inferior (%.{0}f <= %.{0}f)".format(digits),
                                pos.ticket, pos.symbol, current_low, bb_lower,
                            )

                        # Passou além da BB? (close abaixo)
                        if current_close < bb_lower:
                            state["beyond"] = True
                            logger.info(
                                "🚀 BB LOCK SELL #%d %s — Preço ULTRAPASSOU BB inferior (close %.{0}f < %.{0}f) — trailing continua".format(digits),
                                pos.ticket, pos.symbol, current_close, bb_lower,
                            )

                    # Decisão de fechamento
                    if state["touched"] and not state["beyond"]:
                        # Tocou e NÃO ultrapassou → se retraiu, fechar
                        if current_close > bb_lower:
                            should_close = True
                            bb_reason = f"Tocou BB inferior e retraiu (close {current_close:.{digits}f} > BB {bb_lower:.{digits}f})"
                    elif state["beyond"]:
                        # Ultrapassou e voltou para dentro da BB → fechar
                        if current_close >= bb_lower:
                            should_close = True
                            bb_reason = f"Voltou de além da BB inferior (close {current_close:.{digits}f} >= BB {bb_lower:.{digits}f})"

                if should_close:
                    dollar_profit = getattr(pos, 'profit', 0.0)
                    logger.warning(
                        "🎯 BB PROFIT LOCK %s #%d %s — FECHANDO com $%.2f lucro | %s | "
                        "Lucro dist: %.{0}f (%.0f%% ATR)".format(digits),
                        "BUY" if is_buy else "SELL", pos.ticket, pos.symbol,
                        dollar_profit, bb_reason, profit_dist,
                        (profit_dist / atr * 100),
                    )
                    if not self._executor.close_position(pos.ticket, pos.symbol):
                        continue
                    closed_tickets.add(pos.ticket)
                    # Limpar estado
                    self._bb_state.pop(pos.ticket, None)

            except Exception as e:
                logger.debug("BB Profit Lock erro #%d: %s", pos.ticket, e)

        # Limpar estados de posições que já não existem
        stale = set(self._bb_state.keys()) - open_tickets
        for t in stale:
            self._bb_state.pop(t, None)

        return closed_tickets

    # ── Smart Position Monitor (SPM) — Gestão Ativa com IA ──────────────────

    def smart_position_monitor(self, *, gold_early_emergency: Optional[bool] = None) -> None:
        """
        Monitor inteligente que avalia posições abertas a cada ciclo usando
        indicadores técnicos em tempo real. Toma 4 tipos de decisão:

        1. BB PROFIT LOCK: Ativos voláteis (metals/crypto) — fecha ao tocar BB e retrair
        2. MOMENTUM EXIT: Posição em lucro + momentum virando contra → fecha
        3. MICRO-TRAIL: Lucro pequeno (abaixo do trailing normal) → protege SL
        4. LOG ONLY: Registra situação para visibilidade (sem ação)
        """
        import MetaTrader5 as mt5

        positions = self._executor.get_open_positions()
        if not positions:
            return

        active = {p.ticket for p in positions}
        self._early_seen = {k for k in self._early_seen if k[0] in active}
        gold = self._settings.automatic_gold
        if gold_early_emergency is None:
            gold_early_emergency = gold.enabled and gold.tradingMode == "automatic_gold" and gold.earlyEmergencyExit
        early_symbol = self._settings.resolve_broker_symbol(gold.symbol) if gold_early_emergency else None

        # ── BB Profit Lock (metals/crypto) — executa ANTES do SPM ────
        if self.btc_managed:
            positions = [p for p in positions if not self.btc_managed(p)]
        if self.gold_managed:
            positions = [p for p in positions if not self.gold_managed(p)]
        bb_closed = self._bb_profit_lock(positions)

        tf = self._get_mt5_timeframe()

        for pos in positions:
            try:
                # Pular posições já fechadas pelo BB Profit Lock
                if pos.ticket in bb_closed:
                    continue

                import time as _time
                observed_age = _time.time() - pos.time
                if pos.symbol in self.forex_trial_symbols:
                    self._forex_window(pos, observed_age)

                info = mt5.symbol_info(pos.symbol)
                tick = mt5.symbol_info_tick(pos.symbol)
                if tick is None or info is None:
                    continue

                digits = info.digits
                min_dist = self._stop_gap(pos.symbol, info)
                is_buy = pos.type == mt5.ORDER_TYPE_BUY
                current = tick.bid if is_buy else tick.ask
                profit_dist = (current - pos.price_open) if is_buy else (pos.price_open - current)
                dollar_profit = getattr(pos, 'profit', 0.0)

                # ATR para referência (necessário tanto para lucro quanto para perda)
                rates = mt5.copy_rates_from_pos(pos.symbol, tf, 0, 60)
                if rates is None or len(rates) < 30:
                    continue

                import pandas as pd
                df = pd.DataFrame(rates)
                close = df["close"]
                high = df["high"]
                low = df["low"]

                atr_raw = (high - low).rolling(14).mean()
                atr = float(atr_raw.iloc[-1])
                if atr <= 0:
                    continue

                # ════════════════════════════════════════════════════════
                # ── SPM LOSS MONITOR — Posições em prejuízo ────────────
                # ════════════════════════════════════════════════════════
                if profit_dist <= 0 or dollar_profit <= 0:
                    loss_dist = abs(profit_dist)
                    loss_pct_atr = (loss_dist / atr * 100) if atr > 0 else 0
                    pos_dir = "BUY" if is_buy else "SELL"
                    pos_age_sec = observed_age

                    minimum_age = 180 if pos.symbol == early_symbol else 600
                    if pos.symbol in self.forex_trial_symbols:
                        minimum_age = 180  # observation only before 10 min
                    if pos_age_sec < minimum_age:
                        logger.info(
                            "🧠 SPM LOSS [%s #%d %s] $%.2f (%.0f%% ATR) — cooldown (%.0fs/%ds)",
                            pos_dir, pos.ticket, pos.symbol,
                            dollar_profit, loss_pct_atr, pos_age_sec, minimum_age,
                        )
                        continue

                    # Perda mínima: < 30% ATR = drawdown normal, ignorar
                    if loss_pct_atr < 30:
                        logger.info(
                            "🧠 SPM LOSS [%s #%d %s] $%.2f (%.0f%% ATR) — perda pequena, monitorando",
                            pos_dir, pos.ticket, pos.symbol,
                            dollar_profit, loss_pct_atr,
                        )
                        continue

                    # Regime check: RANGING = não cortar (whipsaw risk)
                    ema8 = float(close.ewm(span=8, adjust=False).mean().iloc[-1])
                    ema21 = float(close.ewm(span=21, adjust=False).mean().iloc[-1])
                    delta = close.diff()
                    gain = delta.where(delta > 0, 0.0).rolling(7).mean()
                    loss_s = (-delta.where(delta < 0, 0.0)).rolling(7).mean()
                    rs = gain / loss_s.replace(0, np.nan)
                    rsi = 100 - (100 / (1 + rs))
                    rsi_now = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50.0
                    rsi_prev = float(rsi.iloc[-3]) if not pd.isna(rsi.iloc[-3]) else 50.0

                    ema_fast = close.ewm(span=8, adjust=False).mean()
                    ema_slow = close.ewm(span=21, adjust=False).mean()
                    macd_line = ema_fast - ema_slow
                    macd_signal = macd_line.ewm(span=5, adjust=False).mean()
                    macd_hist = macd_line - macd_signal
                    macd_now = float(macd_hist.iloc[-1])
                    macd_prev = float(macd_hist.iloc[-2])

                    # Detectar regime RANGING: EMA8 ≈ EMA21 + RSI entre 40-60
                    ema_gap_pct = abs(ema8 - ema21) / close.iloc[-1] if close.iloc[-1] > 0 else 0
                    is_ranging = (ema_gap_pct < 0.0003 and 40 <= rsi_now <= 60)

                    if is_ranging:
                        logger.info(
                            "🧠 SPM LOSS [%s #%d %s] $%.2f (%.0f%% ATR) — RANGING detectado, aguardando reversão à média",
                            pos_dir, pos.ticket, pos.symbol,
                            dollar_profit, loss_pct_atr,
                        )
                        continue

                    # Contar sinais de momentum contra a posição
                    loss_signals = 0
                    loss_details = []

                    if is_buy:
                        if rsi_now < 35 and rsi_now < rsi_prev - 2:
                            loss_signals += 1
                            loss_details.append(f"RSI caindo ({rsi_prev:.0f}→{rsi_now:.0f})")
                        if macd_now < macd_prev < 0:
                            loss_signals += 1
                            loss_details.append(f"MACD negativo acelerando ({macd_now:.5f})")
                        if ema8 < ema21:
                            loss_signals += 1
                            loss_details.append(f"EMA8<EMA21")
                    else:
                        if rsi_now > 65 and rsi_now > rsi_prev + 2:
                            loss_signals += 1
                            loss_details.append(f"RSI subindo ({rsi_prev:.0f}→{rsi_now:.0f})")
                        if macd_now > macd_prev > 0:
                            loss_signals += 1
                            loss_details.append(f"MACD positivo acelerando ({macd_now:.5f})")
                        if ema8 > ema21:
                            loss_signals += 1
                            loss_details.append(f"EMA8>EMA21")

                    # Thresholds progressivos (tempo + ATR)
                    should_cut = False
                    cut_reason = ""

                    if pos_age_sec < 600:
                        if profit_dist < 0 and dollar_profit < 0 and loss_pct_atr >= 70 and loss_signals >= 2:
                            should_cut = True
                            cut_reason = f"EMERGÊNCIA ANTECIPADA: {loss_pct_atr:.0f}% ATR + {loss_signals}/3 sinais"
                    # Emergência: loss >= 70% ATR + 1 sinal = fechar
                    elif loss_pct_atr >= 70 and loss_signals >= 1:
                        should_cut = True
                        cut_reason = f"EMERGÊNCIA: {loss_pct_atr:.0f}% ATR + {loss_signals}/3 sinais"

                    # 20+ min aberta: loss >= 55% ATR + 2 sinais
                    elif pos_age_sec >= 1200 and loss_pct_atr >= 55 and loss_signals >= 2:
                        should_cut = True
                        cut_reason = f"PROLONGADA ({pos_age_sec/60:.0f}min): {loss_pct_atr:.0f}% ATR + {loss_signals}/3 sinais"

                    # 10-20 min aberta: loss >= 60% ATR + 2 sinais
                    elif loss_pct_atr >= 60 and loss_signals >= 2:
                        should_cut = True
                        cut_reason = f"CORTE: {loss_pct_atr:.0f}% ATR + {loss_signals}/3 sinais ({pos_age_sec/60:.0f}min)"

                    if should_cut and pos.symbol in self.forex_trial_symbols and pos_age_sec < 600:
                        self._forex_window(pos, pos_age_sec, cut_reason)
                        continue
                    if should_cut:
                        logger.warning(
                            "🧠 SPM LOSS EXIT %s #%d %s — Fechando com $%.2f loss | %s | Sinais: %s",
                            pos_dir, pos.ticket, pos.symbol,
                            dollar_profit, cut_reason, ", ".join(loss_details),
                        )
                        self._executor.close_position(pos.ticket, pos.symbol)
                        continue
                    elif loss_signals >= 2:
                        logger.warning(
                            "🧠 SPM LOSS WARN [%s #%d %s] $%.2f (%.0f%% ATR, %.0fmin) | "
                            "%d/3 sinais: %s — abaixo do threshold, monitorando",
                            pos_dir, pos.ticket, pos.symbol,
                            dollar_profit, loss_pct_atr, pos_age_sec / 60,
                            loss_signals, ", ".join(loss_details),
                        )
                    else:
                        logger.info(
                            "🧠 SPM LOSS [%s #%d %s] $%.2f (%.0f%% ATR, %.0fmin) | "
                            "RSI=%.0f MACD=%.5f | %d/3 sinais — mantendo",
                            pos_dir, pos.ticket, pos.symbol,
                            dollar_profit, loss_pct_atr, pos_age_sec / 60,
                            rsi_now, macd_now, loss_signals,
                        )
                    continue
                # ════════════════════════════════════════════════════════
                # ── SPM PROFIT MONITOR — Posições em lucro (original) ──
                # ════════════════════════════════════════════════════════

                # Verificar se trailing normal já está ativo
                _, activation_mult, _ = self._get_symbol_trail_params(pos.symbol)
                trailing_threshold = atr * activation_mult
                if profit_dist >= trailing_threshold:
                    logger.debug(
                        "\U0001f9e0 SPM [%s #%d %s] Trailing normal ativo ($%.2f, %.0f%% ATR) — não interferir",
                        "BUY" if is_buy else "SELL", pos.ticket, pos.symbol,
                        dollar_profit, (profit_dist / atr * 100),
                    )
                    continue

                # ── Calcular indicadores de momentum ────────────────────
                # RSI (7 períodos — rápido)
                delta = close.diff()
                gain = delta.where(delta > 0, 0.0).rolling(7).mean()
                loss_s = (-delta.where(delta < 0, 0.0)).rolling(7).mean()
                rs = gain / loss_s.replace(0, np.nan)
                rsi = 100 - (100 / (1 + rs))
                rsi_now = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50.0
                rsi_prev = float(rsi.iloc[-3]) if not pd.isna(rsi.iloc[-3]) else 50.0

                # MACD (8, 21, 5)
                ema_fast = close.ewm(span=8, adjust=False).mean()
                ema_slow = close.ewm(span=21, adjust=False).mean()
                macd_line = ema_fast - ema_slow
                macd_signal = macd_line.ewm(span=5, adjust=False).mean()
                macd_hist = macd_line - macd_signal
                macd_now = float(macd_hist.iloc[-1])
                macd_prev = float(macd_hist.iloc[-2])

                # EMA momentum (8 vs 21)
                ema8 = float(close.ewm(span=8, adjust=False).mean().iloc[-1])
                ema21 = float(close.ewm(span=21, adjust=False).mean().iloc[-1])

                # ── Decisão: Momentum Exit ──────────────────────────────
                momentum_against = False
                exit_reason = ""

                if is_buy:
                    if (rsi_now > 70 and rsi_now < rsi_prev - 3):
                        momentum_against = True
                        exit_reason = f"RSI revertendo do overbought ({rsi_prev:.0f}→{rsi_now:.0f})"
                    elif (macd_now < macd_prev < 0 and rsi_now > 60):
                        momentum_against = True
                        exit_reason = f"MACD acelerando negativo ({macd_now:.4f}), RSI={rsi_now:.0f}"
                    elif (ema8 < ema21 and rsi_now < 45):
                        momentum_against = True
                        exit_reason = f"EMA8<EMA21 + RSI fraco ({rsi_now:.0f})"
                else:
                    if (rsi_now < 30 and rsi_now > rsi_prev + 3):
                        momentum_against = True
                        exit_reason = f"RSI revertendo do oversold ({rsi_prev:.0f}→{rsi_now:.0f})"
                    elif (macd_now > macd_prev > 0 and rsi_now < 40):
                        momentum_against = True
                        exit_reason = f"MACD acelerando positivo ({macd_now:.4f}), RSI={rsi_now:.0f}"
                    elif (ema8 > ema21 and rsi_now > 55):
                        momentum_against = True
                        exit_reason = f"EMA8>EMA21 + RSI forte ({rsi_now:.0f})"

                # ── Ação: Fecha se lucro >= 0.7× ATR E momentum contra ──
                min_profit_to_exit = atr * 0.7
                if momentum_against and profit_dist >= min_profit_to_exit:
                    logger.info(
                        "🧠 SPM EXIT %s #%d %s — Fechando com $%.2f lucro | Motivo: %s | "
                        "Lucro: %.{0}f (%.0f%% ATR)".format(digits),
                        "BUY" if is_buy else "SELL", pos.ticket, pos.symbol,
                        dollar_profit, exit_reason, profit_dist,
                        (profit_dist / atr * 100),
                    )
                    self._executor.close_position(pos.ticket, pos.symbol)
                    continue
                elif momentum_against:
                    logger.info(
                        "\U0001f9e0 SPM [%s #%d %s] Momentum CONTRA mas lucro baixo ($%.2f, %.0f%% ATR < 70%%) — monitorando",
                        "BUY" if is_buy else "SELL", pos.ticket, pos.symbol,
                        dollar_profit, (profit_dist / atr * 100),
                    )
                else:
                    logger.info(
                        "\U0001f9e0 SPM [%s #%d %s] $%.2f lucro (%.0f%% ATR) | RSI=%.0f MACD=%.4f | Momentum OK — mantendo",
                        "BUY" if is_buy else "SELL", pos.ticket, pos.symbol,
                        dollar_profit, (profit_dist / atr * 100),
                        rsi_now, macd_now,
                    )
                # ── Micro-Trail: proteger lucros pequenos ───────────────
                breakeven_mult, _, _ = self._get_symbol_trail_params(pos.symbol)
                micro_trail_threshold = atr * 0.8

                if profit_dist >= micro_trail_threshold and profit_dist < trailing_threshold:
                    lock_pct = 0.35
                    if is_buy:
                        micro_sl = round(pos.price_open + profit_dist * lock_pct, digits)
                        max_allowed = round(current - min_dist, digits)
                        micro_sl = min(micro_sl, max_allowed)
                        if micro_sl > pos.sl and round(micro_sl, digits) != round(pos.sl, digits):
                            if not self._executor.modify_position(pos.ticket, sl=micro_sl, tp=pos.tp):
                                continue
                            locked = micro_sl - pos.price_open
                            logger.info(
                                "🧠 SPM MICRO-TRAIL BUY #%d %s — SL: %.{0}f → %.{0}f | "
                                "Protegendo $%.2f (%.0f%% do lucro)".format(digits),
                                pos.ticket, pos.symbol, pos.sl, micro_sl,
                                locked * pos.volume * info.trade_tick_value / info.trade_tick_size
                                if info.trade_tick_size > 0 else 0,
                                lock_pct * 100,
                            )
                    else:
                        micro_sl = round(pos.price_open - profit_dist * lock_pct, digits)
                        min_allowed = round(current + min_dist, digits)
                        micro_sl = max(micro_sl, min_allowed)
                        if (micro_sl < pos.sl or pos.sl == 0) and round(micro_sl, digits) != round(pos.sl, digits):
                            if not self._executor.modify_position(pos.ticket, sl=micro_sl, tp=pos.tp):
                                continue
                            locked = pos.price_open - micro_sl
                            logger.info(
                                "🧠 SPM MICRO-TRAIL SELL #%d %s — SL: %.{0}f → %.{0}f | "
                                "Protegendo $%.2f (%.0f%% do lucro)".format(digits),
                                pos.ticket, pos.symbol, pos.sl, micro_sl,
                                locked * pos.volume * info.trade_tick_value / info.trade_tick_size
                                if info.trade_tick_size > 0 else 0,
                                lock_pct * 100,
                            )

            except Exception as e:
                logger.debug("SPM erro ao processar #%d: %s", pos.ticket, e)
