"""
Oracle Pro — Carregador de Configuração
Lê o settings.json e disponibiliza como dataclass imutável.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

_BASE_DIR = Path(__file__).resolve().parent.parent
_DEFAULT_CONFIG = _BASE_DIR / "config" / "settings.json"


# ─────────────────────────── Data-classes ────────────────────────────────────

@dataclass(frozen=True)
class MT5Config:
    account: int
    password: str
    server: str
    path: str
    timeout_ms: int
    symbol_map: Dict[str, str] = field(default_factory=dict)
    """
    Mapeamento de símbolo lógico → nome real no broker atual.
    Ex: {"XAUUSD": "XAUUSD-STD"}
    Permite trocar de broker sem alterar a lógica do sistema.
    """


@dataclass(frozen=True)
class TradingConfig:
    symbols: List[str]
    timeframe: str
    magic_number: int
    deviation: int
    lot_size: float
    max_positions_per_symbol: int
    max_positions_total: int
    allowed_hours: Dict[str, str]

    @property
    def symbol(self) -> str:
        """Retorna o primeiro símbolo (compatibilidade)."""
        return self.symbols[0] if self.symbols else "XAUUSD"


@dataclass(frozen=True)
class LSTMConfig:
    sequence_length: int
    features: List[str]
    hidden_units: List[int]
    dropout: float
    epochs: int
    batch_size: int
    learning_rate: float
    model_path: str


@dataclass(frozen=True)
class SentimentConfig:
    provider: str
    api_key_env: str
    model: str
    max_tokens: int
    enabled: bool


@dataclass(frozen=True)
class AdaptiveConfig:
    trend_threshold: float
    atr_period: int
    rsi_period: int
    macd_fast: int
    macd_slow: int
    macd_signal: int
    regime_lookback: int
    macro_trend_filter: bool = True
    macro_timeframe: str = "H1"


@dataclass(frozen=True)
class SignalThresholdsConfig:
    prob_offset: float
    min_confidence: float
    ranging_confidence: float
    min_rr: float


@dataclass(frozen=True)
class SymbolStrategyConfig:
    """Parâmetros de estratégia específicos por símbolo/categoria."""
    category: str                   # "forex" | "metals" | "crypto"
    lstm_model: str                 # caminho para modelo LSTM dedicado
    rsi_oversold: float             # RSI zona fortemente oversold
    rsi_overbought: float           # RSI zona fortemente overbought
    rsi_mild_oversold: float        # RSI zona levemente oversold
    rsi_mild_overbought: float      # RSI zona levemente overbought
    bb_block_buy_pct: float         # % BB onde BUY é bloqueado (banda superior)
    bb_block_sell_pct: float        # % BB onde SELL é bloqueado (banda inferior)
    ema_spans: List[int]            # períodos das 3 EMAs [rápida, média, lenta]
    bb_period: int                  # período Bollinger Bands
    stoch_period: int               # período Stochastic
    momentum_period: int            # período Momentum
    signal_net_threshold: float     # limiar mínimo de votos líquidos para sinal
    min_confidence: float           # confiança mínima para executar
    ranging_confidence: float       # confiança mínima em mercado lateral
    atr_sl_multiplier: float        # multiplicador ATR para Stop Loss
    atr_tp_multiplier: float        # multiplicador ATR para Take Profit
    trend_threshold: float          # limiar de força de tendência
    # ── Per-symbol trailing/breakeven overrides (opcional) ────────────────
    breakeven_activation_pct: Optional[float] = None   # override do global
    trailing_activation_pct: Optional[float] = None    # override do global
    trailing_step_pct: Optional[float] = None          # override do global


@dataclass(frozen=True)
class AIConfig:
    lstm: LSTMConfig
    sentiment: SentimentConfig
    adaptive: AdaptiveConfig
    signal_thresholds: SignalThresholdsConfig


@dataclass(frozen=True)
class TrailingStopConfig:
    enabled: bool
    activation_pct: float
    step_pct: float


@dataclass(frozen=True)
class RiskConfig:
    max_risk_per_trade_pct: float
    max_daily_loss_pct: float
    atr_sl_multiplier: float
    atr_tp_multiplier: float
    breakeven_enabled: bool
    breakeven_activation_pct: float
    trailing_stop: TrailingStopConfig
    fibonacci_levels: List[float]


@dataclass(frozen=True)
class DatabaseConfig:
    provider: str
    url_env: str
    key_env: str
    table_trades: str
    table_signals: str
    table_logs: str


@dataclass(frozen=True)
class OrchestrationConfig:
    n8n_webhook_url: str
    whatsapp_enabled: bool
    webhook_enabled: bool
    database: DatabaseConfig


@dataclass(frozen=True)
class ResilienceConfig:
    max_retries: int
    retry_delay_seconds: int
    heartbeat_interval_seconds: int
    log_level: str
    log_file: str
    log_max_bytes: int
    log_backup_count: int


@dataclass(frozen=True)
class SimulationTrainingConfig:
    bars_per_symbol: int
    symbols: List[str]
    walk_forward_splits: int
    spread_cost_in_training: bool


@dataclass(frozen=True)
class SimulationConfig:
    """Simula condições reais de mercado mesmo em conta demo."""
    real_conditions_mode: bool
    slippage_points: int        # pontos extras de slippage sintético
    spread_multiplier: float    # multiplicador do spread real (demo tem spread menor)
    commission_per_lot: float   # comissão em USD por lote (round-turn)
    training: SimulationTrainingConfig


@dataclass(frozen=True)
class ForexConfig:
    enabled: bool = True
    lot_size: float = 0.1


@dataclass(frozen=True)
class CryptoConfig:
    enabled: bool = True
    lot_size: float = 0.1


@dataclass(frozen=True)
class AutomaticGoldConfig:
    enabled: bool = False
    tradingMode: str = "manual"
    symbol: str = "XAUUSD"
    riskProfile: str = "conservador"
    autoSelectTimeframe: bool = True
    autoSelectStrategy: bool = True
    useNewsFilter: bool = True
    useSentimentFilter: bool = True
    useVolatilityFilter: bool = True
    useSpreadFilter: bool = True
    maxSpreadPoints: int = 35
    riskPerTradePct: float = 0.25
    dailyLossLimitPct: float = 2.0
    weeklyLossLimitPct: float = 4.0
    maxConsecutiveLosses: int = 3
    maxPositionsPerSymbol: int = 1
    maxTotalPositions: int = 1
    cooldownMinutesBetweenTrades: int = 30
    pauseOnHighImpactNewsMinutesBefore: int = 30
    pauseOnHighImpactNewsMinutesAfter: int = 30
    atrStopMultiplier: float = 1.5
    atrTakeMultiplier: float = 2.5
    trailingEnabled: bool = True
    trailingAtrMultiplier: float = 1.0
    minConfidenceScore: float = 0.60
    allowTradingDuringRange: bool = False
    lotSizingMode: str = "balance_risk_based"
    fixedLot: float = 0.05
    minLot: float = 0.01
    maxLot: float = 1.0
    allowedTimeframes: List[str] = field(default_factory=lambda: ["M15", "H1"])


# ── Broker Profiles ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class BrokerProfileConfig:
    """Perfil de uma corretora individual."""
    label: str
    account: int
    password: str
    server: str
    path: str
    timeout_ms: int = 10000
    symbol_map: Dict[str, str] = field(default_factory=dict)
    notes: str = ""


@dataclass(frozen=True)
class BrokerProfilesConfig:
    """Gerenciamento de múltiplas corretoras."""
    active_profile: str = "tickmill"
    profiles: Dict[str, BrokerProfileConfig] = field(default_factory=dict)


# ── Automatic Synthetics ────────────────────────────────────────────────────

@dataclass(frozen=True)
class BoomCrashStrategyConfig:
    """
    Anti-Spike Trend Continuation (Drift Riding) para Boom & Crash.
    Boom = SELL (drift desce) · Crash = BUY (drift sobe).
    Entra em zona segura entre spikes, surfa 5 velas, sai antes do próximo.
    """
    # Trend detection (EMA 50/200 padrão profissional)
    ema_fast: int = 50
    ema_slow: int = 200
    # RSI 14 com zona segura restrita
    rsi_period: int = 14
    rsi_safe_min: float = 45.0               # RSI mínimo para entrar
    rsi_safe_max: float = 60.0               # RSI máximo para entrar
    rsi_danger_high: float = 65.0            # RSI acima disso = spike provável, NÃO entrar
    rsi_danger_low: float = 35.0             # RSI abaixo disso = spike provável, NÃO entrar
    # ATR 14
    atr_period: int = 14
    # Spike detection
    spike_candle_atr_mult: float = 3.0       # Vela > 3x ATR = spike
    # Per-index: min candles after spike (calibrado com spike_detect_mult)
    # Regra: ~50-60% do intervalo esperado entre spikes
    min_candles_after_spike_300: int = 2      # V7.15e: 3→2 (300 spikes frequentes, cooldown curto)
    min_candles_after_spike_500: int = 4      # V7.15e: 6→4 (30min era muito, 20min suficiente)
    min_candles_after_spike_1000: int = 5     # V7.15e: 8→5 (8v=40min bloqueava demais, 5v=25min)
    # Spike probability filter
    max_consecutive_same_dir: int = 10        # >10 velas contra-drift = spike provável
    max_ema_distance_atr: float = 15.0         # Preço > 15 ATR da EMA50 = anômalo (drift normal = 5-12 ATR)
    # SL/TP
    atr_sl_multiplier: float = 1.5            # SL = ATR × 1.5
    atr_tp_multiplier: float = 2.0            # TP = ATR × 2
    target_candles: int = 5                   # Alvo alternativo: sair em 5 velas
    max_candles: int = 10                     # Máximo: 10 velas forçar saída
    # Breakeven rápido
    breakeven_after_candles: int = 2          # Mover SL para BE após 2 velas em lucro
    # Risk per index type (conservador: risco menor por trade)
    risk_pct_300: float = 0.25                # 300 = mais conservador (era 0.3)
    risk_pct_500: float = 0.40                # 500 = equilíbrio (era 0.5)
    risk_pct_1000: float = 0.70               # 1000 = mais agressivo (era 1.0)
    # Hard SL real no broker (safety net — IA soft management continua)
    hard_sl_atr_mult: float = 2.5             # V8.2: 3.5→2.5 (3.5 causava SL 46pts = -$6.82 em Boom 1000)
    hard_sl_spike_mult: float = 1.0          # V8.2: 1.2→1.0 (spike*1.2 era excessivo)
    # ATR atividade mínima
    atr_activity_lookback: int = 50           # Janela para ATR médio de referência
    atr_activity_factor: float = 0.50         # ATR atual >= ATR_ref × 0.50 (era 0.6, bloqueava períodos quietos)
    # ADX regime detector
    adx_period: int = 14
    adx_sideways: float = 18.0               # ADX < 18 = SIDEWAYS
    adx_strong_trend: float = 30.0           # ADX >= 30 = STRONG TREND
    # Spike detection multiplier por índice (mult × ATR para considerar spike)
    # 300: spikes a cada ~1 vela M5, ATR já incorpora → mult menor
    # 500: spikes a cada ~8 velas M5 → mult médio
    # 1000: spikes a cada ~17 velas M5 → mult maior
    spike_detect_mult_300: float = 1.5
    spike_detect_mult_500: float = 2.0
    spike_detect_mult_1000: float = 2.5
    # Spike risk model (intervalo esperado entre spikes em velas M5)
    spike_risk_expected_300: int = 5          # 300 = ~1 spike por vela M5
    spike_risk_expected_500: int = 10         # 500 = ~8-10 velas entre spikes
    spike_risk_expected_1000: int = 20        # 1000 = ~17-20 velas entre spikes
    spike_risk_max: float = 2.0              # SpikeRisk > 2.0 → bloqueia (era 1.5, apertado demais p/ Crash 300)
    # Exaustão de movimento
    exhaust_lookback: int = 5                 # Soma corpo últimas N velas
    exhaust_atr_mult: float = 5.0             # Soma > N × ATR → esticado
    # ── Micro-Scalp: saída rápida por $ (defaults para 500) ──
    scalp_target_usd: float = 1.00            # Fechar ao atingir $1 de lucro (500 default)
    scalp_max_loss_usd: float = 1.50          # Fechar ao perder $1.50 (500 default)
    scalp_max_seconds: int = 480              # Máximo 8 minutos (480s) de exposição
    scalp_trail_trigger_usd: float = 0.60     # Iniciar trailing ao atingir $0.60
    scalp_trail_lock_pct: float = 0.40        # Travar 40% do pico de lucro ($)
    scalp_breakeven_usd: float = 0.15         # Mover SL para breakeven após $0.15 de lucro
    # ── Micro-Scalp per-index: targets diferenciados (300=frequente/pequeno, 1000=raro/grande) ──
    # V8.1: 300 ajustado para sym_min=0.50 (Deriv). Com SL ~$8-13/lot, 0.50 lot = $4-6.50 risco.
    # Valores antigos ($0.50/$0.75) causavam 100% bloqueio no lot guard.
    scalp_target_usd_300: float = 2.50        # 300: 0.50 lot × ~5pts = $2.50
    scalp_max_loss_usd_300: float = 3.50      # 300: 0.50 lot × ~7pts = $3.50
    scalp_target_usd_1000: float = 1.50       # V8.2: 2.00→1.50 (dados: wins $0.80-$1.03 via trailing)
    scalp_max_loss_usd_1000: float = 2.00     # V8.2: 2.50→2.00 (cortar perdas mais rápido)
    # ── SpikeCatcher: ganhar COM os spikes (direção INVERTIDA) ──
    spike_catch_enabled: bool = True           # Ativar SpikeCatcher
    spike_catch_min_risk: float = 1.5          # SpikeRisk mínimo para ativar (500 default)
    spike_catch_min_confidence: float = 0.65   # Confiança mínima do drift (era 0.50, muito permissivo)
    spike_catch_target_usd: float = 3.00       # Alvo: $3 (500 default)
    spike_catch_max_loss_usd: float = 2.00     # Stop: $2 (500 default)
    spike_catch_max_seconds: int = 300         # Máximo 5 minutos (spike vem rápido ou não vem)
    spike_catch_trail_trigger_usd: float = 1.50  # Trailing a partir de $1.50
    spike_catch_trail_lock_pct: float = 0.50   # Travar 50% do pico
    # ── SpikeCatcher per-index (300=spikes frequentes/menores, 1000=spikes raros/enormes) ──
    spike_catch_min_risk_300: float = 1.2      # 300: spikes mais frequentes, threshold menor
    # V8.1: 300 ajustado para sym_min=0.50 (Deriv). Antigo $1.50/$1.00 causava bloqueio total.
    spike_catch_target_usd_300: float = 5.00   # 300: 0.50 lot × ~10pts spike
    spike_catch_max_loss_usd_300: float = 4.00 # 300: 0.50 lot × ~8pts guard
    spike_catch_min_risk_1000: float = 1.8     # 1000: spikes muito espaçados, threshold maior
    spike_catch_target_usd_1000: float = 5.00  # 1000: spikes enormes, target ambicioso
    spike_catch_max_loss_usd_1000: float = 3.00  # 1000: dar mais espaço


@dataclass(frozen=True)
class VolatilityStrategyConfig:
    """Estratégia multi-strategy para Volatility indices (V7)."""
    # ── EMAs ──
    ema_spans: List[int] = field(default_factory=lambda: [8, 21, 55])
    rsi_period: int = 14                          # V7: era 7, agora 14 padrão
    rsi_oversold: float = 25.0
    rsi_overbought: float = 75.0
    bb_period: int = 20
    bb_std: int = 2
    # Pesos legados (usado como fallback)
    mean_reversion_weight: float = 0.4
    momentum_weight: float = 0.6
    # SL/TP base
    atr_sl_multiplier: float = 1.5                # V7: era 1.0, agora ATR×1.5 (padrão da Trend Pullback)
    atr_tp_multiplier: float = 2.5                # V7: era 2.0, agora ATR×2.5 (Trend Pullback)
    trailing_aggressive: bool = True
    # ADX regime detector
    adx_period: int = 14
    adx_sideways: float = 18.0
    adx_strong_trend: float = 30.0
    # ── Strategy 1: Trend Pullback (PRINCIPAL) ──
    tp_ema_fast: int = 50
    tp_ema_slow: int = 200
    tp_rsi_buy_min: float = 45.0
    tp_rsi_buy_max: float = 65.0
    tp_rsi_sell_min: float = 35.0
    tp_rsi_sell_max: float = 55.0
    tp_adx_min: float = 15.0                       # V7.7: 20→15 (ADX=16-17 bloqueava tudo em SIDEWAYS)
    tp_ema_touch_atr_mult: float = 1.0            # Price dentro de 1×ATR da EMA50
    tp_sl_atr: float = 2.5                         # V8.1: 4.0→2.5 (4×ATR causava -$20 loss vs wins de $1-5, R:R destruído)
    tp_tp_atr: float = 4.0                         # V8.1: 6.0→4.0 (proporcional ao SL, R/R 1:1.6)
    # ── Strategy 2: Breakout Continuation ──
    bo_ema_fast: int = 20
    bo_ema_slow: int = 50
    bo_lookback: int = 10                          # Máxima/mínima de 10 velas
    bo_sl_atr: float = 2.0                         # V8.1: 3.0→2.0 (breakout rápido não precisa SL largo)
    bo_tp_atr: float = 3.5                         # V8.1: 5.0→3.5 (R/R 1:1.75)
    # ── Strategy 3: Mean Reversion (extremos) ──
    mr_rsi_buy: float = 30.0                        # V7.7: 25→30 (Vol RSI=24-39, precisa capturar)
    mr_rsi_sell: float = 70.0                        # V7.7: 75→70
    mr_bb_buy: float = 0.10                        # BB position < 10%
    mr_bb_sell: float = 0.90                        # BB position > 90%
    mr_adx_max: float = 25.0                        # Bloquear se ADX > 25
    mr_sl_atr: float = 1.5                          # V7.14: 1.0→1.5
    mr_tp_atr: float = 2.0                          # V7.14: 1.5→2.0
    # ── Strategy 4: Volatility Expansion ──
    ve_atr_mult: float = 1.5                        # ATR atual > média × 1.5
    ve_sl_atr: float = 2.5                          # V7.14: 1.5→2.5 (expansão = ATR alto, precisa SL maior)
    ve_tp_atr: float = 4.0                          # V7.14: 3.0→4.0
    # ── V100 Overrides (V100 tem ~30-40% mais ATR que V75, precisa ajustes finos) ──
    # V100: SL/TP maiores (mais volátil), RSI mais permissivo, ADX threshold menor
    v100_tp_sl_atr: float = 2.0                     # V8.2: 3.5→2.0 (SL ~6.6pts vs 11.5pts; 11pt SL causava -$4.31)
    v100_tp_tp_atr: float = 3.5                     # V8.2: 5.5→3.5 (TP mais realístico para trailing exits, R/R 1:1.75)
    v100_bo_sl_atr: float = 2.0                     # V8.2: 2.5→2.0 (breakout falso não merece SL largo)
    v100_bo_tp_atr: float = 3.5                     # V8.2: 4.5→3.5 (R/R 1:1.75)
    v100_mr_rsi_buy: float = 35.0                   # V100: MR RSI buy 30→35 (fica oversold mais tempo)
    v100_mr_rsi_sell: float = 65.0                  # V100: MR RSI sell 70→65 (fica overbought mais tempo)
    v100_mr_adx_max: float = 20.0                   # V100: MR ADX max 25→20 (ADX naturalmente alto)
    v100_tp_rsi_buy_min: float = 40.0               # V100: TP RSI buy min 45→40 (RSI oscila mais)
    v100_tp_rsi_buy_max: float = 70.0               # V100: TP RSI buy max 65→70
    v100_tp_rsi_sell_min: float = 30.0              # V100: TP RSI sell min 35→30
    v100_tp_rsi_sell_max: float = 60.0              # V100: TP RSI sell max 55→60
    v100_tp_adx_min: float = 12.0                   # V100: ADX min 15→12 (ADX parece baixo naturalmente)
    v100_tp_ema_touch_atr_mult: float = 1.5         # V100: EMA touch 1.0→1.5 (puxa mais longe da EMA)
    v100_ve_sl_atr: float = 3.5                     # V100: SL VolExpansion 2.5→3.5
    v100_ve_tp_atr: float = 5.5                     # V100: TP VolExpansion 4.0→5.5



@dataclass(frozen=True)
class AutomaticSyntheticsConfig:
    """Configuração do motor de sintéticos (Boom/Crash + Volatility)."""
    enabled: bool = False
    tradingMode: str = "manual"
    riskProfile: str = "moderado"
    symbols_boom_crash: List[str] = field(default_factory=lambda: [
        "Boom 300 Index", "Boom 500 Index", "Boom 1000 Index",
        "Crash 300 Index", "Crash 500 Index", "Crash 1000 Index",
    ])
    symbols_volatility: List[str] = field(default_factory=lambda: [
        "Volatility 10 Index", "Volatility 25 Index", "Volatility 50 Index",
        "Volatility 75 Index", "Volatility 100 Index",
    ])
    active_symbols: List[str] = field(default_factory=lambda: [
        "Boom 300 Index", "Boom 500 Index", "Boom 1000 Index",
        "Crash 300 Index", "Crash 500 Index", "Crash 1000 Index",
        "Volatility 75 Index", "Volatility 100 Index",
    ])
    timeframe: str = "M5"
    maxSpreadPoints: int = 100
    riskPerTradePct: float = 0.5
    dailyLossLimitPct: float = 3.0
    weeklyLossLimitPct: float = 5.0
    maxConsecutiveLosses: int = 4
    maxPositionsPerSymbol: int = 1
    maxTotalPositions: int = 3
    cooldownMinutesBetweenTrades: int = 10
    atrStopMultiplier: float = 1.5
    atrTakeMultiplier: float = 2.5
    trailingEnabled: bool = True
    trailingAtrMultiplier: float = 1.0
    minConfidenceScore: float = 0.35
    lotSizingMode: str = "balance_risk_based"
    fixedLot: float = 0.2
    minLot: float = 0.2
    maxLot: float = 5.0
    # Spread vs ATR filter (Boom/Crash tem spreads maiores, ratio separado)
    spread_atr_max_ratio: float = 0.15              # Volatility: spread <= 15% ATR
    spread_atr_max_ratio_boom_crash: float = 0.60   # Boom/Crash: spread <= 60% ATR (era 0.35, bloqueava Boom 300 que tem ~0.50 natural)
    # Equity protection
    equity_drawdown_pause_pct: float = 2.0    # pausa se equity cair >2% em 15min
    equity_drawdown_window_min: int = 15      # janela de tempo em minutos
    # Drawdown slope (velocidade de piora)
    drawdown_slope_atr_per_min: float = 0.5   # pts/min em ATR → fechar antecipado
    boom_crash_strategy: BoomCrashStrategyConfig = field(default_factory=BoomCrashStrategyConfig)
    volatility_strategy: VolatilityStrategyConfig = field(default_factory=VolatilityStrategyConfig)


@dataclass(frozen=True)
class Settings:
    mt5: MT5Config
    trading: TradingConfig
    ai: AIConfig
    risk: RiskConfig
    orchestration: OrchestrationConfig
    resilience: ResilienceConfig
    simulation: SimulationConfig
    automatic_gold: AutomaticGoldConfig
    symbol_strategies: Dict[str, SymbolStrategyConfig] = field(default_factory=dict)
    broker_profiles: BrokerProfilesConfig = field(default_factory=BrokerProfilesConfig)
    automatic_synthetics: AutomaticSyntheticsConfig = field(default_factory=AutomaticSyntheticsConfig)
    forex: ForexConfig = field(default_factory=ForexConfig)
    crypto: CryptoConfig = field(default_factory=CryptoConfig)

    def get_symbol_strategy(self, symbol: str) -> Optional[SymbolStrategyConfig]:
        """Retorna a estratégia configurada para o símbolo, ou None se não definida."""
        return self.symbol_strategies.get(symbol.upper())

    def resolve_broker_symbol(self, logical_symbol: str) -> str:
        """
        Traduz nome lógico do símbolo para o nome real no broker atual.
        Se não houver mapeamento, retorna o nome original.

        Exemplos:
          VTMarkets: XAUUSD  → XAUUSD-STD
          Tickmill:  XAUUSD  → XAUUSD  (sem mapeamento = retorna igual)
          Deriv:     XAUUSD  → XAUUSD  (sem mapeamento = retorna igual)
        
        Para trocar de broker: apenas atualize symbol_map em settings.json.
        """
        return self.mt5.symbol_map.get(logical_symbol, logical_symbol)


# ─────────────────────────── Loader ──────────────────────────────────────────

def _resolve_env(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Substitui valores que terminam em '_env' pela variável de ambiente correspondente."""
    resolved = {}
    for key, value in raw.items():
        if isinstance(value, dict):
            resolved[key] = _resolve_env(value)
        elif isinstance(key, str) and key.endswith("_env"):
            resolved[key] = value  # mantém a chave; o módulo consumidor resolve
        else:
            resolved[key] = value
    return resolved


def load_settings(path: Path | str = _DEFAULT_CONFIG) -> Settings:
    """Carrega e valida o arquivo de configuração JSON."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {path}")

    with open(path, "r", encoding="utf-8") as fh:
        raw: Dict[str, Any] = json.load(fh)

    raw = _resolve_env(raw)

    # ── Compatibilidade: trading.symbol → trading.symbols ────────────────────
    t = raw["trading"]
    if "symbols" not in t and "symbol" in t:
        t["symbols"] = [t.pop("symbol")]
    elif "symbol" in t and "symbols" in t:
        t.pop("symbol", None)
    if "max_positions" in t and "max_positions_per_symbol" not in t:
        t["max_positions_per_symbol"] = t.pop("max_positions")
        t.setdefault("max_positions_total", t["max_positions_per_symbol"] * 3)
    t.pop("max_positions", None)

    # ── Ignora chaves extras de orchestration ────────────────────────────────
    orch = raw["orchestration"]
    orch.pop("evolution_api", None)

    # ── signal_thresholds com defaults ───────────────────────────────────────
    st = raw["ai"].get("signal_thresholds", {})
    st.setdefault("prob_offset", 0.04)
    st.setdefault("min_confidence", 0.15)
    st.setdefault("ranging_confidence", 0.25)
    st.setdefault("min_rr", 1.2)

    # ── Simulation com defaults seguros ─────────────────────────────────────
    sim_raw = raw.get("simulation", {})
    sim_train_raw = sim_raw.get("training", {})
    sim_train = SimulationTrainingConfig(
        bars_per_symbol=sim_train_raw.get("bars_per_symbol", 15000),
        symbols=sim_train_raw.get("symbols", ["XAUUSD", "EURUSD", "GBPUSD"]),
        walk_forward_splits=sim_train_raw.get("walk_forward_splits", 5),
        spread_cost_in_training=sim_train_raw.get("spread_cost_in_training", True),
    )
    simulation = SimulationConfig(
        real_conditions_mode=sim_raw.get("real_conditions_mode", False),
        slippage_points=sim_raw.get("slippage_points", 5),
        spread_multiplier=sim_raw.get("spread_multiplier", 1.5),
        commission_per_lot=sim_raw.get("commission_per_lot", 3.50),
        training=sim_train,
    )

    # ── Symbol Strategies (per-symbol overrides) ────────────────────────────
    symbol_strategies: Dict[str, SymbolStrategyConfig] = {}
    raw_sym_strats = raw.get("symbol_strategies", {})
    for sym, cfg in raw_sym_strats.items():
        try:
            # Filtrar campos extras que não existem no dataclass
            valid_fields = {f.name for f in SymbolStrategyConfig.__dataclass_fields__.values()}
            filtered_cfg = {k: v for k, v in cfg.items() if k in valid_fields}
            symbol_strategies[sym.upper()] = SymbolStrategyConfig(**filtered_cfg)
        except TypeError as e:
            import warnings
            warnings.warn(f"Configuração inválida para símbolo '{sym}': {e}")

    # Extrair symbol_map antes de passar ao MT5Config (evita TypeError)
    mt5_raw = dict(raw["mt5"])
    symbol_map: Dict[str, str] = mt5_raw.pop("symbol_map", {})

    # ── Broker Profiles (multi-broker) ───────────────────────────────────────
    raw_bp = raw.get("broker_profiles", {})
    broker_profiles_dict: Dict[str, BrokerProfileConfig] = {}
    for name, bp in raw_bp.get("profiles", {}).items():
        try:
            valid_bp_fields = {f.name for f in BrokerProfileConfig.__dataclass_fields__.values()}
            filtered_bp = {k: v for k, v in bp.items() if k in valid_bp_fields}
            broker_profiles_dict[name] = BrokerProfileConfig(**filtered_bp)
        except TypeError:
            pass
    broker_profiles = BrokerProfilesConfig(
        active_profile=raw_bp.get("active_profile", "tickmill"),
        profiles=broker_profiles_dict,
    )

    # ── Automatic Synthetics ─────────────────────────────────────────────────
    raw_synth = raw.get("automatic_synthetics", {})
    raw_bc_strat = raw_synth.pop("boom_crash_strategy", {}) if isinstance(raw_synth.get("boom_crash_strategy"), dict) else {}
    raw_vol_strat = raw_synth.pop("volatility_strategy", {}) if isinstance(raw_synth.get("volatility_strategy"), dict) else {}
    # Filtrar campos desconhecidos (settings.json pode ter campos antigos)
    bc_fields = {f.name for f in BoomCrashStrategyConfig.__dataclass_fields__.values()}
    raw_bc_strat = {k: v for k, v in raw_bc_strat.items() if k in bc_fields}
    vol_fields = {f.name for f in VolatilityStrategyConfig.__dataclass_fields__.values()}
    raw_vol_strat = {k: v for k, v in raw_vol_strat.items() if k in vol_fields}
    # Remover chaves de sub-estratégia do dict principal antes de construir
    synth_clean = {k: v for k, v in raw_synth.items() if k not in ("boom_crash_strategy", "volatility_strategy")}
    automatic_synthetics = AutomaticSyntheticsConfig(
        **synth_clean,
        boom_crash_strategy=BoomCrashStrategyConfig(**raw_bc_strat) if raw_bc_strat else BoomCrashStrategyConfig(),
        volatility_strategy=VolatilityStrategyConfig(**raw_vol_strat) if raw_vol_strat else VolatilityStrategyConfig(),
    )

    return Settings(
        mt5=MT5Config(**mt5_raw, symbol_map=symbol_map),
        trading=TradingConfig(**raw["trading"]),
        ai=AIConfig(
            lstm=LSTMConfig(**raw["ai"]["lstm"]),
            sentiment=SentimentConfig(**raw["ai"]["sentiment"]),
            adaptive=AdaptiveConfig(**raw["ai"]["adaptive"]),
            signal_thresholds=SignalThresholdsConfig(**st),
        ),
        risk=RiskConfig(
            **{k: v for k, v in raw["risk"].items()
               if k not in ("trailing_stop", "fibonacci_levels", "breakeven_enabled", "breakeven_activation_pct")},
            breakeven_enabled=raw["risk"].get("breakeven_enabled", True),
            breakeven_activation_pct=raw["risk"].get("breakeven_activation_pct", 0.3),
            trailing_stop=TrailingStopConfig(**raw["risk"]["trailing_stop"]),
            fibonacci_levels=raw["risk"]["fibonacci_levels"],
        ),
        orchestration=OrchestrationConfig(
            n8n_webhook_url=raw["orchestration"]["n8n_webhook_url"],
            whatsapp_enabled=raw["orchestration"]["whatsapp_enabled"],
            webhook_enabled=raw["orchestration"].get("webhook_enabled", True),
            database=DatabaseConfig(**raw["orchestration"]["database"]),
        ),
        resilience=ResilienceConfig(**raw["resilience"]),
        simulation=simulation,
        automatic_gold=AutomaticGoldConfig(**raw.get("automatic_gold", {})),
        symbol_strategies=symbol_strategies,
        broker_profiles=broker_profiles,
        automatic_synthetics=automatic_synthetics,
        forex=ForexConfig(**raw.get("forex", {})),
        crypto=CryptoConfig(**raw.get("crypto", {})),
    )
