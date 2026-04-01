"""
Oracle Pro — Automatic Gold Module
Modo de trading automático e determinístico focado no Ouro (XAUUSD).
Garante que a IA seja apenas um vetor de apoio, não a dona do risco.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, Optional

import MetaTrader5 as mt5
import pandas as pd

from config.config import Settings
from modules.data_collector import DataCollector
from modules.risk_manager import RiskManager

logger = logging.getLogger("oracle_pro.automatic_gold")

# ═══════════════════════════ Domínios e Decisão ══════════════════════════════

# MarketRegime (Substituindo Enums complexos por literais simples)
REGIMES = {"TREND_UP", "TREND_DOWN", "RANGE", "HIGH_VOLATILITY", "NEWS_RISK", "NO_TRADE"}

@dataclass
class AutomaticGoldDecision:
    """Objeto imutável de decisão rastreável (Audit Log)."""
    allowed: bool
    symbol: str = "XAUUSD"
    selectedTimeframe: str = "M15"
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
    """Motor dedicado para a operação de Ouro Isolado."""

    def __init__(self, settings: Settings, data_collector: DataCollector, risk_manager: RiskManager) -> None:
        self.settings = settings
        self.ag_cfg = settings.automatic_gold
        self.dc = data_collector
        self.risk = risk_manager

    # ── 1. Detectores de Condição ──────────────────────────────────────────

    def _detect_market_regime(self, df_h1: pd.DataFrame, df_m15: pd.DataFrame) -> str:
        """Classifica o mercado com base na EMA50, EMA200, ATR e Price Action."""
        if len(df_h1) < 200 or len(df_m15) < 200:
            return "NO_TRADE"

        close_h1 = df_h1["close"]
        ema50_h1 = close_h1.ewm(span=50, adjust=False).mean().iloc[-1]
        ema200_h1 = close_h1.ewm(span=200, adjust=False).mean().iloc[-1]
        price = close_h1.iloc[-1]

        # ATR para volatilidade
        high_low = df_h1["high"] - df_h1["low"]
        atr_h1 = high_low.rolling(14).mean().iloc[-1]
        volatility_pct = (atr_h1 / price) * 100

        if volatility_pct > 0.4:  # XAU extremamente violento
            return "HIGH_VOLATILITY"

        # Tendência
        if price > ema50_h1 and ema50_h1 > ema200_h1:
            return "TREND_UP"
        if price < ema50_h1 and ema50_h1 < ema200_h1:
            return "TREND_DOWN"

        return "RANGE"

    def _evaluate_news_risk(self) -> bool:
        """
        Consulta se estamos na janela proibida de notícias usando o config
        (pauseOnHighImpactNewsMinutesBefore/After).
        TODO: Conectar feed de notícias ao vivo (ForexFactory/N8N).
        Por ora, assume fluxo livre caso useNewsFilter seja false,
        ou valida horários rígidos mockados.
        """
        if not self.ag_cfg.useNewsFilter:
            return False
            
        # Simulação temporária: proíbe trades perto do rollover (ex: 23:55-00:05)
        now = datetime.utcnow()
        if now.hour == 23 and now.minute > 50:
            return True
        if now.hour == 0 and now.minute < 10:
            return True
            
        return False

    def _check_spread_filter(self) -> bool:
        """Verifica se o spread atual está acima do teto permitido."""
        if not self.ag_cfg.useSpreadFilter:
            return False
            
        broker_sym = self.settings.resolve_broker_symbol(self.ag_cfg.symbol)
        info = mt5.symbol_info(broker_sym)
        if not info:
            return True # Falhou ao ler info, bloqueia por segurança
            
        spread = info.spread
        if spread > self.ag_cfg.maxSpreadPoints:
            logger.warning("[AutoGold] Bloqueado por spread alto: %d > teto %d", spread, self.ag_cfg.maxSpreadPoints)
            return True
            
        return False

    # ── 2. Decisão e Dimensionamento ───────────────────────────────────────

    def _select_strategy(self, regime: str, df_signal: pd.DataFrame) -> (str, Optional[str]):
        """
        Define qual estratégia usar:
        Trend Pullback (A), Breakout (B), No Trade (C)
        Retorna (NomeEstrategia, Direcao ["BUY", "SELL", None])
        """
        if regime in ("NO_TRADE", "NEWS_RISK", "HIGH_VOLATILITY"):
            return ("NO_TRADE", None)

        if regime == "RANGE" and not self.ag_cfg.allowTradingDuringRange:
            return ("NO_TRADE", None)

        # Lógica de Pullback para TREND_UP (Ex: preço toca Média de 20 e faz candle azul)
        if regime == "TREND_UP":
            ema20 = df_signal["close"].ewm(span=20, adjust=False).mean().iloc[-1]
            price = df_signal["close"].iloc[-1]
            if price > ema20:
                return ("TREND_PULLBACK", "BUY")

        if regime == "TREND_DOWN":
            ema20 = df_signal["close"].ewm(span=20, adjust=False).mean().iloc[-1]
            price = df_signal["close"].iloc[-1]
            if price < ema20:
                return ("TREND_PULLBACK", "SELL")

        return ("NO_TRADE", None)

    def _calculate_dynamic_lot(self, stop_loss_dist: float) -> float:
        """Calcula lote com base no perfil de risco. Sempre determinístico."""
        if self.ag_cfg.lotSizingMode == "fixed":
            return min(max(self.ag_cfg.fixedLot, self.ag_cfg.minLot), self.ag_cfg.maxLot)

        account_info = mt5.account_info()
        if not account_info:
            return self.ag_cfg.minLot

        balance = account_info.balance
        risk_cash = balance * (self.ag_cfg.riskPerTradePct / 100.0)
        
        # Em XAUUSD, 1 lote = 100 onças (em contas padrão). Value = tick_value / tick_size.
        broker_sym = self.settings.resolve_broker_symbol(self.ag_cfg.symbol)
        info = mt5.symbol_info(broker_sym)
        
        if not info or info.trade_tick_size == 0 or stop_loss_dist <= 0:
            return self.ag_cfg.minLot
            
        tick_val = info.trade_tick_value
        tick_size = info.trade_tick_size
        loss_in_ticks = stop_loss_dist / tick_size
        
        if loss_in_ticks <= 0:
            return self.ag_cfg.minLot

        # Calculate contract lot size correctly based on tick cost
        lot_size = risk_cash / (loss_in_ticks * tick_val)
        
        # Arredondamento e limites do broker + teto do confg
        lot_size = round(lot_size / info.volume_step) * info.volume_step
        return min(max(lot_size, self.ag_cfg.minLot, info.volume_min), self.ag_cfg.maxLot, info.volume_max)

    # ── 3. Motor Principal de Execução (O Fluxo) ───────────────────────────

    def generate_decision(self, ai_confidence: float = 0.5) -> AutomaticGoldDecision:
        """
        Avalia o mercado completo e emite uma decisão restrita.
        Recebe opcionalmente o input cru da IA para atuar como peso extra.
        """
        symbol = self.ag_cfg.symbol
        
        # 1. Checagens duras de infraestrutura (News, Spread)
        if self._evaluate_news_risk():
            return AutomaticGoldDecision(allowed=False, blockReason="Bloqueio por Notícia de Impacto (News Filter)")
            
        if self._check_spread_filter():
            return AutomaticGoldDecision(allowed=False, blockReason="Spread excedeu limites de segurança")
            
        # 2. Confiança Mínima IA
        if ai_confidence < self.ag_cfg.minConfidenceScore:
            return AutomaticGoldDecision(
                allowed=False,
                confidenceScore=ai_confidence,
                blockReason=f"IA Confidence ({ai_confidence:.2f}) < Minimum Allowable ({self.ag_cfg.minConfidenceScore:.2f})"
            )

        # 3. Timeframe preferido
        tf_signal = self.ag_cfg.allowedTimeframes[0] if self.ag_cfg.allowedTimeframes else "M15"
        
        df_h1 = self.dc.fetch_ohlcv(symbol, "H1", bars=300)
        df_m15 = self.dc.fetch_ohlcv(symbol, tf_signal, bars=100)
        
        if df_h1.empty or df_m15.empty:
            return AutomaticGoldDecision(allowed=False, blockReason="Dados H1/M15 insuficientes.")

        # 4. Regime e Estratégia
        regime = self._detect_market_regime(df_h1, df_m15)
        strategy, direction = self._select_strategy(regime, df_m15)
        
        if strategy == "NO_TRADE" or not direction:
            return AutomaticGoldDecision(
                allowed=False, marketRegime=regime,
                blockReason=f"Mercado em regime {regime} sem estratégia aplicável."
            )

        # 5. Dimensionar Stop Loss (via ATR cru)
        atr = df_m15["high"] - df_m15["low"]
        atr_val = atr.rolling(14).mean().iloc[-1]
        
        broker_sym = self.settings.resolve_broker_symbol(symbol)
        tick = mt5.symbol_info_tick(broker_sym)
        if not tick:
            return AutomaticGoldDecision(allowed=False, blockReason="Falha ao ler tick MT5.")
            
        price = tick.ask if direction == "BUY" else tick.bid
        sl_dist = atr_val * self.ag_cfg.atrStopMultiplier
        tp_dist = atr_val * self.ag_cfg.atrTakeMultiplier
        
        sl = price - sl_dist if direction == "BUY" else price + sl_dist
        tp = price + tp_dist if direction == "BUY" else price - tp_dist
        
        # 6. Risco e Lote
        lot = self._calculate_dynamic_lot(sl_dist)

        return AutomaticGoldDecision(
            allowed=True,
            symbol=symbol,
            selectedTimeframe=tf_signal,
            selectedStrategy=strategy,
            marketRegime=regime,
            confidenceScore=ai_confidence,
            recommendedLot=lot,
            direction=direction,
            entryReason=f"Estratégia {strategy} validada com regime {regime}",
            stopLoss=sl,
            takeProfit=tp
        )
