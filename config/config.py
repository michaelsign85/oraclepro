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
    symbol: str
    timeframe: str
    magic_number: int
    deviation: int
    lot_size: float
    max_positions: int
    allowed_hours: Dict[str, str]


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
class AIConfig:
    lstm: LSTMConfig
    sentiment: SentimentConfig
    adaptive: AdaptiveConfig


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
    telegram_enabled: bool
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
class Settings:
    mt5: MT5Config
    trading: TradingConfig
    ai: AIConfig
    risk: RiskConfig
    orchestration: OrchestrationConfig
    resilience: ResilienceConfig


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

    return Settings(
        mt5=MT5Config(**raw["mt5"]),
        trading=TradingConfig(**raw["trading"]),
        ai=AIConfig(
            lstm=LSTMConfig(**raw["ai"]["lstm"]),
            sentiment=SentimentConfig(**raw["ai"]["sentiment"]),
            adaptive=AdaptiveConfig(**raw["ai"]["adaptive"]),
        ),
        risk=RiskConfig(
            **{k: v for k, v in raw["risk"].items()
               if k not in ("trailing_stop", "fibonacci_levels")},
            trailing_stop=TrailingStopConfig(**raw["risk"]["trailing_stop"]),
            fibonacci_levels=raw["risk"]["fibonacci_levels"],
        ),
        orchestration=OrchestrationConfig(
            n8n_webhook_url=raw["orchestration"]["n8n_webhook_url"],
            telegram_enabled=raw["orchestration"]["telegram_enabled"],
            database=DatabaseConfig(**raw["orchestration"]["database"]),
        ),
        resilience=ResilienceConfig(**raw["resilience"]),
    )
