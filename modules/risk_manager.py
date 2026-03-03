"""
Oracle Pro — Módulo de Gestão de Risco Proativa
SL/TP dinâmicos (ATR + Fibonacci), Trailing Stop avançado,
controle de exposição diária.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime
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

    def __init__(self, settings: Settings, executor: OrderExecutor) -> None:
        self._cfg = settings.risk
        self._trading_cfg = settings.trading
        self._executor = executor
        self._daily_pnl: float = 0.0
        self._pnl_date: date = date.today()

    # ── Cálculo Dinâmico de SL/TP (ATR) ─────────────────────────────────────

    def _enforce_min_stops(self, direction: str, price: float,
                            sl: float, tp: float, symbol: str) -> tuple[float, float]:
        """Garante que SL/TP respeitem o trade_stops_level mínimo do broker."""
        import MetaTrader5 as mt5
        info = mt5.symbol_info(symbol)
        if info is None:
            return sl, tp

        min_dist = info.trade_stops_level * info.point
        digits = info.digits

        if direction.upper() == "BUY":
            if price - sl < min_dist:
                sl = price - min_dist
                logger.debug("SL ajustado para min_stops: %.{0}f (dist mín: %.{0}f)".format(digits), sl, min_dist)
            if tp - price < min_dist:
                tp = price + min_dist
                logger.debug("TP ajustado para min_stops: %.{0}f".format(digits), tp)
        else:
            if sl - price < min_dist:
                sl = price + min_dist
                logger.debug("SL ajustado para min_stops: %.{0}f".format(digits), sl)
            if price - tp < min_dist:
                tp = price - min_dist
                logger.debug("TP ajustado para min_stops: %.{0}f".format(digits), tp)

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
        # Escala: strength 0.05 → tp_mult × 0.7 | strength 0.5 → tp_mult × 1.0 | strength 1.0 → tp_mult × 1.5
        strength_factor = 0.7 + (signal_strength * 0.8)  # range [0.7 .. 1.5]
        tp_mult = base_tp_mult * strength_factor

        sl_distance = atr * sl_mult
        tp_distance = atr * tp_mult

        # Obter digits do símbolo para arredondamento correto
        info = mt5.symbol_info(symbol)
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

        info = mt5.symbol_info(symbol)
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
        """
        if sl_distance <= 0:
            return self._trading_cfg.lot_size

        import MetaTrader5 as mt5
        account = mt5.account_info()
        if account is None:
            return self._trading_cfg.lot_size

        risk_amount = account.balance * (self._cfg.max_risk_per_trade_pct / 100)

        symbol = symbol or self._trading_cfg.symbol
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            return self._trading_cfg.lot_size

        point_value = symbol_info.trade_tick_value
        sl_points = sl_distance / symbol_info.point
        cost_per_lot = sl_points * point_value

        if cost_per_lot <= 0:
            return self._trading_cfg.lot_size

        size = risk_amount / cost_per_lot

        # Limitar ao lot_size configurado pelo usuário como TETO
        max_lot = self._trading_cfg.lot_size
        if max_lot > 0:
            size = min(size, max_lot)

        # Respeitar limites do símbolo (volume_min, volume_max, volume_step)
        size = max(symbol_info.volume_min, min(size, symbol_info.volume_max))
        step = symbol_info.volume_step
        size = round(size / step) * step

        return round(size, 2)

    # ── Breakeven (Move SL para preço de entrada quando em lucro) ─────────

    def apply_breakeven(self) -> None:
        """
        Quando a posição atinge lucro >= activation_mult × ATR, move o SL
        para o preço de entrada + spread, garantindo lucro 0 ou positivo.
        Usa ATR (não % do preço) para funcionar em TODOS os instrumentos
        (forex, ouro, crypto, oil).
        breakeven_activation_pct é re-interpretado como multiplicador de ATR.
        Ex: 0.5 → ativa breakeven quando lucro ≥ 0.5 × ATR.
        """
        if not self._cfg.breakeven_enabled:
            return

        activation_mult = self._cfg.breakeven_activation_pct  # agora = ATR multiplier

        import MetaTrader5 as mt5
        positions = self._executor.get_open_positions()

        for pos in positions:
            info = mt5.symbol_info(pos.symbol)
            tick = mt5.symbol_info_tick(pos.symbol)
            if tick is None or info is None:
                continue

            digits = info.digits
            spread_points = info.spread * info.point  # spread em preço
            min_dist = info.trade_stops_level * info.point

            # Calcular ATR rápido do símbolo
            rates = mt5.copy_rates_from_pos(pos.symbol, mt5.TIMEFRAME_M1, 0, 25)
            if rates is None or len(rates) < 5:
                continue
            atr = np.mean([r['high'] - r['low'] for r in rates[-20:]])
            activation_dist = atr * activation_mult  # distância mínima de lucro

            if pos.type == mt5.ORDER_TYPE_BUY:
                current = tick.bid
                profit_dist = current - pos.price_open  # distância de lucro em preço
                # Breakeven = preço de entrada + spread (cobre custo de saída)
                be_sl = round(pos.price_open + spread_points, digits)
                be_sl = round(max(be_sl, current - min_dist * 1.1) if min_dist > 0 else be_sl, digits)

                if profit_dist >= activation_dist and pos.sl < be_sl:
                    self._executor.modify_position(pos.ticket, sl=be_sl, tp=pos.tp)
                    logger.info(
                        "BREAKEVEN BUY #%d %s — SL: %.{0}f → %.{0}f (lucro: %.{0}f, ativação ATR: %.{0}f)".format(digits),
                        pos.ticket, pos.symbol, pos.sl, be_sl, profit_dist, activation_dist,
                    )

            else:  # SELL
                current = tick.ask
                profit_dist = pos.price_open - current  # distância de lucro em preço
                be_sl = round(pos.price_open - spread_points, digits)
                be_sl = round(min(be_sl, current + min_dist * 1.1) if min_dist > 0 else be_sl, digits)

                if profit_dist >= activation_dist and (pos.sl > be_sl or pos.sl == 0):
                    self._executor.modify_position(pos.ticket, sl=be_sl, tp=pos.tp)
                    logger.info(
                        "BREAKEVEN SELL #%d %s — SL: %.{0}f → %.{0}f (lucro: %.{0}f, ativação ATR: %.{0}f)".format(digits),
                        pos.ticket, pos.symbol, pos.sl, be_sl, profit_dist, activation_dist,
                    )

    # ── Trailing Stop Progressivo (Scalping) ───────────────────────────────

    def apply_trailing_stop(self, adapted_params: Optional[dict] = None) -> None:
        """
        Trailing stop progressivo para scalping:
        - Após breakeven, conforme o lucro cresce, SL acompanha
        - Usa ATR do símbolo para calcular distância inteligente
        - activation_pct re-interpretado como multiplicador de ATR para ativação
          Ex: 0.3 → ativa trailing quando lucro >= 0.3 × ATR
        - step_pct = multiplicador de ATR para distância do trailing
          Ex: 0.15 → SL fica a 0.15 × ATR de distância do preço atual
        - SL nunca volta — só avança a favor do trade
        """
        enabled = (
            adapted_params.get("trailing_enabled", self._cfg.trailing_stop.enabled)
            if adapted_params else self._cfg.trailing_stop.enabled
        )
        if not enabled:
            return

        activation_mult = (
            adapted_params.get("trailing_activation", self._cfg.trailing_stop.activation_pct)
            if adapted_params else self._cfg.trailing_stop.activation_pct
        )
        # step_pct = multiplicador de ATR para distância do trailing
        trail_atr_mult = self._cfg.trailing_stop.step_pct

        import MetaTrader5 as mt5
        positions = self._executor.get_open_positions()

        for pos in positions:
            info = mt5.symbol_info(pos.symbol)
            tick = mt5.symbol_info_tick(pos.symbol)
            if tick is None or info is None:
                continue

            digits = info.digits
            min_dist = info.trade_stops_level * info.point

            # Calcular ATR rápido (20 períodos) para distância do trailing
            rates = mt5.copy_rates_from_pos(pos.symbol, mt5.TIMEFRAME_M1, 0, 25)
            if rates is None or len(rates) < 5:
                continue

            # ATR simplificado: média do range (high - low) dos últimos 20 candles
            atr = np.mean([r['high'] - r['low'] for r in rates[-20:]])
            trail_dist = max(atr * trail_atr_mult, min_dist)  # nunca menor que min stops
            activation_dist = atr * activation_mult  # distância mínima para ativar

            if pos.type == mt5.ORDER_TYPE_BUY:
                current = tick.bid
                profit_dist = current - pos.price_open  # lucro em unidades de preço

                if profit_dist < activation_dist:
                    continue

                # SL = preço atual - trailing_distance
                new_sl = round(current - trail_dist, digits)

                # Só move se for ACIMA do SL atual (nunca volta)
                # E deve estar acima do preço de entrada (já em lucro)
                if new_sl > pos.sl and new_sl > pos.price_open:
                    locked_profit = new_sl - pos.price_open
                    self._executor.modify_position(pos.ticket, sl=new_sl, tp=pos.tp)
                    logger.info(
                        "Trailing BUY #%d %s — SL: %.{0}f → %.{0}f | Travado: %.{0}f | Dist lucro: %.{0}f | ATR: %.{0}f".format(digits),
                        pos.ticket, pos.symbol, pos.sl, new_sl, locked_profit, profit_dist, atr,
                    )

            else:  # SELL
                current = tick.ask
                profit_dist = pos.price_open - current  # lucro em unidades de preço

                if profit_dist < activation_dist:
                    continue

                new_sl = round(current + trail_dist, digits)

                # Só move se for ABAIXO do SL atual (nunca volta)
                # E deve estar abaixo do preço de entrada
                if (new_sl < pos.sl or pos.sl == 0) and new_sl < pos.price_open:
                    locked_profit = pos.price_open - new_sl
                    self._executor.modify_position(pos.ticket, sl=new_sl, tp=pos.tp)
                    logger.info(
                        "Trailing SELL #%d %s — SL: %.{0}f → %.{0}f | Travado: %.{0}f | Dist lucro: %.{0}f | ATR: %.{0}f".format(digits),
                        pos.ticket, pos.symbol, pos.sl, new_sl, locked_profit, profit_dist, atr,
                    )

    # ── Controle de Perda Diária ─────────────────────────────────────────────

    def check_daily_loss_limit(self) -> bool:
        """Retorna True se ainda pode operar (não atingiu limite diário)."""
        today = date.today()
        if today != self._pnl_date:
            self._daily_pnl = 0.0
            self._pnl_date = today

        import MetaTrader5 as mt5
        account = mt5.account_info()
        if account is None:
            return False

        # PnL do dia: diferença entre saldo e equity
        self._daily_pnl = account.profit
        max_loss = account.balance * (self._cfg.max_daily_loss_pct / 100)

        if self._daily_pnl < -max_loss:
            logger.warning(
                "LIMITE DIÁRIO ATINGIDO — PnL: %.2f | Máx: -%.2f",
                self._daily_pnl, max_loss,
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
            "max_positions": self._trading_cfg.max_positions,
            "balance": account.balance if account else 0,
            "equity": account.equity if account else 0,
            "can_trade": self.check_daily_loss_limit(),
            "timestamp": datetime.utcnow().isoformat(),
        }
