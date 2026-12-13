"""
Oracle Pro — Módulo de Orquestração e Monitoramento
Webhooks para n8n, alertas WhatsApp (Evolution API), persistência no Supabase/PostgreSQL.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional

import requests

from config.config import Settings
from modules.execution import OrderResult

logger = logging.getLogger("oracle_pro.orchestrator")


# ═══════════════════════════ Webhook Dispatcher ══════════════════════════════

class WebhookDispatcher:
    """Envia payloads para o n8n via HTTP Webhook."""

    def __init__(self, settings: Settings) -> None:
        self._url = settings.orchestration.n8n_webhook_url
        self._whatsapp_enabled = settings.orchestration.whatsapp_enabled
        self._enabled = getattr(settings.orchestration, "webhook_enabled", True)
        self._timeout = 10

        if not self._enabled:
            logger.info("Webhook DESATIVADO — modo demo. Notificações n8n/WhatsApp suprimidas.")

    def send(self, event_type: str, payload: Dict[str, Any]) -> bool:
        """
        Dispara webhook para o n8n.
        Retorna True silenciosamente se webhook_enabled=false (modo demo).
        """
        if not self._enabled:
            return True

        body = {
            "event": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": payload,
        }

        try:
            resp = requests.post(
                self._url,
                json=body,
                timeout=self._timeout,
                headers={"Content-Type": "application/json"},
            )
            if resp.status_code in (200, 201, 204):
                logger.debug("Webhook enviado [%s] → %d", event_type, resp.status_code)
                return True

            logger.warning(
                "Webhook retornou status %d: %s", resp.status_code, resp.text[:200]
            )
            return False

        except requests.RequestException as exc:
            logger.error("Falha ao enviar webhook [%s]: %s", event_type, exc)
            return False

    # ── Atalhos para eventos comuns ──────────────────────────────────────────

    def notify_signal(self, signal_data: dict) -> bool:
        return self.send("SIGNAL", signal_data)

    def notify_order(self, order: OrderResult) -> bool:
        return self.send("ORDER", {
            "ticket": order.ticket,
            "symbol": order.symbol,
            "direction": order.direction,
            "volume": order.volume,
            "price": order.price,
            "sl": order.sl,
            "tp": order.tp,
            "success": order.success,
            "comment": order.comment,
        })

    def notify_risk_alert(self, risk_data: dict) -> bool:
        return self.send("RISK_ALERT", risk_data)

    def notify_heartbeat(self, status: dict) -> bool:
        return self.send("HEARTBEAT", status)

    def notify_error(self, error_data: dict) -> bool:
        return self.send("ERROR", error_data)


# ═══════════════════════════ Database Persister ══════════════════════════════

class DatabasePersister:
    """
    Persiste operações, sinais e logs em banco externo (Supabase ou PostgreSQL).
    """

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.orchestration.database
        self._client = None

    def _get_client(self):
        """Inicialização preguiçosa do client do banco."""
        if self._client is not None:
            return self._client

        if self._cfg.provider == "supabase":
            from supabase import create_client
            url = os.getenv(self._cfg.url_env)
            key = os.getenv(self._cfg.key_env)
            if not url or not key:
                raise EnvironmentError(
                    f"Variáveis {self._cfg.url_env} e/ou {self._cfg.key_env} não definidas."
                )
            self._client = create_client(url, key)

        elif self._cfg.provider == "postgresql":
            import psycopg2
            dsn = os.getenv(self._cfg.url_env)
            if not dsn:
                raise EnvironmentError(f"Variável {self._cfg.url_env} não definida.")
            self._client = psycopg2.connect(dsn)

        else:
            raise ValueError(f"Provider de banco desconhecido: {self._cfg.provider}")

        logger.info("Conectado ao banco [%s].", self._cfg.provider)
        return self._client

    # ── Salvar Trade ─────────────────────────────────────────────────────────

    def save_trade(self, order: OrderResult) -> bool:
        """Registra uma operação no banco de dados."""
        record = {
            "ticket": order.ticket,
            "symbol": order.symbol,
            "direction": order.direction,
            "volume": order.volume,
            "price": order.price,
            "sl": order.sl,
            "tp": order.tp,
            "success": order.success,
            "retcode": order.retcode,
            "comment": order.comment,
            "timestamp": order.timestamp.isoformat(),
        }
        return self._insert(self._cfg.table_trades, record)

    # ── Salvar Sinal ─────────────────────────────────────────────────────────

    def save_signal(self, signal_data: dict) -> bool:
        """Registra um sinal da IA."""
        record = {
            **signal_data,
            "timestamp": datetime.utcnow().isoformat(),
        }
        return self._insert(self._cfg.table_signals, record)

    # ── Salvar Log do Sistema ────────────────────────────────────────────────

    def save_system_log(self, level: str, message: str, extra: Optional[dict] = None) -> bool:
        record = {
            "level": level,
            "message": message,
            "extra": json.dumps(extra or {}),
            "timestamp": datetime.utcnow().isoformat(),
        }
        return self._insert(self._cfg.table_logs, record)

    # ── Insert genérico ──────────────────────────────────────────────────────

    def _insert(self, table: str, record: dict) -> bool:
        try:
            client = self._get_client()

            if self._cfg.provider == "supabase":
                result = client.table(table).insert(record).execute()
                if hasattr(result, "data") and result.data:
                    logger.debug("Registro inserido em %s", table)
                    return True
                logger.warning("Insert vazio em %s: %s", table, result)
                return False

            elif self._cfg.provider == "postgresql":
                cols = ", ".join(record.keys())
                placeholders = ", ".join(["%s"] * len(record))
                query = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"
                with client.cursor() as cur:
                    cur.execute(query, list(record.values()))
                client.commit()
                logger.debug("Registro inserido em %s (PostgreSQL)", table)
                return True

        except Exception as exc:
            logger.error("Erro ao inserir em %s: %s", table, exc)
            return False


# ═══════════════════════════ Orchestrator Facade ═════════════════════════════

class Orchestrator:
    """Fachada que unifica webhook + persistência."""

    def __init__(self, settings: Settings) -> None:
        self.webhook = WebhookDispatcher(settings)
        self._db_enabled = bool(
            os.getenv(settings.orchestration.database.url_env)
            and os.getenv(settings.orchestration.database.key_env)
        )
        self.db = DatabasePersister(settings) if self._db_enabled else None

    def on_signal(self, signal_data: dict) -> None:
        self.webhook.notify_signal(signal_data)
        if self.db:
            self.db.save_signal(signal_data)

    def on_order(self, order: OrderResult) -> None:
        self.webhook.notify_order(order)
        if self.db:
            self.db.save_trade(order)

    def on_risk_alert(self, risk_data: dict) -> None:
        self.webhook.notify_risk_alert(risk_data)
        if self.db:
            self.db.save_system_log("WARNING", "Risk alert triggered", risk_data)

    def on_heartbeat(self, status: dict) -> None:
        self.webhook.notify_heartbeat(status)

    def on_error(self, error_msg: str, extra: Optional[dict] = None) -> None:
        self.webhook.notify_error({"message": error_msg, **(extra or {})})
        if self.db:
            self.db.save_system_log("ERROR", error_msg, extra)
