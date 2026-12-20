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

_BAR_CLOSE_OFFSETS = {
    "M1": pd.Timedelta(minutes=1), "M5": pd.Timedelta(minutes=5), "M15": pd.Timedelta(minutes=15),
    "M30": pd.Timedelta(minutes=30), "H1": pd.Timedelta(hours=1), "H4": pd.Timedelta(hours=4),
    "D1": pd.Timedelta(days=1), "W1": pd.Timedelta(weeks=1), "MN1": pd.offsets.MonthBegin(1),
}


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
    if s in ("btcusd", "btc/usd") or "bitcoin" in s:
        return "synthetic_crypto"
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
    elif regime == "HIGH_VOLATILITY":
        pct *= 0.7               # Reduz risco quando o ATR esta muito acima da media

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
    Cooldown adaptativo em segundos (v5: reduzido para mais oportunidades).
    win → 3min | loss → 10min | 3+ losses → 30min | catastrophic → 60min
    """
    if last_result == "catastrophic":
        return 60 * 60
    if consecutive_losses >= 3:
        return 30 * 60
    if last_result == "loss":
        return 10 * 60
    if last_result == "win":
        return 3 * 60
    return 5 * 60               # default


# ═══════════════════════════ Boom & Crash Strategy ═══════════════════════════

@dataclass
class _BoomCrashContext:
    stype: str
    direction: str
    price: float
    ema20: float
    ema50: float
    ema20_prev: float
    ema20_slope: float
    rsi: float
    atr: float
    adx: float
    stoch_k: float
    stoch_d: float
    stoch_k_prev: float
    stoch_d_prev: float
    regime: str
    atr_ratio: float
    ema20_distance_atr: float
    candles_since_spike: int
    spike_risk: float
    recent_spike_magnitude: float
    consecutive_count: int
    consecutive_dir: str


def _last_valid(series: pd.Series, fallback: float) -> float:
    if series.empty:
        return fallback
    value = series.iloc[-1]
    if pd.isna(value) or not np.isfinite(value):
        return fallback
    return float(value)


def _compute_atr_series(df: pd.DataFrame, period: int = 14) -> pd.Series:
    close = df["close"]
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - close.shift()).abs(),
        (df["low"] - close.shift()).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def _classify_trend_context(df: Optional[pd.DataFrame], cfg: object) -> str:
    """Return UP, DOWN or NEUTRAL from EMA20/EMA50, EMA20 slope and price."""
    if df is None or df.empty or len(df) < max(cfg.ema_slow, cfg.rsi_period) + 5:
        return "NEUTRAL"
    close = df["close"]
    ema20 = close.ewm(span=cfg.ema_fast, adjust=False).mean()
    ema50 = close.ewm(span=cfg.ema_slow, adjust=False).mean()
    atr = _last_valid(_compute_atr_series(df, cfg.atr_period), 0.0)
    price = float(close.iloc[-1])
    slope = float(ema20.iloc[-1] - ema20.iloc[-4])
    min_slope = atr * cfg.min_ema20_slope_atr if atr > 0 else 0.0
    if ema20.iloc[-1] > ema50.iloc[-1] and price > ema20.iloc[-1] and slope > min_slope:
        return "UP"
    if ema20.iloc[-1] < ema50.iloc[-1] and price < ema20.iloc[-1] and slope < -min_slope:
        return "DOWN"
    return "NEUTRAL"


class _MarketRegimeDetector:
    def __init__(self, strat) -> None:
        self.strat = strat

    def detect(self, df: pd.DataFrame) -> Tuple[str, float, float]:
        atr_series = _compute_atr_series(df, self.strat.atr_period)
        atr = _last_valid(atr_series, 0.0)
        if atr <= 0:
            return ("LOW_ACTIVITY", 0.0, 0.0)
        lookback = min(self.strat.atr_activity_lookback, len(atr_series))
        atr_ref = atr_series.iloc[-lookback:].mean()
        atr_ratio = 1.0 if pd.isna(atr_ref) or atr_ref <= 0 else float(atr / atr_ref)
        if atr_ratio < self.strat.atr_activity_factor:
            return ("LOW_ACTIVITY", atr, atr_ratio)
        if atr_ratio > self.strat.atr_high_activity_factor:
            return ("HIGH_VOLATILITY", atr, atr_ratio)
        adx = _compute_adx(df, self.strat.adx_period)
        if adx < self.strat.adx_sideways:
            return ("SIDEWAYS", atr, atr_ratio)
        if adx >= self.strat.adx_strong_trend:
            return ("STRONG_TREND", atr, atr_ratio)
        return ("NORMAL_TREND", atr, atr_ratio)


class _SpikeRiskModel:
    def __init__(self, strat) -> None:
        self.strat = strat

    @staticmethod
    def get_index_number(symbol: str) -> int:
        for n in (300, 500, 1000):
            if str(n) in symbol:
                return n
        return 1000

    def expected_interval(self, symbol: str) -> int:
        idx = self.get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_risk_expected_300
        if idx == 500:
            return self.strat.spike_risk_expected_500
        return self.strat.spike_risk_expected_1000

    def min_candles_after_spike(self, symbol: str) -> int:
        idx = self.get_index_number(symbol)
        if idx == 300:
            return self.strat.min_candles_after_spike_300
        if idx == 500:
            return self.strat.min_candles_after_spike_500
        return self.strat.min_candles_after_spike_1000

    def spike_detect_mult(self, symbol: str) -> float:
        idx = self.get_index_number(symbol)
        if idx == 300:
            return self.strat.spike_detect_mult_300
        if idx == 500:
            return self.strat.spike_detect_mult_500
        return self.strat.spike_detect_mult_1000


class _TrendShiftEngine:
    def __init__(self, strat) -> None:
        self.strat = strat

    def confirm(self, ctx: _BoomCrashContext, m15_trend: str, h1_trend: str) -> Tuple[bool, str, float]:
        expected = "DOWN" if ctx.stype == "boom" else "UP"
        contra = "UP" if expected == "DOWN" else "DOWN"
        confidence = 0.0
        if ctx.regime == "LOW_ACTIVITY":
            return (False, f"regime invalido: {ctx.regime}", 0.0)
        if ctx.adx < self.strat.trend_shift_adx_min:
            return (False, f"ADX baixo: {ctx.adx:.1f}<{self.strat.trend_shift_adx_min:.1f}", 0.0)
        if ctx.stype == "boom":
            checks = [
                (ctx.ema20 < ctx.ema50, "EMA20<EMA50"),
                (ctx.ema20_slope < 0, "slope EMA20 negativo"),
                (ctx.price < ctx.ema20, "preco abaixo EMA20"),
                (ctx.rsi < 50, "RSI<50"),
            ]
        else:
            checks = [
                (ctx.ema20 > ctx.ema50, "EMA20>EMA50"),
                (ctx.ema20_slope > 0, "slope EMA20 positivo"),
                (ctx.price > ctx.ema20, "preco acima EMA20"),
                (ctx.rsi > 50, "RSI>50"),
            ]
        failed = [label for ok, label in checks if not ok]
        if failed:
            return (False, "TrendShift falhou: " + ", ".join(failed), 0.0)
        reasons = [label for ok, label in checks if ok]
        confidence += 0.36 if ctx.regime == "SIDEWAYS" else 0.48
        if m15_trend == contra:
            return (False, f"M15 claramente contra: {m15_trend}", 0.0)
        if h1_trend == contra:
            return (False, f"H1 fortemente contra: {h1_trend}", 0.0)
        if m15_trend == expected:
            confidence += 0.12
            reasons.append(f"M15={m15_trend}")
        if h1_trend == expected:
            confidence += 0.08
            reasons.append(f"H1={h1_trend}")
        if ctx.regime == "STRONG_TREND":
            confidence += 0.08
            reasons.append("STRONG_TREND")
        elif ctx.regime == "SIDEWAYS":
            confidence -= 0.06
            reasons.append("SIDEWAYS_REDUCED")
        return (True, "TrendShift OK: " + ", ".join(reasons), confidence)


class _PullbackEntryEngine:
    def __init__(self, strat) -> None:
        self.strat = strat

    def confirm(self, ctx: _BoomCrashContext, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, float]:
        if len(df) < 3:
            return (False, "dados insuficientes para candle de retomada", 0.0)
        last = df.iloc[-1]
        prev = df.iloc[-2]
        if ctx.ema20_distance_atr > self.strat.continuation_ema20_distance_atr:
            return (False, f"preco distante EMA20: {ctx.ema20_distance_atr:.2f} ATR", 0.0)
        pulled_back = (
            abs(float(prev["close"]) - ctx.ema20) <= ctx.atr * self.strat.pullback_ema20_atr_mult
            or abs(float(last["open"]) - ctx.ema20) <= ctx.atr * self.strat.pullback_ema20_atr_mult
            or float(last["high"]) >= ctx.ema20 >= float(last["low"])
        )
        if ctx.stype == "boom":
            rsi_min = self.strat.boom_rsi_entry_min
            if symbol == "Boom 1000 Index" and self.strat.boom1000_relax_entry_rsi:
                rsi_min = self.strat.boom_rsi_block_low
            if not (rsi_min <= ctx.rsi <= self.strat.boom_rsi_entry_max):
                return (False, f"RSI fora zona Boom SELL: {ctx.rsi:.1f}", 0.0)
            if not pulled_back:
                compact_drift = (
                    ctx.ema20_distance_atr <= self.strat.max_entry_ema20_distance_atr
                    and ctx.adx >= self.strat.continuation_adx_min
                    and ctx.price < ctx.ema20
                    and ctx.stoch_k < 65
                    and ctx.rsi < 50
                )
                if compact_drift:
                    return (True, f"ContinuationEntry OK: drift_sell_compacto, dist={ctx.ema20_distance_atr:.2f}ATR", 0.28)
                drift_resume = (
                    ctx.adx >= self.strat.continuation_adx_min
                    and ctx.price < ctx.ema20
                    and (float(last["close"]) < float(last["open"]) or float(last["close"]) < float(prev["close"]))
                    and (ctx.stoch_k < ctx.stoch_d or ctx.stoch_k < ctx.stoch_k_prev)
                )
                if drift_resume:
                    return (True, f"ContinuationEntry OK: drift_sell_sem_pullback_perfeito, dist={ctx.ema20_distance_atr:.2f}ATR", 0.28)
                return (False, f"sem pullback/continuacao SELL valido (dist={ctx.ema20_distance_atr:.2f} ATR)", 0.0)
            stoch_crossed = ctx.stoch_k_prev >= ctx.stoch_d_prev and ctx.stoch_k < ctx.stoch_d
            stoch_continues = (symbol == "Boom 1000 Index" and self.strat.boom1000_allow_stoch_continuation
                               and ctx.stoch_k < ctx.stoch_d and ctx.stoch_k < ctx.stoch_k_prev)
            if not (stoch_crossed or stoch_continues):
                return (False, f"Stochastic nao virou para baixo ({ctx.stoch_k:.1f}/{ctx.stoch_d:.1f})", 0.0)
            if not float(last["close"]) < float(last["open"]):
                return (False, "candle de retomada nao fechou bearish", 0.0)
            if not float(last["close"]) < ctx.ema20:
                return (False, "fechamento ainda nao retomou abaixo da EMA20", 0.0)
            return (True, "PullbackEntry OK: pullback_EMA20, RSI_sell_zone, Stoch_down, bearish_resume", 0.36)
        if not (self.strat.crash_rsi_entry_min <= ctx.rsi <= self.strat.crash_rsi_entry_max):
            return (False, f"RSI fora zona Crash BUY: {ctx.rsi:.1f}", 0.0)
        if not pulled_back:
            compact_drift = (
                ctx.ema20_distance_atr <= self.strat.max_entry_ema20_distance_atr
                and ctx.adx >= self.strat.continuation_adx_min
                and ctx.price > ctx.ema20
                and ctx.stoch_k > 35
                and ctx.rsi > 50
            )
            if compact_drift:
                return (True, f"ContinuationEntry OK: drift_buy_compacto, dist={ctx.ema20_distance_atr:.2f}ATR", 0.28)
            drift_resume = (
                ctx.adx >= self.strat.continuation_adx_min
                and ctx.price > ctx.ema20
                and (float(last["close"]) > float(last["open"]) or float(last["close"]) > float(prev["close"]))
                and (ctx.stoch_k > ctx.stoch_d or ctx.stoch_k > ctx.stoch_k_prev)
            )
            if drift_resume:
                return (True, f"ContinuationEntry OK: drift_buy_sem_pullback_perfeito, dist={ctx.ema20_distance_atr:.2f}ATR", 0.28)
            return (False, f"sem pullback/continuacao BUY valido (dist={ctx.ema20_distance_atr:.2f} ATR)", 0.0)
        if not (ctx.stoch_k_prev <= ctx.stoch_d_prev and ctx.stoch_k > ctx.stoch_d):
            return (False, f"Stochastic nao virou para cima ({ctx.stoch_k:.1f}/{ctx.stoch_d:.1f})", 0.0)
        if not float(last["close"]) > float(last["open"]):
            return (False, "candle de retomada nao fechou bullish", 0.0)
        if not float(last["close"]) > ctx.ema20:
            return (False, "fechamento ainda nao retomou acima da EMA20", 0.0)
        return (True, "PullbackEntry OK: pullback_EMA20, RSI_buy_zone, Stoch_up, bullish_resume", 0.36)


class _AntiSpikeFilter:
    def __init__(self, strat, spike_model: _SpikeRiskModel) -> None:
        self.strat = strat
        self.spike_model = spike_model

    def check(self, symbol: str, ctx: _BoomCrashContext, df: pd.DataFrame) -> Tuple[bool, str, float]:
        blockers = []
        risk_penalty = 0.0
        min_after = self.spike_model.min_candles_after_spike(symbol)
        if ctx.candles_since_spike < min_after:
            blockers.append(f"spike recente: {ctx.candles_since_spike}<{min_after}")
        if ctx.spike_risk > self.strat.spike_risk_max:
            blockers.append(f"spike risk alto: {ctx.spike_risk:.2f}>{self.strat.spike_risk_max:.2f}")
        elif ctx.spike_risk > 1.0:
            risk_penalty += 0.08
        if ctx.stype == "boom":
            if ctx.rsi > self.strat.boom_rsi_block_high or ctx.rsi < self.strat.boom_rsi_block_low:
                blockers.append(f"RSI extremo Boom: {ctx.rsi:.1f}")
            if ctx.consecutive_dir == "down" and ctx.consecutive_count > self.strat.max_consecutive_same_dir:
                blockers.append(f"sequencia drift down excessiva: {ctx.consecutive_count}")
        else:
            if ctx.rsi < self.strat.crash_rsi_block_low or ctx.rsi > self.strat.crash_rsi_block_high:
                blockers.append(f"RSI extremo Crash: {ctx.rsi:.1f}")
            if ctx.consecutive_dir == "up" and ctx.consecutive_count > self.strat.max_consecutive_same_dir:
                blockers.append(f"sequencia drift up excessiva: {ctx.consecutive_count}")
        if ctx.ema20_distance_atr > self.strat.max_ema_distance_atr:
            blockers.append(f"distancia EMA20 excessiva: {ctx.ema20_distance_atr:.2f} ATR")
        if _is_move_exhausted(df, ctx.atr, self.strat.exhaust_lookback, self.strat.exhaust_atr_mult):
            blockers.append("movimento exausto")
        if ctx.regime == "HIGH_VOLATILITY":
            risk_penalty += 0.05
        if blockers:
            return (False, "AntiSpike bloqueou: " + "; ".join(blockers), risk_penalty)
        return (True, f"AntiSpike OK: since_spike={ctx.candles_since_spike}, SR={ctx.spike_risk:.2f}", risk_penalty)


class BoomCrashEngine:
    """
    Active Boom/Crash engine: Hybrid Trend Shift + Pullback + Anti-Spike.
    Trades only with structural drift: Boom SELL, Crash BUY.
    """

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics
        self.strat = self.cfg.boom_crash_strategy
        self._regime = _MarketRegimeDetector(self.strat)
        self._spike_model = _SpikeRiskModel(self.strat)
        self._trend_shift = _TrendShiftEngine(self.strat)
        self._pullback = _PullbackEntryEngine(self.strat)
        self._anti_spike = _AntiSpikeFilter(self.strat, self._spike_model)
        self.last_regime: str = "UNKNOWN"
        self.last_spike_risk: float = 0.0
        self.last_context: Optional[_BoomCrashContext] = None

    def _get_risk_pct(self, symbol: str) -> float:
        idx = self._spike_model.get_index_number(symbol)
        if idx == 300:
            return self.strat.risk_pct_300
        if idx == 500:
            return self.strat.risk_pct_500
        return self.strat.risk_pct_1000

    def _count_consecutive_candles(self, df: pd.DataFrame) -> Tuple[int, str]:
        count = 0
        last_dir = None
        for i in range(len(df) - 1, max(len(df) - 20, -1), -1):
            c = df.iloc[i]
            direction = "up" if c["close"] > c["open"] else "down"
            if last_dir is None:
                last_dir = direction
                count = 1
            elif direction == last_dir:
                count += 1
            else:
                break
        return (count, last_dir or "up")

    def _build_context(self, symbol: str, df: pd.DataFrame) -> Tuple[Optional[_BoomCrashContext], str]:
        stype = _classify_synthetic(symbol)
        if stype not in ("boom", "crash"):
            return (None, f"Nao e Boom/Crash: {symbol}")
        min_bars = max(self.strat.ema_slow, self.strat.atr_activity_lookback, 60) + 5
        if df.empty or len(df) < min_bars:
            return (None, f"Dados insuficientes ({len(df)}<{min_bars} barras)")
        if not {"open", "high", "low", "close"}.issubset(set(df.columns)):
            return (None, "OHLC incompleto")
        close = df["close"]
        price = float(close.iloc[-1])
        ema20_series = close.ewm(span=self.strat.ema_fast, adjust=False).mean()
        ema50_series = close.ewm(span=self.strat.ema_slow, adjust=False).mean()
        ema20 = _last_valid(ema20_series, price)
        ema50 = _last_valid(ema50_series, price)
        ema20_prev = float(ema20_series.iloc[-4]) if len(ema20_series) >= 4 and not pd.isna(ema20_series.iloc[-4]) else ema20
        ema20_slope = ema20 - ema20_prev
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(self.strat.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(self.strat.rsi_period).mean()
        rs = gain / loss.replace(0, np.nan)
        rsi = _last_valid(100 - (100 / (1 + rs)), 50.0)
        regime, atr, atr_ratio = self._regime.detect(df)
        if atr <= 0:
            return (None, "ATR invalido")
        adx = _compute_adx(df, self.strat.adx_period)
        stoch_k, stoch_d, stoch_k_prev, stoch_d_prev = _compute_stochastic_extended(
            df, self.strat.stoch_k_period, self.strat.stoch_d_period
        )
        spike_mult = self._spike_model.spike_detect_mult(symbol)
        candles_since = _detect_last_spike_enhanced(df, atr, stype, spike_mult)
        recent_spike = _get_max_recent_spike_magnitude(df, atr, stype, 50, spike_mult)
        spike_risk = _compute_spike_risk(candles_since, self._spike_model.expected_interval(symbol))
        consecutive_count, consecutive_dir = self._count_consecutive_candles(df)
        direction = "SELL" if stype == "boom" else "BUY"
        ema20_distance_atr = abs(price - ema20) / atr if atr > 0 else 99.0
        return (_BoomCrashContext(
            stype=stype, direction=direction, price=price,
            ema20=ema20, ema50=ema50, ema20_prev=ema20_prev, ema20_slope=ema20_slope,
            rsi=rsi, atr=atr, adx=adx, stoch_k=stoch_k, stoch_d=stoch_d,
            stoch_k_prev=stoch_k_prev, stoch_d_prev=stoch_d_prev,
            regime=regime, atr_ratio=atr_ratio, ema20_distance_atr=ema20_distance_atr,
            candles_since_spike=candles_since, spike_risk=spike_risk,
            recent_spike_magnitude=recent_spike,
            consecutive_count=consecutive_count, consecutive_dir=consecutive_dir,
        ), "OK")

    def evaluate(self, symbol: str, df: pd.DataFrame,
                 df_m15: Optional[pd.DataFrame] = None,
                 df_h1: Optional[pd.DataFrame] = None,
                 ai_confidence: float = 0.5,
                 ai_direction: Optional[str] = None) -> Tuple[str, Optional[str], str, float]:
        ctx, err = self._build_context(symbol, df)
        if ctx is None:
            return ("NO_TRADE", None, err, 0.0)
        self.last_context = ctx
        self.last_regime = ctx.regime
        self.last_spike_risk = ctx.spike_risk
        m15_trend = _classify_trend_context(df_m15, self.strat)
        h1_trend = _classify_trend_context(df_h1, self.strat)
        h1_for_confirmation = h1_trend
        if symbol == "Boom 1000 Index" and self.strat.boom1000_allow_opposing_h1 and h1_trend == "UP":
            h1_for_confirmation = "NEUTRAL"
        trend_ok, trend_reason, trend_conf = self._trend_shift.confirm(ctx, m15_trend, h1_for_confirmation)
        if not trend_ok:
            return ("NO_TRADE", None, trend_reason, trend_conf)
        pullback_ok, pullback_reason, pullback_conf = self._pullback.confirm(ctx, df, symbol)
        if not pullback_ok:
            return ("NO_TRADE", None, pullback_reason + " | " + trend_reason, trend_conf)
        spike_ok, spike_reason, risk_penalty = self._anti_spike.check(symbol, ctx, df)
        if not spike_ok:
            return ("NO_TRADE", None, spike_reason + " | " + trend_reason, max(0.0, trend_conf + pullback_conf - risk_penalty))
        confidence = trend_conf + pullback_conf
        if ctx.regime == "STRONG_TREND":
            confidence += 0.06
        elif ctx.regime == "HIGH_VOLATILITY":
            confidence -= 0.05
        confidence -= risk_penalty
        if ai_direction:
            if ai_direction == ctx.direction:
                confidence += self.strat.ai_confirm_boost * max(0.0, min(ai_confidence, 1.0))
            elif ai_confidence >= 0.65:
                confidence -= self.strat.ai_contra_penalty * ai_confidence
        confidence = max(0.0, min(confidence, 1.0))
        if confidence < self.strat.min_confidence:
            return ("NO_TRADE", None,
                    f"conf baixa {confidence:.2f}<{self.strat.min_confidence:.2f} | {trend_reason} | {pullback_reason} | {spike_reason}",
                    confidence)
        reason = (
            f"HYBRID_TREND_PULLBACK({ctx.stype.upper()}->{ctx.direction}): "
            f"{trend_reason} | {pullback_reason} | {spike_reason} | "
            f"Regime={ctx.regime}, ADX={ctx.adx:.1f}, RSI={ctx.rsi:.1f}, "
            f"Stoch={ctx.stoch_k:.0f}/{ctx.stoch_d:.0f}, EMA20dist={ctx.ema20_distance_atr:.2f}ATR, "
            f"M15={m15_trend}, H1={h1_trend}"
        )
        logger.info("[BoomCrash] %s -> HYBRID_TREND_PULLBACK selecionada (conf=%.2f)", symbol, confidence)
        return ("HYBRID_TREND_PULLBACK", ctx.direction, reason, confidence)

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        df: pd.DataFrame = None, symbol: str = "") -> Tuple[float, float]:
        stype = _classify_synthetic(symbol)
        regime = self.last_regime if self.last_regime != "UNKNOWN" else "NORMAL_TREND"
        recent_spike = 0.0
        if df is not None and len(df) >= 20 and stype in ("boom", "crash") and atr > 0:
            recent_spike = _get_max_recent_spike_magnitude(
                df, atr, stype, 50, self._spike_model.spike_detect_mult(symbol)
            )
        sl_dist = max(atr * self.strat.hard_sl_atr_mult, recent_spike * self.strat.hard_sl_spike_mult)
        if sl_dist <= 0:
            sl_dist = atr * self.strat.atr_sl_multiplier
        if regime == "STRONG_TREND":
            tp_mult = self.strat.strong_trend_tp_atr
        elif regime == "SIDEWAYS":
            tp_mult = self.strat.sideways_tp_atr
        else:
            tp_mult = self.strat.normal_trend_tp_atr
        if regime == "HIGH_VOLATILITY":
            tp_mult = max(self.strat.normal_trend_tp_atr, 1.8)
        tp_dist = max(atr * tp_mult, atr * 1.2)
        if direction == "BUY":
            return (price - sl_dist, price + tp_dist)
        return (price + sl_dist, price - tp_dist)

    def sl_dist_for_lot(self, atr: float) -> float:
        return atr * self.strat.hard_sl_atr_mult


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
        self._current_symbol: str = ""

    @staticmethod
    def _is_v100(symbol: str) -> bool:
        return "100" in symbol and "volatility" in symbol.lower()

    def _p(self, base_attr: str) -> float:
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
        confirm_macd_sign = (self._current_symbol == "Volatility 75 Index"
                             and self.strat.vol75_confirm_reversal_macd_sign)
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
                if (macd_cross_up or macd_improving) and (not confirm_macd_sign or macd_hist > 0):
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
                if (macd_cross_down or macd_declining) and (not confirm_macd_sign or macd_hist < 0):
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

        # Price deve estar perto da EMA50 (dentro de 1×ATR)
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
                    reasons.append(f"RSI={rsi:.0f}ok[{tp_rsi_buy_min:.0f}-{tp_rsi_buy_max:.0f}]")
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
                    reasons.append(f"RSI={rsi:.0f}ok[{tp_rsi_sell_min:.0f}-{tp_rsi_sell_max:.0f}]")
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

            # V8.2b: V100 tinha falsos breakouts caros; usa pullback/expansion/reversal.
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
                if not self._is_v100(self._current_symbol):
                    direction, reason, conf = self._eval_breakout(ind)
                    if direction:
                        results.append(("VOL_BREAKOUT", direction, reason, conf))
            else:
                # Normal trend fallbacks
                direction, reason, conf = self._eval_trend_pullback(ind)
                if direction:
                    results.append(("VOL_TREND_PULLBACK", direction, reason, conf))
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
        """
        self._current_symbol = symbol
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
        """SL/TP per-strategy (V7) com overrides por simbolo."""
        if symbol:
            self._current_symbol = symbol
        # SL/TP por estratégia
        if strategy == "VOL_REVERSAL":
            # V7.15c: Reversal — SL 2.5×ATR, TP = Bollinger Band oposta (alvo natural)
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

class SyntheticBtcEngine:
    """
    BTCUSD isolado para o perfil synthetic.

    Nao usa o pipeline Forex/Metals/Crypto. A logica e tecnica, conservadora e
    voltada para operar apenas quando volatilidade, tendencia e estrutura estao
    coerentes no M5.
    """

    def __init__(self, settings: Settings) -> None:
        self.cfg = settings.automatic_synthetics

    def _compute_indicators(self, df: pd.DataFrame) -> dict:
        close = df["close"]
        high = df["high"]
        low = df["low"]

        ema20 = close.ewm(span=20, adjust=False).mean()
        ema50 = close.ewm(span=50, adjust=False).mean()
        ema200 = close.ewm(span=200, adjust=False).mean()

        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))

        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs(),
        ], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()
        atr_avg = atr.rolling(50).mean()

        ema_fast = close.ewm(span=12, adjust=False).mean()
        ema_slow = close.ewm(span=26, adjust=False).mean()
        macd = ema_fast - ema_slow
        macd_signal = macd.ewm(span=9, adjust=False).mean()
        macd_hist = macd - macd_signal

        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        bb_upper = sma20 + 2 * std20
        bb_lower = sma20 - 2 * std20
        bb_width = bb_upper - bb_lower
        bb_pos = (close - bb_lower) / bb_width.replace(0, np.nan)

        high_20 = high.rolling(20).max()
        low_20 = low.rolling(20).min()
        price = close.iloc[-1]
        atr_value = atr.iloc[-1] if not pd.isna(atr.iloc[-1]) else 0.0
        open_last = float(df["open"].iloc[-1])
        close_prev = float(close.iloc[-2]) if len(close) > 1 else float(price)
        last_bullish = float(price) > open_last
        last_bearish = float(price) < open_last
        recent_bearish = int((df["close"].iloc[-3:] < df["open"].iloc[-3:]).sum()) if len(df) >= 3 else 0
        recent_bullish = int((df["close"].iloc[-3:] > df["open"].iloc[-3:]).sum()) if len(df) >= 3 else 0

        return {
            "price": price,
            "open": open_last,
            "close_prev": close_prev,
            "last_bullish": last_bullish,
            "last_bearish": last_bearish,
            "recent_bearish": recent_bearish,
            "recent_bullish": recent_bullish,
            "ema20": ema20.iloc[-1],
            "ema50": ema50.iloc[-1],
            "ema200": ema200.iloc[-1],
            "ema20_prev": ema20.iloc[-4] if len(ema20) >= 4 else ema20.iloc[-1],
            "rsi": rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50.0,
            "atr": atr_value,
            "atr_avg": atr_avg.iloc[-1] if not pd.isna(atr_avg.iloc[-1]) else atr_value,
            "adx": _compute_adx(df, 14),
            "macd_hist": macd_hist.iloc[-1] if not pd.isna(macd_hist.iloc[-1]) else 0.0,
            "macd_hist_prev": macd_hist.iloc[-2] if len(macd_hist) > 1 and not pd.isna(macd_hist.iloc[-2]) else 0.0,
            "bb_pos": bb_pos.iloc[-1] if not pd.isna(bb_pos.iloc[-1]) else 0.5,
            "high_20_prev": high_20.iloc[-2] if len(high_20) > 1 and not pd.isna(high_20.iloc[-2]) else price,
            "low_20_prev": low_20.iloc[-2] if len(low_20) > 1 and not pd.isna(low_20.iloc[-2]) else price,
        }

    def _loss_filter(self, df: pd.DataFrame, ind: dict) -> Optional[str]:
        atr = ind["atr"]
        atr_avg = ind["atr_avg"]
        if atr <= 0:
            return "BTC ATR invalido"
        if atr_avg > 0 and atr < atr_avg * 0.55:
            return f"BTC LOW_ACTIVITY: ATR={atr:.2f}<0.55x media"
        if atr_avg > 0 and atr > atr_avg * 2.80:
            return f"BTC HIGH_VOLATILITY: ATR={atr / atr_avg:.2f}x media"
        if _is_move_exhausted(df, atr, lookback=5, mult=6.0):
            return "BTC movimento esticado: 5v > 6xATR"
        return None

    def _eval_trend_pullback(self, ind: dict) -> Tuple[Optional[str], str, float]:
        price = ind["price"]
        ema20 = ind["ema20"]
        ema50 = ind["ema50"]
        ema200 = ind["ema200"]
        atr = ind["atr"]
        rsi = ind["rsi"]
        adx = ind["adx"]
        macd = ind["macd_hist"]
        macd_prev = ind["macd_hist_prev"]
        ema20_slope = ema20 - ind["ema20_prev"]

        if adx < 22:
            return (None, f"BTC_TP: ADX={adx:.0f}<22", 0.0)
        ema_dist = min(abs(price - ema20), abs(price - ema50)) / atr if atr > 0 else 999
        if ema_dist > 1.10:
            return (None, f"BTC_TP: dist_EMA={ema_dist:.1f}ATR>1.10", 0.0)

        if ema20 > ema50 > ema200 and price > ema20 and ema20_slope > 0:
            if not (ind["last_bullish"] and price > ind["close_prev"]):
                return (None, "BTC_TP_BUY: sem candle bullish de retomada acima da EMA20", 0.0)
            if ind["recent_bearish"] >= 2:
                return (None, f"BTC_TP_BUY: {ind['recent_bearish']} candles bearish recentes", 0.0)
            if 48 <= rsi <= 64 and macd > 0 and macd >= macd_prev:
                conf = 0.68 + (0.10 if adx >= 28 else 0.0) + (0.07 if macd > 0 else 0.0)
                return ("BUY", f"BTC_TREND_PB: EMA20>50>200, pullback={ema_dist:.1f}ATR, RSI={rsi:.0f}, ADX={adx:.0f}", conf)
            return (None, f"BTC_TP_BUY: RSI={rsi:.0f} fora[48-64] ou MACD<=0/sem retomada", 0.0)

        if ema20 < ema50 < ema200 and price < ema20 and ema20_slope < 0:
            if not (ind["last_bearish"] and price < ind["close_prev"]):
                return (None, "BTC_TP_SELL: sem candle bearish de retomada abaixo da EMA20", 0.0)
            if ind["recent_bullish"] >= 2:
                return (None, f"BTC_TP_SELL: {ind['recent_bullish']} candles bullish recentes", 0.0)
            if 36 <= rsi <= 52 and macd < 0 and macd <= macd_prev:
                conf = 0.68 + (0.10 if adx >= 28 else 0.0) + (0.07 if macd < 0 else 0.0)
                return ("SELL", f"BTC_TREND_PB: EMA20<50<200, pullback={ema_dist:.1f}ATR, RSI={rsi:.0f}, ADX={adx:.0f}", conf)
            return (None, f"BTC_TP_SELL: RSI={rsi:.0f} fora[36-52] ou MACD>=0/sem retomada", 0.0)

        return (None, "BTC_TP: EMAs sem tendencia alinhada", 0.0)

    def _eval_breakout(self, ind: dict) -> Tuple[Optional[str], str, float]:
        price = ind["price"]
        atr = ind["atr"]
        rsi = ind["rsi"]
        adx = ind["adx"]
        margin = atr * 0.15
        if adx < 24:
            return (None, f"BTC_BO: ADX={adx:.0f}<24", 0.0)
        if price > ind["high_20_prev"] + margin and ind["ema20"] > ind["ema50"] and 54 <= rsi <= 70 and ind["macd_hist"] > 0 and ind["last_bullish"]:
            return ("BUY", f"BTC_BREAKOUT: high20 {price:.2f}>{ind['high_20_prev']:.2f}, RSI={rsi:.0f}, ADX={adx:.0f}", 0.70 + (0.10 if adx >= 30 else 0.0))
        if price < ind["low_20_prev"] - margin and ind["ema20"] < ind["ema50"] and 30 <= rsi <= 46 and ind["macd_hist"] < 0 and ind["last_bearish"]:
            return ("SELL", f"BTC_BREAKOUT: low20 {price:.2f}<{ind['low_20_prev']:.2f}, RSI={rsi:.0f}, ADX={adx:.0f}", 0.70 + (0.10 if adx >= 30 else 0.0))
        return (None, f"BTC_BO: sem breakout valido (RSI={rsi:.0f}, ADX={adx:.0f})", 0.0)

    def _eval_mean_reversion(self, ind: dict) -> Tuple[Optional[str], str, float]:
        rsi = ind["rsi"]
        bb_pos = ind["bb_pos"]
        adx = ind["adx"]
        bullish = ind["price"] > ind["open"]
        bearish = ind["price"] < ind["open"]
        if adx > 18:
            return (None, f"BTC_MR: ADX={adx:.0f}>18", 0.0)
        if rsi <= 28 and bb_pos <= 0.08 and bullish and ind["macd_hist"] > ind["macd_hist_prev"]:
            return ("BUY", f"BTC_MEAN_REV: RSI={rsi:.0f}, BB={bb_pos:.2f}, candle bullish", 0.62)
        if rsi >= 72 and bb_pos >= 0.92 and bearish and ind["macd_hist"] < ind["macd_hist_prev"]:
            return ("SELL", f"BTC_MEAN_REV: RSI={rsi:.0f}, BB={bb_pos:.2f}, candle bearish", 0.62)
        return (None, f"BTC_MR: RSI={rsi:.0f}, BB={bb_pos:.2f} sem extremo confirmado", 0.0)

    def evaluate(self, symbol: str, df: pd.DataFrame) -> Tuple[str, Optional[str], str, float]:
        if len(df) < 220:
            return ("NO_TRADE", None, f"BTC dados insuficientes ({len(df)}<220 barras)", 0.0)
        ind = self._compute_indicators(df)
        block = self._loss_filter(df, ind)
        if block:
            return ("NO_TRADE", None, block, 0.0)

        candidates = []
        for name, fn in (
            ("BTC_TREND_PULLBACK", self._eval_trend_pullback),
            ("BTC_BREAKOUT", self._eval_breakout),
            ("BTC_MEAN_REVERT", self._eval_mean_reversion),
        ):
            direction, reason, conf = fn(ind)
            if direction:
                candidates.append((name, direction, reason, conf))

        if not candidates:
            details = []
            for fn in (self._eval_trend_pullback, self._eval_breakout, self._eval_mean_reversion):
                _, reason, _ = fn(ind)
                details.append(reason[:48])
            return ("NO_TRADE", None, "BTC sem sinal: " + " | ".join(details), 0.0)

        strategy, direction, reason, confidence = max(candidates, key=lambda x: x[3])
        return (strategy, direction, reason, confidence)

    def calculate_sl_tp(self, direction: str, price: float, atr: float,
                        strategy: str = "") -> Tuple[float, float]:
        if strategy == "BTC_TREND_PULLBACK":
            sl_mult, tp_mult = 2.2, 3.4
        elif strategy == "BTC_BREAKOUT":
            sl_mult, tp_mult = 2.0, 3.0
        elif strategy == "BTC_MEAN_REVERT":
            sl_mult, tp_mult = 1.6, 2.2
        else:
            sl_mult, tp_mult = 2.0, 3.0

        sl_dist = atr * sl_mult
        tp_dist = atr * tp_mult
        if direction == "BUY":
            return (price - sl_dist, price + tp_dist)
        return (price + sl_dist, price - tp_dist)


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
        self.synthetic_btc = SyntheticBtcEngine(settings)

        self._last_trade_time: Dict[str, datetime] = {}
        # v4: Estado para cooldown adaptativo e equity protection
        self._last_trade_result: Dict[str, str] = {}       # symbol → "win"|"loss"|"catastrophic"
        self._consecutive_losses: Dict[str, int] = {}       # symbol → count
        self._equity_snapshots: List[Tuple[float, float]] = []  # [(timestamp, equity)]
        self._equity_paused_until: float = 0.0              # timestamp até quando pausar
        # V7.11: Drift-trap protection — salva preço+EMA50 no momento do loss
        self._loss_ema50: Dict[str, float] = {}             # symbol → EMA50 no momento do último loss
        self._loss_price: Dict[str, float] = {}             # symbol → preço no momento do último loss
        self._last_opened_dir: Dict[str, str] = {}
        self._consec_dir_losses: Dict[str, Dict[str, int]] = {}
        self._last_dir_loss_time: Dict[str, Dict[str, datetime]] = {}
        self._recorded_closed_positions: Dict[int, int] = {}

    # ── Filtros ──────────────────────────────────────────────────────────────

    def record_open(self, decision: SyntheticDecision) -> None:
        self._last_trade_time[decision.symbol] = datetime.utcnow()
        self._last_opened_dir[decision.symbol] = decision.direction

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
            is_synthetic_crypto = _classify_synthetic(symbol) == "synthetic_crypto"
            if is_boom_crash:
                max_ratio = self.synth_cfg.spread_atr_max_ratio_boom_crash
            elif is_synthetic_crypto:
                max_ratio = self.synth_cfg.spread_atr_max_ratio_synthetic_crypto
            else:
                max_ratio = self.synth_cfg.spread_atr_max_ratio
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

    def sync_closed_positions(self, deals, open_ids, magic: int) -> bool:
        """Record each fully closed bot position once from confirmed broker deals."""
        groups = {}
        active = set(self.get_active_symbols())
        for deal in deals:
            if deal.position_id and deal.symbol in active and self.is_synthetic_symbol(deal.symbol):
                groups.setdefault(deal.position_id, []).append(deal)
        finalized = []
        for position, rows in groups.items():
            if position in open_ids or position in self._recorded_closed_positions:
                continue
            exits = [deal for deal in rows if deal.entry in (1, 2, 3)]
            if not exits:
                continue
            last = max(exits, key=lambda deal: (deal.time, deal.ticket))
            if not any(deal.entry == 0 and deal.order == position for deal in rows):
                rows = mt5.history_deals_get(position=position)
                if not rows or not any(deal.ticket == last.ticket for deal in rows):
                    return False
            net = sum(deal.profit + deal.swap + deal.commission + deal.fee for deal in rows)
            ours = any(deal.entry == 0 and deal.magic == magic for deal in rows)
            finalized.append((last.time, last.ticket, last, net, ours))
        for _, _, deal, net, ours in sorted(finalized, key=lambda row: row[:2]):
            if ours:
                direction = "BUY" if deal.type == mt5.ORDER_TYPE_SELL else "SELL"
                closed_at = datetime.utcfromtimestamp(deal.time)
                self.record_trade_result(deal.symbol, "loss" if net < 0 else "win", closed_at, direction)
            self._recorded_closed_positions[deal.position_id] = deal.time
        cutoff = (datetime.utcnow() - datetime(1970, 1, 1)).total_seconds() - 65 * 60
        self._recorded_closed_positions = {position: stamp for position, stamp in self._recorded_closed_positions.items()
                                           if stamp >= cutoff}
        return True

    def record_trade_result(self, symbol: str, result: str, closed_at: Optional[datetime] = None,
                            direction: Optional[str] = None) -> None:
        """
        v4: Registra resultado de trade para cooldown adaptativo.
        result: "win" | "loss" | "catastrophic"
        """
        closed_at = closed_at or datetime.utcnow()
        self._last_trade_result[symbol] = result
        last_dir = direction or self._last_opened_dir.get(symbol)
        if last_dir:
            dir_losses = self._consec_dir_losses.setdefault(symbol, {"BUY": 0, "SELL": 0})
            if result in ("loss", "catastrophic"):
                dir_losses[last_dir] = dir_losses.get(last_dir, 0) + 1
                self._last_dir_loss_time.setdefault(symbol, {})[last_dir] = closed_at
            elif result == "win":
                dir_losses[last_dir] = 0
        # V8.3: Reseta o tempo do último trade no momento do FECHAMENTO (cooldown conta a partir de agora)
        self._last_trade_time[symbol] = max(closed_at, self._last_trade_time.get(symbol, closed_at))
        if result in ("loss", "catastrophic"):
            self._consecutive_losses[symbol] = self._consecutive_losses.get(symbol, 0) + 1
            # V7.11: Captura EMA50 e preço no momento do loss para drift-trap detection
            try:
                category = _classify_synthetic(symbol)
                tf = "M5" if category in ("boom", "crash") else self.synth_cfg.timeframe
                bars = 250 if category in ("boom", "crash") else 300
                df_snap = self.dc.fetch_ohlcv(symbol, tf, bars=bars, closed_only=True)
                if not df_snap.empty:
                    closed = df_snap.index + _BAR_CLOSE_OFFSETS[tf] <= closed_at
                    prices = df_snap.loc[closed, "close"].tail(60)
                    if len(prices) >= 50:
                        self._loss_ema50[symbol] = prices.ewm(span=50, adjust=False).mean().iloc[-1]
                        self._loss_price[symbol] = prices.iloc[-1]
            except Exception:
                pass
        elif result == "win":
            self._consecutive_losses[symbol] = 0
            # V7.11: Reset drift-trap ao ganhar
            self._loss_ema50.pop(symbol, None)
            self._loss_price.pop(symbol, None)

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

        # --- Camada 5: Cap por $ maximo de perda ---
        # V7.6: Usa _calc_loss_per_lot (order_calc_profit) para calculo exato
        price_now = info.ask if info.ask > 0 else info.last
        if category in ("boom", "crash") and sl_dist > 0:
            max_loss_usd = risk_cash
            loss_per_lot = self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
            if loss_per_lot > 0:
                max_lot_for_loss = max_loss_usd / loss_per_lot
                lot_size = min(lot_size, max_lot_for_loss)
                logger.info("[Synthetics] %s BC CAP RISK: max_lot=%.4f (SL=%.2f, $/lot=%.2f, max$=%.2f)",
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
        elif category == "synthetic_crypto" and sl_dist > 0:
            max_loss_usd = max(10.0, balance * 0.0025)
            loss_per_lot = self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
            if loss_per_lot > 0:
                max_lot_for_loss = max_loss_usd / loss_per_lot
                lot_size = min(lot_size, max_lot_for_loss)
                logger.info("[Synthetics] %s BTC CAP $%.1f (0.25%%bal): max_lot=%.4f (SL=%.2f, $/lot=%.2f)",
                            symbol, max_loss_usd, max_lot_for_loss, sl_dist, loss_per_lot)

        # Primeiro aplica limites, depois floor para volume_step (garante alinhamento)
        lot_size = min(lot_size, hard_max, sym_max)
        lot_size = max(lot_size, sym_min)
        # Floor para volume_step (CRÍTICO: broker rejeita se não for múltiplo exato)
        lot_size = math.floor(lot_size / sym_step) * sym_step
        # Fix floating point (ex: 0.7700000000000001 → 0.77)
        decimals = max(0, len(str(sym_step).rstrip('0').split('.')[-1])) if '.' in str(sym_step) else 0
        lot_size = round(lot_size, max(decimals, 2))

        # Se lot floor ficou abaixo do mínimo, verifica se max_loss permite
        if lot_size < sym_min:
            # BOOM/CRASH: se o volume minimo excede o orcamento de risco, bloqueia.
            if category in ("boom", "crash") and sl_dist > 0:
                # V7.6: Usa _calc_loss_per_lot em vez de tick formula
                loss_at_min = sym_min * self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
                max_loss_allowed = max(risk_cash * 1.2, risk_cash)
                if loss_at_min > max_loss_allowed:
                    logger.warning("[Synthetics] %s BLOQUEADO: sym_min (%.2f) causaria $%.2f de perda > $%.2f max",
                                   symbol, sym_min, loss_at_min, max_loss_allowed)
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
            if category == "synthetic_crypto" and sl_dist > 0:
                btc_max = max(10.0, balance * 0.0025)
                loss_at_min = sym_min * self._calc_loss_per_lot(symbol, "BUY", price_now, sl_dist)
                if loss_at_min > btc_max:
                    logger.warning(
                        "[Synthetics] %s BTC BLOQUEADO: sym_min=%.2f com SL=%.1fpts causaria $%.2f > $%.2f max",
                        symbol, sym_min, sl_dist, loss_at_min, btc_max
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
            df_m15 = self.dc.fetch_ohlcv(symbol, "M15", bars=60, closed_only=True)
            df_h1 = self.dc.fetch_ohlcv(symbol, "H1", bars=50, closed_only=True)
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

        # V7.8c: Bloqueia se QUALQUER TF superior mostra contra-tendência clara
        # Antes exigia M15 E H1, permitindo entrada contra tendência se apenas 1 confirmava
        if len(contra_tfs) >= 1:
            return f"HTF_CONTRA_TREND: {', '.join(contra_tfs)}"
        return None

    def _check_vol_htf_trend(self, symbol: str, direction: str) -> Optional[str]:
        """
        V8.2b: bloqueia Volatility contra uma tendência H1 clara.
        Isso reduz a sequência de reversals contra trend que gerava poucos wins
        pequenos e um loss grande devolvendo o dia.
        """
        try:
            df_h1 = self.dc.fetch_ohlcv(symbol, "H1", bars=80, closed_only=True)
        except Exception as exc:
            logger.debug("[VOL_HTF] %s falha ao buscar H1: %s", symbol, exc)
            return None
        if df_h1.empty or len(df_h1) < 50:
            return None

        close = df_h1["close"]
        ema20 = close.ewm(span=20, adjust=False).mean().iloc[-1]
        ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1]
        price = close.iloc[-1]

        if direction == "SELL" and ema20 > ema50 and price > ema20:
            return f"VOL_HTF_CONTRA: SELL bloqueado H1 UP (EMA20={ema20:.2f}>EMA50={ema50:.2f}, P={price:.2f})"
        if direction == "BUY" and ema20 < ema50 and price < ema20:
            return f"VOL_HTF_CONTRA: BUY bloqueado H1 DOWN (EMA20={ema20:.2f}<EMA50={ema50:.2f}, P={price:.2f})"
        return None

    def _check_btc_htf_trend(self, symbol: str, direction: str) -> Optional[str]:
        """Filtro macro do BTC sintético: M15 e H1 não podem estar claramente contra."""
        contra = []
        for tf in ("M15", "H1"):
            try:
                df_htf = self.dc.fetch_ohlcv(symbol, tf, bars=120, closed_only=True)
            except Exception as exc:
                logger.debug("[BTC_HTF] %s falha ao buscar %s: %s", symbol, tf, exc)
                continue
            if df_htf.empty or len(df_htf) < 60:
                continue
            close = df_htf["close"]
            ema20 = close.ewm(span=20, adjust=False).mean().iloc[-1]
            ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1]
            price = close.iloc[-1]
            if direction == "BUY" and ema20 < ema50 and price < ema20:
                contra.append(f"{tf}:DOWN")
            elif direction == "SELL" and ema20 > ema50 and price > ema20:
                contra.append(f"{tf}:UP")
        if "H1:DOWN" in contra and direction == "BUY":
            return f"BTC_HTF_CONTRA: BUY bloqueado ({', '.join(contra)})"
        if "H1:UP" in contra and direction == "SELL":
            return f"BTC_HTF_CONTRA: SELL bloqueado ({', '.join(contra)})"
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
            df_m5 = self.dc.fetch_ohlcv(symbol, "M5", bars=100, closed_only=True)
            df_m15 = self.dc.fetch_ohlcv(symbol, "M15", bars=60, closed_only=True)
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

    def _drift_trap_pending(self, symbol: str, df: pd.DataFrame, timeframe: str) -> bool:
        if self._consecutive_losses.get(symbol, 0) < 2 or symbol not in self._loss_ema50:
            return False

        close_times = df.index + _BAR_CLOSE_OFFSETS[timeframe]
        closed = close_times <= datetime.utcnow()
        prices = df.loc[closed, "close"]
        if len(prices) < 50:
            return True

        distance = prices - prices.ewm(span=50, adjust=False, min_periods=50).mean()
        after_loss = distance[close_times[closed] > self._last_trade_time[symbol]]
        loss_above = self._loss_price[symbol] > self._loss_ema50[symbol]
        crossed = (after_loss < 0).any() if loss_above else (after_loss > 0).any()
        if not crossed:
            return True

        self._loss_ema50.pop(symbol)
        self._loss_price.pop(symbol)
        logger.info("[Synthetics] %s DRIFT_TRAP: vela fechada cruzou a EMA50 após a perda; bloqueio liberado.", symbol)
        return False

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

        df_m15 = None
        df_h1 = None

        # Buscar dados com timeframes separados
        if category in ("boom", "crash"):
            tf = "M5"
            bars = 250
        else:
            tf = self.synth_cfg.timeframe  # M5 padrão do Dashboard (para Volatility)
            bars = 300

        df = self.dc.fetch_ohlcv(symbol, tf, bars=bars, closed_only=True)
        if df.empty or len(df) < 60:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason=f"Dados insuficientes ({len(df)} barras)")

        drift_trap_pending = self._drift_trap_pending(symbol, df, tf)

        if category in ("boom", "crash"):
            try:
                df_m15 = self.dc.fetch_ohlcv(symbol, "M15", bars=120, closed_only=True)
                df_h1 = self.dc.fetch_ohlcv(symbol, "H1", bars=100, closed_only=True)
            except Exception as exc:
                logger.debug("[Synthetics] %s falha ao buscar MTF Boom/Crash: %s", symbol, exc)

        # Selecionar estratégia baseada no tipo de símbolo
        if category in ("boom", "crash"):
            strategy, direction, reason, confidence = self.boom_crash.evaluate(
                symbol, df,
                df_m15=df_m15,
                df_h1=df_h1,
                ai_confidence=ai_confidence,
                ai_direction=ai_direction,
            )
        elif category == "volatility":
            strategy, direction, reason, confidence = self.volatility.evaluate(symbol, df)
        elif category == "synthetic_crypto":
            strategy, direction, reason, confidence = self.synthetic_btc.evaluate(symbol, df)
        else:
            return SyntheticDecision(allowed=False, symbol=symbol, category=category,
                                    blockReason=f"Tipo desconhecido: {category}")

        # Boost legado de confianca para Volatility. Boom/Crash aplica IA no engine hibrido.
        if category == "volatility" and ai_direction and direction and ai_direction == direction:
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

        if category == "volatility":
            vol_htf_block = self._check_vol_htf_trend(symbol, direction)
            if vol_htf_block:
                logger.info("[Synthetics] %s %s", symbol, vol_htf_block)
                return SyntheticDecision(
                    allowed=False, symbol=symbol, category=category,
                    selectedStrategy=strategy, confidenceScore=confidence,
                    blockReason=vol_htf_block
                )

            dir_losses = self._consec_dir_losses.get(symbol, {}).get(direction, 0)
            if dir_losses >= 2:
                dir_loss_time = self._last_dir_loss_time.get(symbol, {}).get(direction)
                if dir_loss_time:
                    elapsed = (datetime.utcnow() - dir_loss_time).total_seconds()
                    if elapsed < 3600:
                        remaining = (3600 - elapsed) / 60
                        logger.info(
                            "[Synthetics] %s DIR_BLOCK: %d %s losses consecutivos, pausa %.0fmin restantes",
                            symbol, dir_losses, direction, remaining
                        )
                        return SyntheticDecision(
                            allowed=False, symbol=symbol, category=category,
                            selectedStrategy=strategy, confidenceScore=confidence,
                            blockReason=f"DIR_BLOCK: {dir_losses} {direction} losses consecutivos, pausa {remaining:.0f}min"
                        )
                    self._consec_dir_losses.setdefault(symbol, {})[direction] = 0
        elif category == "synthetic_crypto":
            btc_htf_block = self._check_btc_htf_trend(symbol, direction)
            if btc_htf_block:
                logger.info("[Synthetics] %s %s", symbol, btc_htf_block)
                return SyntheticDecision(
                    allowed=False, symbol=symbol, category=category,
                    selectedStrategy=strategy, confidenceScore=confidence,
                    blockReason=btc_htf_block
                )

        # ── V7.15d: Hard cap em losses consecutivos por símbolo ──────────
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
                    drift_trap_pending = False

        if drift_trap_pending:
            return SyntheticDecision(
                allowed=False, symbol=symbol, category=category,
                selectedStrategy=strategy, confidenceScore=confidence,
                blockReason=f"DRIFT_TRAP: {consec_losses} perdas consecutivas, aguardando cruzamento da EMA50 em vela fechada"
            )

        # ── V7.9: M1 RSI Safety Check (anti-spike micro) ──────────────
        # M5 RSI suaviza demais — M1 mostra exaustão do drift ANTES do spike.
        # Boom SELL: drift DOWN → M1 RSI baixo = exaustão → spike UP iminente → NÃO entrar
        # Crash BUY: drift UP → M1 RSI alto = exaustão → spike DOWN iminente → NÃO entrar
        if category in ("boom", "crash"):
            try:
                df_m1 = self.dc.fetch_ohlcv(symbol, "M1", bars=30, closed_only=True)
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
        elif category == "volatility":
            ind = _compute_base_indicators(df, self.volatility.strat.ema_spans)
            atr = ind["atr"]
        else:
            ind = self.synthetic_btc._compute_indicators(df)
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
            sl_dist = abs(price - sl)
        elif category == "volatility":
            sl, tp = self.volatility.calculate_sl_tp(direction, price, atr, df, strategy=strategy, symbol=symbol)
            sl_dist = abs(price - sl)
        else:
            sl, tp = self.synthetic_btc.calculate_sl_tp(direction, price, atr, strategy=strategy)
            sl_dist = abs(price - sl)

        # v4: Regime + spike risk para lot sizing adaptativo
        regime_for_lot = _detect_market_regime(df, 14, 14)
        spike_risk_for_lot = 0.0
        if category in ("boom", "crash"):
            regime_for_lot = self.boom_crash.last_regime or regime_for_lot
            spike_risk_for_lot = self.boom_crash.last_spike_risk

        # v4: Spread vs ATR check (com ATR agora disponivel)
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
        if category in ("volatility", "synthetic_crypto") and info and lot > 0:
            _acct = mt5.account_info()
            if category == "synthetic_crypto" and _acct:
                vol_max_loss = max(10.0, _acct.balance * 0.0025)
            elif _acct:
                vol_max_loss = max(15.0, _acct.balance * 0.0030)
            else:
                vol_max_loss = 20.0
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
        return _classify_synthetic(symbol) in ("boom", "crash", "volatility", "synthetic_crypto")
