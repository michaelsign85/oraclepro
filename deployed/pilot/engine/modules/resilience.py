"""
Oracle Pro — Módulo de Resiliência e Logging
Reconexão automática, heartbeat, tratamento robusto de erros e logs rotativos.
"""

from __future__ import annotations

import functools
import logging
import logging.handlers
import time
from pathlib import Path
from typing import Callable, Optional

from config.config import Settings

logger = logging.getLogger("oracle_pro.resilience")


# ═══════════════════════════ Logging Setup ═══════════════════════════════════

def setup_logging(settings: Settings) -> None:
    """
    Configura o sistema de logging com saída em console e arquivo rotativo.
    """
    cfg = settings.resilience
    log_path = Path(cfg.log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger("oracle_pro")
    root_logger.setLevel(getattr(logging, cfg.log_level.upper(), logging.INFO))

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Arquivo rotativo
    file_handler = logging.handlers.RotatingFileHandler(
        filename=str(log_path),
        maxBytes=cfg.log_max_bytes,
        backupCount=cfg.log_backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)

    logger.info("Sistema de logging configurado — nível: %s | arquivo: %s",
                cfg.log_level, log_path)


# ═══════════════════════════ Retry Decorator ═════════════════════════════════

def retry(
    max_retries: int = 3,
    delay: float = 5.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,),
    on_retry: Optional[Callable] = None,
):
    """
    Decorator que re-tenta a função em caso de exceção, com backoff exponencial.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == max_retries:
                        logger.error(
                            "Todas as %d tentativas falharam para %s: %s",
                            max_retries, func.__name__, exc,
                        )
                        raise
                    logger.warning(
                        "Tentativa %d/%d falhou para %s: %s — retry em %.1fs",
                        attempt, max_retries, func.__name__, exc, current_delay,
                    )
                    if on_retry:
                        on_retry(attempt, exc)
                    time.sleep(current_delay)
                    current_delay *= backoff
        return wrapper
    return decorator


# ═══════════════════════════ Connection Guardian ═════════════════════════════

class ConnectionGuardian:
    """
    Monitora continuamente a conexão com o MT5 e reconecta automaticamente.
    """

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.resilience
        self._mt5_settings = settings.mt5

    def is_mt5_alive(self) -> bool:
        """Verifica se o terminal MT5 está respondendo."""
        try:
            import MetaTrader5 as mt5
            info = mt5.terminal_info()
            return info is not None and info.connected
        except Exception:
            return False

    @retry(max_retries=5, delay=10, backoff=1.5)
    def ensure_connection(self) -> bool:
        """Garante conexão ativa, reconectando se necessário."""
        if self.is_mt5_alive():
            return True

        logger.warning("MT5 desconectado. Tentando reconectar...")
        import MetaTrader5 as mt5

        mt5.shutdown()
        time.sleep(2)

        success = mt5.initialize(
            path=self._mt5_settings.path,
            login=self._mt5_settings.account,
            password=self._mt5_settings.password,
            server=self._mt5_settings.server,
            timeout=self._mt5_settings.timeout_ms,
        )

        if not success:
            error = mt5.last_error()
            raise ConnectionError(f"Reconexão falhou: {error}")

        logger.info("Reconectado ao MT5 com sucesso.")
        return True


# ═══════════════════════════ Heartbeat Monitor ═══════════════════════════════

class HeartbeatMonitor:
    """
    Emite heartbeats periódicos para monitoramento externo.
    """

    def __init__(self, settings: Settings) -> None:
        self._interval = settings.resilience.heartbeat_interval_seconds
        self._last_beat = 0.0

    def should_beat(self) -> bool:
        """Retorna True se já passou tempo suficiente desde o último heartbeat."""
        return (time.time() - self._last_beat) >= self._interval

    def beat(self) -> dict:
        """Gera payload de heartbeat e atualiza timestamp."""
        import MetaTrader5 as mt5

        terminal = mt5.terminal_info()
        account = mt5.account_info()

        status = {
            "alive": True,
            "mt5_connected": terminal.connected if terminal else False,
            "balance": account.balance if account else 0,
            "equity": account.equity if account else 0,
            "profit": account.profit if account else 0,
            "uptime_seconds": time.time() - self._last_beat if self._last_beat > 0 else 0,
        }

        self._last_beat = time.time()
        logger.debug("Heartbeat emitido: %s", status)
        return status


# ═══════════════════════════ Error Classifier ════════════════════════════════

class ErrorClassifier:
    """Classifica erros para decidir a ação correta (retry, abort, alert)."""

    # Erros que justificam retry automático
    RETRYABLE = {
        "TIMEOUT", "CONNECTION_LOST", "TRADE_TIMEOUT",
        "REQUOTE", "PRICE_CHANGED", "TOO_MANY_REQUESTS",
    }

    # Erros fatais — parar o bot
    FATAL = {
        "ACCOUNT_DISABLED", "INVALID_ACCOUNT", "NO_MONEY",
        "MARKET_CLOSED", "TRADE_DISABLED",
    }

    @classmethod
    def classify(cls, error_code: int, error_msg: str) -> str:
        """
        Retorna: 'RETRY' | 'FATAL' | 'WARN'
        """
        upper_msg = error_msg.upper()

        for keyword in cls.FATAL:
            if keyword in upper_msg:
                return "FATAL"

        for keyword in cls.RETRYABLE:
            if keyword in upper_msg:
                return "RETRY"

        return "WARN"
