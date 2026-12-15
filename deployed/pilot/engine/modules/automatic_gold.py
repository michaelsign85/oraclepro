"""
Oracle Pro — Automatic Gold Module
Modo de trading automático focado no Ouro (XAUUSD).
Combina análise técnica multi-timeframe com o sinal da IA para gerar
decisões de alta qualidade. Prioriza qualidade sobre quantidade, mas
NÃO bloqueia oportunidades reais com filtros excessivos.
"""

from __future__ import annotations

import logging
import json
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

import MetaTrader5 as mt5
import numpy as np
import pandas as pd

from config.config import Settings
from modules.data_collector import DataCollector
from modules.risk_manager import RiskManager

logger = logging.getLogger("oracle_pro.automatic_gold")

# ═══════════════════════════ Domínios e Decisão ══════════════════════════════

REGIMES = {"TREND_UP", "TREND_DOWN", "RANGE", "HIGH_VOLATILITY", "NEWS_RISK", "NO_TRADE"}

@dataclass
class AutomaticGoldDecision:
    """Objeto imutável de decisão rastreável (Audit Log)."""
    allowed: bool
    symbol: str = "XAUUSD"
    selectedTimeframe: str = "M5"
    selectedStrategy: str = "NO_TRADE"
    marketRegime: str = "NO_TRADE"
    confidenceScore: float = 0.0
    riskMultiplier: float = 1.0
    recommendedLot: float = 0.0
    direction: Optional[str] = None    # "BUY" ou "SELL"
    blockReason: Optional[str] = None
    entryReason: Optional[str] = None
    stopLoss: Optional[float] = None
    takeProfit: Optional[float] = None


# ═══════════════════════════ Engine Principal ════════════════════════════════

class AutomaticGoldEngine:
    """Motor dedicado para a operação de Ouro (XAUUSD)."""

    def __init__(self, settings: Settings, data_collector: DataCollector, risk_manager: RiskManager) -> None:
        self.settings = settings
        self.ag_cfg = settings.automatic_gold
        self.dc = data_collector
        self.risk = risk_manager
        self._last_trade_time: Optional[datetime] = None
        if self.ag_cfg.enabled and self.ag_cfg.useNewsFilter and not self.ag_cfg.highImpactCalendar:
            logger.info("[AutoGold] Sem calendário econômico configurado. Filtro limitado ao rollover.")

    # ── 1. Detectores de Condição ──────────────────────────────────────────

    def _detect_market_regime(self, df_h1: pd.DataFrame, df_m5: pd.DataFrame) -> str:
        """
        Classifica o regime de mercado usando H1 para tendência macro
        e M5 para volatilidade atual. Tolerante a dados limitados.
        """
        # Precisa de pelo menos 55 barras H1 (para EMA55) — não 200
        if len(df_h1) < 55:
            logger.warning("[AutoGold] H1 insuficiente (%d barras), usando M5 sozinho", len(df_h1))
            # Fallback: usar M5 para decidir
            if len(df_m5) < 30:
                return "NO_TRADE"
            close = df_m5["close"]
            ema8 = close.ewm(span=8, adjust=False).mean().iloc[-1]
            ema21 = close.ewm(span=21, adjust=False).mean().iloc[-1]
            price = close.iloc[-1]
            if price > ema8 > ema21:
                return "TREND_UP"
            if price < ema8 < ema21:
                return "TREND_DOWN"
            return "RANGE"

        close_h1 = df_h1["close"]
        ema21_h1 = close_h1.ewm(span=21, adjust=False).mean().iloc[-1]
        ema55_h1 = close_h1.ewm(span=55, adjust=False).mean().iloc[-1]
        price = close_h1.iloc[-1]

        # ATR para avaliar se volatilidade está extrema (não para bloquear, mas para ajustar)
        high_low = df_h1["high"] - df_h1["low"]
        atr_h1 = high_low.rolling(14).mean().iloc[-1]
        avg_atr = high_low.rolling(50).mean().iloc[-1] if len(df_h1) >= 50 else atr_h1
        volatility_ratio = atr_h1 / avg_atr if avg_atr > 0 else 1.0

        # Volatilidade EXTREMA (2x a média) — sinalizar mas NÃO bloquear
        if volatility_ratio > 2.0:
            return "HIGH_VOLATILITY"

        # Tendência usando EMA 21/55 do H1 (períodos que coincidem com o bot principal)
        ema_diff_pct = abs(ema21_h1 - ema55_h1) / price * 100

        if price > ema21_h1 and ema21_h1 > ema55_h1 and ema_diff_pct > 0.05:
            return "TREND_UP"
        if price < ema21_h1 and ema21_h1 < ema55_h1 and ema_diff_pct > 0.05:
            return "TREND_DOWN"

        return "RANGE"

    def _calendar_block(self, now):
        """Only consume a dated list of high-impact USD events available at decision time."""
        path = self.ag_cfg.highImpactCalendar
        if not self.ag_cfg.useNewsFilter or not path:
            return None
        def parse(value):
            return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        try:
            calendar = json.loads(Path(path).read_text(encoding="utf-8"))
            if not parse(calendar["as_of"]) <= now < parse(calendar["valid_until"]):
                return "Calendário USD vencido ou ainda indisponível"
            events = calendar["high_impact_usd"]
            if not isinstance(events, list):
                raise ValueError
            before = timedelta(minutes=self.ag_cfg.pauseOnHighImpactNewsMinutesBefore)
            after = timedelta(minutes=self.ag_cfg.pauseOnHighImpactNewsMinutesAfter)
            for event in events:
                stamp = parse(event)
                if stamp - before <= now <= stamp + after:
                    return f"Evento USD de alto impacto em {event}"
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            return "Calendário USD configurado, mas inválido ou inacessível"
        return None

    def _rollover_block(self) -> bool:
        """Verifica janela de risco de notícias (rollover)."""
        if not self.ag_cfg.useNewsFilter:
            return False
        now = datetime.utcnow()
        # Proíbe apenas rollover (23:50 - 00:10 UTC) — janela estreita
        if now.hour == 23 and now.minute > 50:
            return True
        if now.hour == 0 and now.minute < 10:
            return True
        return False

    def _check_spread_filter(self) -> bool:
        """Verifica se spread está acima do teto."""
        if not self.ag_cfg.useSpreadFilter:
            return False
        broker_sym = self.settings.resolve_broker_symbol(self.ag_cfg.symbol)
        info = mt5.symbol_info(broker_sym)
        if not info:
            return True
        if info.spread > self.ag_cfg.maxSpreadPoints:
            logger.warning("[AutoGold] Spread alto: %d > teto %d", info.spread, self.ag_cfg.maxSpreadPoints)
            return True
        return False

    def record_open(self, decision: AutomaticGoldDecision) -> None:
        self._last_trade_time = datetime.utcnow()

    def _check_cooldown(self) -> bool:
        """Verifica se está dentro do cooldown entre trades."""
        if self._last_trade_time is None:
            return False
        elapsed = (datetime.utcnow() - self._last_trade_time).total_seconds()
        cooldown_seconds = self.ag_cfg.cooldownMinutesBetweenTrades * 60
        if elapsed < cooldown_seconds:
            logger.debug("[AutoGold] Cooldown ativo: %.0fs restantes", cooldown_seconds - elapsed)
            return True
        return False

    # ── 2. Estratégias de Entrada ──────────────────────────────────────────

    def _compute_indicators(self, df: pd.DataFrame) -> dict:
        """Calcula indicadores técnicos para a decisão do Gold."""
        close = df["close"]
        high = df["high"]
        low = df["low"]

        # EMAs (8/21/55 — padrão metais do bot principal)
        ema8 = close.ewm(span=8, adjust=False).mean()
        ema21 = close.ewm(span=21, adjust=False).mean()
        ema55 = close.ewm(span=55, adjust=False).mean()

        # RSI (7)
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(7).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(7).mean()
        # Stable at both extremes. Only a flat window has no direction.
        total = gain + loss
        rsi = (100 * gain / total.where(total > 0)).fillna(50.0)

        # ATR (14)
        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs()
        ], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()

        # MACD (8, 21, 5) — mesmo do bot principal
        ema_fast = close.ewm(span=8, adjust=False).mean()
        ema_slow = close.ewm(span=21, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        macd_signal = macd_line.ewm(span=5, adjust=False).mean()
        macd_hist = macd_line - macd_signal

        # Bollinger Bands (20, 2)
        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        bb_upper = sma20 + 2 * std20
        bb_lower = sma20 - 2 * std20
        bb_width = bb_upper - bb_lower
        bb_position = (close - bb_lower) / bb_width.replace(0, np.nan)

        return {
            "price": close.iloc[-1],
            "ema8": ema8.iloc[-1],
            "ema21": ema21.iloc[-1],
            "ema55": ema55.iloc[-1],
            "ema8_prev": ema8.iloc[-2] if len(ema8) > 1 else ema8.iloc[-1],
            "ema21_prev": ema21.iloc[-2] if len(ema21) > 1 else ema21.iloc[-1],
            "rsi": float(rsi.iloc[-1]),
            "atr": atr.iloc[-1],
            "macd_hist": macd_hist.iloc[-1],
            "macd_hist_prev": macd_hist.iloc[-2] if len(macd_hist) > 1 else 0,
            "bb_position": bb_position.iloc[-1] if not pd.isna(bb_position.iloc[-1]) else 0.5,
            "bb_upper": bb_upper.iloc[-1],
            "bb_lower": bb_lower.iloc[-1],
        }

    def _select_strategy(self, regime: str, ind: dict, ai_direction: Optional[str]) -> Tuple[str, Optional[str], str]:
        """
        Seleciona estratégia e direção combinando regime + indicadores + sinal IA.

        Retorna (strategy_name, direction, reason)

        Estratégias:
        - TREND_FOLLOW: EMA alinhadas + MACD confirma + IA concorda
        - TREND_PULLBACK: Preço retraiu para EMA 21 em tendência forte
        - RANGE_BOUNCE: RSI extremo em mercado lateral
        - COMBINED: Sinal combinado, inclusive quando a rede está neutra
        - HIGH_VOL_TREND: Alta volatilidade mas tendência clara
        """
        price = ind["price"]
        ema8, ema21, ema55 = ind["ema8"], ind["ema21"], ind["ema55"]
        rsi = ind["rsi"]
        macd_hist = ind["macd_hist"]
        macd_hist_prev = ind["macd_hist_prev"]
        bb_pos = ind["bb_position"]

        # ── TREND_UP scenarios ────────────────────────────────────────
        if regime == "TREND_UP":
            # A) Trend Follow: EMAs alinhadas + MACD crescendo
            if ema8 > ema21 > ema55 and macd_hist > 0 and macd_hist > macd_hist_prev:
                if ai_direction != "SELL":  # IA não contradiz
                    return ("TREND_FOLLOW", "BUY",
                            f"EMAs alinhadas UP, MACD crescendo ({macd_hist:.2f}), RSI={rsi:.0f}")

            # B) Pullback: Preço recuou para EMA21 (compra no reteste)
            pullback_zone = abs(price - ema21) / ind["atr"] if ind["atr"] > 0 else 999
            if pullback_zone < 0.5 and price > ema55 and rsi < 55:
                return ("TREND_PULLBACK", "BUY",
                        f"Pullback para EMA21 em tendência UP, RSI={rsi:.0f}")

            # C) Sinal combinado BUY e tendência é UP — confia
            if ai_direction == "BUY":
                return ("COMBINED", "BUY",
                        f"Sinal combinado BUY em TREND_UP, RSI={rsi:.0f}")

        # ── TREND_DOWN scenarios ──────────────────────────────────────
        if regime == "TREND_DOWN":
            if ema8 < ema21 < ema55 and macd_hist < 0 and macd_hist < macd_hist_prev:
                if ai_direction != "BUY":
                    return ("TREND_FOLLOW", "SELL",
                            f"EMAs alinhadas DOWN, MACD caindo ({macd_hist:.2f}), RSI={rsi:.0f}")

            pullback_zone = abs(price - ema21) / ind["atr"] if ind["atr"] > 0 else 999
            if pullback_zone < 0.5 and price < ema55 and rsi > 45:
                return ("TREND_PULLBACK", "SELL",
                        f"Pullback para EMA21 em tendência DOWN, RSI={rsi:.0f}")

            if ai_direction == "SELL":
                return ("COMBINED", "SELL",
                        f"Sinal combinado SELL em TREND_DOWN, RSI={rsi:.0f}")

        # ── RANGE scenarios ───────────────────────────────────────────
        if regime == "RANGE":
            # Bounce nos extremos do Bollinger com RSI confirmando
            if rsi < 30 and bb_pos < 0.15:
                if ai_direction != "SELL":
                    return ("RANGE_BOUNCE", "BUY",
                            f"RSI oversold ({rsi:.0f}) + BB inferior ({bb_pos:.2f})")
            if rsi > 70 and bb_pos > 0.85:
                if ai_direction != "BUY":
                    return ("RANGE_BOUNCE", "SELL",
                            f"RSI overbought ({rsi:.0f}) + BB superior ({bb_pos:.2f})")

            # Em RANGE, se IA tem sinal forte e RSI não contradiz
            if ai_direction == "BUY" and rsi < 60 and bb_pos < 0.65:
                return ("COMBINED", "BUY",
                        f"Sinal combinado BUY em RANGE, RSI={rsi:.0f}, BB={bb_pos:.2f}")
            if ai_direction == "SELL" and rsi > 40 and bb_pos > 0.35:
                return ("COMBINED", "SELL",
                        f"Sinal combinado SELL em RANGE, RSI={rsi:.0f}, BB={bb_pos:.2f}")

            # RANGE sem IA: usar MACD + EMA crossover como fallback técnico
            if ai_direction is None:
                if ema8 > ema21 and macd_hist > 0 and macd_hist > macd_hist_prev and rsi < 60:
                    return ("RANGE_BOUNCE", "BUY",
                            f"RANGE técnico: EMA8>EMA21, MACD crescendo, RSI={rsi:.0f}")
                if ema8 < ema21 and macd_hist < 0 and macd_hist < macd_hist_prev and rsi > 40:
                    return ("RANGE_BOUNCE", "SELL",
                            f"RANGE técnico: EMA8<EMA21, MACD caindo, RSI={rsi:.0f}")

        # ── HIGH_VOLATILITY — operar SÓ se tendência é clara ─────────
        if regime == "HIGH_VOLATILITY":
            if ema8 > ema21 > ema55 and ai_direction == "BUY":
                return ("HIGH_VOL_TREND", "BUY",
                        f"Alta vol mas tendência UP clara + sinal combinado BUY, RSI={rsi:.0f}")
            if ema8 < ema21 < ema55 and ai_direction == "SELL":
                return ("HIGH_VOL_TREND", "SELL",
                        f"Alta vol mas tendência DOWN clara + sinal combinado SELL, RSI={rsi:.0f}")

        # ── Fallback: sinal combinado com tendência de EMA simples ────────────────
        if ai_direction == "BUY" and ema8 > ema21 and rsi < 65:
            return ("COMBINED", "BUY",
                    f"Fallback: sinal combinado BUY + EMA8>EMA21, RSI={rsi:.0f}")
        if ai_direction == "SELL" and ema8 < ema21 and rsi > 35:
            return ("COMBINED", "SELL",
                    f"Fallback: sinal combinado SELL + EMA8<EMA21, RSI={rsi:.0f}")

        return ("NO_TRADE", None, f"Sem confluência suficiente (regime={regime}, combinado={ai_direction}, RSI={rsi:.0f})")

    # ── 3. Dimensionamento ─────────────────────────────────────────────────

    def _calculate_dynamic_lot(self, stop_loss_dist: float) -> float:
        """Calcula lote com base no perfil de risco. Sempre determinístico."""
        if self.ag_cfg.lotSizingMode == "fixed":
            return min(max(self.ag_cfg.fixedLot, self.ag_cfg.minLot), self.ag_cfg.maxLot)

        account_info = mt5.account_info()
        if not account_info:
            return self.ag_cfg.minLot

        balance = account_info.balance
        risk_cash = balance * (self.ag_cfg.riskPerTradePct / 100.0)

        broker_sym = self.settings.resolve_broker_symbol(self.ag_cfg.symbol)
        info = mt5.symbol_info(broker_sym)

        if not info or info.trade_tick_size == 0 or stop_loss_dist <= 0:
            return self.ag_cfg.minLot

        tick_val = info.trade_tick_value
        tick_size = info.trade_tick_size
        loss_in_ticks = stop_loss_dist / tick_size

        if loss_in_ticks <= 0:
            return self.ag_cfg.minLot

        lot_size = risk_cash / (loss_in_ticks * tick_val)
        lot_size = round(lot_size / info.volume_step) * info.volume_step
        return min(max(lot_size, self.ag_cfg.minLot, info.volume_min), self.ag_cfg.maxLot, info.volume_max)

    # ── 4. Motor Principal ─────────────────────────────────────────────────

    def generate_decision(self, ai_confidence: float = 0.5, ai_direction: Optional[str] = None,
                          *, closed_m5: Optional[pd.DataFrame] = None) -> AutomaticGoldDecision:
        """
        Avalia o mercado e emite decisão combinando IA + Análise Técnica.

        Agora recebe ai_direction (BUY/SELL/NEUTRAL) do sinal principal para
        usar como vetor de apoio, não como gatekeeper.
        """
        symbol = self.ag_cfg.symbol

        # 1. Checagens de infraestrutura
        if self._rollover_block():
            return AutomaticGoldDecision(allowed=False, blockReason="Bloqueio de horário de rollover")

        event_block = self._calendar_block(datetime.utcnow())
        if event_block:
            return AutomaticGoldDecision(allowed=False, blockReason=event_block)

        if self._check_spread_filter():
            return AutomaticGoldDecision(allowed=False, blockReason="Spread excedeu limites")

        if self._check_cooldown():
            return AutomaticGoldDecision(allowed=False, blockReason="Cooldown entre trades ativo")

        # 2. Confiança mínima da IA — RELAXADA (usa como peso, não como bloqueio total)
        #    Só bloqueia se confidence é realmente baixa (< threshold)
        if ai_confidence < self.ag_cfg.minConfidenceScore:
            # Mesmo com confiança baixa, se técnico for forte, permite
            # Só bloqueia totalmente se confiança < 50% do threshold
            hard_block = self.ag_cfg.minConfidenceScore * 0.5
            if ai_confidence < hard_block:
                return AutomaticGoldDecision(
                    allowed=False,
                    confidenceScore=ai_confidence,
                    blockReason=f"Força combinada muito baixa ({ai_confidence:.2f} < {hard_block:.2f})"
                )
            # Abaixo do threshold mas acima do hard_block: continua sem sinal IA
            logger.info("[AutoGold] Sinal combinado fraco (%.2f), avaliando regras locais", ai_confidence)
            ai_direction = None  # Invalida sinal IA, depende só do técnico

        # 3. Buscar dados: M5 para sinais, H1 para regime
        broker_sym = self.settings.resolve_broker_symbol(symbol)
        df_m5 = (closed_m5.tail(200) if closed_m5 is not None else
                 self.dc.fetch_ohlcv(symbol, "M5", bars=200, closed_only=True))
        df_h1 = self.dc.fetch_ohlcv(symbol, "H1", bars=100, closed_only=True)

        if df_m5.empty or len(df_m5) < 30:
            return AutomaticGoldDecision(allowed=False, blockReason="Dados M5 insuficientes")

        if len(df_h1) < 55:
            return AutomaticGoldDecision(allowed=False, blockReason="Histórico H1 insuficiente")
        def epoch(index):
            return int(index.value // 10**9) if isinstance(index, pd.Timestamp) else int(index)
        cut = epoch(df_m5.index[-1]) + 300
        if epoch(df_h1.index[-1]) + 3600 != cut // 3600 * 3600:
            return AutomaticGoldDecision(allowed=False, blockReason="H1 e M5 sem fechamento sincronizado")
        logger.info("[%s] AutoGold | Últimos fechamentos UTC | M5=%s | H1=%s", symbol,
                    datetime.utcfromtimestamp(cut), datetime.utcfromtimestamp(cut // 3600 * 3600))

        # 4. Regime e Indicadores
        regime = self._detect_market_regime(df_h1, df_m5)
        ind = self._compute_indicators(df_m5)

        logger.info(
            "[AutoGold] Regime=%s | Price=%.2f | EMA8=%.2f EMA21=%.2f EMA55=%.2f | RSI=%.1f | MACD_H=%.2f | BB=%.2f | combinado=%s(%.2f)",
            regime, ind["price"], ind["ema8"], ind["ema21"], ind["ema55"],
            ind["rsi"], ind["macd_hist"], ind["bb_position"],
            ai_direction or "NONE", ai_confidence
        )

        # 5. Estratégia e direção
        strategy, direction, reason = self._select_strategy(regime, ind, ai_direction)

        if strategy == "NO_TRADE" or not direction:
            return AutomaticGoldDecision(
                allowed=False, marketRegime=regime,
                confidenceScore=ai_confidence,
                blockReason=reason
            )

        # 6. SL/TP via ATR
        atr = ind["atr"]
        if atr <= 0 or pd.isna(atr):
            return AutomaticGoldDecision(allowed=False, blockReason="ATR inválido")

        tick = mt5.symbol_info_tick(broker_sym)
        if not tick:
            return AutomaticGoldDecision(allowed=False, blockReason="Falha ao ler tick MT5")

        price = tick.ask if direction == "BUY" else tick.bid
        sl_dist = atr * self.ag_cfg.atrStopMultiplier
        tp_dist = atr * self.ag_cfg.atrTakeMultiplier

        # Ajuste para HIGH_VOLATILITY: SL 20% mais largo, TP igual
        if regime == "HIGH_VOLATILITY":
            sl_dist *= 1.2

        # Ajuste para RANGE: SL/TP mais curtos (mean reversion)
        if strategy == "RANGE_BOUNCE":
            sl_dist *= 0.8
            tp_dist *= 0.7

        sl = price - sl_dist if direction == "BUY" else price + sl_dist
        tp = price + tp_dist if direction == "BUY" else price - tp_dist

        # 7. Lote dinâmico
        lot = self._calculate_dynamic_lot(sl_dist)

        # 8. Confidence boost: estratégias com mais confluência ganham bônus
        effective_confidence = ai_confidence
        if strategy == "TREND_FOLLOW":
            effective_confidence = min(ai_confidence + 0.15, 1.0)
        elif strategy == "TREND_PULLBACK":
            effective_confidence = min(ai_confidence + 0.10, 1.0)

        info = mt5.symbol_info(broker_sym)
        digits = info.digits if info else 2
        sl = round(sl, digits)
        tp = round(tp, digits)

        logger.info(
            "[AutoGold] DECISÃO: %s %s | Estratégia=%s | SL=%.2f TP=%.2f | Lote=%.2f | Motivo: %s",
            direction, symbol, strategy, sl, tp, lot, reason
        )

        return AutomaticGoldDecision(
            allowed=True,
            symbol=symbol,
            selectedTimeframe="M5",
            selectedStrategy=strategy,
            marketRegime=regime,
            confidenceScore=effective_confidence,
            recommendedLot=lot,
            direction=direction,
            entryReason=reason,
            stopLoss=sl,
            takeProfit=tp
        )
