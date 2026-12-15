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
class AutomaticGoldConfig:
    enabled: bool = False
    tradingMode: str = "manual"
    symbol: str = "XAUUSD"
    earlyEmergencyExit: bool = False
    highImpactCalendar: str = ""
    xgbDemo: bool = False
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
    Hybrid Trend Shift + Pullback + Anti-Spike para Boom & Crash.
    Boom = SELL (drift desce). Crash = BUY (drift sobe).
    A IA atua apenas como ajuste de confianca/risco, nunca como preditor de spike.
    """
    # Trend shift + pullback
    ema_fast: int = 20
    ema_slow: int = 50
    rsi_period: int = 14
    atr_period: int = 14
    adx_period: int = 14
    stoch_k_period: int = 5
    stoch_d_period: int = 3
    stoch_slowing: int = 3
    min_ema20_slope_atr: float = 0.03        # slope EMA20 minimo em ATR
    pullback_ema20_atr_mult: float = 1.25    # pullback deve chegar perto da EMA20
    max_entry_ema20_distance_atr: float = 2.20
    continuation_ema20_distance_atr: float = 4.50  # permite drift continuation sem pullback perfeito
    continuation_adx_min: float = 16.0
    trend_shift_adx_min: float = 14.0
    min_confidence: float = 0.68
    ai_confirm_boost: float = 0.05
    ai_contra_penalty: float = 0.10
    # RSI por tipo
    boom_rsi_entry_min: float = 38.0
    boom1000_allow_stoch_continuation: bool = False
    boom1000_relax_entry_rsi: bool = False
    boom1000_allow_opposing_h1: bool = False
    boom_rsi_entry_max: float = 58.0
    boom_rsi_block_low: float = 25.0
    boom_rsi_block_high: float = 65.0
    crash_rsi_entry_min: float = 42.0
    crash_rsi_entry_max: float = 62.0
    crash_rsi_block_low: float = 35.0
    crash_rsi_block_high: float = 75.0
    # Spike detection
    spike_candle_atr_mult: float = 3.0       # vela > mult x ATR = spike
    # Per-index: min candles after spike (calibrado com spike_detect_mult)
    # Regra: ~50-60% do intervalo esperado entre spikes
    min_candles_after_spike_300: int = 2      # V7.15e: 3→2 (300 spikes frequentes, cooldown curto)
    min_candles_after_spike_500: int = 4      # V7.15e: 6→4 (30min era muito, 20min suficiente)
    min_candles_after_spike_1000: int = 5     # V7.15e: 8→5 (8v=40min bloqueava demais, 5v=25min)
    # Spike probability filter
    max_consecutive_same_dir: int = 10        # >10 velas contra-drift = spike provável
    max_ema_distance_atr: float = 2.20        # distancia max ate EMA20 na entrada
    # SL/TP
    atr_sl_multiplier: float = 3.0            # Hard SL base = ATR x 3
    atr_tp_multiplier: float = 2.0            # NORMAL_TREND = ATR x 2
    strong_trend_tp_atr: float = 2.5
    normal_trend_tp_atr: float = 2.0
    sideways_tp_atr: float = 1.2
    target_candles: int = 5                   # Alvo alternativo: sair em 5 velas
    max_candles: int = 12                     # timeout conservador em velas M5
    breakeven_atr_trigger: float = 0.80
    trailing_start_atr: float = 1.20
    trailing_lock_pct: float = 0.45
    thesis_loss_atr: float = 1.20
    thesis_min_age_seconds: int = 300
    # Risk per index type (conservador: risco menor por trade)
    risk_pct_300: float = 0.25                # 300 = mais conservador (era 0.3)
    risk_pct_500: float = 0.40                # 500 = equilíbrio (era 0.5)
    risk_pct_1000: float = 0.70               # 1000 = mais agressivo (era 1.0)
    # Hard SL real no broker (safety net — IA soft management continua)
    hard_sl_atr_mult: float = 3.5             # Hard SL = max(ATR×3.5, spike×1.2)
    hard_sl_spike_mult: float = 1.2           # Hard SL >= maior_spike_recente × 1.2
    # ATR atividade mínima
    atr_activity_lookback: int = 50           # Janela para ATR médio de referência
    atr_activity_factor: float = 0.6          # ATR atual >= ATR_ref × 0.6
    adx_sideways: float = 18.0               # ADX < 18 = SIDEWAYS
    adx_strong_trend: float = 28.0           # ADX >= 28 = STRONG TREND
    atr_high_activity_factor: float = 1.8     # ATR atual muito acima da media = HIGH_VOLATILITY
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
    spike_risk_max: float = 1.5              # SpikeRisk > 1.5 → bloqueia (era 0.8, janela muito estreita)
    # Exaustão de movimento
    exhaust_lookback: int = 5                 # Soma corpo últimas N velas
    exhaust_atr_mult: float = 5.0             # Soma > N × ATR → esticado


@dataclass(frozen=True)
class VolatilityStrategyConfig:
    """Estratégia multi-strategy para Volatility indices (V7)."""
    # ── EMAs ──
    ema_spans: List[int] = field(default_factory=lambda: [8, 21, 55])
    rsi_period: int = 14                          # V7: era 7, agora 14 padrão
    rsi_oversold: float = 25.0
    rsi_overbought: float = 75.0
    vol75_confirm_reversal_macd_sign: bool = False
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
    tp_sl_atr: float = 2.5                         # V8.2b: reduz loss grande sem estrangular pullback
    tp_tp_atr: float = 4.0                         # V8.2b: TP mais realista para exits/trailing
    # ── Strategy 2: Breakout Continuation ──
    bo_ema_fast: int = 20
    bo_ema_slow: int = 50
    bo_lookback: int = 10                          # Máxima/mínima de 10 velas
    bo_sl_atr: float = 2.0                         # V8.2b: breakout falso nao merece SL largo
    bo_tp_atr: float = 3.5                         # V8.2b: TP proporcional ao SL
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
    # V8.2b: overrides para Volatility 100, que tem comportamento diferente do V75.
    v100_tp_sl_atr: float = 2.0
    v100_tp_tp_atr: float = 3.5
    v100_bo_sl_atr: float = 2.0
    v100_bo_tp_atr: float = 3.5
    v100_mr_rsi_buy: float = 35.0
    v100_mr_rsi_sell: float = 65.0
    v100_mr_adx_max: float = 20.0
    v100_tp_rsi_buy_min: float = 40.0
    v100_tp_rsi_buy_max: float = 70.0
    v100_tp_rsi_sell_min: float = 30.0
    v100_tp_rsi_sell_max: float = 60.0
    v100_tp_adx_min: float = 12.0
    v100_tp_ema_touch_atr_mult: float = 1.5
    v100_ve_sl_atr: float = 3.5
    v100_ve_tp_atr: float = 5.5


@dataclass(frozen=True)
class AutomaticSyntheticsConfig:
    """Configuração do motor de sintéticos (Boom/Crash + Volatility)."""
    enabled: bool = False
    weekend_only: bool = False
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
    symbols_synthetic_crypto: List[str] = field(default_factory=lambda: [
        "BTCUSD",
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
    spread_atr_max_ratio_synthetic_crypto: float = 0.50  # BTCUSD sintético: spread natural maior vs ATR M5
    # Equity protection
    equity_drawdown_pause_pct: float = 2.0    # pausa se equity cair >2% em 15min
    equity_drawdown_window_min: int = 15      # janela de tempo em minutos
    # Drawdown slope (velocidade de piora)
    drawdown_slope_atr_per_min: float = 0.5   # pts/min em ATR → fechar antecipado
    boom_crash_strategy: BoomCrashStrategyConfig = field(default_factory=BoomCrashStrategyConfig)
    volatility_strategy: VolatilityStrategyConfig = field(default_factory=VolatilityStrategyConfig)


@dataclass(frozen=True)
class TradingProfileConfig:
    """Configuração de perfil de trading (Forex/Metals/Crypto vs Sintéticos)."""
    name: str
    description: str
    symbols: List[str] = field(default_factory=list)
    symbols_synthetics: List[str] = field(default_factory=list)
    timeframe: str = "M5"
    max_positions_per_symbol: int = 2
    max_positions_total: int = 8
    risk_per_trade_pct: float = 1.5
    daily_loss_limit_pct: float = 5.0
    cooldown_minutes: int = 15
    atr_sl_multiplier: float = 1.8
    atr_tp_multiplier: float = 2.5
    min_confidence: float = 0.35
    lot_size: float = 0.1
    enable_synthetics: bool = False
    synthetic_risk_per_trade_pct: float = 0.5
    synthetic_max_positions: int = 3


@dataclass(frozen=True)
class TradingProfilesConfig:
    """Gerenciamento de múltiplos perfis de trading."""
    active_profile: str = "forex_metal_crypto"
    profiles: Dict[str, TradingProfileConfig] = field(default_factory=dict)

    def get_active(self) -> Optional[TradingProfileConfig]:
        """Retorna o perfil ativo."""
        return self.profiles.get(self.active_profile)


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
    trading_profiles: TradingProfilesConfig = field(default_factory=TradingProfilesConfig)

    def get_symbol_strategy(self, symbol: str) -> Optional[SymbolStrategyConfig]:
        """Retorna a estratégia configurada para o símbolo, ou None se não definida."""
        return self.symbol_strategies.get(symbol.upper())

    def get_active_profile(self) -> Optional[TradingProfileConfig]:
        """Retorna o perfil de trading ativo."""
        return self.trading_profiles.get_active()

    def get_active_symbols(self) -> List[str]:
        """Retorna símbolos ativos baseados no perfil."""
        profile = self.get_active_profile()
        if not profile:
            return self.trading.symbols
        return profile.symbols

    def get_risk_per_trade_pct(self) -> float:
        """Retorna risco por trade baseado no perfil ativo."""
        profile = self.get_active_profile()
        if profile:
            return profile.risk_per_trade_pct
        return self.risk.max_risk_per_trade_pct

    def get_max_positions_total(self) -> int:
        """Retorna max posições total baseado no perfil ativo."""
        profile = self.get_active_profile()
        if profile:
            return profile.max_positions_total
        return self.trading.max_positions_total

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

    # ── Trading Profiles ────────────────────────────────────────────────────
    raw_tp = raw.get("trading_profiles", {})
    profiles_dict: Dict[str, TradingProfileConfig] = {}
    for name, cfg in raw_tp.get("profiles", {}).items():
        try:
            valid_tp_fields = TradingProfileConfig.__dataclass_fields__.keys()
            filtered_tp = {k: v for k, v in cfg.items() if k in valid_tp_fields}
            filtered_tp["name"] = name
            profiles_dict[name] = TradingProfileConfig(**filtered_tp)
        except Exception as e:
            print(f"Erro ao carregar perfil '{name}': {e}")
    trading_profiles = TradingProfilesConfig(
        active_profile=raw_tp.get("active_profile", "forex_metal_crypto"),
        profiles=profiles_dict,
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
        trading_profiles=trading_profiles,
    )
