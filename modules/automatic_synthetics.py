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
    entryATR: float = 0.0      # V7.15: ATR no momento da entrada (para trailing baseado em ATR)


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


# ═══════════════════════ Helpers Avançados (v4) ═════════════════════════════

def _is_spike_candle(candle, atr: float, mult: float = 3.0) -> bool:
    """
    V7.15e: Detecção de spike — apenas range E corpo grandes.
    Spike requer AMBAS condições (AND, não OR):
      - (High-Low) > mult × ATR (range grande)
      - body > mult × 0.6 × ATR (corpo significativo, não só pavio)
    OU condição extrema (spike inequívoco):
      - body > mult × ATR (corpo sozinho maior que mult×ATR)
    Removido: wick isolado > 2×ATR causava falsos positivos em velas normais
    de drift com pavios grandes, bloqueando entradas por horas.
    """
    if atr <= 0:
        return False
    body = abs(candle["close"] - candle["open"])
    full_range = candle["high"] - candle["low"]

    # Spike inequívoco: corpo > mult × ATR
    if body > mult * atr:
        return True
    # Spike provável: range grande + corpo significativo
    if full_range > mult * atr and body > mult * 0.6 * atr:
        return True
    return False


def _detect_last_spike_enhanced(df: pd.DataFrame, atr: float,
                                stype: str, mult: float = 3.0) -> int:
    """
    Conta velas desde último spike usando detecção melhorada (corpo + wick + range).
    Retorna candles_since_spike (999 se nenhum).
    """
    lookback = min(50, len(df))
    for i in range(len(df) - 1, max(len(df) - lookback - 1, -1), -1):
        candle = df.iloc[i]
        if _is_spike_candle(candle, atr, mult):
            is_up = candle["close"] > candle["open"] or (candle["high"] - candle["open"]) > 2.0 * atr
            is_down = candle["close"] < candle["open"] or (candle["open"] - candle["low"]) > 2.0 * atr
            if stype == "boom" and is_up:
                return len(df) - 1 - i
            elif stype == "crash" and is_down:
                return len(df) - 1 - i
    return 999


def _get_max_recent_spike_magnitude(df: pd.DataFrame, atr: float,
                                    stype: str, lookback: int = 50,
                                    mult: float = 3.0) -> float:
    """
    Retorna a magnitude (em pontos) do maior spike recente.
    Usado para calcular hard SL = max(ATR×mult, spike×1.2).
    """
    max_mag = 0.0
    n = min(lookback, len(df))
    for i in range(len(df) - n, len(df)):
        candle = df.iloc[i]
        if _is_spike_candle(candle, atr, mult):
            mag = candle["high"] - candle["low"]
            if stype == "boom" and candle["close"] > candle["open"]:
                max_mag = max(max_mag, mag)
            elif stype == "crash" and candle["close"] < candle["open"]:
                max_mag = max(max_mag, mag)
    return max_mag


def _is_market_active(df: pd.DataFrame, atr_period: int = 14,
                      lookback: int = 50, factor: float = 0.6) -> Tuple[bool, float]:
    """
    Verifica atividade real de mercado: ATR atual >= ATR_ref × factor.
    Retorna (is_active, ratio).
    """
    close = df["close"]
    high = df["high"]
    low = df["low"]
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)
    atr_series = tr.rolling(atr_period).mean()
    atr_current = atr_series.iloc[-1]
    if pd.isna(atr_current) or atr_current <= 0:
        return (False, 0.0)

    lookback_actual = min(lookback, len(atr_series))
    atr_ref = atr_series.iloc[-lookback_actual:].mean()
    if pd.isna(atr_ref) or atr_ref <= 0:
        return (True, 1.0)

    ratio = atr_current / atr_ref
    return (ratio >= factor, ratio)


def _compute_adx(df: pd.DataFrame, period: int = 14) -> float:
    """
    Calcula ADX (Average Directional Index).
    Retorna valor ADX atual (0-100).
    """
    if len(df) < period * 2 + 1:
        return 25.0  # fallback neutro

    high = df["high"].values
    low = df["low"].values
    close = df["close"].values

    plus_dm = np.zeros(len(df))
    minus_dm = np.zeros(len(df))
    tr = np.zeros(len(df))

    for i in range(1, len(df)):
        h_diff = high[i] - high[i - 1]
        l_diff = low[i - 1] - low[i]
        plus_dm[i] = h_diff if (h_diff > l_diff and h_diff > 0) else 0.0
        minus_dm[i] = l_diff if (l_diff > h_diff and l_diff > 0) else 0.0
        tr[i] = max(high[i] - low[i],
                     abs(high[i] - close[i - 1]),
                     abs(low[i] - close[i - 1]))

    # Smoothed with Wilder's method
    atr_smooth = np.zeros(len(df))
    plus_smooth = np.zeros(len(df))
    minus_smooth = np.zeros(len(df))

    atr_smooth[period] = np.sum(tr[1:period + 1])
    plus_smooth[period] = np.sum(plus_dm[1:period + 1])
    minus_smooth[period] = np.sum(minus_dm[1:period + 1])

    for i in range(period + 1, len(df)):
        atr_smooth[i] = atr_smooth[i - 1] - (atr_smooth[i - 1] / period) + tr[i]
        plus_smooth[i] = plus_smooth[i - 1] - (plus_smooth[i - 1] / period) + plus_dm[i]
        minus_smooth[i] = minus_smooth[i - 1] - (minus_smooth[i - 1] / period) + minus_dm[i]

    # DI+ DI- DX
    dx_values = []
    for i in range(period, len(df)):
        if atr_smooth[i] == 0:
            continue
        plus_di = 100.0 * plus_smooth[i] / atr_smooth[i]
        minus_di = 100.0 * minus_smooth[i] / atr_smooth[i]
        di_sum = plus_di + minus_di
        if di_sum == 0:
            continue
        dx_values.append(abs(plus_di - minus_di) / di_sum * 100.0)

    if len(dx_values) < period:
        return 25.0

    # ADX = SMA of DX
    adx = np.mean(dx_values[-period:])
    return float(adx)


def _detect_market_regime(df: pd.DataFrame, adx_period: int = 14,
                          atr_period: int = 14,
                          adx_sideways: float = 18.0,
                          adx_strong: float = 30.0) -> str:
    """
    Detecta regime de mercado usando ADX + ATR relativo.
    Retorna: 'STRONG_TREND' | 'NORMAL_TREND' | 'SIDEWAYS' | 'LOW_ACTIVITY'
    """
    active, atr_ratio = _is_market_active(df, atr_period, lookback=50, factor=0.6)
    if not active and atr_ratio < 0.4:
        return "LOW_ACTIVITY"

    adx = _compute_adx(df, adx_period)

    if adx >= adx_strong:
        return "STRONG_TREND"
    elif adx >= adx_sideways:
        return "NORMAL_TREND"
    else:
        return "SIDEWAYS"


def _is_move_exhausted(df: pd.DataFrame, atr: float,
                       lookback: int = 5, mult: float = 4.0) -> bool:
    """
    Detecta exaustão de movimento: soma dos corpos das últimas N velas > mult × ATR.
    Mercado esticado = entrada arriscada.
    """
    if len(df) < lookback or atr <= 0:
        return False
    body_sum = sum(abs(df.iloc[-i]["close"] - df.iloc[-i]["open"]) for i in range(1, lookback + 1))
    return body_sum > mult * atr


def _compute_spike_risk(candles_since_spike: int, expected_interval: int) -> float:
    """
    Modelo de risco de spike: quanto mais tempo sem spike, maior probabilidade.
    spike_risk = candles_since / expected_interval
    > 1.0 = acima do intervalo esperado (alto risco)
    """
    if expected_interval <= 0:
        return 0.0
    return candles_since_spike / expected_interval


# ═══════════════════════ V7.16: Spike Catch Enhancements ═════════════════════

def _detect_rsi_divergence(df: pd.DataFrame, rsi_period: int = 7,
                           lookback: int = 20, stype: str = "boom") -> Tuple[bool, float]:
    """
    V7.16: Detecta divergência RSI/preço — indicador-chave para spike iminente.
    Divide últimos N candles em 2 segmentos e compara extremos.
    Boom (drift DOWN): Preço faz lower low, RSI faz higher low → divergência bullish
    Crash (drift UP): Preço faz higher high, RSI faz lower high → divergência bearish
    Retorna (has_divergence, strength 0.0-1.0)
    """
    if len(df) < lookback + rsi_period:
        return (False, 0.0)

    close = df["close"]
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0).rolling(rsi_period).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(rsi_period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi_series = 100 - (100 / (1 + rs))

    half = lookback // 2
    seg1_close = close.iloc[-lookback:-half]
    seg2_close = close.iloc[-half:]
    seg1_rsi = rsi_series.iloc[-lookback:-half]
    seg2_rsi = rsi_series.iloc[-half:]

    if seg1_rsi.isna().all() or seg2_rsi.isna().all():
        return (False, 0.0)

    if stype == "boom":
        # Boom drift DOWN → preço faz lower lows, RSI faz higher lows = exaustão
        price1_low = seg1_close.min()
        price2_low = seg2_close.min()
        rsi1_low = seg1_rsi.min()
        rsi2_low = seg2_rsi.min()
        if pd.isna(rsi1_low) or pd.isna(rsi2_low):
            return (False, 0.0)
        if price2_low < price1_low and rsi2_low > rsi1_low:
            strength = (rsi2_low - rsi1_low) / 50.0  # 10pt RSI diff = 0.2 strength
            return (True, min(max(strength, 0.1), 1.0))

    elif stype == "crash":
        # Crash drift UP → preço faz higher highs, RSI faz lower highs = exaustão
        price1_high = seg1_close.max()
        price2_high = seg2_close.max()
        rsi1_high = seg1_rsi.max()
        rsi2_high = seg2_rsi.max()
        if pd.isna(rsi1_high) or pd.isna(rsi2_high):
            return (False, 0.0)
        if price2_high > price1_high and rsi2_high < rsi1_high:
            strength = (rsi1_high - rsi2_high) / 50.0
            return (True, min(max(strength, 0.1), 1.0))

    return (False, 0.0)


def _detect_reversal_candle(df: pd.DataFrame, atr: float,
                            stype: str) -> Tuple[bool, str]:
    """
    V7.16: Detecta padrões de vela reversal na última vela.
    Pin Bar, Engolfo (Engulfing), Doji Libélula/Lápide.
    """
    if len(df) < 3 or atr <= 0:
        return (False, "")

    c = df.iloc[-1]
    p = df.iloc[-2]
    body = abs(c["close"] - c["open"])
    full_range = c["high"] - c["low"]

    if full_range < atr * 0.1:
        return (False, "")

    upper_wick = c["high"] - max(c["close"], c["open"])
    lower_wick = min(c["close"], c["open"]) - c["low"]
    p_body = abs(p["close"] - p["open"])

    if stype == "boom":
        # Padrões BULLISH: drift DOWN → esperamos reversão UP (spike)
        # Pin Bar Bullish: pavio inferior longo, corpo pequeno no topo
        if lower_wick > body * 2 and lower_wick > full_range * 0.6:
            return (True, "PinBar↑")
        # Engolfo Bullish: vela verde engole vermelha anterior
        if (c["close"] > c["open"] and p["close"] < p["open"]
                and body > p_body and c["close"] > p["open"]
                and c["open"] <= p["close"]):
            return (True, "Engolfo↑")
        # Dragonfly Doji: corpo minúsculo no topo, pavio inferior gigante
        if body < full_range * 0.1 and lower_wick > full_range * 0.7:
            return (True, "Dragonfly")

    elif stype == "crash":
        # Padrões BEARISH: drift UP → esperamos reversão DOWN (spike)
        # Pin Bar Bearish: pavio superior longo, corpo pequeno embaixo
        if upper_wick > body * 2 and upper_wick > full_range * 0.6:
            return (True, "PinBar↓")
        # Engolfo Bearish: vela vermelha engole verde anterior
        if (c["close"] < c["open"] and p["close"] > p["open"]
                and body > p_body and c["open"] > p["close"]
                and c["close"] <= p["open"]):
            return (True, "Engolfo↓")
        # Gravestone Doji: corpo minúsculo embaixo, pavio superior gigante
        if body < full_range * 0.1 and upper_wick > full_range * 0.7:
            return (True, "Gravestone")

    return (False, "")


def _detect_bb_squeeze(df: pd.DataFrame, period: int = 20,
                       std_mult: float = 2.0) -> Tuple[bool, float]:
    """
    V7.16: Detecta Bollinger Band Squeeze — bandas comprimindo indica spike próximo.
    Retorna (is_squeezing, squeeze_ratio) onde ratio < 0.80 = squeeze ativo.
    """
    close = df["close"]
    std = close.rolling(period).std()
    bb_width = 2 * std_mult * std

    if len(bb_width.dropna()) < period:
        return (False, 1.0)

    current_width = bb_width.iloc[-1]
    avg_width = bb_width.iloc[-period:].mean()

    if pd.isna(current_width) or pd.isna(avg_width) or avg_width <= 0:
        return (False, 1.0)

    ratio = current_width / avg_width
    return (ratio < 0.80, ratio)


def _compute_stochastic_extended(df: pd.DataFrame, k_period: int = 5,
                                 d_period: int = 3) -> Tuple[float, float, float, float]:
    """
    V7.16: Stochastic com valores atuais + anteriores para detecção de crossover.
    Retorna (k_val, d_val, k_prev, d_prev).
    """
    if len(df) < k_period + d_period + 1:
        return (50.0, 50.0, 50.0, 50.0)

    close = df["close"]
    lowest = df["low"].rolling(k_period).min()
    highest = df["high"].rolling(k_period).max()
    range_hl = highest - lowest
    k_raw = ((close - lowest) / range_hl.replace(0, np.nan)) * 100
    k_smooth = k_raw.rolling(d_period).mean()
    d_line = k_smooth.rolling(d_period).mean()

    k_val = k_smooth.iloc[-1] if not pd.isna(k_smooth.iloc[-1]) else 50.0
    d_val = d_line.iloc[-1] if not pd.isna(d_line.iloc[-1]) else 50.0
    k_prev = k_smooth.iloc[-2] if len(k_smooth) > 1 and not pd.isna(k_smooth.iloc[-2]) else 50.0
    d_prev = d_line.iloc[-2] if len(d_line) > 1 and not pd.isna(d_line.iloc[-2]) else 50.0
    return (k_val, d_val, k_prev, d_prev)


def _is_european_session() -> bool:
    """V7.16: Sessão europeia (07:00-13:00 UTC) — pico de atividade de spikes."""
    from datetime import timezone
    now = datetime.now(timezone.utc)
    return 7 <= now.hour <= 13


def _get_dynamic_tp_multiplier(regime: str, base_mult: float) -> float:
    """TP adaptativo por regime de mercado."""
    if regime == "STRONG_TREND":
        return base_mult * 1.25   # Trend forte: TP mais ambicioso
    elif regime == "SIDEWAYS":
        return base_mult * 0.6    # Lateral: TP conservador
    elif regime == "LOW_ACTIVITY":
        return base_mult * 0.5    # Mercado parado: TP mínimo
    return base_mult              # NORMAL_TREND: base


def _get_dynamic_confidence_threshold(engine: str, regime: str,
                                      base: float) -> float:
    """Threshold de confiança dinâmico por engine e regime."""
    adjustment = 0.0
    if regime == "SIDEWAYS":
        adjustment = 0.10         # Lateral: exige mais confiança
    elif regime == "LOW_ACTIVITY":
        adjustment = 0.15         # Mercado morto: muito mais exigente
    elif regime == "STRONG_TREND":
        adjustment = -0.05        # Trend forte: ligeiramente menor
    return max(base + adjustment, 0.30)


def _is_spread_acceptable_atr(spread_value: float, atr: float,
                              max_ratio: float = 0.15) -> Tuple[bool, float]:
    """
    Spread aceitável vs ATR: spread <= max_ratio × ATR.
    Retorna (aceitável, ratio_atual).
    """
    if atr <= 0:
        return (True, 0.0)
    ratio = spread_value / atr
    return (ratio <= max_ratio, ratio)


def _get_adaptive_risk_percent(base_pct: float, regime: str,
                               spike_risk: float,
                               consecutive_losses: int = 0) -> float:
    """
    Risco adaptativo: reduz em mercado lateral, spike risk alto, ou perdas consecutivas.
    """
    pct = base_pct

    # Regime adjustment
    if regime == "SIDEWAYS":
        pct *= 0.5               # Metade do risco em lateral
    elif regime == "LOW_ACTIVITY":
        pct *= 0.3               # 30% do risco em mercado morto

    # Spike risk adjustment (ordem: maior primeiro!)
    if spike_risk > 1.3:
        pct *= 0.5               # 50% se muito acima do intervalo esperado
    elif spike_risk > 1.0:
        pct *= 0.7               # 70% se acima do intervalo esperado

    # Consecutive losses
    if consecutive_losses >= 3:
        pct *= 0.5
    elif consecutive_losses >= 2:
        pct *= 0.7

    return max(pct, 0.05)        # Mínimo 0.05%


def _get_adaptive_cooldown(last_result: str, consecutive_losses: int = 0) -> int:
    """
    Cooldown adaptativo em segundos.
    V8.2b: win → 10min (era 3min — re-entrada imediata queimava spread)
    loss → 10min | 3+ losses → 30min | catastrophic → 60min
    """
    if last_result == "catastrophic":
        return 60 * 60
    if consecutive_losses >= 3:
        return 30 * 60
    if last_result == "loss":
        return 10 * 60
    if last_result == "win":
        return 10 * 60   # V8.2b: 3→10min (evitar re-entrada que só paga spread)
    return 5 * 60               # default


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

    def _get_scalp_target(self, symbol: str) -> float:
        """Retorna scalp target USD por índice (V8: per-index)."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.scalp_target_usd_300
        elif idx == 1000:
            return self.strat.scalp_target_usd_1000
        return self.strat.scalp_target_usd  # 500 = default

    def _get_scalp_max_loss(self, symbol: str) -> float:
        """Retorna scalp max loss USD por índice (V8: per-index)."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.scalp_max_loss_usd_300
        elif idx == 1000:
            return self.strat.scalp_max_loss_usd_1000
        return self.strat.scalp_max_loss_usd  # 500 = default

    def _get_spike_catch_target(self, symbol: str) -> float:
        """Retorna spike catch target USD por índice (V8: per-index)."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_catch_target_usd_300
        elif idx == 1000:
            return self.strat.spike_catch_target_usd_1000
        return self.strat.spike_catch_target_usd  # 500 = default

    def _get_spike_catch_max_loss(self, symbol: str) -> float:
        """Retorna spike catch max loss USD por índice (V8: per-index)."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_catch_max_loss_usd_300
        elif idx == 1000:
            return self.strat.spike_catch_max_loss_usd_1000
        return self.strat.spike_catch_max_loss_usd  # 500 = default

    def _get_spike_catch_min_risk(self, symbol: str) -> float:
        """Retorna spike catch min risk por índice (V8: per-index)."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_catch_min_risk_300
        elif idx == 1000:
            return self.strat.spike_catch_min_risk_1000
        return self.strat.spike_catch_min_risk  # 500 = default

    def _get_spike_detect_mult(self, symbol: str) -> float:
        """Retorna multiplicador de detecção de spike por índice.
        300: 1.5 (spikes frequentes, ATR já incorpora)
        500: 2.0 (spikes médios)
        1000: 2.5 (spikes grandes e espaçados)
        """
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_detect_mult_300
        elif idx == 500:
            return self.strat.spike_detect_mult_500
        return self.strat.spike_detect_mult_1000

    def _detect_last_spike(self, df: pd.DataFrame, atr: float, stype: str,
                           symbol: str = "") -> int:
        """
        Conta velas desde o último spike (v4: detecção por corpo + wick + range).
        Usa mult por índice para calibrar sensibilidade.
        Retorna candles_since_spike (999 se nenhum encontrado).
        """
        mult = self._get_spike_detect_mult(symbol) if symbol else self.strat.spike_candle_atr_mult
        return _detect_last_spike_enhanced(df, atr, stype, mult)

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

        # ── ATR atividade real (v4: ATR > 0 sozinho é inútil) ──
        active, atr_ratio = _is_market_active(
            df, self.strat.atr_period,
            self.strat.atr_activity_lookback, self.strat.atr_activity_factor
        )
        if not active:
            return ("NO_TRADE", None, f"LOW_ACTIVITY: ATR_ratio={atr_ratio:.2f}<{self.strat.atr_activity_factor}", 0.0)

        # ── Regime de mercado via ADX (v4) ──
        regime = _detect_market_regime(
            df, self.strat.adx_period, self.strat.atr_period,
            self.strat.adx_sideways, self.strat.adx_strong_trend
        )

        price = close.iloc[-1]
        ema50_val = ema50.iloc[-1]
        ema200_val = ema200.iloc[-1]

        # ── RSI zones type-specific (V7.4: reduzido para drift FRESCO apenas) ──
        # Boom drifta DOWN → RSI cai durante drift. Seguro SELL = RSI ALTO (drift fresco pós-spike)
        # Crash drifta UP → RSI sobe durante drift. Seguro BUY = RSI BAIXO (drift fresco pós-spike)
        # RSI no meio/extremo do drift = spike iminente, NÃO entrar
        if stype == "boom":
            rsi_safe_min, rsi_safe_max = 15.0, 55.0     # V7.8: restaurado V7.3 (drift profundo RSI=15-30 é válido)
            rsi_danger_low, rsi_danger_high = 8.0, 70.0  # <8 = extremo, >70 = pós-spike UP
        else:  # crash
            rsi_safe_min, rsi_safe_max = 45.0, 85.0      # V7.8: restaurado V7.3 (drift maduro RSI=80-85 é normal)
            rsi_danger_low, rsi_danger_high = 30.0, 92.0  # <30 = pós-spike DOWN, >92 = extremo

        # ── Spike distance ──
        candles_since_spike = self._detect_last_spike(df, atr, stype, symbol)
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

        # FILTRO 5 (v4): Exaustão de movimento
        if _is_move_exhausted(df, atr, self.strat.exhaust_lookback, self.strat.exhaust_atr_mult):
            blocks.append("movimento_exausto⚠️")

        # FILTRO 6 (v4): Spike risk model
        idx = self._get_index_number(symbol)
        expected_map = {300: self.strat.spike_risk_expected_300,
                        500: self.strat.spike_risk_expected_500,
                        1000: self.strat.spike_risk_expected_1000}
        spike_risk = _compute_spike_risk(candles_since_spike, expected_map.get(idx, 80))
        if spike_risk > self.strat.spike_risk_max:
            blocks.append(f"SpikeRisk={spike_risk:.2f}>{self.strat.spike_risk_max}⚠️")

        # FILTRO 7 (v4): Bloquear em SIDEWAYS/LOW_ACTIVITY
        if regime == "LOW_ACTIVITY":
            blocks.append(f"regime={regime}")
        elif regime == "SIDEWAYS":
            blocks.append(f"regime={regime}(ADX baixo)")

        if blocks:
            reason = "BLOQUEADO: " + ", ".join(blocks)
            return ("NO_TRADE", None, reason, 0.0)

        # ═══ CONDIÇÕES DE ENTRADA ═══
        # V7.8c: C1+C2 (EMAs) são OBRIGATÓRIAS — definem a tendência
        # Sem tendência correta, RSI/Stoch/Mom não importam
        passes = []
        fails = []

        if stype == "boom":
            direction = "SELL"

            # C1: EMA50 < EMA200 (tendência de baixa) — OBRIGATÓRIO
            if ema50_val < ema200_val:
                passes.append("EMA50<EMA200")
            else:
                info_str = f"spike_dist={candles_since_spike}v, consec={consec_count}{consec_dir}, ema_dist={ema_distance:.1f}ATR, Stoch={stoch_k:.0f}/{stoch_d:.0f}"
                return ("NO_TRADE", None, f"FAIL({stype}→SELL): EMA50>EMA200(tendência_UP⚠️) | {info_str}", 0.0)

            # C2: Preço < EMA50 (abaixo da média rápida) — OBRIGATÓRIO
            if price < ema50_val:
                passes.append("Price<EMA50")
            else:
                info_str = f"spike_dist={candles_since_spike}v, consec={consec_count}{consec_dir}, ema_dist={ema_distance:.1f}ATR, Stoch={stoch_k:.0f}/{stoch_d:.0f}"
                return ("NO_TRADE", None, f"FAIL({stype}→SELL): Price>EMA50(acima_da_média⚠️) | {info_str}", 0.0)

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

            # C1: EMA50 > EMA200 (tendência de alta) — OBRIGATÓRIO
            if ema50_val > ema200_val:
                passes.append("EMA50>EMA200")
            else:
                info_str = f"spike_dist={candles_since_spike}v, consec={consec_count}{consec_dir}, ema_dist={ema_distance:.1f}ATR, Stoch={stoch_k:.0f}/{stoch_d:.0f}"
                return ("NO_TRADE", None, f"FAIL({stype}→BUY): EMA50<EMA200(tendência_DOWN⚠️) | {info_str}", 0.0)

            # C2: Preço > EMA50 (acima da média rápida) — OBRIGATÓRIO
            if price > ema50_val:
                passes.append("Price>EMA50")
            else:
                info_str = f"spike_dist={candles_since_spike}v, consec={consec_count}{consec_dir}, ema_dist={ema_distance:.1f}ATR, Stoch={stoch_k:.0f}/{stoch_d:.0f}"
                return ("NO_TRADE", None, f"FAIL({stype}→BUY): Price<EMA50(abaixo_da_média⚠️) | {info_str}", 0.0)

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

        # V7.7: Confidence-based ao invés de ALL-OR-NOTHING
        # 60% mínimo (3/5 boom, 4/6 crash) — antes ANY fail = NO_TRADE
        if confidence < 0.60:
            reason = f"FAIL({stype}→{direction}): {', '.join(fails)} | OK: {', '.join(passes)} | {info_str}"
            return ("NO_TRADE", None, reason, confidence)

        if fails:
            reason = f"ANTI_SPIKE({stype.upper()}→{direction}): {', '.join(passes)} | WARN: {', '.join(fails)} | {info_str}"
        else:
            reason = f"ANTI_SPIKE({stype.upper()}→{direction}): {', '.join(passes)} | {info_str}"
        return ("ANTI_SPIKE_TREND", direction, reason, confidence)

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        df: pd.DataFrame = None, symbol: str = "") -> Tuple[float, float]:
        """
        Boom/Crash: Hard SL REAL no broker (v4) + TP dinâmico por regime.
        Hard SL = max(ATR × 3.5, maior_spike_recente × 1.2).
        Mantém proteção soft via IA (spike recovery) como segunda camada.
        """
        # ── Regime para TP dinâmico ──
        regime = "NORMAL_TREND"
        if df is not None and len(df) >= 60:
            regime = _detect_market_regime(
                df, self.strat.adx_period, self.strat.atr_period,
                self.strat.adx_sideways, self.strat.adx_strong_trend
            )

        tp_mult = _get_dynamic_tp_multiplier(regime, self.strat.atr_tp_multiplier)
        tp_dist = atr * tp_mult

        # ── Hard SL: max(ATR×3.5, spike_magnitude×1.2) ──
        sl_atr = atr * self.strat.hard_sl_atr_mult

        sl_spike = 0.0
        if df is not None:
            stype = "boom" if direction == "SELL" else "crash"
            spike_mult = self._get_spike_detect_mult(symbol) if symbol else self.strat.spike_candle_atr_mult
            spike_mag = _get_max_recent_spike_magnitude(df, atr, stype, lookback=50, mult=spike_mult)
            if spike_mag > 0:
                sl_spike = spike_mag * self.strat.hard_sl_spike_mult

        hard_sl_dist = max(sl_atr, sl_spike)

        if direction == "SELL":
            return (price + hard_sl_dist, price - tp_dist)
        else:
            return (price - hard_sl_dist, price + tp_dist)

    def sl_dist_for_lot(self, atr: float) -> float:
        """Distância de SL para cálculo de lote (usa hard SL mult)."""
        return atr * self.strat.hard_sl_atr_mult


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

    def _get_spike_detect_mult(self, symbol: str) -> float:
        """Retorna multiplicador de detecção de spike por índice."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_detect_mult_300
        elif idx == 500:
            return self.strat.spike_detect_mult_500
        return self.strat.spike_detect_mult_1000

    def _get_spike_catch_min_risk(self, symbol: str) -> float:
        """Retorna spike catch min risk por índice (V8: per-index)."""
        idx = self._get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_catch_min_risk_300
        elif idx == 1000:
            return self.strat.spike_catch_min_risk_1000
        return self.strat.spike_catch_min_risk  # 500 = default

    def _detect_recent_spike(self, df: pd.DataFrame, atr: float, stype: str,
                             symbol: str = "") -> Tuple[bool, int]:
        """Detecta spike recente usando detecção melhorada (v4: corpo+wick+range)."""
        mult = self._get_spike_detect_mult(symbol) if symbol else self.strat.spike_candle_atr_mult
        candles_since = _detect_last_spike_enhanced(df, atr, stype, mult)
        return (candles_since < 999, candles_since)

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

        spike_found, candles_since = self._detect_recent_spike(df, atr, stype, symbol)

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

        # ── FILTROS IGUAIS AO ANTI-SPIKE (v4: DriftRiding era permissivo demais) ──

        # RSI danger zones (mesmo limites Anti-Spike)
        if rsi > self.strat.rsi_danger_high:
            return ("NO_TRADE", None,
                    f"DR_RSI={rsi:.0f}>={self.strat.rsi_danger_high:.0f}⚠️spike", 0.0)
        if rsi < self.strat.rsi_danger_low:
            return ("NO_TRADE", None,
                    f"DR_RSI={rsi:.0f}<={self.strat.rsi_danger_low:.0f}⚠️spike", 0.0)

        # Velas consecutivas contra-drift (spike iminente)
        price = df["close"].iloc[-1]
        consec_count, consec_dir = 0, ""
        closes = df["close"].values
        if len(closes) >= 2:
            d = "up" if closes[-1] > closes[-2] else "down"
            count = 1
            for i in range(len(closes) - 2, 0, -1):
                dd = "up" if closes[i] > closes[i - 1] else "down"
                if dd == d:
                    count += 1
                else:
                    break
            consec_count, consec_dir = count, d
        max_consec = self.strat.max_consecutive_same_dir
        if stype == "boom" and consec_dir == "up" and consec_count >= max_consec:
            return ("NO_TRADE", None,
                    f"DR_{consec_count}velas_UP⚠️spike_boom", 0.0)
        if stype == "crash" and consec_dir == "down" and consec_count >= max_consec:
            return ("NO_TRADE", None,
                    f"DR_{consec_count}velas_DOWN⚠️spike_crash", 0.0)

        # EMA distance (preço muito longe = anômalo)
        ema50_val = df["close"].ewm(span=50, adjust=False).mean().iloc[-1]
        ema_distance = abs(price - ema50_val) / atr if atr > 0 else 0
        if ema_distance > self.strat.max_ema_distance_atr:
            return ("NO_TRADE", None,
                    f"DR_dist_EMA={ema_distance:.1f}ATR⚠️esticado", 0.0)

        # Spike risk model (CRÍTICO: bloqueia quando spike está overdue)
        expected_map = {300: self.strat.spike_risk_expected_300,
                        500: self.strat.spike_risk_expected_500,
                        1000: self.strat.spike_risk_expected_1000}
        spike_risk = _compute_spike_risk(candles_since, expected_map.get(idx_number, 80))
        if spike_risk > self.strat.spike_risk_max:
            return ("NO_TRADE", None,
                    f"DR_SpikeRisk={spike_risk:.2f}>{self.strat.spike_risk_max}⚠️", 0.0)

        # ── Regime + Exaustão (v4) ──
        regime = _detect_market_regime(
            df, self.strat.adx_period, self.strat.atr_period,
            self.strat.adx_sideways, self.strat.adx_strong_trend
        )
        if regime == "LOW_ACTIVITY":
            return ("NO_TRADE", None, f"DR_regime={regime}", 0.0)
        if regime == "SIDEWAYS":
            return ("NO_TRADE", None, f"DR_regime={regime}(ADX baixo)", 0.0)

        if _is_move_exhausted(df, atr, self.strat.exhaust_lookback, self.strat.exhaust_atr_mult):
            return ("NO_TRADE", None, "DR_movimento_exausto", 0.0)

        # Threshold dinâmico por regime
        min_conf = _get_dynamic_confidence_threshold("drift_ride", regime, self._MIN_CONFIDENCE)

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
            # V7.8: RSI zona segura para SELL restaurado V7.3 [15-55]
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
            # V7.8: RSI zona segura para BUY restaurado V7.3 [45-85]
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

        if confidence >= min_conf:
            return ("DRIFT_RIDE", direction, full_reason, confidence)

        return ("NO_TRADE", None,
                f"DriftConf insuf {stype}({direction}): {confidence:.2f}<{min_conf:.2f} — {reason_str}", confidence)

    def evaluate_spike_catch(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        """
        V7.16: SPIKE CATCHER melhorado com confluência multi-sinal.

        Melhorias baseadas nas melhores estratégias documentadas pela comunidade:
        1. RSI Divergência — preço faz novo extremo, RSI não confirma (FORTE)
        2. Stochastic Crossover — K cruzando D em zona extrema (não apenas zona)
        3. Padrões de vela reversal — Pin Bar, Engolfo, Doji
        4. Bollinger Band Squeeze — bandas comprimindo = spike próximo
        5. Sessão europeia — horário de pico de spikes (07-13 UTC)
        6. EMA50 distance como sinal positivo (preço afastado = drift esticado)
        """
        if not self.strat.spike_catch_enabled:
            return ("NO_TRADE", None, "SpikeCatch desativado", 0.0)

        stype = _classify_synthetic(symbol)
        if stype not in ("boom", "crash"):
            return ("NO_TRADE", None, f"Não é Boom/Crash: {symbol}", 0.0)
        if len(df) < 60:
            return ("NO_TRADE", None, "Dados insuficientes", 0.0)

        ind = _compute_base_indicators(df, self._EMA_SPANS, self._RSI_PERIOD)
        ema_fast = ind[f"ema{self._EMA_SPANS[0]}"]
        ema_mid = ind[f"ema{self._EMA_SPANS[1]}"]
        ema_slow = ind[f"ema{self._EMA_SPANS[2]}"]
        rsi = ind["rsi"]
        macd_hist = ind["macd_hist"]
        bb_pos = ind["bb_position"]
        atr = ind["atr"]

        if atr <= 0 or pd.isna(atr):
            return ("NO_TRADE", None, "ATR inválido", 0.0)

        # V7.16: Stochastic estendido com crossover detection
        stoch_k, stoch_d, stoch_k_prev, stoch_d_prev = _compute_stochastic_extended(df, 5, 3)
        spike_found, candles_since = self._detect_recent_spike(df, atr, stype, symbol)

        # ── REQUISITO 1: Spike deve estar OVERDUE ──
        idx_number = self._get_index_number(symbol)
        expected_map = {300: self.strat.spike_risk_expected_300,
                        500: self.strat.spike_risk_expected_500,
                        1000: self.strat.spike_risk_expected_1000}
        spike_risk = _compute_spike_risk(candles_since, expected_map.get(idx_number, 80))

        min_risk = self._get_spike_catch_min_risk(symbol)
        if spike_risk < min_risk:
            return ("NO_TRADE", None,
                    f"SC_SpikeRisk={spike_risk:.2f}<{min_risk}(baixo)", 0.0)

        # ── REQUISITO 2: Regime deve ser ativo (não lateral/morto) ──
        regime = _detect_market_regime(
            df, self.strat.adx_period, self.strat.atr_period,
            self.strat.adx_sideways, self.strat.adx_strong_trend
        )
        if regime in ("LOW_ACTIVITY", "SIDEWAYS"):
            return ("NO_TRADE", None, f"SC_regime={regime}", 0.0)

        # V7.16: Novos sinais
        has_divergence, div_strength = _detect_rsi_divergence(df, self._RSI_PERIOD, 20, stype)
        has_reversal_candle, candle_pattern = _detect_reversal_candle(df, atr, stype)
        is_squeezing, squeeze_ratio = _detect_bb_squeeze(df)
        is_euro_session = _is_european_session()

        # EMA50 distance (usa EMA34 que é nosso slow span como proxy de EMA50)
        ema_distance_atr = abs(ind["price"] - ema_slow) / atr if atr > 0 else 0

        # ── SCORING: Confluência multi-sinal ──
        confidence = 0.0
        reasons = []

        if stype == "boom":
            catch_direction = "BUY"

            # ── SINAL 1: EMAs descendentes (drift DOWN forte) ──
            if ema_fast < ema_mid < ema_slow:
                confidence += 0.20
                reasons.append("EMAs↓esticado")
            elif ema_fast < ema_mid:
                confidence += 0.10
                reasons.append("EMA5<13")

            # ── SINAL 2: RSI em zona extrema (com 3 níveis por info do usuário) ──
            if rsi <= 12:
                confidence += 0.30
                reasons.append(f"RSI={rsi:.0f}EXTREMO↓")
            elif rsi < 20:
                confidence += 0.25
                reasons.append(f"RSI={rsi:.0f}extremo↓")
            elif rsi < 30:
                confidence += 0.15
                reasons.append(f"RSI={rsi:.0f}baixo")
            elif rsi > 55:
                confidence -= 0.10
                reasons.append(f"RSI={rsi:.0f}alto(drift fraco)")

            # ── SINAL 3: RSI DIVERGÊNCIA (NOVO V7.16 - o mais poderoso) ──
            if has_divergence:
                confidence += 0.30
                reasons.append(f"DIV_RSI↑(str={div_strength:.2f})")

            # ── SINAL 4: Stochastic com CROSSOVER (MELHORADO V7.16) ──
            stoch_cross_up = stoch_k_prev < stoch_d_prev and stoch_k > stoch_d
            if stoch_k < 20 and stoch_cross_up:
                # Crossover bullish em zona oversold = sinal forte
                confidence += 0.25
                reasons.append(f"Stoch={stoch_k:.0f}×D↑(cross)")
            elif stoch_k < 20:
                confidence += 0.10
                reasons.append(f"Stoch={stoch_k:.0f}oversold")
            elif stoch_cross_up and stoch_k < 40:
                confidence += 0.15
                reasons.append(f"Stoch={stoch_k:.0f}×D↑")

            # ── SINAL 5: MACD esgotando ──
            if macd_hist < 0:
                confidence += 0.10
                reasons.append("MACD↓(esgotando)")

            # ── SINAL 6: BB Squeeze (NOVO V7.16) ──
            if is_squeezing:
                confidence += 0.10
                reasons.append(f"BB_squeeze({squeeze_ratio:.2f})")
            elif bb_pos < 0.20:
                confidence += 0.10
                reasons.append(f"BB={bb_pos:.2f}↓extremo")

            # ── SINAL 7: Padrão de vela reversal (NOVO V7.16) ──
            if has_reversal_candle:
                confidence += 0.15
                reasons.append(f"Vela:{candle_pattern}")

            # ── SINAL 8: EMA distance positiva (NOVO V7.16) ──
            if ema_distance_atr >= 5.0:
                confidence += 0.10
                reasons.append(f"EMA_dist={ema_distance_atr:.1f}ATR(esticado)")

        elif stype == "crash":
            catch_direction = "SELL"

            # ── SINAL 1: EMAs ascendentes (drift UP forte) ──
            if ema_fast > ema_mid > ema_slow:
                confidence += 0.20
                reasons.append("EMAs↑esticado")
            elif ema_fast > ema_mid:
                confidence += 0.10
                reasons.append("EMA5>13")

            # ── SINAL 2: RSI em zona extrema (3 níveis: 70, 85, 95) ──
            if rsi >= 95:
                confidence += 0.30
                reasons.append(f"RSI={rsi:.0f}EXTREMO↑")
            elif rsi > 85:
                confidence += 0.25
                reasons.append(f"RSI={rsi:.0f}extremo↑")
            elif rsi > 70:
                confidence += 0.15
                reasons.append(f"RSI={rsi:.0f}alto")
            elif rsi < 45:
                confidence -= 0.10
                reasons.append(f"RSI={rsi:.0f}baixo(drift fraco)")

            # ── SINAL 3: RSI DIVERGÊNCIA (NOVO V7.16) ──
            if has_divergence:
                confidence += 0.30
                reasons.append(f"DIV_RSI↓(str={div_strength:.2f})")

            # ── SINAL 4: Stochastic com CROSSOVER (MELHORADO V7.16) ──
            stoch_cross_down = stoch_k_prev > stoch_d_prev and stoch_k < stoch_d
            if stoch_k > 80 and stoch_cross_down:
                confidence += 0.25
                reasons.append(f"Stoch={stoch_k:.0f}×D↓(cross)")
            elif stoch_k > 80:
                confidence += 0.10
                reasons.append(f"Stoch={stoch_k:.0f}overbought")
            elif stoch_cross_down and stoch_k > 60:
                confidence += 0.15
                reasons.append(f"Stoch={stoch_k:.0f}×D↓")

            # ── SINAL 5: MACD esgotando ──
            if macd_hist > 0:
                confidence += 0.10
                reasons.append("MACD↑(esgotando)")

            # ── SINAL 6: BB Squeeze (NOVO V7.16) ──
            if is_squeezing:
                confidence += 0.10
                reasons.append(f"BB_squeeze({squeeze_ratio:.2f})")
            elif bb_pos > 0.80:
                confidence += 0.10
                reasons.append(f"BB={bb_pos:.2f}↑extremo")

            # ── SINAL 7: Padrão de vela reversal (NOVO V7.16) ──
            if has_reversal_candle:
                confidence += 0.15
                reasons.append(f"Vela:{candle_pattern}")

            # ── SINAL 8: EMA distance positiva (NOVO V7.16) ──
            if ema_distance_atr >= 5.0:
                confidence += 0.10
                reasons.append(f"EMA_dist={ema_distance_atr:.1f}ATR(esticado)")

        else:
            return ("NO_TRADE", None, f"Tipo desconhecido: {stype}", 0.0)

        # ── BONUS comuns ──
        # Spike risk alto = mais certeza
        if spike_risk > 2.0:
            confidence += 0.15
            reasons.append(f"SR={spike_risk:.1f}(muito_alto)")
        elif spike_risk > 1.5:
            confidence += 0.10
            reasons.append(f"SR={spike_risk:.1f}(alto)")

        # Sessão europeia = pico de spikes
        if is_euro_session:
            confidence += 0.05
            reasons.append("Sessão_EU")

        reason_str = ", ".join(reasons) if reasons else "sem sinais"
        full_reason = (f"SPIKE_CATCH({stype.upper()}→{catch_direction}): {reason_str}"
                       f" | SR={spike_risk:.2f}, Stoch={stoch_k:.0f}/{stoch_d:.0f}")

        min_conf = self.strat.spike_catch_min_confidence
        if confidence >= min_conf:
            return ("SPIKE_CATCH", catch_direction, full_reason, confidence)

        return ("NO_TRADE", None,
                f"SC_conf insuf {stype}({catch_direction}): {confidence:.2f}<{min_conf:.2f} — {reason_str}", confidence)


# ═══════════════════════════ Coordenador Boom/Crash ═════════════════════════

class BoomCrashEngine:
    """
    Coordenador Boom/Crash com DUAS estratégias complementares:

    1. Anti-Spike (pós-spike): Entra COM o drift após spike recente.
       Segura, conservadora, $1 target.
    2. SpikeCatcher (pré-spike): Entra CONTRA o drift quando spike está overdue.
       Mais agressiva, $3 target, lucra com o spike em si.

    DriftRiding DESABILITADO como fallback: análise mostrou que 100% dos losses
    vieram de DriftRiding entrando quando AntiSpike bloqueava (corretamente).

    Fluxo:
    1. Anti-Spike → condições pós-spike perfeitas → entra COM drift
    2. SpikeCatcher → spike overdue + drift esticado → entra CONTRA drift
    3. Ambas falham → NO_TRADE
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
        """AntiSpike (pós-spike) ou SpikeCatcher (pré-spike)."""
        # 1. Tentar Anti-Spike (pós-spike, COM o drift)
        strat, direction, reason, conf = self._anti_spike.evaluate(symbol, df)
        if strat != "NO_TRADE":
            logger.info("[BoomCrash] %s → ANTI_SPIKE selecionada (conf=%.2f)", symbol, conf)
            return (strat, direction, reason, conf)

        anti_spike_reason = reason

        # 2. Tentar SpikeCatcher (pré-spike, CONTRA o drift)
        strat3, direction3, reason3, conf3 = self._drift_ride.evaluate_spike_catch(symbol, df)
        if strat3 != "NO_TRADE":
            logger.info("[BoomCrash] %s → SPIKE_CATCH selecionada (conf=%.2f) [AS: %s]",
                        symbol, conf3, anti_spike_reason[:80])
            return (strat3, direction3, reason3, conf3)

        # 3. Ambas falharam → NO_TRADE
        sc_info = reason3[:60]
        combined = f"AS:{anti_spike_reason[:60]} | SC:{sc_info}"
        return ("NO_TRADE", None, combined, max(conf, conf3))

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        df: pd.DataFrame = None, symbol: str = "") -> Tuple[float, float]:
        """SL/TP delegado para Anti-Spike (mesmos parâmetros para ambas)."""
        return self._anti_spike.calculate_sl_tp(direction, price, atr, df, symbol)

    def sl_dist_for_lot(self, atr: float) -> float:
        """Distância fictícia de SL para cálculo de lote (delegado)."""
        return self._anti_spike.sl_dist_for_lot(atr)


# ═══════════════════════════ Volatility Multi-Strategy Engine (V7) ══════════

class VolatilityEngine:
    """
    Multi-Strategy Adaptive Engine para Volatility Indices (Vol 50, 75, 100).

    4 estratégias comprovadas:
    1. TREND_PULLBACK (principal): Price toca EMA50 em tendência confirmada
    2. BREAKOUT: Rompe high/low de 10 velas com EMAs alinhadas
    3. MEAN_REVERSION: RSI extremo + BB toque (apenas SIDEWAYS, ADX<25)
    4. VOL_EXPANSION: ATR > 1.5× média + tendência = movimentos fortes

    Strategy Selector:
    - STRONG_TREND → Trend Pullback
    - HIGH_VOLATILITY → Breakout
    - SIDEWAYS → Mean Reversion
    - LOW_ACTIVITY → NO_TRADE

    A/B Test: Rastreia win_rate, profit_factor por estratégia.
    """

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics
        self.strat = self.cfg.volatility_strategy
        # A/B Test: performance por estratégia
        self._strategy_stats: Dict[str, Dict] = {
            "VOL_TREND_PULLBACK": {"wins": 0, "losses": 0, "total_profit": 0.0},
            "VOL_BREAKOUT": {"wins": 0, "losses": 0, "total_profit": 0.0},
            "VOL_MEAN_REVERT": {"wins": 0, "losses": 0, "total_profit": 0.0},
            "VOL_EXPANSION": {"wins": 0, "losses": 0, "total_profit": 0.0},
        }
        # Symbol atualmente sendo avaliado (setado em evaluate())
        self._current_symbol: str = ""

    @staticmethod
    def _is_v100(symbol: str) -> bool:
        """Retorna True se é Volatility 100 Index."""
        return "100" in symbol and "volatility" in symbol.lower()

    def _p(self, base_attr: str) -> float:
        """
        Retorna parâmetro ajustado para V100 se aplicável, senão V75/default.
        Busca v100_<base_attr> no strat; se não existir, retorna o base.
        Ex: _p('tp_sl_atr') → retorna v100_tp_sl_atr se V100, senão tp_sl_atr.
        """
        if self._is_v100(self._current_symbol):
            v100_attr = f"v100_{base_attr}"
            if hasattr(self.strat, v100_attr):
                return getattr(self.strat, v100_attr)
        return getattr(self.strat, base_attr)

    def record_strategy_result(self, strategy: str, result: str, profit: float = 0.0) -> None:
        """Registra resultado de trade para A/B test."""
        if strategy in self._strategy_stats:
            stats = self._strategy_stats[strategy]
            if result == "win":
                stats["wins"] += 1
            else:
                stats["losses"] += 1
            stats["total_profit"] += profit

    def _get_strategy_win_rate(self, strategy: str) -> float:
        """Retorna win rate da estratégia (0-1)."""
        stats = self._strategy_stats.get(strategy, {})
        total = stats.get("wins", 0) + stats.get("losses", 0)
        if total < 5:  # mínimo 5 trades para avaliar
            return 0.50  # neutro
        return stats["wins"] / total

    # ── Indicadores expandidos ──────────────────────────────────────────

    def _compute_indicators(self, df: pd.DataFrame) -> dict:
        """Calcula todos os indicadores necessários para as 4 estratégias."""
        close = df["close"]
        high = df["high"]
        low = df["low"]

        # EMAs para Trend Pullback (50, 200)
        ema50 = close.ewm(span=self.strat.tp_ema_fast, adjust=False).mean()
        ema200 = close.ewm(span=self.strat.tp_ema_slow, adjust=False).mean()

        # EMAs para Breakout (20, 50)
        ema20 = close.ewm(span=self.strat.bo_ema_fast, adjust=False).mean()
        ema50_bo = close.ewm(span=self.strat.bo_ema_slow, adjust=False).mean()

        # RSI 14
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(self.strat.rsi_period).mean()
        loss_s = (-delta.where(delta < 0, 0.0)).rolling(self.strat.rsi_period).mean()
        rs = gain / loss_s.replace(0, np.nan)
        rsi_series = 100 - (100 / (1 + rs))

        # ATR 14
        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs()
        ], axis=1).max(axis=1)
        atr_series = tr.rolling(14).mean()

        # ADX
        adx = _compute_adx(df, self.strat.adx_period)

        # Bollinger Bands
        sma20 = close.rolling(self.strat.bb_period).mean()
        std20 = close.rolling(self.strat.bb_period).std()
        bb_upper = sma20 + self.strat.bb_std * std20
        bb_lower = sma20 - self.strat.bb_std * std20
        bb_width = bb_upper - bb_lower
        bb_position = (close - bb_lower) / bb_width.replace(0, np.nan)

        # Breakout levels (10-bar high/low)
        lookback = self.strat.bo_lookback
        high_10 = high.rolling(lookback).max()
        low_10 = low.rolling(lookback).min()

        # ATR médio (50 barras) para Vol Expansion
        atr_avg_50 = atr_series.rolling(50).mean()

        # MACD (para confirmação)
        ema_f = close.ewm(span=12, adjust=False).mean()
        ema_s = close.ewm(span=26, adjust=False).mean()
        macd_line = ema_f - ema_s
        macd_signal = macd_line.ewm(span=9, adjust=False).mean()
        macd_hist = macd_line - macd_signal

        price = close.iloc[-1]
        atr = atr_series.iloc[-1] if not pd.isna(atr_series.iloc[-1]) else 0.0

        # V7.15: MACD crossover detection para entrada em reversão
        macd_hist_curr = macd_hist.iloc[-1] if not pd.isna(macd_hist.iloc[-1]) else 0.0
        macd_hist_prev = macd_hist.iloc[-2] if len(macd_hist) > 1 and not pd.isna(macd_hist.iloc[-2]) else 0.0
        # Crossover bullish: hist era negativo, agora positivo (MACD cruzou acima signal)
        macd_cross_up = macd_hist_prev < 0 and macd_hist_curr > 0
        # Crossover bearish: hist era positivo, agora negativo
        macd_cross_down = macd_hist_prev > 0 and macd_hist_curr < 0

        # V7.15: RSI history para detectar saída de zona extrema
        rsi_curr = rsi_series.iloc[-1] if not pd.isna(rsi_series.iloc[-1]) else 50.0
        rsi_prev = rsi_series.iloc[-2] if len(rsi_series) > 1 and not pd.isna(rsi_series.iloc[-2]) else 50.0
        rsi_min_5 = rsi_series.iloc[-5:].min() if len(rsi_series) >= 5 else rsi_curr
        rsi_max_5 = rsi_series.iloc[-5:].max() if len(rsi_series) >= 5 else rsi_curr
        if pd.isna(rsi_min_5):
            rsi_min_5 = rsi_curr
        if pd.isna(rsi_max_5):
            rsi_max_5 = rsi_curr

        return {
            "price": price,
            "ema50": ema50.iloc[-1],
            "ema200": ema200.iloc[-1],
            "ema20": ema20.iloc[-1],
            "ema50_bo": ema50_bo.iloc[-1],
            "rsi": rsi_curr,
            "rsi_prev": rsi_prev,
            "rsi_min_5": rsi_min_5,
            "rsi_max_5": rsi_max_5,
            "atr": atr,
            "adx": adx,
            "bb_pos": bb_position.iloc[-1] if not pd.isna(bb_position.iloc[-1]) else 0.5,
            "bb_upper": bb_upper.iloc[-1] if not pd.isna(bb_upper.iloc[-1]) else price,
            "bb_lower": bb_lower.iloc[-1] if not pd.isna(bb_lower.iloc[-1]) else price,
            "bb_mid": sma20.iloc[-1] if not pd.isna(sma20.iloc[-1]) else price,
            "high_10": high_10.iloc[-1] if not pd.isna(high_10.iloc[-1]) else price,
            "low_10": low_10.iloc[-1] if not pd.isna(low_10.iloc[-1]) else price,
            "high_10_prev": high_10.iloc[-2] if len(high_10) > 1 and not pd.isna(high_10.iloc[-2]) else price,
            "low_10_prev": low_10.iloc[-2] if len(low_10) > 1 and not pd.isna(low_10.iloc[-2]) else price,
            "atr_avg_50": atr_avg_50.iloc[-1] if not pd.isna(atr_avg_50.iloc[-1]) else atr,
            "macd_hist": macd_hist_curr,
            "macd_hist_prev": macd_hist_prev,
            "macd_cross_up": macd_cross_up,
            "macd_cross_down": macd_cross_down,
            "close_prev": close.iloc[-2] if len(close) > 1 else price,
        }

    # ── Strategy 0: REVERSAL (V7.15 — PRIORIDADE MÁXIMA) ──────────────

    def _eval_reversal(self, ind: dict) -> Tuple[Optional[str], str, float]:
        """
        V7.15b: Reversal — Entrada em reversão de zona extrema.
        BUY: RSI estava <25 nas últimas 5 velas + MACD crossover bullish + RSI subindo
        SELL: RSI estava >75 nas últimas 5 velas + MACD crossover bearish + RSI descendo
        V7.15b fix: Aceita RSI>=15 (era 20) + detecta recuperação intra-vela via rsi > rsi_min_5+5
        """
        rsi = ind["rsi"]
        rsi_prev = ind["rsi_prev"]
        rsi_min_5 = ind["rsi_min_5"]
        rsi_max_5 = ind["rsi_max_5"]
        macd_cross_up = ind["macd_cross_up"]
        macd_cross_down = ind["macd_cross_down"]
        macd_hist = ind["macd_hist"]
        macd_hist_prev = ind["macd_hist_prev"]
        price = ind["price"]
        ema50 = ind["ema50"]

        # ── BUY REVERSAL: Saída de oversold ──
        # RSI esteve <= 25 recentemente (últimas 5 velas M5)
        if rsi_min_5 <= 25:
            # V7.15b: RSI subindo = rsi > rsi_prev (cross-candle) OU rsi > rsi_min_5 + 5 (intra-candle recovery)
            rsi_recovering = (rsi > rsi_prev) or (rsi > rsi_min_5 + 5)
            # V7.15b: Range 15-50 (era 20-50) para capturar reversões mais cedo
            if 15 <= rsi <= 50 and rsi_recovering:
                # MACD confirma: crossover bullish OU melhorando (ficando menos negativo)
                macd_improving = macd_hist > macd_hist_prev
                if macd_cross_up or macd_improving:
                    conf = 0.0
                    reasons = []
                    conf += 0.30
                    reasons.append(f"RSI_min5={rsi_min_5:.0f}≤25(oversold)")
                    conf += 0.25
                    reasons.append(f"RSI={rsi:.0f}↑(de min={rsi_min_5:.0f},prev={rsi_prev:.0f})")
                    if macd_cross_up:
                        conf += 0.25
                        reasons.append("MACD_CROSS↑")
                    else:
                        conf += 0.15
                        reasons.append(f"MACD_improving({macd_hist:.1f}>{macd_hist_prev:.1f})")
                    # Bônus: preço ainda abaixo da EMA50 (compra barata)
                    if price < ema50:
                        conf += 0.10
                        reasons.append("Price<EMA50(desconto)")
                    # Bônus: MACD cruzou E está melhorando
                    if macd_cross_up and macd_improving:
                        conf += 0.05
                        reasons.append("MACD_double_confirm")
                    return ("BUY", f"REVERSAL: {', '.join(reasons)}", conf)
                return (None, f"REV_BUY: RSI_min5={rsi_min_5:.0f}≤25 RSI={rsi:.0f}↑ mas MACD não confirma(hist={macd_hist:.1f})", 0.0)
            if rsi > 50:
                return (None, f"REV_BUY: RSI_min5={rsi_min_5:.0f}≤25 mas RSI={rsi:.0f}>50(tarde demais)", 0.0)
            return (None, f"REV_BUY: RSI_min5={rsi_min_5:.0f}≤25 RSI={rsi:.0f} prev={rsi_prev:.0f} min5={rsi_min_5:.0f}(aguardando recuperação)", 0.0)

        # ── SELL REVERSAL: Saída de overbought ──
        if rsi_max_5 >= 75:
            # V7.15b: RSI descendo = rsi < rsi_prev (cross-candle) OU rsi < rsi_max_5 - 5 (intra-candle)
            rsi_declining = (rsi < rsi_prev) or (rsi < rsi_max_5 - 5)
            if 50 <= rsi <= 85 and rsi_declining:
                macd_declining = macd_hist < macd_hist_prev
                if macd_cross_down or macd_declining:
                    conf = 0.0
                    reasons = []
                    conf += 0.30
                    reasons.append(f"RSI_max5={rsi_max_5:.0f}≥75(overbought)")
                    conf += 0.25
                    reasons.append(f"RSI={rsi:.0f}↓(de max={rsi_max_5:.0f},prev={rsi_prev:.0f})")
                    if macd_cross_down:
                        conf += 0.25
                        reasons.append("MACD_CROSS↓")
                    else:
                        conf += 0.15
                        reasons.append(f"MACD_declining({macd_hist:.1f}<{macd_hist_prev:.1f})")
                    if price > ema50:
                        conf += 0.10
                        reasons.append("Price>EMA50(prêmio)")
                    if macd_cross_down and macd_declining:
                        conf += 0.05
                        reasons.append("MACD_double_confirm")
                    return ("SELL", f"REVERSAL: {', '.join(reasons)}", conf)
                return (None, f"REV_SELL: RSI_max5={rsi_max_5:.0f}≥75 RSI={rsi:.0f}↓ mas MACD não confirma(hist={macd_hist:.1f})", 0.0)
            if rsi < 50:
                return (None, f"REV_SELL: RSI_max5={rsi_max_5:.0f}≥75 mas RSI={rsi:.0f}<50(tarde demais)", 0.0)
            return (None, f"REV_SELL: RSI_max5={rsi_max_5:.0f}≥75 RSI={rsi:.0f} prev={rsi_prev:.0f} max5={rsi_max_5:.0f}(aguardando queda)", 0.0)

        return (None, f"REV: RSI_min5={rsi_min_5:.0f}>25, RSI_max5={rsi_max_5:.0f}<75 (sem extremo recente)", 0.0)

    # ── Strategy 1: TREND PULLBACK ─────────────────────────────────────

    def _eval_trend_pullback(self, ind: dict) -> Tuple[Optional[str], str, float]:
        """
        Trend Pullback: Price toca EMA50 durante tendência confirmada.
        BUY: EMA50>EMA200, Price≈EMA50, RSI 45-65, ADX>20
        SELL: EMA50<EMA200, Price≈EMA50, RSI 35-55, ADX>20
        V8: Parâmetros V100 diferenciados via _p().
        """
        price = ind["price"]
        ema50 = ind["ema50"]
        ema200 = ind["ema200"]
        rsi = ind["rsi"]
        adx = ind["adx"]
        atr = ind["atr"]

        tp_adx_min = self._p("tp_adx_min")
        tp_ema_touch = self._p("tp_ema_touch_atr_mult")
        tp_rsi_buy_min = self._p("tp_rsi_buy_min")
        tp_rsi_buy_max = self._p("tp_rsi_buy_max")
        tp_rsi_sell_min = self._p("tp_rsi_sell_min")
        tp_rsi_sell_max = self._p("tp_rsi_sell_max")

        if atr <= 0 or adx < tp_adx_min:
            return (None, f"TP: ADX={adx:.0f}<{tp_adx_min}", 0.0)

        # Price deve estar perto da EMA50 (dentro de touch×ATR)
        ema_dist = abs(price - ema50) / atr if atr > 0 else 999
        if ema_dist > tp_ema_touch:
            return (None, f"TP: dist_EMA50={ema_dist:.1f}ATR>{tp_ema_touch}", 0.0)

        # BUY setup
        if ema50 > ema200:
            # V7.12: MACD momentum guard — MACD negativo forte = queda real, NÃO pullback
            # Vol 75 fez BUY com EMA50>200 mas MACD=-98 (crash em andamento)
            if ind["macd_hist"] < 0 and ind.get("macd_hist_prev", 0) < ind["macd_hist"]:
                pass  # MACD negativo mas melhorando → pode ser pullback válido
            elif ind["macd_hist"] < 0 and price < ema50:
                return (None, f"TP_BUY: MACD={ind['macd_hist']:.1f}<0 + Price<EMA50 (queda, não pullback)", 0.0)
            if tp_rsi_buy_min <= rsi <= tp_rsi_buy_max:
                # Price deve estar tocando EMA50 por baixo (pullback de alta)
                if price >= ema50 - atr * tp_ema_touch:
                    conf = 0.0
                    reasons = []
                    # Scoring
                    conf += 0.30  # EMA50 > EMA200
                    reasons.append(f"EMA50>200")
                    conf += 0.25  # Price touch EMA50
                    reasons.append(f"Touch_EMA50(dist={ema_dist:.1f}ATR)")
                    conf += 0.20  # RSI in zone
                    reasons.append(f"RSI={rsi:.0f}✓[{tp_rsi_buy_min:.0f}-{tp_rsi_buy_max:.0f}]")
                    if adx > self.strat.adx_strong_trend:
                        conf += 0.15
                        reasons.append(f"ADX={adx:.0f}(strong)")
                    else:
                        conf += 0.10
                        reasons.append(f"ADX={adx:.0f}")
                    if ind["macd_hist"] > 0:
                        conf += 0.10
                        reasons.append("MACD+")
                    return ("BUY", f"TREND_PB: {', '.join(reasons)}", conf)
            return (None, f"TP_BUY: RSI={rsi:.0f}fora[{tp_rsi_buy_min:.0f}-{tp_rsi_buy_max:.0f}]", 0.0)

        # SELL setup
        if ema50 < ema200:
            # V7.12: MACD momentum guard — MACD positivo forte = alta real, NÃO pullback
            if ind["macd_hist"] > 0 and ind.get("macd_hist_prev", 0) > ind["macd_hist"]:
                pass  # MACD positivo mas caindo → pode ser pullback válido
            elif ind["macd_hist"] > 0 and price > ema50:
                return (None, f"TP_SELL: MACD={ind['macd_hist']:.1f}>0 + Price>EMA50 (alta, não pullback)", 0.0)
            if tp_rsi_sell_min <= rsi <= tp_rsi_sell_max:
                if price <= ema50 + atr * tp_ema_touch:
                    conf = 0.0
                    reasons = []
                    conf += 0.30
                    reasons.append(f"EMA50<200")
                    conf += 0.25
                    reasons.append(f"Touch_EMA50(dist={ema_dist:.1f}ATR)")
                    conf += 0.20
                    reasons.append(f"RSI={rsi:.0f}✓[{tp_rsi_sell_min:.0f}-{tp_rsi_sell_max:.0f}]")
                    if adx > self.strat.adx_strong_trend:
                        conf += 0.15
                        reasons.append(f"ADX={adx:.0f}(strong)")
                    else:
                        conf += 0.10
                        reasons.append(f"ADX={adx:.0f}")
                    if ind["macd_hist"] < 0:
                        conf += 0.10
                        reasons.append("MACD-")
                    return ("SELL", f"TREND_PB: {', '.join(reasons)}", conf)
            return (None, f"TP_SELL: RSI={rsi:.0f}fora[{tp_rsi_sell_min:.0f}-{tp_rsi_sell_max:.0f}]", 0.0)

        return (None, f"TP: EMAs cruzadas (EMA50≈EMA200)", 0.0)

    # ── Strategy 2: BREAKOUT CONTINUATION ──────────────────────────────

    def _eval_breakout(self, ind: dict) -> Tuple[Optional[str], str, float]:
        """
        Breakout: Preço rompe high/low de 10 velas com EMAs alinhadas.
        BUY: Price > High_10_prev, EMA20 > EMA50
        SELL: Price < Low_10_prev, EMA20 < EMA50
        """
        price = ind["price"]
        ema20 = ind["ema20"]
        ema50_bo = ind["ema50_bo"]
        close_prev = ind["close_prev"]
        high_10_prev = ind["high_10_prev"]
        low_10_prev = ind["low_10_prev"]

        # BUY breakout: preço fechou acima da máxima de 10 velas
        # V7.13: Margem mínima de 0.1×ATR para evitar micro-breakouts (678.61>678.59 = ruído)
        atr_bo = ind["atr"]
        min_margin = atr_bo * 0.1 if atr_bo > 0 else 0
        if price > high_10_prev + min_margin and ema20 > ema50_bo:
            # V7.12: MACD momentum guard — não comprar breakout com momentum negativo
            if ind["macd_hist"] < 0 and price < ind["ema50"]:
                return (None, f"BO_BUY: MACD={ind['macd_hist']:.1f}<0 + P<EMA50 (falso breakout)", 0.0)
            conf = 0.0
            reasons = []
            conf += 0.35
            reasons.append(f"Breakout_HIGH({price:.2f}>{high_10_prev:.2f})")
            conf += 0.25
            reasons.append(f"EMA20>50")
            if ind["adx"] > 20:
                conf += 0.15
                reasons.append(f"ADX={ind['adx']:.0f}")
            if ind["macd_hist"] > 0:
                conf += 0.10
                reasons.append("MACD+")
            # Volume surge (se ATR elevado = breakout forte)
            if ind["atr"] > ind["atr_avg_50"] * 1.2:
                conf += 0.10
                reasons.append("ATR_surge")
            return ("BUY", f"BREAKOUT: {', '.join(reasons)}", conf)

        # SELL breakout: preço fechou abaixo da mínima de 10 velas
        if price < low_10_prev - min_margin and ema20 < ema50_bo:
            # V7.12: MACD momentum guard — não vender breakout com momentum positivo
            if ind["macd_hist"] > 0 and price > ind["ema50"]:
                return (None, f"BO_SELL: MACD={ind['macd_hist']:.1f}>0 + P>EMA50 (falso breakout)", 0.0)
            conf = 0.0
            reasons = []
            conf += 0.35
            reasons.append(f"Breakout_LOW({price:.2f}<{low_10_prev:.2f})")
            conf += 0.25
            reasons.append(f"EMA20<50")
            if ind["adx"] > 20:
                conf += 0.15
                reasons.append(f"ADX={ind['adx']:.0f}")
            if ind["macd_hist"] < 0:
                conf += 0.10
                reasons.append("MACD-")
            if ind["atr"] > ind["atr_avg_50"] * 1.2:
                conf += 0.10
                reasons.append("ATR_surge")
            return ("SELL", f"BREAKOUT: {', '.join(reasons)}", conf)

        return (None, f"BO: sem breakout (P={price:.2f}, H10={high_10_prev:.2f}, L10={low_10_prev:.2f})", 0.0)

    # ── Strategy 3: MEAN REVERSION (EXTREMOS) ──────────────────────────

    def _eval_mean_reversion(self, ind: dict) -> Tuple[Optional[str], str, float]:
        """
        Mean Reversion: Apenas em extremos (RSI + BB).
        BUY: RSI < 25, Price ≈ BB lower. SELL: RSI > 75, Price ≈ BB upper.
        BLOQUEADO se ADX > 25 (tendência forte = reversão perigosa).
        BLOQUEADO se ATR expandido > 1.3× média (crash/spike, não reversão).
        """
        rsi = ind["rsi"]
        bb_pos = ind["bb_pos"]
        adx = ind["adx"]

        mr_adx_max = self._p("mr_adx_max")
        mr_rsi_buy = self._p("mr_rsi_buy")
        mr_rsi_sell = self._p("mr_rsi_sell")

        if adx > mr_adx_max:
            return (None, f"MR: ADX={adx:.0f}>{mr_adx_max}(trend forte)", 0.0)

        # V7.3: ATR expandido = crash/spike em andamento, NÃO é reversão
        # Vol 75 perdeu $20 tentando MR durante crash (RSI baixo mas ATR explodindo)
        atr_avg = ind["atr_avg_50"]
        if atr_avg > 0 and ind["atr"] > atr_avg * 1.3:
            atr_ratio = ind["atr"] / atr_avg
            return (None, f"MR: ATR_expandido={atr_ratio:.1f}×(>1.3) crash_em_andamento", 0.0)

        # V7.9b: Filtro de tendência — MR NÃO deve operar contra EMAs
        # Mean Reversion em SIDEWAYS fazia SELL contra uptrend nascente (ADX ainda baixo)
        # Se EMAs mostram tendência clara, MR só opera NA DIREÇÃO da tendência
        ema50 = ind["ema50"]
        ema200 = ind["ema200"]
        price = ind["price"]
        ema_trend_up = ema50 > ema200 and price > ema50
        ema_trend_down = ema50 < ema200 and price < ema50

        # BUY: RSI oversold + BB lower
        if rsi < mr_rsi_buy and bb_pos < self.strat.mr_bb_buy:
            # Bloquear BUY contra downtrend clara
            if ema_trend_down:
                return (None, f"MR: RSI={rsi:.0f} BB={bb_pos:.2f} BUY bloqueado(EMA50<200,P<EMA50)", 0.0)
            conf = 0.0
            reasons = []
            conf += 0.35
            reasons.append(f"RSI={rsi:.0f}<{mr_rsi_buy:.0f}")
            conf += 0.30
            reasons.append(f"BB={bb_pos:.2f}<{self.strat.mr_bb_buy}")
            if adx < 15:
                conf += 0.15
                reasons.append(f"ADX={adx:.0f}(flat)")
            else:
                conf += 0.05
            if ind["macd_hist"] > ind.get("macd_hist_prev", ind["macd_hist"]):
                conf += 0.10
                reasons.append("MACD_turning↑")
            return ("BUY", f"MEAN_REV: {', '.join(reasons)}", conf)

        # SELL: RSI overbought + BB upper
        if rsi > mr_rsi_sell and bb_pos > self.strat.mr_bb_sell:
            # Bloquear SELL contra uptrend clara
            if ema_trend_up:
                return (None, f"MR: RSI={rsi:.0f} BB={bb_pos:.2f} SELL bloqueado(EMA50>200,P>EMA50)", 0.0)
            conf = 0.0
            reasons = []
            conf += 0.35
            reasons.append(f"RSI={rsi:.0f}>{mr_rsi_sell:.0f}")
            conf += 0.30
            reasons.append(f"BB={bb_pos:.2f}>{self.strat.mr_bb_sell}")
            if adx < 15:
                conf += 0.15
                reasons.append(f"ADX={adx:.0f}(flat)")
            else:
                conf += 0.05
            if ind["macd_hist"] < ind.get("macd_hist_prev", ind["macd_hist"]):
                conf += 0.10
                reasons.append("MACD_turning↓")
            return ("SELL", f"MEAN_REV: {', '.join(reasons)}", conf)

        return (None, f"MR: RSI={rsi:.0f} BB={bb_pos:.2f} (não extremo)", 0.0)

    # ── Strategy 4: VOLATILITY EXPANSION ───────────────────────────────

    def _eval_vol_expansion(self, ind: dict) -> Tuple[Optional[str], str, float]:
        """
        Volatility Expansion: ATR >> média = movimento forte em curso.
        Entrar na direção da tendência quando mercado está expandindo.
        """
        atr = ind["atr"]
        atr_avg = ind["atr_avg_50"]
        ema50 = ind["ema50"]
        ema200 = ind["ema200"]
        price = ind["price"]

        if atr_avg <= 0:
            return (None, "VE: ATR_avg inválido", 0.0)

        atr_ratio = atr / atr_avg
        if atr_ratio < self.strat.ve_atr_mult:
            return (None, f"VE: ATR_ratio={atr_ratio:.2f}<{self.strat.ve_atr_mult}", 0.0)

        # Tendência confirmada + expansão
        if ema50 > ema200 and price > ema50:
            conf = 0.0
            reasons = []
            conf += 0.30
            reasons.append(f"ATR_exp={atr_ratio:.2f}×")
            conf += 0.25
            reasons.append("EMA50>200")
            conf += 0.20
            reasons.append("Price>EMA50")
            if ind["macd_hist"] > 0:
                conf += 0.10
                reasons.append("MACD+")
            if ind["adx"] > self.strat.adx_strong_trend:
                conf += 0.15
                reasons.append(f"ADX={ind['adx']:.0f}(strong)")
            return ("BUY", f"VOL_EXP: {', '.join(reasons)}", conf)

        if ema50 < ema200 and price < ema50:
            conf = 0.0
            reasons = []
            conf += 0.30
            reasons.append(f"ATR_exp={atr_ratio:.2f}×")
            conf += 0.25
            reasons.append("EMA50<200")
            conf += 0.20
            reasons.append("Price<EMA50")
            if ind["macd_hist"] < 0:
                conf += 0.10
                reasons.append("MACD-")
            if ind["adx"] > self.strat.adx_strong_trend:
                conf += 0.15
                reasons.append(f"ADX={ind['adx']:.0f}(strong)")
            return ("SELL", f"VOL_EXP: {', '.join(reasons)}", conf)

        return (None, f"VE: ATR_exp={atr_ratio:.2f}× mas EMAs sem tendência", 0.0)

    # ── Strategy Selector ──────────────────────────────────────────────

    def _select_strategy_by_regime(self, regime: str, ind: dict) -> Tuple[str, Optional[str], str, float]:
        """
        V7.15: Seleciona e executa a melhor estratégia para o regime atual.
        REVERSAL é tentado em TODOS os regimes (prioridade máxima).
        STRONG_TREND → Trend Pullback
        HIGH_VOLATILITY (ATR > 1.5× avg) → Breakout → Vol Expansion
        NORMAL_TREND → Trend Pullback → Breakout
        SIDEWAYS → Mean Reversion
        """
        results = []

        # V7.15: REVERSAL — prioridade máxima em qualquer regime
        direction, reason, conf = self._eval_reversal(ind)
        if direction:
            results.append(("VOL_REVERSAL", direction, reason, conf))

        if regime in ("STRONG_TREND", "NORMAL_TREND"):
            # Tentar Trend Pullback primeiro (principal)
            direction, reason, conf = self._eval_trend_pullback(ind)
            if direction:
                results.append(("VOL_TREND_PULLBACK", direction, reason, conf))

            # V8.2: VOL_BREAKOUT desabilitado para V100 (0/3 trades, SL largo, falsos breakouts)
            if not self._is_v100(self._current_symbol):
                direction, reason, conf = self._eval_breakout(ind)
                if direction:
                    results.append(("VOL_BREAKOUT", direction, reason, conf))

            # Se forte: também tentar Vol Expansion
            if regime == "STRONG_TREND":
                direction, reason, conf = self._eval_vol_expansion(ind)
                if direction:
                    results.append(("VOL_EXPANSION", direction, reason, conf))

        elif regime == "SIDEWAYS":
            # Apenas Mean Reversion em SIDEWAYS
            direction, reason, conf = self._eval_mean_reversion(ind)
            if direction:
                results.append(("VOL_MEAN_REVERT", direction, reason, conf))

        else:
            # HIGH_VOLATILITY (detectado via ATR, não ADX)
            # Verificar se ATR está expandido
            atr_ratio = ind["atr"] / ind["atr_avg_50"] if ind["atr_avg_50"] > 0 else 1.0
            if atr_ratio >= self.strat.ve_atr_mult:
                direction, reason, conf = self._eval_vol_expansion(ind)
                if direction:
                    results.append(("VOL_EXPANSION", direction, reason, conf))
                # V8.2: VOL_BREAKOUT desabilitado para V100
                if not self._is_v100(self._current_symbol):
                    direction, reason, conf = self._eval_breakout(ind)
                    if direction:
                        results.append(("VOL_BREAKOUT", direction, reason, conf))
            else:
                # Normal trend fallbacks
                direction, reason, conf = self._eval_trend_pullback(ind)
                if direction:
                    results.append(("VOL_TREND_PULLBACK", direction, reason, conf))
                # V8.2: VOL_BREAKOUT desabilitado para V100
                if not self._is_v100(self._current_symbol):
                    direction, reason, conf = self._eval_breakout(ind)
                    if direction:
                        results.append(("VOL_BREAKOUT", direction, reason, conf))

        if not results:
            # Coleta detalhes de cada estratégia para log
            details = []
            _, rev_r, _ = self._eval_reversal(ind)
            details.append(rev_r[:40])
            _, tp_r, _ = self._eval_trend_pullback(ind)
            details.append(tp_r[:40])
            _, bo_r, _ = self._eval_breakout(ind)
            details.append(bo_r[:40])
            _, mr_r, _ = self._eval_mean_reversion(ind)
            details.append(mr_r[:40])
            return ("NO_TRADE", None,
                    f"Vol sem sinal: regime={regime} | {' | '.join(details)}",
                    0.0)

        # A/B Test: penalizar estratégias com WR < 40%
        for i, (strat, direction, reason, conf) in enumerate(results):
            wr = self._get_strategy_win_rate(strat)
            if wr < 0.40:
                total = self._strategy_stats[strat]["wins"] + self._strategy_stats[strat]["losses"]
                if total >= 10:  # só penalizar com dados suficientes
                    results[i] = (strat, direction, reason, conf * 0.7)

        # Escolher a de maior confiança
        best = max(results, key=lambda x: x[3])
        return best

    # ── Filtros de perda ───────────────────────────────────────────────

    def _check_loss_filters(self, df: pd.DataFrame, ind: dict) -> Optional[str]:
        """
        Filtros para reduzir losses:
        1. ATR mínimo (mercado morto)
        2. Movimento esticado (5 velas > 3×ATR)
        3. Spread alto (via ATR)
        """
        atr = ind["atr"]
        atr_avg = ind["atr_avg_50"]

        # Filtro 1: ATR muito baixo
        if atr_avg > 0 and atr < atr_avg * 0.6:
            return f"ATR_baixo: {atr:.2f} < avg×0.6={atr_avg * 0.6:.2f}"

        # Filtro 2: Movimento esticado
        if _is_move_exhausted(df, atr, lookback=5, mult=4.0):  # V7.7: 3.0→4.0 (3× bloqueava demais)
            return "Movimento_esticado: 5v > 4×ATR"

        return None

    # ── Interface pública (mesma assinatura da versão anterior) ────────

    def evaluate(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        """
        Avalia um símbolo Volatility usando Multi-Strategy Selection (V7).
        Retorna: (strategy_name, direction, reason, confidence)
        V8: Parâmetros ajustados automaticamente para V100 (mais volátil que V75).
        """
        self._current_symbol = symbol  # V8: para _p() retornar params corretos
        if len(df) < 210:  # Precisa de 200+ barras para EMA200
            return ("NO_TRADE", None, f"Dados insuficientes ({len(df)}<210 barras)", 0.0)

        # Regime de mercado
        regime = _detect_market_regime(
            df, self.strat.adx_period, 14,
            self.strat.adx_sideways, self.strat.adx_strong_trend
        )
        if regime == "LOW_ACTIVITY":
            return ("NO_TRADE", None, f"Vol regime={regime} — mercado inativo", 0.0)

        # Calcular todos os indicadores
        ind = self._compute_indicators(df)

        # Filtros de perda
        filter_block = self._check_loss_filters(df, ind)
        if filter_block:
            return ("NO_TRADE", None, f"Vol FILTRO: {filter_block}", 0.0)

        # Selecionar e executar melhor estratégia para o regime
        strategy, direction, reason, confidence = self._select_strategy_by_regime(regime, ind)

        # Threshold mínimo de confiança
        min_conf = 0.40
        if confidence < min_conf and strategy != "NO_TRADE":
            return ("NO_TRADE", None,
                    f"Vol conf_baixa: {strategy} {direction} conf={confidence:.2f}<{min_conf} | {reason}",
                    confidence)

        # V7.15: Filtro RSI overbought/oversold para Volatility indices
        # V7.4b original: 80/20. V7.15: 70/30 (evitar entrar em zona de exaustão)
        # Exceção: VOL_REVERSAL SELL pode operar com RSI alto (está vendendo do topo)
        #          VOL_REVERSAL BUY pode operar com RSI baixo (está comprando do fundo)
        rsi = ind["rsi"]
        if direction == "BUY" and rsi > 70 and strategy != "VOL_REVERSAL":
            return ("NO_TRADE", None,
                    f"Vol RSI_OVERBOUGHT: {strategy} BUY bloqueado RSI={rsi:.0f}>70",
                    confidence)
        if direction == "SELL" and rsi < 30 and strategy != "VOL_REVERSAL":
            return ("NO_TRADE", None,
                    f"Vol RSI_OVERSOLD: {strategy} SELL bloqueado RSI={rsi:.0f}<30",
                    confidence)

        return (strategy, direction, reason, confidence)

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        df: pd.DataFrame = None, strategy: str = "",
                        symbol: str = "") -> Tuple[float, float]:
        """SL/TP per-strategy (V7). V8: Ajustes V100 via _p()."""
        if symbol:
            self._current_symbol = symbol  # V8: para _p() retornar params corretos
        # SL/TP por estratégia
        if strategy == "VOL_REVERSAL":
            # V8.1c: Reversal — SL 1.5×ATR (contra-tendência precisa SL apertado)
            # Era 2.5×ATR: V75 SELL acumulava -$12/-$5.72 antes do SL. Contra-tendência
            # ou reverte rápido ou está errado — SL largo só amplia o prejuízo.
            sl_dist = atr * 1.5
            # Calcular BB do df para TP dinâmico
            tp_dist = atr * 5.0  # fallback se BB indisponível
            if df is not None and len(df) >= 20:
                close = df["close"]
                sma20 = close.rolling(20).mean()
                std20 = close.rolling(20).std()
                bb_upper = sma20 + 2 * std20
                bb_lower = sma20 - 2 * std20
                bb_mid = sma20
                if direction == "SELL" and not pd.isna(bb_lower.iloc[-1]):
                    # SELL reversal: TP = BB lower (onde preço tende a reverter)
                    bb_tp_dist = price - bb_lower.iloc[-1]
                    if bb_tp_dist > atr * 1.5:  # mínimo 1.5×ATR
                        tp_dist = bb_tp_dist
                elif direction == "BUY" and not pd.isna(bb_upper.iloc[-1]):
                    # BUY reversal: TP = BB upper
                    bb_tp_dist = bb_upper.iloc[-1] - price
                    if bb_tp_dist > atr * 1.5:
                        tp_dist = bb_tp_dist
            # Cap: máximo 5×ATR (evita TP irreal em mercado muito expandido)
            tp_dist = min(tp_dist, atr * 5.0)
        elif strategy == "VOL_TREND_PULLBACK":
            sl_dist = atr * self._p("tp_sl_atr")
            tp_dist = atr * self._p("tp_tp_atr")
        elif strategy == "VOL_BREAKOUT":
            sl_dist = atr * self._p("bo_sl_atr")
            tp_dist = atr * self._p("bo_tp_atr")
        elif strategy == "VOL_MEAN_REVERT":
            sl_dist = atr * self.strat.mr_sl_atr
            tp_dist = atr * self.strat.mr_tp_atr
        elif strategy == "VOL_EXPANSION":
            sl_dist = atr * self._p("ve_sl_atr")
            tp_dist = atr * self._p("ve_tp_atr")
        else:
            # Fallback
            sl_dist = atr * self.strat.atr_sl_multiplier
            tp_dist = atr * self.strat.atr_tp_multiplier

        # TP dinâmico por regime
        if df is not None and len(df) >= 60:
            regime = _detect_market_regime(
                df, self.strat.adx_period, 14,
                self.strat.adx_sideways, self.strat.adx_strong_trend
            )
            tp_mult = _get_dynamic_tp_multiplier(regime, 1.0)  # 1.0 = sem base, já aplicado acima
            if regime == "STRONG_TREND":
                tp_dist *= 1.15  # +15% em trend forte
            elif regime == "SIDEWAYS":
                tp_dist *= 0.80  # -20% em lateral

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
        # v4: Estado para cooldown adaptativo e equity protection
        self._last_trade_result: Dict[str, str] = {}       # symbol → "win"|"loss"|"catastrophic"
        self._consecutive_losses: Dict[str, int] = {}       # symbol → count
        self._equity_snapshots: List[Tuple[float, float]] = []  # [(timestamp, equity)]
        self._equity_paused_until: float = 0.0              # timestamp até quando pausar
        # V7.11: Drift-trap protection — salva preço+EMA50 no momento do loss
        self._loss_ema50: Dict[str, float] = {}             # symbol → EMA50 no momento do último loss
        self._loss_price: Dict[str, float] = {}             # symbol → preço no momento do último loss
        self._drift_trap_since: Dict[str, datetime] = {}    # V8.1: timestamp de quando DRIFT_TRAP ativou
        # V8.2: Tracking direcional — bloqueia mesma direção após 2 losses consecutivos
        self._consec_dir_losses: Dict[str, Dict[str, int]] = {}   # symbol → {"BUY": n, "SELL": n}
        self._last_dir_loss_time: Dict[str, Dict[str, datetime]] = {}  # symbol → {"BUY": dt, "SELL": dt}

    # ── Filtros ──────────────────────────────────────────────────────────────

    def _check_cooldown(self, symbol: str) -> bool:
        """Verifica cooldown adaptativo (v4): depende do resultado recente."""
        last = self._last_trade_time.get(symbol)
        if last is None:
            return False
        elapsed = (datetime.utcnow() - last).total_seconds()
        # v4: Cooldown adaptativo baseado em resultado recente
        last_result = self._last_trade_result.get(symbol, "none")
        consec = self._consecutive_losses.get(symbol, 0)
        cooldown = _get_adaptive_cooldown(last_result, consec)
        if elapsed < cooldown:
            logger.debug("[Synthetics] %s cooldown adaptativo: %.0fs restantes (result=%s, losses=%d)",
                         symbol, cooldown - elapsed, last_result, consec)
            return True
        return False

    def _check_spread(self, symbol: str, atr: float = 0.0) -> bool:
        """Verifica spread: absoluto (% preço) + relativo ao ATR (v4)."""
        info = mt5.symbol_info(symbol)
        if not info:
            return True
        tick = mt5.symbol_info_tick(symbol)
        if not tick or tick.ask <= 0:
            return True
        # Spread em valor absoluto
        spread_value = info.spread * info.point
        spread_pct = (spread_value / tick.ask) * 100
        # Limites absolutos por tipo de instrumento
        max_spread_pct = 0.5 if ("Boom" in symbol or "Crash" in symbol) else 0.3
        if spread_pct > max_spread_pct:
            logger.warning("[Synthetics] %s spread alto: %.3f%% > %.1f%% (raw=%d pts)",
                           symbol, spread_pct, max_spread_pct, info.spread)
            return True
        # v4: Spread relativo ao ATR (se ATR disponível)
        if atr > 0:
            is_boom_crash = ("Boom" in symbol or "Crash" in symbol)
            max_ratio = (self.synth_cfg.spread_atr_max_ratio_boom_crash
                         if is_boom_crash
                         else self.synth_cfg.spread_atr_max_ratio)
            acceptable, ratio = _is_spread_acceptable_atr(
                spread_value, atr, max_ratio
            )
            if not acceptable:
                logger.warning("[Synthetics] %s spread/ATR alto: ratio=%.3f > %.2f",
                               symbol, ratio, max_ratio)
                return True
        return False

    def _check_equity_protection(self) -> bool:
        """
        v4: Equity protection layer — pausa se drawdown abrupto.
        Retorna True se deve BLOQUEAR novas entradas.
        """
        import time as _time

        now = _time.time()

        # Se já está em modo pausa
        if now < self._equity_paused_until:
            remaining = self._equity_paused_until - now
            logger.warning("[Synthetics] EQUITY PROTECTION: pausado, %.0fs restantes", remaining)
            return True

        account = mt5.account_info()
        if not account:
            return False

        equity = account.equity

        # Registrar snapshot
        self._equity_snapshots.append((now, equity))

        # Limpar snapshots antigos (mais de 30 min)
        cutoff = now - 1800
        self._equity_snapshots = [(t, e) for t, e in self._equity_snapshots if t > cutoff]

        # Verificar drawdown na janela configurada
        window_secs = self.synth_cfg.equity_drawdown_window_min * 60
        window_start = now - window_secs
        window_equities = [e for t, e in self._equity_snapshots if t >= window_start]

        if len(window_equities) >= 2:
            peak = max(window_equities)
            if peak > 0:
                dd_pct = ((peak - equity) / peak) * 100
                if dd_pct >= self.synth_cfg.equity_drawdown_pause_pct:
                    # Pausar por 15 minutos
                    self._equity_paused_until = now + window_secs
                    logger.warning(
                        "[Synthetics] EQUITY PROTECTION ATIVADA: drawdown %.2f%% >= %.1f%% em %d min. "
                        "Pausando novas entradas por %d min. Peak=$%.2f, Atual=$%.2f",
                        dd_pct, self.synth_cfg.equity_drawdown_pause_pct,
                        self.synth_cfg.equity_drawdown_window_min,
                        self.synth_cfg.equity_drawdown_window_min,
                        peak, equity
                    )
                    return True

        return False

    def record_trade_result(self, symbol: str, result: str) -> None:
        """
        v4: Registra resultado de trade para cooldown adaptativo.
        result: "win" | "loss" | "catastrophic"
        V8.2: Também atualiza tracking por direção (BUY/SELL separados).
        """
        self._last_trade_result[symbol] = result

        # V8.2: Tracking direcional
        _last_dir = getattr(self, '_last_opened_dir', {}).get(symbol)
        if _last_dir:
            if symbol not in self._consec_dir_losses:
                self._consec_dir_losses[symbol] = {"BUY": 0, "SELL": 0}
            if symbol not in self._last_dir_loss_time:
                self._last_dir_loss_time[symbol] = {}
            if result in ("loss", "catastrophic"):
                self._consec_dir_losses[symbol][_last_dir] = self._consec_dir_losses[symbol].get(_last_dir, 0) + 1
                self._last_dir_loss_time[symbol][_last_dir] = datetime.utcnow()
            elif result == "win":
                self._consec_dir_losses[symbol][_last_dir] = 0

        if result in ("loss", "catastrophic"):
            self._consecutive_losses[symbol] = self._consecutive_losses.get(symbol, 0) + 1
            # V7.11: Captura EMA50 e preço no momento do loss para drift-trap detection
            try:
                category = _classify_synthetic(symbol)
                tf = "M5" if category in ("boom", "crash") else self.synth_cfg.timeframe
                df_snap = self.dc.fetch_ohlcv(symbol, tf, bars=60)
                if not df_snap.empty and len(df_snap) >= 50:
                    ema50 = df_snap["close"].ewm(span=50, adjust=False).mean().iloc[-1]
                    self._loss_ema50[symbol] = ema50
                    self._loss_price[symbol] = df_snap["close"].iloc[-1]
            except Exception:
                pass
        elif result == "win":
            self._consecutive_losses[symbol] = 0
            # V7.11: Reset drift-trap ao ganhar
            self._loss_ema50.pop(symbol, None)
            self._loss_price.pop(symbol, None)
            self._drift_trap_since.pop(symbol, None)

    @staticmethod
    def _calc_loss_per_lot(symbol: str, direction: str, price: float, sl_dist: float) -> float:
        """Calcula perda por lote usando mt5.order_calc_profit (preciso para TODOS os símbolos).
        V7.6: Corrige bug onde trade_tick_size/trade_tick_value dava resultado 100x errado para Vol 75."""
        if sl_dist <= 0 or price <= 0:
            return 0.0
        # SL price baseado na direção
        if direction == "BUY":
            sl_price = price - sl_dist
        else:
            sl_price = price + sl_dist
        # mt5.order_calc_profit retorna o lucro/perda EXATO para 1.0 lot
        profit = mt5.order_calc_profit(
            mt5.ORDER_TYPE_BUY if direction == "BUY" else mt5.ORDER_TYPE_SELL,
            symbol, 1.0, price, sl_price
        )
        if profit is not None:
            return abs(profit)  # Retorna valor positivo (perda)
        # Fallback: fórmula tick (pode ser imprecisa para alguns símbolos)
        info = mt5.symbol_info(symbol)
        if info and info.trade_tick_size > 0 and info.trade_tick_value > 0:
            return (sl_dist / info.trade_tick_size) * info.trade_tick_value
        return sl_dist  # Último fallback

    def _calculate_lot(self, symbol: str, sl_dist: float,
                       regime: str = "NORMAL_TREND",
                       spike_risk: float = 0.0,
                       strategy: str = "") -> float:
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
            # V7.8: restaurado V7.3 (Vol 100 sym_min=1.00, hard_max=0.50 bloqueava permanentemente)
            hard_max = max(1.00, (balance / 10000.0) * 0.50)
        else:
            hard_max = max(0.10, (balance / 10000.0) * 0.30)

        # --- Camada 2: Cálculo baseado em risco ---
        # v4: Risco adaptativo por regime, spike risk e perdas consecutivas
        if category in ("boom", "crash"):
            base_risk_pct = min(self.boom_crash._get_risk_pct(symbol), 1.0)
        else:
            base_risk_pct = min(self.synth_cfg.riskPerTradePct, 1.0)

        consec = self._consecutive_losses.get(symbol, 0)
        risk_pct = _get_adaptive_risk_percent(base_risk_pct, regime, spike_risk, consec)
        risk_cash = balance * (risk_pct / 100.0)

        lot_size = sym_min  # fallback seguro

        # V7.6: Usar order_calc_profit para perda/lot EXATA (corrige bug Vol 75 100x)
        loss_per_lot = self._calc_loss_per_lot(symbol, "BUY", info.ask if info.ask > 0 else info.last, sl_dist)
        if loss_per_lot > 0 and sl_dist > 0:
            lot_size = risk_cash / loss_per_lot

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

        # --- Camada 5: Cap por $ máximo de perda (MICRO-SCALP / SPIKE_CATCH) ---
        # V7.6: Usa _calc_loss_per_lot (order_calc_profit) para cálculo exato
        price_now = info.ask if info.ask > 0 else info.last
        if category in ("boom", "crash") and sl_dist > 0:
            if strategy == "SPIKE_CATCH":
                max_loss_usd = self.boom_crash._anti_spike._get_spike_catch_max_loss(symbol)
            else:
                max_loss_usd = self.boom_crash._anti_spike._get_scalp_max_loss(symbol)
            loss_per_lot = self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
            if loss_per_lot > 0:
                max_lot_for_loss = max_loss_usd / loss_per_lot
                lot_size = min(lot_size, max_lot_for_loss)
                logger.info("[Synthetics] %s CAP SCALP: max_lot=%.4f (SL=%.2f, $/lot=%.2f, max$=%.2f)",
                            symbol, max_lot_for_loss, sl_dist, loss_per_lot, max_loss_usd)

        # V7.14: Volatility — cap lote proporcional ao saldo (0.30%, era 0.20%)
        # 0.20% era $13.82 → guard_final com broker min SL bloqueava Vol 75
        elif category == "volatility" and sl_dist > 0:
            max_loss_usd = max(15.0, balance * 0.0030)  # V7.14: 0.30% do saldo, mín $15
            loss_per_lot = self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
            if loss_per_lot > 0:
                max_lot_for_loss = max_loss_usd / loss_per_lot
                lot_size = min(lot_size, max_lot_for_loss)
                logger.info("[Synthetics] %s VOL CAP $%.1f (0.30%%bal): max_lot=%.4f (SL=%.2f, $/lot=%.2f)",
                            symbol, max_loss_usd, max_lot_for_loss, sl_dist, loss_per_lot)

        # Primeiro aplica limites, depois floor para volume_step (garante alinhamento)
        lot_size_before_min = min(lot_size, hard_max, sym_max)
        lot_size = max(lot_size_before_min, sym_min)
        # Floor para volume_step (CRÍTICO: broker rejeita se não for múltiplo exato)
        lot_size = math.floor(lot_size / sym_step) * sym_step
        # Fix floating point (ex: 0.7700000000000001 → 0.77)
        decimals = max(0, len(str(sym_step).rstrip('0').split('.')[-1])) if '.' in str(sym_step) else 0
        lot_size = round(lot_size, max(decimals, 2))

        # V8: Guard — se lot calculado < sym_min, verifica se sym_min causa perda excessiva
        # Corrige bug onde max(lot, sym_min) igualava lot=sym_min e guard nunca disparava
        if lot_size_before_min < sym_min or lot_size < sym_min:
            # BOOM/CRASH: Se sym_min causaria perda > 2x max_loss da estratégia, BLOQUEIA
            if category in ("boom", "crash") and sl_dist > 0:
                if strategy == "SPIKE_CATCH":
                    strat_max = self.boom_crash._anti_spike._get_spike_catch_max_loss(symbol)
                else:
                    strat_max = self.boom_crash._anti_spike._get_scalp_max_loss(symbol)
                # V7.6: Usa _calc_loss_per_lot em vez de tick formula
                loss_at_min = sym_min * self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
                if loss_at_min > strat_max * 2:
                    logger.warning("[Synthetics] %s BLOQUEADO: sym_min (%.2f) causaria $%.2f de perda > $%.2f max (strat=%s)",
                                   symbol, sym_min, loss_at_min, strat_max * 2, strategy)
                    return 0.0
            # V7.14: VOLATILITY — Se sym_min com SL causa perda > cap proporcional, BLOQUEIA
            if category == "volatility" and sl_dist > 0:
                vol_max = max(15.0, balance * 0.0030)  # V7.14: mesmo cap (0.30%)
                loss_at_min = sym_min * self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
                if loss_at_min > vol_max:
                    logger.warning(
                        "[Synthetics] %s VOL BLOQUEADO: sym_min=%.2f com SL=%.1fpts causaria $%.2f > $%.2f max",
                        symbol, sym_min, sl_dist, loss_at_min, vol_max
                    )
                    return 0.0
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

        # V7.8d: Exige AMBOS TFs contrários para bloquear (revert V7.8c)
        # Boom/Crash operam contra-tendência — 1 TF contrário é normal.
        # Só bloqueia se M15 E H1 confirmam tendência oposta.
        if len(contra_tfs) >= 2:
            return f"HTF_CONTRA_TREND: {', '.join(contra_tfs)}"
        return None

    # ── V8.2: Vol HTF Trend Filter ───────────────────────────────────────────

    def _check_vol_htf_trend(self, symbol: str, direction: str) -> Optional[str]:
        """
        V8.2: Bloqueia Volatility contra tendência H1 clara.
        SELL bloqueado se H1 é UP (EMA20>EMA50, Price>EMA20).
        BUY bloqueado se H1 é DOWN (EMA20<EMA50, Price<EMA20).
        Dados: 07:15-08:01, 5 SELLs consecutivos contra uptrend = -$20.54.
        """
        try:
            df_h1 = self.dc.fetch_ohlcv(symbol, "H1", bars=50)
        except Exception:
            return None
        if df_h1.empty or len(df_h1) < 25:
            return None
        close = df_h1["close"]
        ema20 = close.ewm(span=20, adjust=False).mean().iloc[-1]
        ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1]
        price = close.iloc[-1]
        if direction == "SELL" and ema20 > ema50 and price > ema20:
            return f"VOL_HTF_CONTRA: SELL bloqueado — H1 UP (EMA20>{ema50:.2f}, P={price:.2f}>EMA20={ema20:.2f})"
        if direction == "BUY" and ema20 < ema50 and price < ema20:
            return f"VOL_HTF_CONTRA: BUY bloqueado — H1 DOWN (EMA20<{ema50:.2f}, P={price:.2f}<EMA20={ema20:.2f})"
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

        # v4: Equity protection layer
        if self._check_equity_protection():
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="EQUITY_PROTECTION: drawdown abrupto — pausado")

        # Filtros de infraestrutura
        if self._check_cooldown(symbol):
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="Cooldown ativo")

        # Spread check (sem ATR ainda, verificação absoluta apenas)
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
            bars = 300  # V7: precisa 210+ para EMA200 + indicadores

        df = self.dc.fetch_ohlcv(symbol, tf, bars=bars)
        if df.empty or len(df) < 60:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason=f"Dados insuficientes ({len(df)} barras)")

        # ── Multi-Timeframe: M15 + H1 confirmam tendência (Boom/Crash) ──
        # V6: HTF bloqueia TODAS as estratégias (SpikeCatcher contra HTF perdia consistentemente)
        htf_blocked = False
        htf_block = None
        if category in ("boom", "crash"):
            htf_block = self._check_higher_timeframe_trend(symbol, category)
            if htf_block:
                htf_blocked = True  # guardar para checar depois do evaluate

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

        # HTF contra-tendência: bloqueia TODAS as estratégias (V6: SpikeCatcher também)
        # Dados mostraram que SpikeCatcher contra HTF perde consistentemente
        if htf_blocked:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason=htf_block)

        # V8.2: HTF filter para Volatility — bloqueia contra-tendência H1 clara
        # 07:15-08:01: 5 SELLs contra uptrend forte = -$20.54 em 45min
        # VOL_REVERSAL SELL é particularmente perigoso contra tendência H1 UP
        if category == "volatility" and direction:
            vol_htf_block = self._check_vol_htf_trend(symbol, direction)
            if vol_htf_block:
                logger.info("[Synth:%s] %s", symbol, vol_htf_block)
                return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                        selectedStrategy=strategy, confidenceScore=confidence,
                                        blockReason=vol_htf_block)

        if strategy == "NO_TRADE" or not direction:
            return SyntheticDecision(
                allowed=False, symbol=symbol, category=category,
                selectedStrategy=strategy, confidenceScore=confidence,
                blockReason=reason
            )

        # ── V8.2: Bloqueio direcional — 2+ losses consecutivos na mesma direção ──
        # Evita re-entrada insistente. 5 SELLs consecutivos contra uptrend custaram -$20.54.
        # Após 2 losses na mesma direção, bloqueia essa direção por 60 min.
        dir_losses = self._consec_dir_losses.get(symbol, {}).get(direction, 0)
        if dir_losses >= 2:
            dir_loss_time = self._last_dir_loss_time.get(symbol, {}).get(direction)
            if dir_loss_time:
                dir_elapsed = (datetime.utcnow() - dir_loss_time).total_seconds()
                if dir_elapsed < 3600:  # 60 min
                    remaining = (3600 - dir_elapsed) / 60
                    logger.info(
                        "[Synthetics] %s DIR_BLOCK: %d %s losses consecutivos, pausa %.0fmin restantes",
                        symbol, dir_losses, direction, remaining
                    )
                    return SyntheticDecision(
                        allowed=False, symbol=symbol, category=category,
                        selectedStrategy=strategy, confidenceScore=confidence,
                        blockReason=f"DIR_BLOCK: {dir_losses} {direction} losses consecutivos, pausa {remaining:.0f}min"
                    )
                else:
                    # Timeout expirou: resetar contador dessa direção
                    self._consec_dir_losses[symbol][direction] = 0

        # ── V7.15d: Hard cap em losses consecutivos por símbolo ──────────
        # Crash 1000 abriu 6 SPIKE_CATCH seguidos, todos loss ($-5.65 total).
        # Drift-trap exige cruzar EMA50, mas em drift forte o preço fica no
        # mesmo lado indefinidamente. Cap hard: max 3 losses → pausa de 30 min.
        consec_losses = self._consecutive_losses.get(symbol, 0)
        if consec_losses >= 3:
            # Verificar se já passou tempo suficiente desde último trade
            last_time = self._last_trade_time.get(symbol)
            if last_time:
                pause_minutes = 30  # 30 min pausa após 3 losses consecutivos
                elapsed = (datetime.utcnow() - last_time).total_seconds()
                if elapsed < pause_minutes * 60:
                    remaining = pause_minutes - elapsed / 60
                    return SyntheticDecision(
                        allowed=False, symbol=symbol, category=category,
                        selectedStrategy=strategy, confidenceScore=confidence,
                        blockReason=f"LOSS_CAP: {consec_losses} losses consecutivos, pausa {remaining:.0f}min restantes"
                    )
                else:
                    # Pausa expirou: resetar contagem para dar 3 novas chances
                    self._consecutive_losses[symbol] = 0
                    self._loss_ema50.pop(symbol, None)
                    self._loss_price.pop(symbol, None)
                    self._drift_trap_since.pop(symbol, None)
                    consec_losses = 0

        # ── V7.11: Drift-Trap Protection ──────────────────────────────
        # Após 2+ losses consecutivos, exigir que o preço tenha CRUZADO a EMA50
        # para o outro lado. Impede re-entrada no mesmo drift que já causou loss.
        # Boom 300: 4 BUY SpikeCatcher consecutivos perderam $6.52 porque o drift
        # DOWN continuava e o spike UP nunca veio — cooldown expirava, sinais
        # permaneciam iguais, e o bot re-entrava no mesmo cenário falho.
        # V8.1: Timeout de 20 minutos — Boom/Crash drift é unidirecional por design,
        # preço pode nunca cruzar EMA50. Após 20 min, condições de mercado mudaram
        # o suficiente para permitir nova tentativa.
        if consec_losses >= 2 and symbol in self._loss_ema50:
            # V8.1: Verificar timeout do DRIFT_TRAP (20 minutos máximo)
            trap_start = self._drift_trap_since.get(symbol)
            if trap_start:
                trap_elapsed = (datetime.utcnow() - trap_start).total_seconds()
                if trap_elapsed >= 1200:  # 20 minutos
                    logger.info(
                        "[Synthetics] %s DRIFT_TRAP TIMEOUT: %.0fs >= 1200s. Resetando trap, re-entrada permitida.",
                        symbol, trap_elapsed
                    )
                    self._loss_ema50.pop(symbol, None)
                    self._loss_price.pop(symbol, None)
                    self._drift_trap_since.pop(symbol, None)
                    # NÃO reseta consecutive_losses — LOSS_CAP ainda protege
                    # Pula o bloco de drift-trap abaixo (já liberou)
                    consec_losses = 0  # Permite passar pelo check abaixo

            loss_ema50 = self._loss_ema50.get(symbol)
            if loss_ema50 is not None:
                loss_price = self._loss_price.get(symbol, 0.0)
                current_price = df["close"].iloc[-1]
                current_ema50 = df["close"].ewm(span=50, adjust=False).mean().iloc[-1]

                # Checar se o preço CRUZOU a EMA50 (mudou de lado)
                loss_side = "above" if loss_price > loss_ema50 else "below"
                current_side = "above" if current_price > current_ema50 else "below"

                if loss_side == current_side:
                    # Preço AINDA do mesmo lado da EMA50 → drift intacto → bloquear
                    # V8.1: Registrar quando o trap começou (se ainda não registrou)
                    if symbol not in self._drift_trap_since:
                        self._drift_trap_since[symbol] = datetime.utcnow()
                    pct_move = abs(current_price - loss_price) / loss_price * 100 if loss_price > 0 else 0
                    logger.info(
                        "[Synthetics] %s DRIFT_TRAP: %d losses, preço %s EMA50 (loss_side=%s, move=%.1f%%). Bloqueado.",
                        symbol, consec_losses, current_side, loss_side, pct_move
                    )
                    return SyntheticDecision(
                        allowed=False, symbol=symbol, category=category,
                        selectedStrategy=strategy, confidenceScore=confidence,
                        blockReason=f"DRIFT_TRAP: {consec_losses} losses, preço ainda {current_side} EMA50 (drift intacto, aguardar reversão)"
                    )
                else:
                    logger.info(
                        "[Synthetics] %s DRIFT_TRAP: preço cruzou EMA50 (%s→%s). Drift resolvido, re-entrada permitida.",
                        symbol, loss_side, current_side
                    )
                    # Reset drift-trap pois cenário mudou
                    self._loss_ema50.pop(symbol, None)
                    self._loss_price.pop(symbol, None)
                    self._drift_trap_since.pop(symbol, None)

        # ── V7.9b: M1 RSI Safety Check — só para DRIFT_RIDING ──────────
        # Anti-Spike entra no drift ativo (RSI extremo = drift forte = bom).
        # Drift-Riding opera com momentum menor → M1 RSI extremo pode indicar exaustão.
        # SpikeCatch tem lógica própria — não filtrar aqui.
        if category in ("boom", "crash") and strategy == "DRIFT_RIDING":
            try:
                df_m1 = self.dc.fetch_ohlcv(symbol, "M1", bars=30)
                if not df_m1.empty and len(df_m1) >= 14:
                    _c_m1 = df_m1["close"]
                    _delta_m1 = _c_m1.diff()
                    _gain_m1 = _delta_m1.where(_delta_m1 > 0, 0.0).rolling(14).mean()
                    _loss_m1 = (-_delta_m1.where(_delta_m1 < 0, 0.0)).rolling(14).mean()
                    _rs_m1 = _gain_m1 / _loss_m1.replace(0, np.nan)
                    _rsi_m1 = (100 - (100 / (1 + _rs_m1))).iloc[-1]
                    if not pd.isna(_rsi_m1):
                        stype = _classify_synthetic(symbol)
                        # Boom SELL: RSI M1 < 25 = drift DOWN exausto, spike UP vem
                        if stype == "boom" and _rsi_m1 < 25:
                            return SyntheticDecision(
                                allowed=False, symbol=symbol, category=category,
                                blockReason=f"M1_RSI_SPIKE_RISK: RSI(M1)={_rsi_m1:.0f}<25 (sobrevenda M1, spike UP iminente)")
                        # Crash BUY: RSI M1 > 75 = drift UP exausto, spike DOWN vem
                        if stype == "crash" and _rsi_m1 > 75:
                            return SyntheticDecision(
                                allowed=False, symbol=symbol, category=category,
                                blockReason=f"M1_RSI_SPIKE_RISK: RSI(M1)={_rsi_m1:.0f}>75 (sobrecompra M1, spike DOWN iminente)")
                        logger.debug("[M1_RSI] %s RSI(M1)=%.0f — seguro", symbol, _rsi_m1)
            except Exception as e:
                logger.debug("[M1_RSI] %s erro ao buscar M1: %s", symbol, e)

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
            sl, tp = self.boom_crash.calculate_sl_tp(direction, price, atr, df, symbol)
            sl_dist = self.boom_crash.sl_dist_for_lot(atr)
        else:
            sl, tp = self.volatility.calculate_sl_tp(direction, price, atr, df, strategy=strategy, symbol=symbol)
            sl_dist = abs(price - sl)

        # v4: Regime + spike risk para lot sizing adaptativo
        regime_for_lot = _detect_market_regime(df, 14, 14)
        spike_risk_for_lot = 0.0
        if category in ("boom", "crash"):
            stype = _classify_synthetic(symbol)
            # Usar mult por índice para detecção de spike
            spike_mult = self.boom_crash._anti_spike._get_spike_detect_mult(symbol)
            candles_since = _detect_last_spike_enhanced(df, atr, stype, spike_mult)
            idx_num = self.boom_crash._anti_spike._get_index_number(symbol)
            expected_map = {300: self.boom_crash.strat.spike_risk_expected_300,
                            500: self.boom_crash.strat.spike_risk_expected_500,
                            1000: self.boom_crash.strat.spike_risk_expected_1000}
            spike_risk_for_lot = _compute_spike_risk(candles_since, expected_map.get(idx_num, 80))

        # v4: Spread vs ATR check (com ATR agora disponível)
        # SpikeCatcher tolera spread mais alto (target $3 compensa, volatilidade pré-spike é normal)
        if strategy == "SPIKE_CATCH":
            spread_ok = True  # SpikeCatcher ignora spread/ATR (já validou absolutamente)
        else:
            spread_ok = not self._check_spread(symbol, atr)
        if not spread_ok:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="Spread vs ATR excedeu limites")

        # Lote dinâmico (v4: regime + spike risk)
        lot = self._calculate_lot(symbol, sl_dist, regime_for_lot, spike_risk_for_lot, strategy)
        if lot <= 0:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason="Lote zero — volume mínimo excede limite de risco")

        # Arredondar SL/TP
        info = mt5.symbol_info(symbol)
        digits = info.digits if info else 2

        # V7.5: REMOVIDO o V6 SL Tightener para Volatility
        # O SL Tightener criava paradoxo: apertava SL→broker rejeitava(10016)→executor alargava→perda >>$5
        # Agora: SL largo (3×ATR) + lot pequeno (cap 0.15% saldo) = pullbacks sobrevivem

        sl = round(sl, digits)
        tp = round(tp, digits)

        # V7.6: Guard final — verifica se lot × SL_efetivo cabe no cap proporcional
        # Usa order_calc_profit para cálculo exato
        if category == "volatility" and info and lot > 0:
            _acct = mt5.account_info()
            vol_max_loss = max(15.0, _acct.balance * 0.0030) if _acct else 20.0  # V7.14: 0.20%→0.30% (min $15)
            stops_level = getattr(info, 'trade_stops_level', 0)
            point = getattr(info, 'point', 0)
            # V7.14: stops_level×3 era excessivo (323pts vs SL calc 206pts)
            # Broker exige stops_level×1, usar ×1.5 como margem de segurança
            min_sl_dist_broker = max(stops_level * 1.5, 10) * point
            actual_sl_dist = abs(price - sl)
            effective_sl_dist = max(actual_sl_dist, min_sl_dist_broker)
            loss_per_lot = self._calc_loss_per_lot(symbol, direction, price, effective_sl_dist)
            loss_at_effective_sl = lot * loss_per_lot
            if loss_at_effective_sl > vol_max_loss:
                    logger.warning(
                        "[Synthetics] %s VOL BLOQUEADO (guard final): lot=%.2f sl_dist=%.1f "
                        "min_broker_sl=%.1f effective_sl=%.1f → $%.2f > $%.2f max",
                        symbol, lot, actual_sl_dist, min_sl_dist_broker,
                        effective_sl_dist, loss_at_effective_sl, vol_max_loss
                    )
                    return SyntheticDecision(
                        allowed=False, symbol=symbol, category=category,
                        blockReason=f"VOL guard_final: lot={lot:.2f} SL_efetivo={effective_sl_dist:.0f}pts → ${loss_at_effective_sl:.2f} > ${vol_max_loss:.0f}"
                    )

        # Registrar trade time
        self._last_trade_time[symbol] = datetime.utcnow()

        # V8.2: Registrar direção aberta para tracking direcional
        if symbol not in self._consec_dir_losses:
            self._consec_dir_losses[symbol] = {"BUY": 0, "SELL": 0}
        self._last_opened_dir = getattr(self, '_last_opened_dir', {})
        self._last_opened_dir[symbol] = direction

        # Regime para log (v4: ADX-based)
        regime = regime_for_lot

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
            entryATR=atr,
        )

    def get_active_symbols(self) -> List[str]:
        """Retorna símbolos ativos dos sintéticos."""
        return list(self.synth_cfg.active_symbols)

    def is_synthetic_symbol(self, symbol: str) -> bool:
        """Verifica se um símbolo é sintético."""
        return _classify_synthetic(symbol) in ("boom", "crash", "volatility")
