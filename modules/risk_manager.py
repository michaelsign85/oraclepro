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
    ) -> RiskLevels:
        """
        Calcula SL e TP com base no ATR e multiplicadores (possivelmente
        ajustados pelo algoritmo adaptativo).
        """
        import MetaTrader5 as mt5
        symbol = symbol or self._trading_cfg.symbol

        sl_mult = (
            adapted_params.get("atr_sl_mult", self._cfg.atr_sl_multiplier)
            if adapted_params else self._cfg.atr_sl_multiplier
        )
        tp_mult = (
            adapted_params.get("atr_tp_mult", self._cfg.atr_tp_multiplier)
            if adapted_params else self._cfg.atr_tp_multiplier
        )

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
        Usa valor do tick real do símbolo.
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
        # Respeitar limites do símbolo
        size = max(symbol_info.volume_min, min(size, symbol_info.volume_max))
        # Arredondar para o step do volume
        step = symbol_info.volume_step
        size = round(size / step) * step

        return round(size, 2)

    # ── Trailing Stop Avançado ───────────────────────────────────────────────

    def apply_trailing_stop(self, adapted_params: Optional[dict] = None) -> None:
        """
        Percorre todas as posições abertas do bot e ajusta o SL
        conforme o Trailing Stop avançado.
        """
        enabled = (
            adapted_params.get("trailing_enabled", self._cfg.trailing_stop.enabled)
            if adapted_params else self._cfg.trailing_stop.enabled
        )
        if not enabled:
            return

        activation_pct = (
            adapted_params.get("trailing_activation", self._cfg.trailing_stop.activation_pct)
            if adapted_params else self._cfg.trailing_stop.activation_pct
        )
        step_pct = self._cfg.trailing_stop.step_pct / 100

        positions = self._executor.get_open_positions()
        for pos in positions:
            import MetaTrader5 as mt5
            tick = mt5.symbol_info_tick(pos.symbol)
            if tick is None:
                continue

            if pos.type == mt5.ORDER_TYPE_BUY:
                current = tick.bid
                profit_pct = ((current - pos.price_open) / pos.price_open) * 100
                if profit_pct < activation_pct:
                    continue
                new_sl = current * (1 - step_pct)
                if new_sl > pos.sl:
                    self._executor.modify_position(pos.ticket, sl=round(new_sl, 5), tp=pos.tp)
                    logger.info(
                        "Trailing BUY #%d — SL: %.5f → %.5f (lucro: %.2f%%)",
                        pos.ticket, pos.sl, new_sl, profit_pct,
                    )
            else:  # SELL
                current = tick.ask
                profit_pct = ((pos.price_open - current) / pos.price_open) * 100
                if profit_pct < activation_pct:
                    continue
                new_sl = current * (1 + step_pct)
                if new_sl < pos.sl or pos.sl == 0:
                    self._executor.modify_position(pos.ticket, sl=round(new_sl, 5), tp=pos.tp)
                    logger.info(
                        "Trailing SELL #%d — SL: %.5f → %.5f (lucro: %.2f%%)",
                        pos.ticket, pos.sl, new_sl, profit_pct,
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
