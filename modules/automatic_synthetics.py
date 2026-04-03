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


def _compute_stochastic(df: pd.DataFrame, k_period: int = 5,
                        d_period: int = 3) -> Tuple[float, float]:
    """
    Stochastic Oscillator (K, D) — módulo-level para reuso em múltiplos engines.
    %K = (Close - Low_N) / (High_N - Low_N) × 100 (smoothed)
    %D = SMA(K, d_period)
    """
    if len(df) < k_period + d_period:
        return (50.0, 50.0)

    close = df["close"]
    high = df["high"]
    low = df["low"]

    lowest = low.rolling(k_period).min()
    highest = high.rolling(k_period).max()
    range_hl = highest - lowest
    k_raw = ((close - lowest) / range_hl.replace(0, np.nan)) * 100
    # Smooth K (slow stochastic)
    k_smooth = k_raw.rolling(d_period).mean()
    d_line = k_smooth.rolling(d_period).mean()

    k_val = k_smooth.iloc[-1] if not pd.isna(k_smooth.iloc[-1]) else 50.0
    d_val = d_line.iloc[-1] if not pd.isna(d_line.iloc[-1]) else 50.0
    return (k_val, d_val)


# ═══════════════════════════ Boom & Crash Strategy ═══════════════════════════

class _AntiSpikeEngine:
    """
    Anti-Spike Trend Continuation Strategy para Boom & Crash.

    Conceito:
    - Boom: spike UP esporádico → tendência segura = SELL (drift desce)
    - Crash: spike DOWN esporádico → tendência segura = BUY (drift sobe)

    Regras de entrada (ALL must pass):
    1. TREND: EMA50 vs EMA200 confirma direção
    2. PRICE: Preço está do lado correto da EMA50
    3. RSI 14: Zona segura TYPE-SPECIFIC (Boom 15-55 / Crash 45-85)
    4. SPIKE DISTANCE: Mínimo 15-25 velas desde último spike (por índice)
    5. ANTI-SPIKE FILTER: RSI extremo, >10 velas CONTRA-drift, preço >15 ATR da EMA

    Saída:
    - TP: ATR × 2 ou 5 velas de profit
    - SL: ATR × 1.5
    - Breakeven após 2 velas em lucro
    - Max 10 velas forçar saída
    """

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics
        self.strat = self.cfg.boom_crash_strategy

    def _get_index_number(self, symbol: str) -> int:
        """Extrai o número do índice (300, 500, 1000)."""
        for n in (300, 500, 1000):
            if str(n) in symbol:
                return n
        return 1000  # fallback

    def _get_min_candles_after_spike(self, symbol: str) -> int:
        """Retorna min candles pós-spike por tipo de índice."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.min_candles_after_spike_300
        elif idx == 500:
            return self.strat.min_candles_after_spike_500
        return self.strat.min_candles_after_spike_1000

    def _get_risk_pct(self, symbol: str) -> float:
        """Retorna risk % por tipo de índice."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.risk_pct_300
        elif idx == 500:
            return self.strat.risk_pct_500
        return self.strat.risk_pct_1000

    def _detect_last_spike(self, df: pd.DataFrame, atr: float, stype: str) -> int:
        """
        Conta velas desde o último spike.
        Spike = vela com corpo > 3× ATR na direção do spike do índice.
        Retorna candles_since_spike (999 se nenhum encontrado).
        """
        lookback = min(50, len(df))
        threshold = atr * self.strat.spike_candle_atr_mult

        for i in range(len(df) - 1, max(len(df) - lookback - 1, -1), -1):
            candle = df.iloc[i]
            body = abs(candle["close"] - candle["open"])
            if body > threshold:
                if stype == "boom" and candle["close"] > candle["open"]:  # Spike UP
                    return len(df) - 1 - i
                elif stype == "crash" and candle["close"] < candle["open"]:  # Spike DOWN
                    return len(df) - 1 - i

        return 999

    def _count_consecutive_candles(self, df: pd.DataFrame) -> Tuple[int, str]:
        """
        Conta velas consecutivas na mesma direção (últimas).
        Retorna (count, direction: 'up' | 'down').
        """
        count = 0
        last_dir = None
        for i in range(len(df) - 1, max(len(df) - 20, -1), -1):
            c = df.iloc[i]
            d = "up" if c["close"] > c["open"] else "down"
            if last_dir is None:
                last_dir = d
                count = 1
            elif d == last_dir:
                count += 1
            else:
                break
        return (count, last_dir or "up")

    def evaluate(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        """
        Avalia usando Anti-Spike Trend Continuation.

        RSI zones são TYPE-SPECIFIC porque:
        - Boom drifta DOWN → RSI naturalmente BAIXO → zona segura SELL = 15-55
        - Crash drifta UP → RSI naturalmente ALTO → zona segura BUY = 45-85

        EMA distance: Boom/Crash driftam LONGE da EMA200 → limite 15 ATR (não 2.5).
        """
        stype = _classify_synthetic(symbol)
        if stype not in ("boom", "crash"):
            return ("NO_TRADE", None, f"Não é Boom/Crash: {symbol}", 0.0)

        if len(df) < 210:
            return ("NO_TRADE", None, f"Dados insuficientes ({len(df)}<210 barras)", 0.0)

        close = df["close"]

        # ── Indicadores ──
        ema50 = close.ewm(span=self.strat.ema_fast, adjust=False).mean()
        ema200 = close.ewm(span=self.strat.ema_slow, adjust=False).mean()

        # RSI 14
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(self.strat.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(self.strat.rsi_period).mean()
        rs = gain / loss.replace(0, np.nan)
        rsi_series = 100 - (100 / (1 + rs))
        rsi = rsi_series.iloc[-1] if not pd.isna(rsi_series.iloc[-1]) else 50.0

        # ATR 14
        high = df["high"]
        low = df["low"]
        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs()
        ], axis=1).max(axis=1)
        atr = tr.rolling(self.strat.atr_period).mean().iloc[-1]
        if atr <= 0 or pd.isna(atr):
            return ("NO_TRADE", None, "ATR inválido", 0.0)

        price = close.iloc[-1]
        ema50_val = ema50.iloc[-1]
        ema200_val = ema200.iloc[-1]

        # ── RSI zones type-specific ──
        # Boom drifta DOWN → RSI naturalmente baixo durante drift seguro
        # Crash drifta UP → RSI naturalmente alto durante drift seguro
        if stype == "boom":
            rsi_safe_min, rsi_safe_max = 15.0, 55.0     # SELL zone: RSI baixo = normal
            rsi_danger_low, rsi_danger_high = 8.0, 70.0  # <8 = extremo, >70 = pós-spike UP
        else:  # crash
            rsi_safe_min, rsi_safe_max = 45.0, 85.0      # BUY zone: RSI alto = normal
            rsi_danger_low, rsi_danger_high = 30.0, 92.0  # <30 = pós-spike DOWN, >92 = extremo

        # ── Spike distance ──
        candles_since_spike = self._detect_last_spike(df, atr, stype)
        min_candles = self._get_min_candles_after_spike(symbol)

        # ── Stochastic Oscillator (5, 3, 3) — timing pós-spike ──
        # Melhor que RSI para timing em drift: detecta momentum turning points
        stoch_k, stoch_d = _compute_stochastic(df, 5, 3)

        # ── Consecutive candles ──
        consec_count, consec_dir = self._count_consecutive_candles(df)

        # ── Distance from EMA50 ──
        ema_distance = abs(price - ema50_val) / atr if atr > 0 else 0

        # ═══ FILTROS BLOQUEANTES (qualquer um = NO TRADE) ═══
        blocks = []

        # FILTRO 1: Spike distance insuficiente
        if candles_since_spike < min_candles:
            blocks.append(f"spike_recente({candles_since_spike}<{min_candles}v)")

        # FILTRO 2: RSI em zona de perigo (TYPE-SPECIFIC)
        if rsi > rsi_danger_high:
            blocks.append(f"RSI={rsi:.0f}>={rsi_danger_high:.0f}⚠️spike")
        if rsi < rsi_danger_low:
            blocks.append(f"RSI={rsi:.0f}<={rsi_danger_low:.0f}⚠️spike")

        # FILTRO 3: Muitas velas consecutivas na direção do DRIFT
        # Boom drifta DOWN → muitas down = normal | muitas UP = spike provável
        # Crash drifta UP → muitas up = normal | muitas DOWN = spike provável
        max_consec = self.strat.max_consecutive_same_dir
        if stype == "boom" and consec_dir == "up" and consec_count >= max_consec:
            blocks.append(f"{consec_count}velas_UP⚠️spike_boom")
        elif stype == "crash" and consec_dir == "down" and consec_count >= max_consec:
            blocks.append(f"{consec_count}velas_DOWN⚠️spike_crash")

        # FILTRO 4: Preço EXTREMAMENTE longe da EMA50 (>15 ATR = mercado anômalo)
        if ema_distance > self.strat.max_ema_distance_atr:
            blocks.append(f"dist_EMA={ema_distance:.1f}ATR⚠️esticado")

        if blocks:
            reason = "BLOQUEADO: " + ", ".join(blocks)
            return ("NO_TRADE", None, reason, 0.0)

        # ═══ CONDIÇÕES DE ENTRADA (todas AND) ═══
        passes = []
        fails = []

        if stype == "boom":
            direction = "SELL"

            # C1: EMA50 < EMA200 (tendência de baixa)
            if ema50_val < ema200_val:
                passes.append("EMA50<EMA200")
            else:
                fails.append("EMA50>EMA200")

            # C2: Preço < EMA50 (abaixo da média rápida)
            if price < ema50_val:
                passes.append("Price<EMA50")
            else:
                fails.append("Price>EMA50")

            # C3: RSI na zona segura (TYPE-SPECIFIC: 15-55 para Boom)
            if rsi_safe_min <= rsi <= rsi_safe_max:
                passes.append(f"RSI={rsi:.0f}✓[{rsi_safe_min:.0f}-{rsi_safe_max:.0f}]")
            else:
                fails.append(f"RSI={rsi:.0f}fora[{rsi_safe_min:.0f}-{rsi_safe_max:.0f}]")

            # C4: ATR > 0 (mercado ativo, não lateral)
            if atr > 0:
                passes.append("ATR>0")

            # C5: Stochastic confirma momentum SELL (pós-spike, drift retomando)
            # %K < 80 e %K < %D = momentum caindo = drift DOWN ativo
            if stoch_k < 80 and stoch_k < stoch_d:
                passes.append(f"Stoch={stoch_k:.0f}<D={stoch_d:.0f}✓")
            elif stoch_k < 50:
                passes.append(f"Stoch={stoch_k:.0f}<50(drift↓)")
            else:
                fails.append(f"Stoch={stoch_k:.0f}>D={stoch_d:.0f}(spike_up?)")

        elif stype == "crash":
            direction = "BUY"

            # C1: EMA50 > EMA200 (tendência de alta)
            if ema50_val > ema200_val:
                passes.append("EMA50>EMA200")
            else:
                fails.append("EMA50<EMA200")

            # C2: Preço > EMA50 (acima da média rápida)
            if price > ema50_val:
                passes.append("Price>EMA50")
            else:
                fails.append("Price<EMA50")

            # C3: RSI na zona segura (TYPE-SPECIFIC: 45-85 para Crash)
            if rsi_safe_min <= rsi <= rsi_safe_max:
                passes.append(f"RSI={rsi:.0f}✓[{rsi_safe_min:.0f}-{rsi_safe_max:.0f}]")
            else:
                fails.append(f"RSI={rsi:.0f}fora[{rsi_safe_min:.0f}-{rsi_safe_max:.0f}]")

            # C4: ATR > 0
            if atr > 0:
                passes.append("ATR>0")

            # C5: MOMENTUM UP — últimas 3 velas com fechamento subindo
            if len(df) >= 4:
                last3 = df["close"].iloc[-3:].values
                if last3[0] < last3[1] < last3[2]:
                    passes.append("Mom3v↑")
                else:
                    fails.append("Mom3v_sem_subida")

            # C6: Stochastic confirma momentum BUY (pós-spike, drift retomando)
            # %K > 20 e %K > %D = momentum subindo = drift UP ativo
            if stoch_k > 20 and stoch_k > stoch_d:
                passes.append(f"Stoch={stoch_k:.0f}>D={stoch_d:.0f}✓")
            elif stoch_k > 50:
                passes.append(f"Stoch={stoch_k:.0f}>50(drift↑)")
            else:
                fails.append(f"Stoch={stoch_k:.0f}<D={stoch_d:.0f}(spike_down?)")

        else:
            return ("NO_TRADE", None, f"Tipo desconhecido: {stype}", 0.0)

        # ── Avaliar resultado ──
        total_conditions = len(passes) + len(fails)
        confidence = len(passes) / total_conditions if total_conditions > 0 else 0

        info_str = f"spike_dist={candles_since_spike}v, consec={consec_count}{consec_dir}, ema_dist={ema_distance:.1f}ATR, Stoch={stoch_k:.0f}/{stoch_d:.0f}"

        if fails:
            reason = f"FAIL({stype}→{direction}): {', '.join(fails)} | OK: {', '.join(passes)} | {info_str}"
            return ("NO_TRADE", None, reason, confidence)

        # Todas passaram!
        reason = f"ANTI_SPIKE({stype.upper()}→{direction}): {', '.join(passes)} | {info_str}"
        return ("ANTI_SPIKE_TREND", direction, reason, confidence)

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        df: pd.DataFrame = None) -> Tuple[float, float]:
        """
        Boom/Crash: SEM SL fixo (spike é temporário, drift recupera).
        SL=0 para o broker (sem stop loss).
        TP = ATR × 2 como alvo.
        Retorna também sl_dist_for_lot = ATR × 3 (apenas para cálculo de lote).
        """
        tp_dist = atr * self.strat.atr_tp_multiplier

        if direction == "SELL":
            return (0.0, price - tp_dist)  # SL=0 = sem stop loss
        else:
            return (0.0, price + tp_dist)  # SL=0 = sem stop loss

    def sl_dist_for_lot(self, atr: float) -> float:
        """Distância fictícia de SL apenas para cálculo de lote (ATR × 3)."""
        return atr * 3.0


# ═══════════════════════════ Drift Riding (Fallback) ════════════════════════

class _DriftRidingEngine:
    """
    Estratégia DRIFT RIDING original (scoring/confidence).
    Boom = SELL (drift desce) · Crash = BUY (drift sobe).
    Usa EMAs [5,13,34], RSI, MACD, BB como sistema de pontuação.
    Funciona como fallback quando Anti-Spike bloqueia.
    """

    _EMA_SPANS = [5, 13, 34]
    _RSI_PERIOD = 7
    _MIN_CONFIDENCE = 0.50

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics
        self.strat = self.cfg.boom_crash_strategy

    def _get_index_number(self, symbol: str) -> int:
        """Extrai o número do índice (300, 500, 1000)."""
        for n in (300, 500, 1000):
            if str(n) in symbol:
                return n
        return 1000

    def _detect_recent_spike(self, df: pd.DataFrame, atr: float, stype: str) -> Tuple[bool, int]:
        """Detecta spike recente e conta velas desde ele."""
        lookback = min(30, len(df))
        if len(df) < lookback:
            return (False, 999)
        recent = df.iloc[-lookback:]
        threshold = atr * self.strat.spike_candle_atr_mult
        for i in range(len(recent) - 1, -1, -1):
            candle = recent.iloc[i]
            body = abs(candle["close"] - candle["open"])
            if body > threshold:
                if stype == "boom" and candle["close"] > candle["open"]:
                    return (True, len(recent) - 1 - i)
                elif stype == "crash" and candle["close"] < candle["open"]:
                    return (True, len(recent) - 1 - i)
        return (False, 999)

    def evaluate(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        """Avalia usando scoring/confidence (mais permissivo que Anti-Spike)."""
        stype = _classify_synthetic(symbol)
        if stype not in ("boom", "crash"):
            return ("NO_TRADE", None, f"Não é Boom/Crash: {symbol}", 0.0)
        if len(df) < 60:
            return ("NO_TRADE", None, "Dados insuficientes para Drift Riding", 0.0)

        ind = _compute_base_indicators(df, self._EMA_SPANS, self._RSI_PERIOD)
        ema_fast = ind[f"ema{self._EMA_SPANS[0]}"]
        ema_mid = ind[f"ema{self._EMA_SPANS[1]}"]
        ema_slow = ind[f"ema{self._EMA_SPANS[2]}"]
        rsi = ind["rsi"]
        macd_hist = ind["macd_hist"]
        macd_prev = ind["macd_hist_prev"]
        bb_pos = ind["bb_position"]
        atr = ind["atr"]

        if atr <= 0 or pd.isna(atr):
            return ("NO_TRADE", None, "ATR inválido", 0.0)

        # Stochastic (5,3,3) — reusa função módulo-level
        stoch_k, stoch_d = _compute_stochastic(df, 5, 3)

        spike_found, candles_since = self._detect_recent_spike(df, atr, stype)

        # ── BLOQUEIO por spike recente (mesma regra Anti-Spike: 15-25 por índice) ──
        idx_number = self._get_index_number(symbol)
        if idx_number == 300:
            min_spike_dist = self.strat.min_candles_after_spike_300
        elif idx_number == 500:
            min_spike_dist = self.strat.min_candles_after_spike_500
        else:
            min_spike_dist = self.strat.min_candles_after_spike_1000

        if spike_found and candles_since < min_spike_dist:
            return ("NO_TRADE", None,
                    f"DR_spike_recente({candles_since}<{min_spike_dist}v)", 0.0)

        confidence = 0.0
        reasons = []

        if stype == "boom":
            direction = "SELL"
            # EMAs descendentes
            if ema_fast < ema_mid < ema_slow:
                confidence += 0.25
                reasons.append("EMAs↓alinhadas")
            elif ema_fast < ema_mid:
                confidence += 0.15
                reasons.append("EMA5<EMA13")
            # PENALIDADE: EMAs totalmente CONTRA (uptrend = perigoso para SELL Boom)
            if ema_fast > ema_mid > ema_slow:
                confidence -= 0.25
                reasons.append("EMAs↑CONTRA⚠️")
            # RSI zona segura para SELL (15-55 = drift normal)
            if 15 < rsi < 55:
                confidence += 0.20
                reasons.append(f"RSI={rsi:.0f}ok")
            elif rsi > 65:
                confidence -= 0.10
                reasons.append(f"RSI={rsi:.0f}alto⚠️")
            # Pós-spike (melhor momento)
            if spike_found and 3 <= candles_since <= 20:
                confidence += 0.20
                reasons.append(f"pós-spike({candles_since}v)")
            elif not spike_found:
                confidence += 0.10
                reasons.append("drift-longo")
            # MACD confirmando
            if macd_hist < 0 and macd_hist < macd_prev:
                confidence += 0.15
                reasons.append("MACD↓")
            elif macd_hist < 0:
                confidence += 0.05
            # BB posição
            if bb_pos < 0.40:
                confidence += 0.10
                reasons.append(f"BB={bb_pos:.2f}")
            # Red flag
            if rsi < 8:
                confidence -= 0.15
                reasons.append("RSI<8⚠️spike")
            # Stochastic: %K < %D = momentum caindo = drift DOWN ativo
            if stoch_k < 80 and stoch_k < stoch_d:
                confidence += 0.15
                reasons.append(f"Stoch={stoch_k:.0f}<D={stoch_d:.0f}✓")
            elif stoch_k > 80:
                confidence -= 0.10
                reasons.append(f"Stoch={stoch_k:.0f}>80⚠️")

        elif stype == "crash":
            direction = "BUY"
            # EMAs ascendentes
            if ema_fast > ema_mid > ema_slow:
                confidence += 0.25
                reasons.append("EMAs↑alinhadas")
            elif ema_fast > ema_mid:
                confidence += 0.15
                reasons.append("EMA5>EMA13")
            # PENALIDADE: EMAs totalmente CONTRA (downtrend = perigoso para BUY Crash)
            if ema_fast < ema_mid < ema_slow:
                confidence -= 0.25
                reasons.append("EMAs↓CONTRA⚠️")
            # RSI zona segura para BUY (45-85 = drift normal)
            if 45 < rsi < 85:
                confidence += 0.20
                reasons.append(f"RSI={rsi:.0f}ok")
            elif rsi < 30:
                confidence -= 0.10
                reasons.append(f"RSI={rsi:.0f}baixo⚠️")
            # Pós-spike
            if spike_found and 3 <= candles_since <= 20:
                confidence += 0.20
                reasons.append(f"pós-spike({candles_since}v)")
            elif not spike_found:
                confidence += 0.10
                reasons.append("drift-longo")
            # MACD
            if macd_hist > 0 and macd_hist > macd_prev:
                confidence += 0.15
                reasons.append("MACD↑")
            elif macd_hist > 0:
                confidence += 0.05
            # BB
            if bb_pos > 0.60:
                confidence += 0.10
                reasons.append(f"BB={bb_pos:.2f}")
            # Red flag
            if rsi > 92:
                confidence -= 0.15
                reasons.append("RSI>92⚠️spike")
            # Stochastic: %K > %D = momentum subindo = drift UP ativo
            if stoch_k > 20 and stoch_k > stoch_d:
                confidence += 0.15
                reasons.append(f"Stoch={stoch_k:.0f}>D={stoch_d:.0f}✓")
            elif stoch_k < 20:
                confidence -= 0.10
                reasons.append(f"Stoch={stoch_k:.0f}<20⚠️")
            # Momentum extra: últimas 3 velas subindo (Crash BUY precisa confirmação)
            if len(df) >= 4:
                last3 = df["close"].iloc[-3:].values
                if last3[0] < last3[1] < last3[2]:
                    confidence += 0.10
                    reasons.append("Mom3v↑")
        else:
            return ("NO_TRADE", None, f"Tipo desconhecido: {stype}", 0.0)

        reason_str = ", ".join(reasons) if reasons else "sem sinais"
        full_reason = f"DRIFT_RIDE({stype.upper()}→{direction}): {reason_str} | Stoch={stoch_k:.0f}/{stoch_d:.0f}"

        if confidence >= self._MIN_CONFIDENCE:
            return ("DRIFT_RIDE", direction, full_reason, confidence)

        return ("NO_TRADE", None,
                f"DriftConf insuf {stype}({direction}): {confidence:.2f} — {reason_str}", confidence)


# ═══════════════════════════ Coordenador Boom/Crash ═════════════════════════

class BoomCrashEngine:
    """
    Coordenador que tenta Anti-Spike (mais seguro) e cai para Drift Riding.

    Fluxo:
    1. Anti-Spike analisa → se ALL conditions pass → usa Anti-Spike
    2. Se Anti-Spike bloqueia → Drift Riding analisa → se confiança >= 0.40 → usa
    3. Se ambos falham → NO_TRADE

    Isso garante mais trades (Drift Riding mais permissivo) sem perder
    a segurança do Anti-Spike quando as condições ideais existem.
    """

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics
        self.strat = self.cfg.boom_crash_strategy
        self._anti_spike = _AntiSpikeEngine(settings)
        self._drift_ride = _DriftRidingEngine(settings)

    def _get_risk_pct(self, symbol: str) -> float:
        """Proxy para o per-index risk (usado por _calculate_lot)."""
        return self._anti_spike._get_risk_pct(symbol)

    def evaluate(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        """Tenta Anti-Spike primeiro, fallback para Drift Riding."""
        # 1. Tentar Anti-Spike (estratégia primária, mais segura)
        strat, direction, reason, conf = self._anti_spike.evaluate(symbol, df)
        if strat != "NO_TRADE":
            logger.info("[BoomCrash] %s → ANTI_SPIKE selecionada (conf=%.2f)", symbol, conf)
            return (strat, direction, reason, conf)

        anti_spike_reason = reason  # guardar motivo do bloqueio

        # 2. Fallback: Drift Riding (mais permissivo, scoring)
        strat2, direction2, reason2, conf2 = self._drift_ride.evaluate(symbol, df)
        if strat2 != "NO_TRADE":
            logger.info("[BoomCrash] %s → DRIFT_RIDE selecionada (conf=%.2f) [Anti-Spike: %s]",
                        symbol, conf2, anti_spike_reason[:80])
            return (strat2, direction2, reason2, conf2)

        # 3. Ambas falharam
        combined = f"AS:{anti_spike_reason[:60]} | DR:{reason2[:60]}"
        return ("NO_TRADE", None, combined, max(conf, conf2))

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        df: pd.DataFrame = None) -> Tuple[float, float]:
        """SL/TP delegado para Anti-Spike (mesmos parâmetros para ambas)."""
        return self._anti_spike.calculate_sl_tp(direction, price, atr, df)

    def sl_dist_for_lot(self, atr: float) -> float:
        """Distância fictícia de SL para cálculo de lote (delegado)."""
        return self._anti_spike.sl_dist_for_lot(atr)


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

        v3.1: RSI extremo bloqueia mean-reversion (momentum > reversão).
              Favorece trend-following quando Vol está em tendência forte.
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

        # BLOQUEIO: RSI EXTREMO = momentum forte, NÃO é reversão
        # Vol indices com RSI < 15 ou > 85 = tendência violenta, mean reversion é suicídio
        rsi_extreme = rsi < 15 or rsi > 85

        if not rsi_extreme:
            # RSI moderadamente oversold/overbought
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

        # ── FILTRO DE CONFLIITO: Mean-Reversion CONTRA tendência forte ──
        # Se EMAs mostram tendência forte mas MR quer ir contra → bloqueia MR
        # Ex: TREND_DOWN mas MR diz BUY = catching falling knife
        if regime == "TREND_DOWN" and mr_buy_score > 0 and mom_sell_score > mom_buy_score:
            mr_buy_score = 0.0  # anula mean-reversion contra tendência
            buy_score = mom_buy_score * mom_weight  # recalcular
        if regime == "TREND_UP" and mr_sell_score > 0 and mom_buy_score > mom_sell_score:
            mr_sell_score = 0.0
            sell_score = mom_sell_score * mom_weight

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
            if rsi_extreme:
                reason += f" [RSI_extreme={rsi:.0f}→MR_blocked]"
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
            if rsi_extreme:
                reason += f" [RSI_extreme={rsi:.0f}→MR_blocked]"
            return (strategy, "SELL", reason, sell_score)

        extra = ""
        if rsi_extreme:
            extra = f" [RSI_extreme={rsi:.0f}→MR_blocked]"
        return ("NO_TRADE", None,
                f"Vol sem confluência: BUY={buy_score:.2f} SELL={sell_score:.2f} RSI={rsi:.0f}{extra}", 0.0)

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
            # Volatility: 0.25 lote por $10K — Vol 75 com 0.38 causava -$66/trade
            hard_max = max(0.10, (balance / 10000.0) * 0.25)
        else:
            hard_max = max(0.10, (balance / 10000.0) * 0.30)

        # --- Camada 2: Cálculo baseado em risco ---
        # Risco por trade: per-index para Boom/Crash, global para Volatility
        if category in ("boom", "crash"):
            risk_pct = min(self.boom_crash._get_risk_pct(symbol), 1.0)
        else:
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

    # ── Multi-Timeframe ──────────────────────────────────────────────────────

    def _check_higher_timeframe_trend(self, symbol: str, category: str) -> Optional[str]:
        """
        Verifica tendência em M15 e H1 para Boom/Crash.
        Só bloqueia se AMBOS M15 E H1 mostram contra-tendência clara.
        Um TF neutro/favorável = permite trade.

        Retorna motivo de bloqueio ou None se OK.
        """
        try:
            df_m15 = self.dc.fetch_ohlcv(symbol, "M15", bars=60)
            df_h1 = self.dc.fetch_ohlcv(symbol, "H1", bars=50)
        except Exception as exc:
            logger.debug("[MTF] %s falha ao buscar HTF: %s", symbol, exc)
            return None

        contra_tfs = []

        for tf_label, df_htf in [("M15", df_m15), ("H1", df_h1)]:
            if df_htf.empty or len(df_htf) < 25:
                continue
            close = df_htf["close"]
            ema20 = close.ewm(span=20, adjust=False).mean().iloc[-1]
            ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1]
            price = close.iloc[-1]

            if category == "boom":
                if ema20 > ema50 and price > ema20:
                    contra_tfs.append(f"{tf_label}:UP(EMA20>50,P>EMA20)")
            elif category == "crash":
                if ema20 < ema50 and price < ema20:
                    contra_tfs.append(f"{tf_label}:DOWN(EMA20<50,P<EMA20)")

        # Só bloqueia se AMBOS M15 e H1 mostraram contra-tendência
        if len(contra_tfs) >= 2:
            return f"HTF_CONTRA_TREND: {', '.join(contra_tfs)}"
        return None

    # ── Spike Recovery Analysis ──────────────────────────────────────────────

    def analyze_spike_recovery(self, symbol: str, pos_direction: str) -> Tuple[bool, str]:
        """
        Analisa se uma posição Boom/Crash em drawdown deve ser mantida.
        Chamada pelo monitor quando detecta spike contra a posição.

        Verifica:
        1. Tendência M15/H1 ainda favorável (drift vai continuar)
        2. RSI não em zona extrema de reversão
        3. EMA5 vs EMA13 no M5 (drift micro ainda ativo)

        Retorna (manter: bool, motivo: str)
        """
        category = _classify_synthetic(symbol)
        keep_reasons = []
        close_reasons = []

        try:
            df_m5 = self.dc.fetch_ohlcv(symbol, "M5", bars=100)
            df_m15 = self.dc.fetch_ohlcv(symbol, "M15", bars=60)
        except Exception:
            return (True, "Dados indisponíveis — manter por segurança")

        # 1. Tendência M15 favorável?
        if not df_m15.empty and len(df_m15) >= 25:
            close_m15 = df_m15["close"]
            ema20_m15 = close_m15.ewm(span=20, adjust=False).mean().iloc[-1]
            ema50_m15 = close_m15.ewm(span=50, adjust=False).mean().iloc[-1]

            if category == "boom" and pos_direction == "SELL":
                if ema20_m15 < ema50_m15:
                    keep_reasons.append("M15:tendência_DOWN")
                else:
                    close_reasons.append("M15:tendência_UP⚠️")
            elif category == "crash" and pos_direction == "BUY":
                if ema20_m15 > ema50_m15:
                    keep_reasons.append("M15:tendência_UP")
                else:
                    close_reasons.append("M15:tendência_DOWN⚠️")

        # 2. RSI M5 não extremo (reversão confirmada)
        if not df_m5.empty and len(df_m5) >= 20:
            close_m5 = df_m5["close"]
            delta = close_m5.diff()
            gain = delta.where(delta > 0, 0.0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
            rs = gain / loss.replace(0, np.nan)
            rsi = 100 - (100 / (1 + rs))
            rsi_val = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50.0

            if category == "boom":
                # Boom SELL: RSI alto = spike UP acabou de ocorrer → vai reverter DOWN
                if rsi_val > 60:
                    keep_reasons.append(f"RSI={rsi_val:.0f}>60(pós-spike,reverterá)")
                elif rsi_val < 15:
                    close_reasons.append(f"RSI={rsi_val:.0f}<15(drift esgotado)")
                else:
                    keep_reasons.append(f"RSI={rsi_val:.0f}ok")
            elif category == "crash":
                # Crash BUY: RSI baixo = spike DOWN acabou → vai reverter UP
                if rsi_val < 40:
                    keep_reasons.append(f"RSI={rsi_val:.0f}<40(pós-spike,reverterá)")
                elif rsi_val > 85:
                    close_reasons.append(f"RSI={rsi_val:.0f}>85(drift esgotado)")
                else:
                    keep_reasons.append(f"RSI={rsi_val:.0f}ok")

            # 3. EMA5 vs EMA13 micro-drift
            ema5 = close_m5.ewm(span=5, adjust=False).mean().iloc[-1]
            ema13 = close_m5.ewm(span=13, adjust=False).mean().iloc[-1]
            if category == "boom" and ema5 < ema13:
                keep_reasons.append("EMA5<13(drift↓ativo)")
            elif category == "crash" and ema5 > ema13:
                keep_reasons.append("EMA5>13(drift↑ativo)")
            elif category == "boom" and ema5 > ema13:
                close_reasons.append("EMA5>13(drift↓quebrou)")
            elif category == "crash" and ema5 < ema13:
                close_reasons.append("EMA5<13(drift↑quebrou)")

        # Decisão: manter se mais razões para keep ou empate (confiança no drift)
        should_keep = len(keep_reasons) >= len(close_reasons)
        all_reasons = f"KEEP:{','.join(keep_reasons or ['nenhum'])} | CLOSE:{','.join(close_reasons or ['nenhum'])}"
        return (should_keep, all_reasons)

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

        # Buscar dados — Todos usam M5 (filtro mais limpo)
        if category in ("boom", "crash"):
            tf = "M5"   # Anti-spike usa M5 para reduzir ruído
            bars = 250  # ~20h de dados em M5, precisa 210+ para EMA200
        else:
            tf = self.synth_cfg.timeframe  # M5 padrão
            bars = 200

        df = self.dc.fetch_ohlcv(symbol, tf, bars=bars)
        if df.empty or len(df) < 60:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason=f"Dados insuficientes ({len(df)} barras)")

        # ── Multi-Timeframe: M15 + H1 confirmam tendência (Boom/Crash) ──
        if category in ("boom", "crash"):
            htf_block = self._check_higher_timeframe_trend(symbol, category)
            if htf_block:
                return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                        blockReason=htf_block)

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
        if category in ("boom", "crash"):
            # ATR 14 calculado diretamente (BoomCrash não usa _compute_base_indicators)
            _close = df["close"]
            _high = df["high"]
            _low = df["low"]
            _tr = pd.concat([
                _high - _low,
                (_high - _close.shift()).abs(),
                (_low - _close.shift()).abs()
            ], axis=1).max(axis=1)
            atr = _tr.rolling(self.boom_crash.strat.atr_period).mean().iloc[-1]
        else:
            ind = _compute_base_indicators(df, self.volatility.strat.ema_spans)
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
            # Boom/Crash: sem SL fixo, usar distância fictícia para cálculo de lote
            sl_dist = self.boom_crash.sl_dist_for_lot(atr)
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
        if category in ("boom", "crash"):
            _close_s = df["close"]
            _ema50 = _close_s.ewm(span=50, adjust=False).mean().iloc[-1]
            _ema200 = _close_s.ewm(span=200, adjust=False).mean().iloc[-1]
            regime = "TREND_DOWN" if _ema50 < _ema200 else "TREND_UP"
        else:
            ema_spans = self.volatility.strat.ema_spans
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
