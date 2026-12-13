import json
from datetime import timezone
from types import SimpleNamespace
from urllib.request import Request, urlopen

import numpy as np

ENDPOINT = 'http://127.0.0.1:18743/mt5'


def rpc(method, *args):
    request = Request(ENDPOINT, json.dumps({'method': method, 'args': args}).encode(),
                      {'Content-Type': 'application/json'}, method='POST')
    with urlopen(request, timeout=10) as response:
        data = json.load(response)
    if 'error' in data:
        raise RuntimeError(data['error'])
    return data['result']


def copy_rates_from_pos(symbol, timeframe, start_pos, count):
    rates = rpc('copy_rates_from_pos', symbol, timeframe, start_pos, count)
    if rates is None:
        return None
    fields = [(field, 'f8' if field in ('open', 'high', 'low', 'close') else 'i8') for field in rates['columns']]
    return np.array([tuple(row) for row in rates['rows']], dtype=fields)


def symbol_select(symbol, enable):
    return rpc('symbol_select', symbol, enable)


def positions_get(*, symbol=None, ticket=None):
    if ticket is not None:
        position = rpc('position_get', ticket)
        return (SimpleNamespace(**position),) if position is not None else ()
    positions = rpc('positions_get', *([symbol] if symbol else []))
    return [SimpleNamespace(**position) for position in positions] if positions is not None else None


def history_deals_get(start=None, end=None, *, position=None):
    def utc_epoch(value):
        return int((value if value.tzinfo else value.replace(tzinfo=timezone.utc)).timestamp())

    arguments = (position,) if position is not None else (utc_epoch(start), utc_epoch(end))
    deals = rpc('history_deals_get', *arguments)
    return tuple(SimpleNamespace(**deal) for deal in deals) if deals is not None else None


def initialize(path=None, login=None, password=None, server=None, timeout=None, portable=True):
    if path or password or login not in (None, 41356269) or str(server or 'Deriv-Demo').casefold() != 'deriv-demo':
        return False
    return rpc('status')['connected']


def shutdown():
    # A sessão do terminal pertence à ponte do Wine, compartilhada com o painel.
    return None


def last_error():
    return -1, 'Consulte a conexão do MT5 remoto ou o retorno da ordem.'


def order_calc_profit(side, symbol, volume, opening, closing):
    return rpc('order_calc_profit', side, symbol, volume, opening, closing)


def info_call(name):
    def read(*args):
        result = rpc(name, *args)
        return SimpleNamespace(**result) if result is not None else None
    return read


terminal_info = info_call('terminal_info')
account_info = info_call('account_info')
symbol_info = info_call('symbol_info')
symbol_info_tick = info_call('symbol_info_tick')
SymbolInfo = SimpleNamespace
Tick = SimpleNamespace


def order_send(request):
    return SimpleNamespace(**rpc('order_send', request))


def order_check(request):
    return SimpleNamespace(**rpc('order_check', request))


globals().update(rpc('constants'))
