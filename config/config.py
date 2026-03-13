"""
Oracle Pro — Carregador de Configuração
Lê o settings.json e disponibiliza como dataclass imutável.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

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


@dataclass(frozen=True)
class SignalThresholdsConfig:
    prob_offset: float
    min_confidence: float
    ranging_confidence: float
    min_rr: float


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
class Settings:
    mt5: MT5Config
    trading: TradingConfig
    ai: AIConfig
    risk: RiskConfig
    orchestration: OrchestrationConfig
    resilience: ResilienceConfig
    simulation: SimulationConfig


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

    return Settings(
        mt5=MT5Config(**raw["mt5"]),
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
    )
