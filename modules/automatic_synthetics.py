"""
Oracle Pro — Automatic Synthetics Module
Motor de trading para índices sintéticos da Deriv (Boom/Crash + Volatility).

Duas estratégias independentes:
  1. BoomCrashEngine  — Spike surfing (Boom = só BUY, Crash = só SELL)
  2. VolatilityEngine  — Mean-reversion + momentum híbrido (bidirecional)

Funciona como sidecar igual ao AutomaticGoldEngine — quando ativado,
assume os símbolos sintéticos sem interferir no fluxo principal.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import MetaTrader5 as mt5
import numpy as np
import pandas as pd

from config.config import Settings
from modules.data_collector import DataCollector
from modules.risk_manager import RiskManager

logger = logging.getLogger("oracle_pro.automatic_synthetics")


# ═════════════════════════════ Decisão ═══════════════════════════════════════

@dataclass
class SyntheticDecision:
    """Objeto de decisão rastreável para sintéticos."""
    allowed: bool
    symbol: str = ""
    category: str = ""          # "boom_crash" | "volatility"
    selectedStrategy: str = "NO_TRADE"
    marketRegime: str = "UNKNOWN"
    confidenceScore: float = 0.0
    recommendedLot: float = 0.0
    direction: Optional[str] = None
    blockReason: Optional[str] = None
    entryReason: Optional[str] = None
    stopLoss: Optional[float] = None
    takeProfit: Optional[float] = None


# ═════════════════════════════ Helpers ════════════════════════════════════════

def _classify_synthetic(symbol: str) -> str:
    """Classifica se o símbolo é boom, crash ou volatility."""
    s = symbol.lower()
    if "boom" in s:
        return "boom"
    if "crash" in s:
        return "crash"
    if "volatility" in s or "vol" in s:
        return "volatility"
    return "unknown"


def _compute_base_indicators(df: pd.DataFrame, ema_spans: list, rsi_period: int = 7) -> dict:
    """Calcula indicadores compartilhados por ambas estratégias."""
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["tick_volume"] if "tick_volume" in df.columns else df.get("volume", pd.Series(dtype=float))

    # EMAs
    emas = {}
    for span in ema_spans:
        emas[f"ema{span}"] = close.ewm(span=span, adjust=False).mean()

    # RSI
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0).rolling(rsi_period).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(rsi_period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    # ATR (14)
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()

    # MACD (8, 21, 5)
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

    # Volume médio (para tick_volume surge)
    vol_avg = volume.rolling(20).mean() if len(volume) > 0 else pd.Series([1.0])

    result = {
        "price": close.iloc[-1],
        "rsi": rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50.0,
        "atr": atr.iloc[-1] if not pd.isna(atr.iloc[-1]) else 0.0,
        "macd_hist": macd_hist.iloc[-1] if not pd.isna(macd_hist.iloc[-1]) else 0.0,
        "macd_hist_prev": macd_hist.iloc[-2] if len(macd_hist) > 1 and not pd.isna(macd_hist.iloc[-2]) else 0.0,
        "bb_position": bb_position.iloc[-1] if not pd.isna(bb_position.iloc[-1]) else 0.5,
        "bb_upper": bb_upper.iloc[-1] if not pd.isna(bb_upper.iloc[-1]) else close.iloc[-1],
        "bb_lower": bb_lower.iloc[-1] if not pd.isna(bb_lower.iloc[-1]) else close.iloc[-1],
        "volume_current": volume.iloc[-1] if len(volume) > 0 else 0,
        "volume_avg": vol_avg.iloc[-1] if len(vol_avg) > 0 and not pd.isna(vol_avg.iloc[-1]) else 1.0,
    }

    # Adicionar EMAs ao resultado
    for span in ema_spans:
        key = f"ema{span}"
        series = emas[key]
        result[key] = series.iloc[-1] if not pd.isna(series.iloc[-1]) else close.iloc[-1]
        result[f"{key}_prev"] = series.iloc[-2] if len(series) > 1 and not pd.isna(series.iloc[-2]) else result[key]

    return result


# ═══════════════════════════ Boom & Crash Strategy ═══════════════════════════

class BoomCrashEngine:
    """
    Estratégia DRIFT RIDING para Boom & Crash Indices.

    Conceito-chave:
    - Boom indices: preço faz DRIFT NATURAL PARA BAIXO, com spikes UP esporádicos
    - Crash indices: preço faz DRIFT NATURAL PARA CIMA, com spikes DOWN esporádicos

    Estratégia:
    → Boom = SELL (surfar o drift de descida entre os spikes)
    → Crash = BUY (surfar o drift de subida entre os spikes)

    Fluxo:
    1. Detectar se houve spike recente (vela com corpo > 3x ATR)
    2. Esperar 2-3 velas pós-spike para drift normalizar
    3. Confirmar drift com EMA alignment + RSI em zona neutra
    4. Entrar na direção do drift (SELL Boom / BUY Crash)
    5. Alvo: 5-10 velas de lucro incremental, com trailing stop
    6. SL acima/abaixo do spike anterior (proteção contra spike)
    """

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics
        self.strat = self.cfg.boom_crash_strategy

    def _detect_recent_spike(self, df: pd.DataFrame, atr: float, stype: str) -> Tuple[bool, int]:
        """
        Detecta se houve spike recente e quantas velas atrás.
        Retorna (spike_detected, candles_since_spike).
        """
        lookback = 30  # Olhar últimas 30 velas
        if len(df) < lookback:
            return (False, 999)

        recent = df.iloc[-lookback:]
        threshold = atr * self.strat.spike_candle_atr_mult

        candles_since = 999
        for i in range(len(recent) - 1, -1, -1):
            candle = recent.iloc[i]
            body = abs(candle["close"] - candle["open"])
            if body > threshold:
                # Verificar se é spike na direção esperada
                if stype == "boom" and candle["close"] > candle["open"]:  # Spike UP
                    candles_since = len(recent) - 1 - i
                    return (True, candles_since)
                elif stype == "crash" and candle["close"] < candle["open"]:  # Spike DOWN
                    candles_since = len(recent) - 1 - i
                    return (True, candles_since)

        return (False, 999)

    def evaluate(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        """
        Avalia um símbolo Boom ou Crash para drift riding.
        Retorna: (strategy_name, direction, reason, confidence)
        """
        stype = _classify_synthetic(symbol)
        if stype not in ("boom", "crash"):
            return ("NO_TRADE", None, f"Símbolo {symbol} não é Boom/Crash", 0.0)

        if len(df) < 60:
            return ("NO_TRADE", None, "Dados insuficientes para Boom/Crash", 0.0)

        ind = _compute_base_indicators(df, self.strat.ema_spans, self.strat.rsi_period)

        ema_fast = ind[f"ema{self.strat.ema_spans[0]}"]
        ema_mid = ind[f"ema{self.strat.ema_spans[1]}"]
        ema_slow = ind[f"ema{self.strat.ema_spans[2]}"]
        rsi = ind["rsi"]
        macd_hist = ind["macd_hist"]
        macd_prev = ind["macd_hist_prev"]
        bb_pos = ind["bb_position"]
        atr = ind["atr"]

        if atr <= 0 or pd.isna(atr):
            return ("NO_TRADE", None, "ATR inválido", 0.0)

        # 1. Detectar spike recente
        spike_found, candles_since = self._detect_recent_spike(df, atr, stype)

        confidence = 0.0
        reasons = []

        if stype == "boom":
            # Boom → SELL (drift desce naturalmente)
            direction = "SELL"

            # ── Condição 1: Drift ativo (EMAs descendentes) ──
            if ema_fast < ema_mid < ema_slow:
                confidence += 0.25
                reasons.append("EMAs↓alinhadas")
            elif ema_fast < ema_mid:
                confidence += 0.15
                reasons.append("EMA5<EMA13")

            # ── Condição 2: RSI em zona segura para SELL ──
            if self.strat.rsi_boom_min < rsi < self.strat.rsi_boom_max:
                confidence += 0.20
                reasons.append(f"RSI={rsi:.0f}ok")
            elif rsi > 55:
                # RSI alto demais = spike pode estar vindo
                confidence -= 0.10
                reasons.append(f"RSI={rsi:.0f}alto")

            # ── Condição 3: Pós-spike (melhor momento para entrar) ──
            if spike_found and self.strat.post_spike_wait_candles <= candles_since <= 15:
                confidence += 0.25
                reasons.append(f"pós-spike({candles_since}v)")
            elif not spike_found:
                # Sem spike recente — drift longo, ok mas menos confiante
                confidence += 0.10
                reasons.append("drift-longo")

            # ── Condição 4: MACD confirmando queda ──
            if macd_hist < 0 and macd_hist < macd_prev:
                confidence += 0.15
                reasons.append("MACD↓")
            elif macd_hist < 0:
                confidence += 0.05

            # ── Condição 5: Preço na metade inferior de BB (drift ativo) ──
            if bb_pos < 0.40:
                confidence += 0.10
                reasons.append(f"BB={bb_pos:.2f}")

            # ── Red flag: RSI muito baixo = possível spike UP iminente ──
            if rsi < 20:
                confidence -= 0.15
                reasons.append("RSI<20⚠️spike")

        elif stype == "crash":
            # Crash → BUY (drift sobe naturalmente)
            direction = "BUY"

            # ── Condição 1: Drift ativo (EMAs ascendentes) ──
            if ema_fast > ema_mid > ema_slow:
                confidence += 0.25
                reasons.append("EMAs↑alinhadas")
            elif ema_fast > ema_mid:
                confidence += 0.15
                reasons.append("EMA5>EMA13")

            # ── Condição 2: RSI em zona segura para BUY ──
            if self.strat.rsi_crash_min < rsi < self.strat.rsi_crash_max:
                confidence += 0.20
                reasons.append(f"RSI={rsi:.0f}ok")
            elif rsi < 45:
                confidence -= 0.10
                reasons.append(f"RSI={rsi:.0f}baixo")

            # ── Condição 3: Pós-spike (melhor momento para entrar) ──
            if spike_found and self.strat.post_spike_wait_candles <= candles_since <= 15:
                confidence += 0.25
                reasons.append(f"pós-spike({candles_since}v)")
            elif not spike_found:
                confidence += 0.10
                reasons.append("drift-longo")

            # ── Condição 4: MACD confirmando subida ──
            if macd_hist > 0 and macd_hist > macd_prev:
                confidence += 0.15
                reasons.append("MACD↑")
            elif macd_hist > 0:
                confidence += 0.05

            # ── Condição 5: Preço na metade superior de BB (drift ativo) ──
            if bb_pos > 0.60:
                confidence += 0.10
                reasons.append(f"BB={bb_pos:.2f}")

            # ── Red flag: RSI muito alto = possível spike DOWN iminente ──
            if rsi > 80:
                confidence -= 0.15
                reasons.append("RSI>80⚠️spike")

        else:
            return ("NO_TRADE", None, f"Tipo desconhecido: {stype}", 0.0)

        reason_str = ", ".join(reasons) if reasons else "sem sinais"
        full_reason = f"DRIFT_RIDE({stype.upper()}→{direction}): {reason_str}"

        if confidence >= 0.35:
            return ("DRIFT_RIDE", direction, full_reason, confidence)

        return ("NO_TRADE", None,
                f"Conf insuficiente {stype}({direction}): {confidence:.2f} — {reason_str}", confidence)

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        df: pd.DataFrame = None) -> Tuple[float, float]:
        """
        SL/TP para drift riding.
        SL: mais largo (proteger do spike contrário) = 2x ATR
        TP: conservador (capturar drift de 5-10 velas) = 1.5x ATR
        """
        sl_dist = atr * self.strat.atr_sl_multiplier
        tp_dist = atr * self.strat.atr_tp_multiplier

        if direction == "SELL":
            sl = price + sl_dist   # SL acima (protege de spike UP)
            tp = price - tp_dist   # TP abaixo (drift desce)
        else:  # BUY
            sl = price - sl_dist   # SL abaixo (protege de spike DOWN)
            tp = price + tp_dist   # TP acima (drift sobe)

        return (sl, tp)


# ═══════════════════════════ Volatility Index Strategy ══════════════════════

class VolatilityEngine:
    """
    Estratégia para Volatility Indices (Vol 10, 25, 50, 75, 100).

    Combina mean-reversion e momentum com pesos configuráveis.
    - Mean-reversion: RSI extremos + Bollinger Bands
    - Momentum: EMA crossover + MACD
    Bidirecional (BUY e SELL permitidos).
    Sem gaps de notícias → permite trailing mais agressivo.
    """

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics
        self.strat = self.cfg.volatility_strategy

    def evaluate(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        """
        Avalia um símbolo Volatility.
        Retorna: (strategy_name, direction, reason, confidence)
        """
        if len(df) < 60:
            return ("NO_TRADE", None, "Dados insuficientes para Volatility", 0.0)

        ind = _compute_base_indicators(df, self.strat.ema_spans, self.strat.rsi_period)

        ema_fast = ind[f"ema{self.strat.ema_spans[0]}"]
        ema_mid = ind[f"ema{self.strat.ema_spans[1]}"]
        ema_slow = ind[f"ema{self.strat.ema_spans[2]}"]
        rsi = ind["rsi"]
        macd_hist = ind["macd_hist"]
        macd_prev = ind["macd_hist_prev"]
        bb_pos = ind["bb_position"]
        price = ind["price"]

        mr_weight = self.strat.mean_reversion_weight
        mom_weight = self.strat.momentum_weight

        # ── Score Mean-Reversion ────────────────────────────────────────
        mr_buy_score = 0.0
        mr_sell_score = 0.0

        # RSI extremos
        if rsi < self.strat.rsi_oversold:
            mr_buy_score += 0.50
        elif rsi < 35:
            mr_buy_score += 0.25

        if rsi > self.strat.rsi_overbought:
            mr_sell_score += 0.50
        elif rsi > 65:
            mr_sell_score += 0.25

        # Bollinger Bands
        if bb_pos < 0.10:
            mr_buy_score += 0.50
        elif bb_pos < 0.25:
            mr_buy_score += 0.25

        if bb_pos > 0.90:
            mr_sell_score += 0.50
        elif bb_pos > 0.75:
            mr_sell_score += 0.25

        # ── Score Momentum ──────────────────────────────────────────────
        mom_buy_score = 0.0
        mom_sell_score = 0.0

        # EMA alignment
        if ema_fast > ema_mid > ema_slow:
            mom_buy_score += 0.40
        elif ema_fast > ema_mid:
            mom_buy_score += 0.20

        if ema_fast < ema_mid < ema_slow:
            mom_sell_score += 0.40
        elif ema_fast < ema_mid:
            mom_sell_score += 0.20

        # MACD confirmação
        if macd_hist > 0 and macd_hist > macd_prev:
            mom_buy_score += 0.35
        elif macd_hist > 0:
            mom_buy_score += 0.15

        if macd_hist < 0 and macd_hist < macd_prev:
            mom_sell_score += 0.35
        elif macd_hist < 0:
            mom_sell_score += 0.15

        # EMA crossover recente
        ema_fast_prev = ind[f"ema{self.strat.ema_spans[0]}_prev"]
        ema_mid_prev = ind[f"ema{self.strat.ema_spans[1]}_prev"]
        if ema_fast > ema_mid and ema_fast_prev <= ema_mid_prev:
            mom_buy_score += 0.25  # crossover bullish
        if ema_fast < ema_mid and ema_fast_prev >= ema_mid_prev:
            mom_sell_score += 0.25  # crossover bearish

        # ── Score Combinado ─────────────────────────────────────────────
        buy_score = (mr_buy_score * mr_weight) + (mom_buy_score * mom_weight)
        sell_score = (mr_sell_score * mr_weight) + (mom_sell_score * mom_weight)

        # Detectar regime para log
        if ema_fast > ema_mid > ema_slow:
            regime = "TREND_UP"
        elif ema_fast < ema_mid < ema_slow:
            regime = "TREND_DOWN"
        else:
            regime = "RANGE"

        # Determinar estratégia dominante
        if buy_score >= 0.35 and buy_score > sell_score + 0.05:
            if mr_buy_score > mom_buy_score:
                strategy = "VOL_MEAN_REVERT"
            else:
                strategy = "VOL_MOMENTUM"
            reason = (
                f"VOL {strategy}: MR={mr_buy_score:.2f}×{mr_weight}, "
                f"MOM={mom_buy_score:.2f}×{mom_weight}, RSI={rsi:.0f}, BB={bb_pos:.2f}"
            )
            return (strategy, "BUY", reason, buy_score)

        if sell_score >= 0.35 and sell_score > buy_score + 0.05:
            if mr_sell_score > mom_sell_score:
                strategy = "VOL_MEAN_REVERT"
            else:
                strategy = "VOL_MOMENTUM"
            reason = (
                f"VOL {strategy}: MR={mr_sell_score:.2f}×{mr_weight}, "
                f"MOM={mom_sell_score:.2f}×{mom_weight}, RSI={rsi:.0f}, BB={bb_pos:.2f}"
            )
            return (strategy, "SELL", reason, sell_score)

        return ("NO_TRADE", None,
                f"Vol sem confluência: BUY={buy_score:.2f} SELL={sell_score:.2f} RSI={rsi:.0f}", 0.0)

    def calculate_sl_tp(self, direction: str, price: float, atr: float) -> Tuple[float, float]:
        """SL/TP para Volatility com trailing agressivo disponível."""
        sl_dist = atr * self.strat.atr_sl_multiplier
        tp_dist = atr * self.strat.atr_tp_multiplier

        if direction == "BUY":
            return (price - sl_dist, price + tp_dist)
        else:
            return (price + sl_dist, price - tp_dist)


# ═══════════════════════════ Motor Principal ════════════════════════════════

class AutomaticSyntheticsEngine:
    """
    Motor dedicado para operação de sintéticos (Deriv).
    Combina BoomCrashEngine e VolatilityEngine.
    Funciona como sidecar — chamado pelo main.py quando ativado.
    """

    def __init__(self, settings: Settings, data_collector: DataCollector,
                 risk_manager: RiskManager) -> None:
        self.settings = settings
        self.synth_cfg = settings.automatic_synthetics
        self.dc = data_collector
        self.risk = risk_manager

        self.boom_crash = BoomCrashEngine(settings)
        self.volatility = VolatilityEngine(settings)

        self._last_trade_time: Dict[str, datetime] = {}

    # ── Filtros ──────────────────────────────────────────────────────────────

    def _check_cooldown(self, symbol: str) -> bool:
        """Verifica cooldown por símbolo."""
        last = self._last_trade_time.get(symbol)
        if last is None:
            return False
        elapsed = (datetime.utcnow() - last).total_seconds()
        cooldown = self.synth_cfg.cooldownMinutesBetweenTrades * 60
        if elapsed < cooldown:
            logger.debug("[Synthetics] %s cooldown: %.0fs restantes", symbol, cooldown - elapsed)
            return True
        return False

    def _check_spread(self, symbol: str) -> bool:
        """Verifica spread do símbolo usando spread relativo (% do preço)."""
        info = mt5.symbol_info(symbol)
        if not info:
            return True
        tick = mt5.symbol_info_tick(symbol)
        if not tick or tick.ask <= 0:
            return True
        # Spread relativo: spread em pontos * point / preço * 100 = percentual
        spread_value = info.spread * info.point
        spread_pct = (spread_value / tick.ask) * 100
        # Limites por tipo de instrumento sintético:
        # Boom/Crash: até 0.5% é normal (spikes geram spreads maiores)
        # Volatility: até 0.3% é aceitável
        max_spread_pct = 0.5 if ("Boom" in symbol or "Crash" in symbol) else 0.3
        if spread_pct > max_spread_pct:
            logger.warning("[Synthetics] %s spread alto: %.3f%% > %.1f%% (raw=%d pts)",
                           symbol, spread_pct, max_spread_pct, info.spread)
            return True
        return False

    def _calculate_lot(self, symbol: str, sl_dist: float) -> float:
        """
        Calcula lote seguro para sintéticos com múltiplas camadas de proteção.

        Limites de segurança hard-coded por tipo de instrumento (Deriv):
        - Boom/Crash: máx 1.0 lote para contas até $10K, escala com saldo
        - Volatility: máx 0.50 lote para contas até $10K, escala com saldo

        Regra principal: risco máximo por trade = 1% do saldo (nunca mais).
        """
        info = mt5.symbol_info(symbol)
        if not info:
            return 0.20

        sym_min = info.volume_min
        sym_max = info.volume_max
        sym_step = info.volume_step

        account_info = mt5.account_info()
        if not account_info:
            return sym_min

        balance = account_info.balance
        if balance <= 0:
            return sym_min

        # --- Camada 1: Limites HARD por tipo de instrumento ---
        # Escala linear: por cada $10K de saldo, permite X lotes
        category = _classify_synthetic(symbol)
        if category in ("boom", "crash"):
            # Boom/Crash: 1.0 lote por $10K de saldo
            hard_max = max(0.20, (balance / 10000.0) * 1.0)
        elif category == "volatility":
            # Volatility: 0.50 lote por $10K de saldo
            hard_max = max(0.10, (balance / 10000.0) * 0.50)
        else:
            hard_max = max(0.10, (balance / 10000.0) * 0.30)

        # --- Camada 2: Cálculo baseado em risco ---
        # Risco por trade: usa config mas NUNCA mais de 1% do saldo
        risk_pct = min(self.synth_cfg.riskPerTradePct, 1.0)
        risk_cash = balance * (risk_pct / 100.0)

        lot_size = sym_min  # fallback seguro

        if info.trade_tick_size > 0 and sl_dist > 0 and info.trade_tick_value > 0:
            tick_size = info.trade_tick_size
            tick_val = info.trade_tick_value
            loss_in_ticks = sl_dist / tick_size

            if loss_in_ticks > 0:
                lot_size = risk_cash / (loss_in_ticks * tick_val)

        # --- Camada 3: Verificação por margem ---
        # Não usar mais de 5% do saldo em margem para uma posição
        if info.margin_initial and info.margin_initial > 0:
            max_margin = balance * 0.05  # 5% do saldo para margem
            margin_lot = max_margin / info.margin_initial
            lot_size = min(lot_size, margin_lot)

        # --- Camada 4: Aplicar todos os limites ---
        # SEGURANÇA: se volume mínimo do broker > hard_max, NÃO operar (risco excessivo)
        if sym_min > hard_max:
            logger.warning("[Synthetics] %s BLOQUEADO: sym_min (%.2f) > hard_max (%.2f) — risco excessivo para o saldo ($%.2f)",
                           symbol, sym_min, hard_max, balance)
            return 0.0

        # Primeiro aplica limites, depois floor para volume_step (garante alinhamento)
        lot_size = min(lot_size, hard_max, sym_max)
        lot_size = max(lot_size, sym_min)
        # Floor para volume_step (CRÍTICO: broker rejeita se não for múltiplo exato)
        lot_size = math.floor(lot_size / sym_step) * sym_step
        # Fix floating point (ex: 0.7700000000000001 → 0.77)
        decimals = max(0, len(str(sym_step).rstrip('0').split('.')[-1])) if '.' in str(sym_step) else 0
        lot_size = round(lot_size, max(decimals, 2))
        # Se floor empurrou abaixo do mínimo, usa mínimo
        if lot_size < sym_min:
            lot_size = sym_min

        logger.info("[Synthetics] %s lote calculado: %.2f (hard_max=%.2f, sym_min=%.2f, sym_step=%.4f, sym_max=%.2f, risk=$%.2f, balance=$%.2f)",
                    symbol, lot_size, hard_max, sym_min, sym_step, sym_max, risk_cash, balance)

        return lot_size

    # ── Decisão Principal ────────────────────────────────────────────────────

    def generate_decision(self, symbol: str,
                          ai_confidence: float = 0.5,
                          ai_direction: Optional[str] = None) -> SyntheticDecision:
        """
        Avalia um símbolo sintético e retorna decisão de trade.
        Chamado por main.py para cada símbolo ativo nos sintéticos.
        """
        category = _classify_synthetic(symbol)

        # Filtros de infraestrutura
        if self._check_cooldown(symbol):
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="Cooldown ativo")

        if self._check_spread(symbol):
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="Spread excedeu limites")

        # Confiança mínima (usa como peso, não bloqueio total)
        if ai_confidence < self.synth_cfg.minConfidenceScore * 0.5:
            return SyntheticDecision(
                allowed=False, symbol=symbol, category=category,
                confidenceScore=ai_confidence,
                blockReason=f"Confidence muito baixa ({ai_confidence:.2f})"
            )

        # Buscar dados — Boom/Crash usa M1 (capturar spikes), Volatility usa M5
        if category in ("boom", "crash"):
            tf = "M1"
            bars = 500  # ~8h de dados em M1
        else:
            tf = self.synth_cfg.timeframe  # M5 padrão
            bars = 200

        df = self.dc.fetch_ohlcv(symbol, tf, bars=bars)
        if df.empty or len(df) < 60:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason=f"Dados insuficientes ({len(df)} barras)")

        # Selecionar estratégia baseada no tipo de símbolo
        if category in ("boom", "crash"):
            strategy, direction, reason, confidence = self.boom_crash.evaluate(symbol, df)
        elif category == "volatility":
            strategy, direction, reason, confidence = self.volatility.evaluate(symbol, df)
        else:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason=f"Tipo desconhecido: {category}")

        # Boost de confiança se IA concorda
        if ai_direction and direction and ai_direction == direction:
            confidence = min(confidence + 0.15, 1.0)

        logger.info(
            "[Synthetics] %s | Cat=%s | Strat=%s | Dir=%s | Conf=%.2f | %s",
            symbol, category, strategy, direction, confidence, reason
        )

        if strategy == "NO_TRADE" or not direction:
            return SyntheticDecision(
                allowed=False, symbol=symbol, category=category,
                selectedStrategy=strategy, confidenceScore=confidence,
                blockReason=reason
            )

        # Calcular SL/TP
        ind = _compute_base_indicators(
            df,
            self.boom_crash.strat.ema_spans if category in ("boom", "crash")
            else self.volatility.strat.ema_spans,
        )
        atr = ind["atr"]
        if atr <= 0 or pd.isna(atr):
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="ATR inválido")

        tick = mt5.symbol_info_tick(symbol)
        if not tick:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="Falha ao ler tick MT5")

        price = tick.ask if direction == "BUY" else tick.bid

        if category in ("boom", "crash"):
            sl, tp = self.boom_crash.calculate_sl_tp(direction, price, atr)
        else:
            sl, tp = self.volatility.calculate_sl_tp(direction, price, atr)

        sl_dist = abs(price - sl)

        # Lote dinâmico
        lot = self._calculate_lot(symbol, sl_dist)
        if lot <= 0:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="Lote zero — volume mínimo excede limite de risco")

        # Arredondar SL/TP
        info = mt5.symbol_info(symbol)
        digits = info.digits if info else 2
        sl = round(sl, digits)
        tp = round(tp, digits)

        # Registrar trade time
        self._last_trade_time[symbol] = datetime.utcnow()

        # Regime para log
        ema_spans = (self.boom_crash.strat.ema_spans if category in ("boom", "crash")
                     else self.volatility.strat.ema_spans)
        ema_fast = ind[f"ema{ema_spans[0]}"]
        ema_mid = ind[f"ema{ema_spans[1]}"]
        ema_slow = ind[f"ema{ema_spans[2]}"]
        if ema_fast > ema_mid > ema_slow:
            regime = "TREND_UP"
        elif ema_fast < ema_mid < ema_slow:
            regime = "TREND_DOWN"
        else:
            regime = "RANGE"

        logger.info(
            "[Synthetics] DECISÃO: %s %s | Strat=%s | SL=%.5f TP=%.5f | Lote=%.2f | %s",
            direction, symbol, strategy, sl, tp, lot, reason
        )

        return SyntheticDecision(
            allowed=True,
            symbol=symbol,
            category=category,
            selectedStrategy=strategy,
            marketRegime=regime,
            confidenceScore=confidence,
            recommendedLot=lot,
            direction=direction,
            entryReason=reason,
            stopLoss=sl,
            takeProfit=tp,
        )

    def get_active_symbols(self) -> List[str]:
        """Retorna símbolos ativos dos sintéticos."""
        return list(self.synth_cfg.active_symbols)

    def is_synthetic_symbol(self, symbol: str) -> bool:
        """Verifica se um símbolo é sintético."""
        return _classify_synthetic(symbol) in ("boom", "crash", "volatility")
