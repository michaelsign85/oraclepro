"""
Oracle Pro — Consulta de Posições Abertas
Retorna JSON com posições abertas e resumo da conta MT5.
"""

import json
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

import MetaTrader5 as mt5
from config.config import load_settings


def main():
    settings = load_settings()

    if not mt5.initialize(
        path=settings.mt5.path,
        login=settings.mt5.account,
        password=settings.mt5.password,
        server=settings.mt5.server,
        timeout=settings.mt5.timeout_ms,
    ):
        print(json.dumps({"success": False, "error": str(mt5.last_error())}))
        return

    account = mt5.account_info()
    magic = settings.trading.magic_number

    # Todas as posições abertas
    all_positions = mt5.positions_get()
    positions = []

    if all_positions:
        for p in all_positions:
            # Pega tick atual para calcular preço atual
            tick = mt5.symbol_info_tick(p.symbol)
            current_price = 0
            if tick:
                current_price = tick.bid if p.type == mt5.ORDER_TYPE_BUY else tick.ask

            positions.append({
                "ticket": p.ticket,
                "symbol": p.symbol,
                "type": "BUY" if p.type == mt5.ORDER_TYPE_BUY else "SELL",
                "volume": p.volume,
                "price_open": p.price_open,
                "price_current": current_price,
                "sl": p.sl,
                "tp": p.tp,
                "profit": round(p.profit, 2),
                "swap": round(p.swap, 2),
                "commission": round(p.commission, 2) if hasattr(p, 'commission') else 0,
                "time_open": datetime.utcfromtimestamp(p.time).strftime("%Y-%m-%d %H:%M:%S"),
                "magic": p.magic,
                "comment": p.comment,
                "is_bot": p.magic == magic,
            })

    # Resumo da conta
    account_info = {
        "balance": round(account.balance, 2),
        "equity": round(account.equity, 2),
        "margin": round(account.margin, 2),
        "free_margin": round(account.margin_free, 2),
        "margin_level": round(account.margin_level, 2) if account.margin_level else 0,
        "profit": round(account.profit, 2),
        "leverage": f"1:{account.leverage}",
        "currency": account.currency,
    }

    # Histórico de ordens recentes (últimas 50)
    from datetime import timedelta
    date_from = datetime.now() - timedelta(days=7)
    deals = mt5.history_deals_get(date_from, datetime.now())
    recent_deals = []
    if deals:
        # Filtra apenas negociações de SAÍDA (fechamento de posições)
        out_deals = [d for d in deals if d.entry in (mt5.DEAL_ENTRY_OUT, mt5.DEAL_ENTRY_INOUT) and (d.magic == magic or d.magic == 0)]
        
        for d in out_deals[-50:]:
            # No fechamento, o tipo de deal é o inverso da posição original
            # Deal SELL fecha Posição BUY. Deal BUY fecha Posição SELL.
            if d.type == mt5.DEAL_TYPE_BUY:
                pos_type = "SELL"
            elif d.type == mt5.DEAL_TYPE_SELL:
                pos_type = "BUY"
            else:
                pos_type = "OTHER"
                
            recent_deals.append({
                "ticket": d.position_id, # Usar position_id para bater com o histórico do MT5 em vez do ticket do deal
                "order": d.order,
                "symbol": d.symbol,
                "type": pos_type,
                "volume": d.volume,
                "price": d.price,
                "profit": round(d.profit, 2),
                "swap": round(d.swap, 2),
                "commission": round(d.commission, 2),
                "time": datetime.utcfromtimestamp(d.time).strftime("%Y-%m-%d %H:%M:%S"),
                "comment": d.comment,
                "magic": d.magic,
            })

    mt5.shutdown()

    result = {
        "success": True,
        "account": account_info,
        "positions": positions,
        "positions_count": len(positions),
        "bot_positions_count": len([p for p in positions if p["is_bot"]]),
        "recent_deals": recent_deals,
        "symbols_active": list(set(p["symbol"] for p in positions)),
        "total_profit": round(sum(p["profit"] for p in positions), 2),
    }

    print(json.dumps(result))


if __name__ == "__main__":
    main()
