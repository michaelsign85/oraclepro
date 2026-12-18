import json
import math
import sys
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4

import MetaTrader5 as mt5
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracle_runtime import CLASSIC, SYMBOLS, load_runtime, selected_symbols
import risk_wall

TERMINAL = Path(r'Z:\state\mt5\terminal64.exe')
EXPECTED_LOGIN = 41356269
METHODS = {'copy_rates_from_pos', 'symbol_info', 'symbol_info_tick', 'symbol_select', 'positions_get', 'orders_get'}
CONSTANTS = {name: getattr(mt5, name) for name in dir(mt5)
             if name.isupper() and type(getattr(mt5, name)) is int}
STATE = Path(r'Z:\state')
ORDER_SWITCH = STATE / 'enable-demo-orders'
ORDER_AUDIT = STATE / 'demo-order-audit.jsonl'
BOT_MAGIC = 202603
uncertain_orders = {}


def demo_session():
    terminal = mt5.terminal_info()
    account = mt5.account_info()
    if not terminal and mt5.initialize(str(TERMINAL), portable=True, timeout=2500):
        terminal = mt5.terminal_info()
        account = mt5.account_info()
    if not (terminal and terminal.connected and account and account.login == EXPECTED_LOGIN
            and account.server.casefold() == 'deriv-demo' and account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO):
        return None, None
    if Path(terminal.data_path).resolve() != TERMINAL.parent.resolve():
        raise ValueError('Unexpected MT5 data path')
    return terminal, account


def demo_trade_allowed(terminal, account):
    return bool(terminal and terminal.connected and account and account.login == EXPECTED_LOGIN
                and account.server.casefold() == 'deriv-demo' and account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
                and terminal.trade_allowed
                and not terminal.tradeapi_disabled and account.trade_allowed and account.trade_expert
                and account.currency == 'USD')


def execution_ready(terminal, account):
    return ORDER_SWITCH.is_file() and demo_trade_allowed(terminal, account)


def reject(reason, code=10027):
    return {'retcode': code, 'comment': reason, 'order': 0, 'price': 0.0}


def fresh_quote(symbol):
    tick = mt5.symbol_info_tick(symbol)
    return tick if tick and abs(time.time() - tick.time) <= 45 else None


def managed_position(ticket):
    if type(ticket) is not int or ticket <= 0:
        return None
    positions = mt5.positions_get(ticket=ticket)
    return next((p for p in positions or () if p.magic == BOT_MAGIC and p.symbol in SYMBOLS), None)


def guard_entry(account, config, request, tick, positions, final):
    # The HTTPServer processes one submission at a time. The preflight never reserves
    # capacity. Recompute the wall on a fresh account and positions before sending.
    now = int(time.time())
    event = dict(at=now, version=risk_wall.VERSION, symbol=request['symbol'], side=request['type'],
                 stage='submit' if final else 'check')
    try:
        risk_wall.assess(mt5,account,config,request,tick,positions,now,BOT_MAGIC,event)
        event['result'] = 'pass'
    except risk_wall.Block as error:
        event.update(result='block',reason=str(error))
    except Exception as error:
        event.update(result='block',reason='dados de risco indisponíveis',error=type(error).__name__)
    try:
        with (STATE/'risk-wall.jsonl').open('a',encoding='utf-8') as f:
            f.write(json.dumps(event,allow_nan=False)+'\n')
    except (OSError,ValueError,TypeError):
        return reject('Risk Wall | entrada bloqueada por falha na auditoria')
    if event['result']=='block':
        return reject('Risk Wall | entrada bloqueada | '+event['reason'])
    return None


def validate_order(request, terminal, account, manual=False, *, quote=None):
    if not (demo_trade_allowed(terminal, account) and (manual or ORDER_SWITCH.is_file())):
        return reject('Execução demo desativada')
    if not isinstance(request, dict) or request.get('magic') != BOT_MAGIC or request.get('symbol') not in SYMBOLS:
        return reject('Tipo de solicitação fora do escopo')
    symbol = request['symbol']
    ticket = request.get('position')
    position = managed_position(ticket) if ticket is not None else None
    if (ticket is not None and (not position or position.symbol != symbol)) or (manual and not position):
        return reject('Posição demo do Oracle indisponível')
    tick, info = fresh_quote(symbol), mt5.symbol_info(symbol)
    if not tick or not info:
        return reject('Cotação recente indisponível')
    if quote is not None and request.get('action') == mt5.TRADE_ACTION_DEAL:
        quote.update(bid=tick.bid, ask=tick.ask, quote_time=tick.time)
    if request.get('action') == mt5.TRADE_ACTION_SLTP and position and not manual:
        if set(request) != {'action', 'symbol', 'position', 'sl', 'tp', 'magic'}:
            return reject('Campos inválidos para atualização do stop')
        stop = request['sl']
        if type(stop) not in (int, float) or not 0 < stop < 1e9 or request['tp'] != position.tp:
            return reject('A atualização deve preservar o take profit')
        distance = max(info.trade_stops_level, info.trade_freeze_level) * info.point
        if (position.type == mt5.POSITION_TYPE_BUY and position.sl < stop <= tick.bid - distance
                or position.type == mt5.POSITION_TYPE_SELL and tick.ask + distance <= stop
                and (position.sl == 0 or stop < position.sl)):
            return None
        return reject('O stop deve avançar respeitando a distância mínima da Deriv')
    fields = {'action', 'symbol', 'volume', 'type', 'price', 'deviation', 'magic', 'comment',
              'type_time', 'type_filling'} | ({'position'} if position else {'sl', 'tp'})
    if set(request) != fields or request.get('action') != mt5.TRADE_ACTION_DEAL:
        return reject('Tipo de solicitação fora do escopo')
    side = request['type']
    if (side not in (mt5.ORDER_TYPE_BUY, mt5.ORDER_TYPE_SELL)
            or request['type_time'] != mt5.ORDER_TIME_GTC
            or not isinstance(request['comment'], str) or not request['comment'].isascii()):
        return reject('Somente ordens a mercado do Oracle na demo')
    numeric = ('volume', 'price') if position else ('volume', 'price', 'sl', 'tp')
    if any(type(request[key]) not in (float, int) or not 0 < request[key] < 1e9 for key in numeric):
        return reject('Volume ou preços inválidos')
    if type(request['deviation']) is not int or not 0 <= request['deviation'] <= 10:
        return reject('Desvio fora dos limites')
    if position:
        if position.type == side or request['volume'] != position.volume:
            return reject('O fechamento deve consumir apenas a posição selecionada')
        return None
    config = load_runtime(STATE)
    if symbol not in selected_symbols(config):
        return reject('Ativo fora do perfil selecionado')
    positions = mt5.positions_get(symbol=symbol)
    total = mt5.positions_get()
    if positions is None or total is None or len(positions) >= config['per_symbol'] or len(total) >= config['total']:
        return reject('Limite de posições atingido ou indisponível')
    if any(p.type != side for p in positions):
        return reject('Já existe uma posição oposta nesse ativo')
    volume = request['volume']
    if not (info.volume_min <= volume <= info.volume_max and info.volume_step > 0
            and math.isclose(volume / info.volume_step, round(volume / info.volume_step), abs_tol=1e-7)):
        return reject('Volume fora dos limites da Deriv')
    if symbol in CLASSIC and volume > max(config['lot'], info.volume_min):
        return reject('Volume acima do limite configurado')
    sl, tp = request['sl'], request['tp']
    if not (sl < tick.bid < tick.ask < tp if side == mt5.ORDER_TYPE_BUY else tp < tick.bid < tick.ask < sl):
        return reject('Stop loss e take profit são obrigatórios')
    return guard_entry(account,config,request,tick,total,quote is not None)


def submit(method, request, terminal, account, manual=False):
    rejection = validate_order(request, terminal, account, manual)
    if rejection:
        return rejection
    if 'comment' in request:
        request = {**request, 'comment': request['comment'][:31]}
    symbol = request['symbol']
    key = (symbol, request.get('position'), request['action'])
    if request['action'] == mt5.TRADE_ACTION_DEAL:
        check = mt5.order_check(request)
        if check is None:
            return reject('MT5 não retornou a pré-validação')
        if method == 'order_check' or check.retcode not in (0, mt5.TRADE_RETCODE_DONE):
            return reject(check.comment, check.retcode)
    elif method == 'order_check':
        return reject('Stop validado', 0)
    if time.monotonic() - uncertain_orders.get(key, -3600) < 300:
        return reject('Aguardando confirmação da tentativa anterior')
    terminal, account = demo_session()
    quote = {}
    rejection = validate_order(request, terminal, account, manual, quote=quote)
    if rejection:
        return rejection
    attempt = uuid4().hex
    submission = {'at': int(time.time()), 'symbol': symbol, 'event': 'submit', 'attempt': attempt,
                  'action': request['action'], 'position': request.get('position')}
    if quote:
        submission.update(quote, side=request['type'], requested_price=request['price'],
                          requested_volume=request['volume'])
    with ORDER_AUDIT.open('a', encoding='utf-8') as audit:
        audit.write(json.dumps(submission) + '\n')
        audit.flush()
        result = mt5.order_send(request)
        outcome = {'at': int(time.time()), 'symbol': symbol, 'event': 'result', 'attempt': attempt,
                   'code': result.retcode if result else None}
        if result and quote:
            outcome.update(deal=result.deal, order=result.order, filled_price=result.price,
                           filled_volume=result.volume)
        audit.write(json.dumps(outcome) + '\n')
    if not result or result.retcode == mt5.TRADE_RETCODE_TIMEOUT:
        uncertain_orders[key] = time.monotonic()
    if not result:
        return reject('Sem confirmação do MT5; aguardando próximo ciclo')
    return {'retcode': result.retcode, 'comment': result.comment,
            'order': result.order, 'price': result.price}


def manual_close(ticket, terminal, account):
    position = managed_position(ticket)
    if not position:
        return reject('A posição já fechou ou não pertence a este bot')
    tick, info = fresh_quote(position.symbol), mt5.symbol_info(position.symbol)
    if not tick or not info:
        return reject('Cotação de fechamento indisponível')
    short = position.type == mt5.POSITION_TYPE_SELL
    filling = mt5.ORDER_FILLING_FOK if info.filling_mode & 1 else (
        mt5.ORDER_FILLING_IOC if info.filling_mode & 2 else mt5.ORDER_FILLING_RETURN)
    request = dict(action=mt5.TRADE_ACTION_DEAL, symbol=position.symbol, position=ticket, volume=position.volume,
                   type=mt5.ORDER_TYPE_BUY if short else mt5.ORDER_TYPE_SELL,
                   price=tick.ask if short else tick.bid, deviation=10, magic=BOT_MAGIC,
                   comment='OraclePro_Close', type_time=mt5.ORDER_TIME_GTC, type_filling=filling)
    return submit('order_send', request, terminal, account, manual=True)


def dashboard_snapshot(terminal, account):
    positions = mt5.positions_get()
    now = datetime.now(timezone.utc)
    deals = mt5.history_deals_get(now - timedelta(days=7), now)
    pfields = ('ticket', 'symbol', 'type', 'volume', 'price_open', 'price_current', 'sl', 'tp', 'profit', 'time')
    dfields = ('ticket', 'symbol', 'type', 'volume', 'price', 'profit', 'swap', 'commission', 'fee', 'time', 'entry')
    return {
        'connected': True, 'server': 'Deriv-Demo', 'currency': account.currency,
        'balance': account.balance, 'equity': account.equity, 'profit': account.profit,
        'free_margin': account.margin_free, 'execution_enabled': execution_ready(terminal, account),
        'positions': [{**{key: getattr(item, key) for key in pfields}, 'managed': item.magic == BOT_MAGIC}
                      for item in positions if item.symbol in SYMBOLS][:50]
                     if positions is not None else None,
        'deals': [{key: getattr(item, key) for key in dfields} for item in reversed(deals)
                  if item.symbol in SYMBOLS and item.type in (0, 1)][:40] if deals is not None else None,
    }


def serialize(value):
    if hasattr(value, '_asdict'):
        return dict(value._asdict())
    if isinstance(value, np.ndarray):
        return {'columns': value.dtype.names, 'rows': value.tolist()}
    if isinstance(value, tuple):
        return [serialize(item) for item in value]
    return value


def dispatch(method, arguments):
    if method == 'constants':
        return CONSTANTS
    terminal, account = demo_session()
    if method == 'status':
        return {'connected': bool(account), 'server': 'Deriv-Demo' if account else None,
                'execution_enabled': execution_ready(terminal, account), 'risk_wall': risk_wall.VERSION}
    if method == 'dashboard':
        return dashboard_snapshot(terminal, account) if account else {'connected': False}
    if not account:
        raise ValueError('Deriv Demo is not connected')
    if method in {'terminal_info', 'account_info'}:
        return serialize(terminal if method == 'terminal_info' else account)
    if method == 'history_deals_get':
        if len(arguments) == 1 and type(arguments[0]) is int and arguments[0] > 0:
            deals = mt5.history_deals_get(position=arguments[0])
        elif len(arguments) == 2:
            start, end = arguments
            now = time.time()
            if not now - 26 * 3600 <= start <= end <= now + 5:
                raise ValueError('Invalid daily history range')
            deals = mt5.history_deals_get(datetime.fromtimestamp(start, timezone.utc),
                                         datetime.fromtimestamp(end, timezone.utc))
        else:
            raise ValueError('Invalid history request')
        fields = ('ticket', 'order', 'time', 'type', 'entry', 'magic', 'position_id', 'symbol',
                  'volume', 'price', 'profit', 'swap', 'commission', 'fee')
        return [{key: getattr(deal, key) for key in fields} for deal in deals] if deals is not None else None
    if method in {'order_check', 'order_send'} and len(arguments) == 1:
        return submit(method, arguments[0], terminal, account)
    if method == 'manual_close' and len(arguments) == 1:
        return manual_close(arguments[0], terminal, account)
    if method == 'available_symbols' and not arguments:
        return sorted(symbol for symbol in SYMBOLS if (info := mt5.symbol_info(symbol)) and info.trade_mode != 0)
    if method == 'order_calc_profit' and len(arguments) == 5 and arguments[1] in SYMBOLS:
        return mt5.order_calc_profit(*arguments)
    if method == 'position_get' and len(arguments) == 1:
        return serialize(managed_position(arguments[0]))
    if method not in METHODS:
        raise ValueError('Method is outside the read-only pilot')
    if method in {'positions_get', 'orders_get'}:
        if not arguments:
            return serialize(getattr(mt5, method)())
        if arguments[0] not in SYMBOLS or len(arguments) != 1:
            raise ValueError('Invalid symbol')
        return serialize(getattr(mt5, method)(symbol=arguments[0]))
    if not arguments or arguments[0] not in SYMBOLS:
        raise ValueError('Invalid symbol')
    if method == 'copy_rates_from_pos' and (len(arguments) != 4 or arguments[2] < 0 or not 1 <= arguments[3] <= 800):
        raise ValueError('Invalid candle request')
    return serialize(getattr(mt5, method)(*arguments))


class Bridge(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/mt5':
            self.send_error(404)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 1 <= length <= 2048:
                raise ValueError('Invalid request size')
            request = json.loads(self.rfile.read(length))
            response = {'result': dispatch(request['method'], request['args'])}
        except (OSError, KeyError, TypeError, ValueError) as error:
            response = {'error': str(error)}
        data = json.dumps(response, allow_nan=False).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


if __name__ == '__main__':
    HTTPServer(('127.0.0.1', 18743), Bridge).serve_forever()
