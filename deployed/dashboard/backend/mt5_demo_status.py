import hashlib
import hmac
import json
import math
import os
import socket
import time
from pathlib import Path
from threading import Lock

from flask import Blueprint, jsonify, request

from auth_service import get_authenticated_user

mt5_demo = Blueprint('mt5_demo', __name__)
status_lock = Lock()
latest_status = None
last_seen = 0.0
max_age_seconds = 60
account_metrics = ('balance', 'equity', 'profit', 'free_margin')
symbols = {'XAUUSD', 'BTCUSD', 'EURUSD', 'GBPUSD', 'USDJPY'} | {
    f'{group} {size} Index' for group, sizes in (('Boom', (300, 500, 1000)), ('Crash', (300, 500, 1000)),
                                                  ('Volatility', (10, 25, 50, 75, 100))) for size in sizes
}
position_data_fields = ('volume', 'price_open', 'price_current', 'sl', 'tp', 'profit')
deal_data_fields = ('volume', 'price', 'profit', 'swap')


def safe_number(value):
    return type(value) in (int, float) and -1e12 <= value <= 1e12 and math.isfinite(value)


def safe_rows(rows, numeric_fields, history=False):
    if not isinstance(rows, list):
        return None
    result = []
    for row in rows[:50]:
        if not isinstance(row, dict):
            continue
        key = row.get('symbol')
        side = row.get('type')
        ticket = row.get('ticket')
        timestamp = row.get('time')
        if (not isinstance(key, str) or key not in symbols or type(side) is not int or side not in (0, 1)
                or type(ticket) is not int or not 0 < ticket < 2**53
                or type(timestamp) is not int or not 0 < timestamp <= 4102444800
                or not all(safe_number(row.get(field)) for field in numeric_fields)):
            continue
        fields = {'ticket': ticket, 'symbol': key, 'type': side, 'time': timestamp}
        fields.update({field: row[field] for field in numeric_fields})
        if not history:
            fields['managed'] = row.get('managed') is True
        if history:
            entry = row.get('entry')
            fields['entry'] = entry if type(entry) is int and entry in (0, 1, 2, 3) else None
            for key in ('commission', 'fee'):
                fields[key] = row[key] if safe_number(row.get(key)) else None
        result.append(fields)
    return result


def remote_status(path):
    offline = {'connected': False, 'source': 'hostinger'}
    try:
        with Path(path).open(encoding='utf-8') as snapshot:
            record = json.loads(snapshot.read(65536))
        reported_at = record['at']
        data = record['status']
        if (type(reported_at) is not int or not -5 <= time.time() - reported_at < max_age_seconds
                or data.get('connected') is not True or data.get('server') != 'Deriv-Demo'
                or data.get('currency') != 'USD' or not all(safe_number(data.get(key)) for key in account_metrics)):
            return offline
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return offline
    return {
        **offline, 'connected': True, 'server': 'Deriv-Demo', 'currency': 'USD',
        **{key: data[key] for key in account_metrics},
        'execution_enabled': data.get('execution_enabled') is True,
        'positions': safe_rows(data.get('positions'), position_data_fields),
        'deals': safe_rows(data.get('deals'), deal_data_fields, history=True),
    }


def bearer_token():
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    return token if scheme.lower() == 'bearer' else ''


@mt5_demo.route('/mt5/demo/control', methods=('GET', 'POST'))
def demo_control():
    token = bearer_token()
    user = get_authenticated_user(token) if token else None
    if not user:
        return jsonify(error='Sessão inválida ou expirada.'), 401
    owner = os.getenv('ORACLE_MT5_DEMO_OWNER_ID')
    if not owner or str(user.id) != owner:
        return jsonify(error='Controle disponível para o titular da conta demo.'), 403
    command = 'status'
    max_response = 24000
    if request.method == 'GET' and request.args.get('view') == 'logs':
        command = {'action': 'logs', 'limit': request.args.get('limit', 300, type=int),
                   'level': request.args.get('level', ''), 'kind': request.args.get('kind', ''),
                   'query': request.args.get('query', '')}
        if (not 1 <= command['limit'] <= 1000 or len(command['query']) > 80
                or len(command['kind']) > 12 or len(command['level']) > 8):
            return jsonify(error='Filtros de log inválidos.'), 400
        max_response = 5 * 1024 * 1024
    if request.method == 'POST':
        if not 0 < (request.content_length or 0) <= 3072:
            return jsonify(error='Comando inválido.'), 400
        data = request.get_json(silent=True)
        action = data.get('action') if isinstance(data, dict) else None
        if action not in ('pause', 'resume', 'train', 'train_synthetic', 'train_forex', 'save', 'close', 'gold_model', 'forex_model'):
            return jsonify(error='Comando inválido.'), 400
        command = data
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(13)
            client.connect('/run/oracle-mt5/control.sock')
            client.sendall(json.dumps(command).encode() + b'\n')
            with client.makefile('rb') as stream:
                result = json.loads(stream.readline(max_response))
    except (OSError, ValueError):
        return jsonify(error='Controle da VPS indisponível.'), 503
    response = jsonify(result)
    response.headers['Cache-Control'] = 'no-store'
    return response, 409 if 'error' in result else 200


@mt5_demo.get('/mt5/demo/status')
def read_demo_status():
    token = bearer_token()
    user = get_authenticated_user(token) if token else None
    if not user:
        return jsonify(error='Sessão inválida ou expirada.'), 401
    owner = os.getenv('ORACLE_MT5_DEMO_OWNER_ID', '')
    status = {'connected': False}
    if owner and str(user.id) == owner:
        file_path = os.getenv('ORACLE_MT5_STATUS_FILE')
        if file_path:
            status = remote_status(file_path)
        else:
            with status_lock:
                if latest_status and time.monotonic() - last_seen < max_age_seconds:
                    status = latest_status
    response = jsonify(status)
    response.headers['Cache-Control'] = 'no-store'
    return response


@mt5_demo.post('/mt5/demo/status')
def update_demo_status():
    global latest_status, last_seen
    token = bearer_token()
    token_hash = os.getenv('ORACLE_MT5_DEMO_TOKEN_HASH', '')
    if not token_hash or not token or not hmac.compare_digest(
        hashlib.sha256(token.encode('utf-8')).hexdigest(), token_hash
    ):
        return jsonify(error='Autorização inválida.'), 401
    if not 0 < (request.content_length or 0) <= 1024:
        return jsonify(error='Tamanho inválido.'), 400
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or type(data.get('connected')) is not bool:
        return jsonify(error='Estado inválido.'), 400
    status = {'connected': False}
    if data['connected']:
        if data.get('server') != 'Deriv-Demo' or data.get('currency') != 'USD':
            return jsonify(error='Conta demo inválida.'), 400
        metrics = {key: data.get(key) for key in account_metrics}
        if not all(safe_number(value) for value in metrics.values()):
            return jsonify(error='Valores inválidos.'), 400
        status = {'connected': True, 'server': 'Deriv-Demo', 'currency': 'USD', **metrics}
    with status_lock:
        latest_status = status
        last_seen = time.monotonic()
    return '', 204
