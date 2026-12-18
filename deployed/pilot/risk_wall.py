"""Entry-only guard. No order submission, mutation, model inference or local clock timezone."""
from collections import defaultdict
from datetime import datetime, timezone
from math import fsum, isfinite

from oracle_runtime import FOREX_SYMBOLS, SYNTHETIC

VERSION = 'risk-wall-v1'
LOOKBACK = 86400
LOSSES = 3
COOLDOWN = 3600
LIMITS = {'forex': 'risk', 'gold': 'gold_risk', 'btc': 'risk', 'synthetics': 'synthetic_risk'}


class Block(ValueError):
    pass


def group(symbol):
    if symbol in FOREX_SYMBOLS:
        return 'forex'
    if symbol in SYNTHETIC:
        return 'synthetics'
    return {'BTCUSD': 'btc', 'XAUUSD': 'gold'}.get(symbol)


def usd(symbol, side):
    """Signed dollar leg of the supported contracts, including manual exposures."""
    if symbol in SYNTHETIC:
        return 0
    if not (symbol.startswith('USD') or symbol.endswith('USD')):
        return 0
    if side not in (0, 1):
        raise Block('lado da exposição USD indisponível')
    return (1 if symbol.startswith('USD') else -1) * (1 if side == 0 else -1)


def positive(value):
    if type(value) not in (float, int) or not isfinite(value) or value <= 0:
        raise Block('preço, volume, patrimônio ou limite inválido')
    return value


def cash_risk(mt, side, symbol, qty, price, stop):
    if (side not in (0, 1) or type(stop) not in (int,float) or not isfinite(stop)
            or stop <= 0 or (positive(price)-stop)*(1 if side==0 else -1) <= 0):
        raise Block('stop ausente ou incompatível em '+symbol)
    value = mt.order_calc_profit(side, symbol, positive(qty), price, stop)
    if value is None or not isfinite(value) or value >= 0:
        raise Block('não foi possível calcular o risco de '+symbol)
    return -value


def streaks(mt, now, positions, magic):
    """Count fully settled positions by closing time, never individual deals."""
    since = now - LOOKBACK
    history = mt.history_deals_get(datetime.fromtimestamp(since,timezone.utc),
                                   datetime.fromtimestamp(now,timezone.utc))
    if history is None:
        raise Block('histórico de 24h indisponível')
    live = {getattr(p,'identifier',p.ticket) for p in positions}
    grouped = defaultdict(list)
    for d in history:
        if d.type in (0,1) and group(d.symbol) and d.position_id not in live:
            grouped[d.position_id].append(d)
    closed = []
    for ticket, deals in grouped.items():
        # A partial close or an opening before the window needs full cost basis.
        if not ticket:
            raise Block('posição sem identificador no histórico')
        if (not any(d.entry==0 for d in deals) or
                not any(d.entry in (1,3) for d in deals) or
                abs(fsum(d.volume if d.entry==0 else -d.volume for d in deals))>1e-7):
            full = mt.history_deals_get(position=ticket)
            if not full:
                raise Block('liquidação pendente de conciliação')
            deals = [d for d in full if d.type in (0,1)]
        entries = [d for d in deals if d.entry==0]
        exits = [d for d in deals if d.entry in (1,3)]
        if (not entries or not exits or len(entries)+len(exits)!=len(deals)
                or any(d.position_id!=ticket or d.symbol!=entries[0].symbol for d in deals)
                or abs(fsum(positive(d.volume) if d.entry==0 else -positive(d.volume) for d in deals))>1e-7):
            raise Block('posição ainda não conciliada no MT5')
        if not any(d.magic==magic for d in entries):
            continue
        end = max(exits,key=lambda d:(d.time,d.ticket))
        net = fsum(d.profit+d.swap+d.commission+d.fee for d in deals)
        if not isfinite(net):
            raise Block('resultado líquido indisponível')
        if since <= end.time <= now:
            closed.append((end.time,end.ticket,group(end.symbol),round(net,2)))
    result = {name:dict(losses=0,until=0) for name in LIMITS}
    for at,_,name,net in sorted(closed):
        state = result[name]
        if net > 0:
            state.update(losses=0,until=0)
        elif net < 0:
            state['losses'] += 1
            if state['losses'] >= LOSSES:
                state['until'] = at + COOLDOWN
    return result


def assess(mt, account, config, request, tick, positions, now, magic, audit):
    symbol, side = request['symbol'],request['type']
    name = group(symbol)
    if name is None or side not in (0,1) or account.currency!='USD':
        raise Block('estratégia, lado ou moeda inválidos')
    exposure = usd(symbol,side)
    budget = positive(account.equity)*positive(config[LIMITS[name]])/100
    audit.update(strategy=name,usd=exposure,budget=round(budget,2))
    pending = mt.orders_get()
    if pending is None or positions is None:
        raise Block('posições ou ordens pendentes indisponíveis')
    for order in pending:
        if group(order.symbol)==name or (exposure and 'USD' in order.symbol):
            raise Block('aguardando ordem pendente em '+order.symbol)
    used = 0.
    for p in positions:
        if exposure and usd(p.symbol,p.type)==exposure:
            audit.update(conflict=p.symbol)
            raise Block('exposição USD já aberta no mesmo sentido em '+p.symbol)
        if group(p.symbol)==name:
            used += cash_risk(mt,p.type,p.symbol,p.volume,p.price_current,p.sl)
    state = streaks(mt,now,positions,magic)[name]
    audit.update(state)
    if now < state['until']:
        raise Block(f"{name} com {state['losses']} perdas consecutivas, pausa por mais {state['until']-now}s")
    # Use the worse of requested and current executable price. No implicit volume changes.
    price = max(tick.ask,request['price']) if side==0 else min(tick.bid,request['price'])
    proposed = cash_risk(mt,side,symbol,request['volume'],price,request['sl'])
    audit.update(used=round(used,2),proposed=round(proposed,2))
    if used + proposed > budget + 1e-8:
        raise Block(f'{name} com risco até o SL de US$ {used+proposed:.2f} acima de US$ {budget:.2f}')
