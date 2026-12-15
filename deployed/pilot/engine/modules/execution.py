"""
Oracle Pro — Módulo de Execução de Ordens
Envio de ordens Buy/Sell ao MetaTrader 5 com validação pré-envio.
"""

from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import MetaTrader5 as mt5

from config.config import Settings

logger = logging.getLogger("oracle_pro.execution")


# ═══════════════════════════ Data-classes ═════════════════════════════════════

@dataclass
class OrderResult:
    """Resultado padronizado de uma operação enviada."""
    success: bool
    ticket: int
    symbol: str
    direction: str
    volume: float
    price: float
    sl: float
    tp: float
    comment: str
    retcode: int
    timestamp: datetime

    def __bool__(self) -> bool:
        """A failed MT5 request must never be counted as a fill."""
        return bool(self.success)


# ═══════════════════════════ Order Executor ═══════════════════════════════════

class OrderExecutor:
    """Responsável por enviar e gerenciar ordens no MT5."""

    def __init__(self, settings: Settings) -> None:
        self._cfg = settings.trading
        self._settings = settings          # para resolve_broker_symbol()
        self._magic = settings.trading.magic_number

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _get_filling_mode(self, symbol: str) -> int:
        """Detecta automaticamente o filling mode suportado pelo símbolo."""
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        info = mt5.symbol_info(broker_sym)
        if info is None:
            logger.warning("symbol_info indisponível para %s — usando RETURN", symbol)
            return mt5.ORDER_FILLING_RETURN

        filling = info.filling_mode  # bitmask

        # Tenta FOK primeiro (mais comum na Deriv)
        if filling & 1:  # SYMBOL_FILLING_FOK
            return mt5.ORDER_FILLING_FOK
        if filling & 2:  # SYMBOL_FILLING_IOC
            return mt5.ORDER_FILLING_IOC

        # RETURN é sempre permitido como fallback
        return mt5.ORDER_FILLING_RETURN

    def _get_tick(self, symbol: Optional[str] = None) -> Optional[mt5.Tick]:
        logical = symbol or self._cfg.symbol
        broker_sym = self._settings.resolve_broker_symbol(logical)
        tick = mt5.symbol_info_tick(broker_sym)
        if tick is None:
            logger.error("Tick indisponível para %s", logical)
        return tick

    def _count_open_positions(self, symbol: Optional[str] = None) -> int:
        symbol = symbol or self._cfg.symbol
        positions = mt5.positions_get(symbol=symbol)
        return len(positions) if positions else 0

    def _count_total_positions(self) -> int:
        """Conta todas as posições abertas do bot (todos os símbolos)."""
        positions = mt5.positions_get()
        if positions is None:
            return 0
        return len([p for p in positions if p.magic == self._magic])

    def _validate_pre_trade(self, symbol: str) -> bool:
        """Checagens antes de enviar ordem."""
        if self._count_open_positions(symbol) >= self._cfg.max_positions_per_symbol:
            logger.warning("Máximo de posições por símbolo atingido (%d) para %s",
                           self._cfg.max_positions_per_symbol, symbol)
            return False

        if self._count_total_positions() >= self._cfg.max_positions_total:
            logger.warning("Máximo total de posições atingido (%d)",
                           self._cfg.max_positions_total)
            return False

        now = datetime.now()
        start_h, start_m = map(int, self._cfg.allowed_hours["start"].split(":"))
        end_h, end_m = map(int, self._cfg.allowed_hours["end"].split(":"))
        now_mins = now.hour * 60 + now.minute
        start_mins = start_h * 60 + start_m
        end_mins = end_h * 60 + end_m

        # Sintéticos (Boom, Crash, Volatility) operam 24/7 — pular filtro de horário
        synth_cfg = getattr(self._settings, "automatic_synthetics", None)
        synthetic_btc_active = bool(
            synth_cfg and synth_cfg.enabled and "BTCUSD" in getattr(synth_cfg, "active_symbols", [])
        )
        is_synth = any(sn in symbol for sn in ("Boom", "Crash", "Volatility")) or (
            synthetic_btc_active and symbol == "BTCUSD"
        )

        if not is_synth:
            if end_mins <= start_mins:
                # Horário cruza meia-noite (ex: 07:00 → 00:00 ou 22:00 → 06:00)
                in_range = now_mins >= start_mins or now_mins <= end_mins
            else:
                in_range = start_mins <= now_mins <= end_mins

            if not in_range:
                logger.info("Fora do horário permitido de negociação.")
                return False

        # Verificar se o mercado do símbolo está aberto
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        sym_info = mt5.symbol_info(broker_sym)
        if sym_info is not None and sym_info.trade_mode == 0:
            logger.info("[%s] Mercado fechado (trade_mode=DISABLED). Pulando.", symbol)
            return False

        return True

    # ── Execução ─────────────────────────────────────────────────────────────

    def open_position(
        self,
        direction: str,
        volume: Optional[float] = None,
        sl: float = 0.0,
        tp: float = 0.0,
        comment: str = "OraclePro",
        symbol: Optional[str] = None,
        entry_gate=None,
    ) -> OrderResult:
        """
        Abre uma posição BUY ou SELL.
        Retorna OrderResult com detalhes da operação.
        """
        symbol = symbol or self._cfg.symbol
        volume = self._cfg.lot_size if volume is None else volume
        if not all(math.isfinite(v) and v > 0 for v in (volume, sl, tp)):
            return OrderResult(False, 0, symbol, direction, volume, 0, sl, tp,
                               'Volume ou proteções inválidos', -1, datetime.utcnow())

        if not self._validate_pre_trade(symbol):
            return OrderResult(
                success=False, ticket=0, symbol=symbol, direction=direction,
                volume=volume, price=0, sl=sl, tp=tp, comment="Validação falhou",
                retcode=-1, timestamp=datetime.utcnow(),
            )

        tick = self._get_tick(symbol)
        if tick is None:
            return OrderResult(
                success=False, ticket=0, symbol=symbol, direction=direction,
                volume=volume, price=0, sl=sl, tp=tp, comment="Sem tick",
                retcode=-1, timestamp=datetime.utcnow(),
            )

        if direction.upper() == "BUY":
            order_type = mt5.ORDER_TYPE_BUY
            price = tick.ask
        elif direction.upper() == "SELL":
            order_type = mt5.ORDER_TYPE_SELL
            price = tick.bid
        else:
            raise ValueError(f"Direção inválida: {direction}")

        bracket_ok = (sl < tick.bid < tick.ask < tp if direction.upper() == 'BUY'
                      else tp < tick.bid < tick.ask < sl)
        if not bracket_ok:
            return OrderResult(False, 0, symbol, direction, volume, price, sl, tp,
                               'Cotação ou proteções incompatíveis', -1, datetime.utcnow())
        if entry_gate is not None and not entry_gate(tick):
            return OrderResult(False, 0, symbol, direction, volume, price, sl, tp,
                               'Veto XGBoost', -2, datetime.utcnow())
        broker_sym = self._settings.resolve_broker_symbol(symbol)
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": broker_sym,
            "volume": volume,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": self._cfg.deviation,
            "magic": self._magic,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": self._get_filling_mode(symbol),
        }

        # ── Pré-validação: evita Retcode 10016 (Invalid Stops) ───────────────
        # order_check() simula a ordem sem enviar — detecta stops inválidos
        check = mt5.order_check(request)
        # Nunca aumentar a distância ao stop depois de dimensionar o lote.
        if check is None or check.retcode not in (0, mt5.TRADE_RETCODE_DONE):
            code = getattr(check, 'retcode', -1)
            logger.warning('[%s] Entrada recusada na pré-validação: %s', symbol, code)
            return OrderResult(False, 0, symbol, direction, volume, price, sl, tp,
                               'Pré-validação indisponível ou rejeitada', code, datetime.utcnow())

        result = mt5.order_send(request)
        if result is None:
            logger.error("order_send retornou None: %s", mt5.last_error())
            return OrderResult(
                success=False, ticket=0, symbol=symbol, direction=direction,
                volume=volume, price=price, sl=sl, tp=tp,
                comment=str(mt5.last_error()), retcode=-1,
                timestamp=datetime.utcnow(),
            )

        success = result.retcode == mt5.TRADE_RETCODE_DONE
        order_result = OrderResult(
            success=success,
            ticket=result.order if success else 0,
            symbol=symbol,
            direction=direction,
            volume=volume,
            price=result.price if success else price,
            sl=sl,
            tp=tp,
            comment=result.comment,
            retcode=result.retcode,
            timestamp=datetime.utcnow(),
        )

        if success:
            logger.info(
                "Ordem executada — Ticket: %d | %s %.2f lots @ %.5f | SL: %.5f | TP: %.5f",
                order_result.ticket, direction, volume, order_result.price, sl, tp,
            )
        else:
            logger.error(
                "Ordem rejeitada — Retcode: %d | %s",
                result.retcode, result.comment,
            )

        if success and os.getenv('ORACLE_SHADOW_FILE'):
            # Only a copy of a confirmed fill; no model, no decision returned to the engine.
            try:
                from quantlab.capture import observe
                observe(mt5, symbol, broker_sym, direction.upper(), comment,
                        int(tick.time), result.price, sl, tp, tick.ask - tick.bid, volume)
            except Exception:
                logger.warning('Observador opcional indisponível; execução já confirmada.')
        return order_result

    # ── Fechar Posição ───────────────────────────────────────────────────────

    def close_position(self, ticket: int, symbol: Optional[str] = None) -> OrderResult:
        """Fecha uma posição existente pelo ticket."""
        symbol = symbol or self._cfg.symbol
        positions = mt5.positions_get(ticket=ticket)

        if not positions:
            logger.warning("Posição %d não encontrada.", ticket)
            return OrderResult(
                success=False, ticket=ticket, symbol=symbol, direction="CLOSE",
                volume=0, price=0, sl=0, tp=0, comment="Posição não encontrada",
                retcode=-1, timestamp=datetime.utcnow(),
            )

        pos = positions[0]
        close_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
        tick = self._get_tick(pos.symbol)
        price = tick.bid if close_type == mt5.ORDER_TYPE_SELL else tick.ask

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": pos.symbol,
            "volume": pos.volume,
            "type": close_type,
            "position": ticket,
            "price": price,
            "deviation": self._cfg.deviation,
            "magic": self._magic,
            "comment": "OraclePro_Close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": self._get_filling_mode(pos.symbol),
        }

        result = mt5.order_send(request)
        success = result is not None and result.retcode == mt5.TRADE_RETCODE_DONE

        if success:
            logger.info("Posição %d fechada com sucesso.", ticket)
        else:
            logger.error("Falha ao fechar posição %d: %s", ticket,
                         result.comment if result else mt5.last_error())

        return OrderResult(
            success=success,
            ticket=ticket,
            symbol=pos.symbol,
            direction="CLOSE",
            volume=pos.volume,
            price=result.price if success else price,
            sl=0, tp=0,
            comment=result.comment if result else "Erro",
            retcode=result.retcode if result else -1,
            timestamp=datetime.utcnow(),
        )

    # ── Modificar SL/TP (para Trailing Stop) ────────────────────────────────

    def modify_position(self, ticket: int, sl: float, tp: float) -> bool:
        """Modifica SL e TP de uma posição aberta."""
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            logger.warning("Posição %d não encontrada para modificação.", ticket)
            return False

        pos = positions[0]
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "symbol": pos.symbol,
            "position": ticket,
            "sl": sl,
            "tp": tp,
            "magic": self._magic,
        }

        result = mt5.order_send(request)
        if result and result.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info("Posição %d atualizada — SL: %.5f | TP: %.5f", ticket, sl, tp)
            return True

        logger.error("Falha ao modificar posição %d: %s", ticket,
                     result.comment if result else mt5.last_error())
        return False

    # ── Listar Posições Abertas ──────────────────────────────────────────────

    def get_open_positions(self, symbol: Optional[str] = None) -> list:
        """Retorna lista de posições abertas (do magic number do bot)."""
        if symbol:
            positions = mt5.positions_get(symbol=symbol)
        else:
            positions = mt5.positions_get()
        if positions is None:
            return []
        return [p for p in positions if p.magic == self._magic]

    def get_all_positions_info(self) -> list:
        """Retorna dicts com info detalhada de todas as posições abertas do bot."""
        positions = mt5.positions_get()
        if positions is None:
            return []
        result = []
        for p in positions:
            if p.magic != self._magic:
                continue
            result.append({
                "ticket": p.ticket,
                "symbol": p.symbol,
                "type": "BUY" if p.type == mt5.ORDER_TYPE_BUY else "SELL",
                "volume": p.volume,
                "price_open": p.price_open,
                "sl": p.sl,
                "tp": p.tp,
                "profit": p.profit,
                "swap": p.swap,
                "time": str(datetime.utcfromtimestamp(p.time)),
                "magic": p.magic,
                "comment": p.comment,
            })
        return result
