"""Local control for the dedicated Deriv Demo worker. No public listener."""

import fcntl
import json
import os
import re
import signal
import socketserver
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4
from gold_models import latest_candidate, read_json, select_model, selected_job, write_json
from oracle_runtime import CLASSIC, FOREX_SYMBOLS, load_runtime, selected_symbols, validate


STATE = Path('/state')
SOCKET = STATE / 'dashboard-feed' / 'control.sock'
ORDERS = STATE / 'enable-demo-orders'
WORKER = STATE / 'enable-oracle-soak'
DIRECTORY = STATE / 'training'
REPORT = DIRECTORY / 'status.json'
LOCK = DIRECTORY / 'training.lock'
LOG_LEVELS = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
LOG_KINDS = {
    'decision': re.compile(r'autogold|auto gold|\bsinal:|\b(?:bloquead[oa]|vet[oa]|sem sinal|no_trade)\b|intervalo entre operações|limite diário', re.I),
    'execution': re.compile(r'ordem (?:executada|rejeitada)|\|\s*oracle_pro\.execution\s*\||\bexecutando\b', re.I),
    'management': re.compile(r'\b(?:SPM|AIRA|breakeven|trailing|micro-trail|spike protection)\b', re.I),
}
child = None


def bridge(method, *args):
    request = Request('http://127.0.0.1:18743/mt5', json.dumps({'method': method, 'args': args}).encode())
    try:
        with urlopen(request, timeout=3) as response:
            return json.load(response).get('result') or {}
    except (ValueError, OSError):
        return {}


def training_status():
    if not REPORT.exists():
        return {'state': 'idle'}
    data = json.loads(REPORT.read_text(encoding='utf-8'))
    if data['state'] == 'running':
        with LOCK.open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return data
        data = {**data, 'state': 'failed', 'interrupted': True}
    return data


def worker_pids():
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            args = (process / 'cmdline').read_bytes().rstrip(b'\0').split(b'\0')
            if args == [b'python', b'-B', b'soak.py'] and (process / 'cwd').resolve() == Path('/pilot/engine'):
                yield int(process.name)
        except (ProcessLookupError, FileNotFoundError, PermissionError):
            continue


def stop_worker():
    for pid in worker_pids():
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            continue


def pause():
    ORDERS.unlink(missing_ok=True)
    WORKER.unlink(missing_ok=True)
    stop_worker()


def store_runtime(config):
    path = STATE / 'engine-settings.json'
    previous = load_runtime(STATE)
    if previous == config:
        return
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(config), encoding='utf-8')
    temporary.replace(path)
    if WORKER.is_file():
        stop_worker()


def recent_log_lines():
    path = STATE / 'oracle-engine.log'
    remaining = 3 * 1024 * 1024
    for log in (path, *(path.with_suffix(f'.log.{index}') for index in range(1, 4))):
        if not remaining:
            break
        try:
            source = log.open('rb')
        except FileNotFoundError:
            continue
        with source:
            cursor = source.seek(0, os.SEEK_END)
            partial = b''
            while cursor and remaining:
                chunk_size = min(cursor, remaining, 64 * 1024)
                cursor -= chunk_size
                remaining -= chunk_size
                source.seek(cursor)
                partial, *rows = (source.read(chunk_size) + partial).split(b'\n')
                for row in reversed(rows):
                    if row:
                        yield row.decode('utf-8', errors='replace').rstrip('\r')
            if not cursor and partial:
                yield partial.decode('utf-8', errors='replace').rstrip('\r')


def log_tail(limit=75, level='', kind='', query=''):
    if (type(limit) is not int or not 1 <= limit <= 1000 or level not in ('', *LOG_LEVELS)
            or kind not in ('', *LOG_KINDS) or not isinstance(query, str) or len(query) > 80):
        raise ValueError('Filtros de log inválidos.')
    pattern = LOG_KINDS.get(kind)
    query = query.strip().casefold()

    def filtered(line):
        line = re.sub(r'(?i)(conta:\s*)\d+', r'\1••••', line)
        fields = line.split('|', 2)
        if level and (len(fields) < 2 or fields[1].strip() != level):
            return None
        if (pattern and not pattern.search(line)) or query not in line.casefold():
            return None
        return line[:700]

    lines = []
    for line in recent_log_lines():
        match = filtered(line)
        if match:
            lines.append(match)
            if len(lines) == limit:
                break
    lines.reverse()
    training = training_status()
    job = training.get('job', '')
    if isinstance(job, str) and re.fullmatch(r'[0-9a-f]{12}', job):
        log = DIRECTORY / f'{job}.log'
        timestamp = datetime.fromtimestamp(REPORT.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
        symbol = training.get('symbol') or 'ativo'
        prefix = f'Treino de {symbol} ({job})'
        state = training['state']
        training_level = 'ERROR' if state == 'failed' else 'INFO'
        if state == 'failed':
            message = ('foi interrompido antes de salvar um modelo.' if training.get('interrupted')
                       else 'falhou antes de salvar um modelo.')
            if log.is_file():
                with log.open('rb') as source:
                    source.seek(max(0, log.stat().st_size - 2048))
                    if b'TimeoutError: timed out' in source.read():
                        message = 'falhou por tempo limite na consulta ao MT5.'
        elif state == 'complete':
            samples = training.get('test_samples')
            message = f'concluído. Candidato salvo com {samples} amostras de teste.' if samples else 'concluído. Candidato salvo.'
        elif training.get('stage') == 'training':
            message = 'treinando o modelo após coletar o histórico.'
        else:
            message = 'coletando velas fechadas no MT5.'
        line = filtered(f'{timestamp} | {training_level:<8} | oracle_pro.training | {prefix} {message}')
        if line:
            lines.append(line)
            lines.sort(key=lambda item: item[:19])
    return lines[-limit:]


def start_training(symbol):
    global child
    with LOCK.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        pause()
        gold_candidate = latest_candidate(STATE)
        if gold_candidate and not (DIRECTORY / 'latest-XAUUSD.json').exists():
            write_json(DIRECTORY / 'latest-XAUUSD.json', gold_candidate)
        job = uuid4().hex[:12]
        temporary = REPORT.with_suffix('.tmp')
        temporary.write_text(json.dumps({'state': 'running', 'stage': 'history', 'job': job,
                                         'symbol': symbol}), encoding='utf-8')
        temporary.replace(REPORT)
        env = {**os.environ, 'TF_NUM_INTRAOP_THREADS': '1', 'TF_NUM_INTEROP_THREADS': '1',
               'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1', 'TF_CPP_MIN_LOG_LEVEL': '2'}
        with (DIRECTORY / f'{job}.log').open('w') as log:
            child = subprocess.Popen([sys.executable, '-B', '/pilot/train_btc.py', job, symbol], env=env,
                                     stdout=log, stderr=subprocess.STDOUT, pass_fds=(lock.fileno(),))


def dispatch(action, data=None):
    if child is not None:
        child.poll()
    if action == 'pause':
        pause()
    if action == 'logs':
        options = data or {}
        return {'logs': log_tail(options.get('limit', 75), options.get('level', ''),
                                 options.get('kind', ''), options.get('query', ''))}
    if action == 'close':
        ticket = data.get('ticket')
        if type(ticket) is not int or not 0 < ticket < 2**53:
            return {'error': 'Posição inválida.'}
        result = bridge('manual_close', ticket)
        if result.get('retcode') not in (10009, 10010):
            return {'error': result.get('comment', 'MT5 indisponível para o fechamento.')}
        return {'closed': result['retcode'] == 10009, 'ticket': ticket}
    status = bridge('status')
    available = bridge('available_symbols') if status.get('connected') else []
    config = load_runtime(STATE)
    if action == 'save':
        config = validate(data.get('settings'))
        store_runtime(config)
    if action in ('gold_model', 'forex_model'):
        market = 'gold' if action == 'gold_model' else 'forex'
        model_symbols = {'XAUUSD'} if market == 'gold' else set(FOREX_SYMBOLS)
        choice = data.get('choice')
        if choice not in ('candidate', 'original'):
            return {'error': 'Escolha o modelo candidato ou o original.'}
        if training_status()['state'] == 'running':
            return {'error': 'Aguarde o treinamento terminar.'}
        candidate = latest_candidate(STATE, market)
        if choice == 'candidate' and not candidate:
            return {'error': 'Treine o mercado selecionado para gerar um candidato disponível.'}
        job = candidate['job'] if choice == 'candidate' else None
        if selected_job(STATE, market) != job:
            if candidate:
                write_json(DIRECTORY / f'latest-{candidate["symbol"]}.json', candidate)
            if model_symbols.intersection(selected_symbols(config)) and ORDERS.is_file():
                pause()
            select_model(STATE, job, market)
        status = bridge('status')
    if action in ('train', 'train_synthetic', 'train_forex') and training_status()['state'] != 'running':
        if not status.get('connected'):
            return {'error': 'Conecte a Deriv Demo para coletar o histórico.'}
        symbol = data.get('symbol', 'BTCUSD') if data else 'BTCUSD'
        if action == 'train_forex':
            missing = sorted(set(FOREX_SYMBOLS) - set(available))
            if missing:
                return {'error': f'Histórico Forex indisponível para {", ".join(missing)}.'}
            symbol = 'FOREX'
        elif action == 'train_synthetic':
            symbol = next((item for item in config['synthetics'] if item in available), None)
        elif symbol not in CLASSIC:
            return {'error': 'Selecione um ativo do perfil Forex, Metais e Cripto.'}
        if not symbol or (symbol != 'FOREX' and symbol not in available):
            return {'error': 'Ativo sem histórico disponível na Deriv Demo.'}
        start_training(symbol)
    if action == 'resume':
        if training_status()['state'] == 'running':
            return {'error': 'Aguarde o treinamento terminar.'}
        if not (status.get('connected') and status.get('server') == 'Deriv-Demo'):
            return {'error': 'Conecte a Deriv Demo no MT5 remoto.'}
        terminal, account = bridge('terminal_info'), bridge('account_info')
        if not (terminal.get('trade_allowed') and not terminal.get('tradeapi_disabled', True)
                and account.get('trade_allowed') and account.get('trade_expert') and account.get('currency') == 'USD'):
            return {'error': 'Confira a conexão e a negociação algorítmica no MT5 remoto.'}
        if data and 'mode' in data:
            config = validate({**config, 'mode': data['mode']})
            if config['mode'] == 'gold':
                config['gold_mode'] = True
        if not any(symbol in available for symbol in selected_symbols(config)):
            return {'error': 'Nenhum ativo desse perfil está disponível na Deriv Demo.'}
        store_runtime(config)
        ORDERS.touch()
        WORKER.touch()
    if action in ('train', 'train_synthetic', 'train_forex', 'resume'):
        status = bridge('status')
    return {'paused': not ORDERS.is_file(), 'execution_enabled': status.get('execution_enabled') is True,
            'connected': status.get('connected') is True, 'training': training_status(),
            'running': any(worker_pids()), 'settings': config, 'available': available or [],
            'active_symbols': [s for s in selected_symbols(config) if s in available],
            'gold_model': {'selected_job': selected_job(STATE), 'candidate': latest_candidate(STATE)},
            'forex_model': {'selected_job': selected_job(STATE, 'forex'), 'candidate': latest_candidate(STATE, 'forex')},
            'forex_training': read_json(DIRECTORY / 'latest-FOREX.json') or None}


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(8)
        try:
            request = json.loads(self.rfile.readline(4096))
            data = request if isinstance(request, dict) else {}
            action = data.get('action', request)
            if action not in ('status', 'pause', 'resume', 'train', 'train_synthetic', 'train_forex', 'save', 'close', 'logs', 'gold_model', 'forex_model'):
                result = {'error': 'Comando inválido.'}
            else:
                result = dispatch(action, data)
        except ValueError as error:
            result = {'error': str(error)}
        except (OSError, KeyError, TypeError) as error:
            print(f'Controle indisponível: {error}', flush=True)
            result = {'error': 'Controle da VPS indisponível.'}
        self.wfile.write(json.dumps(result, ensure_ascii=False).encode() + b'\n')


if __name__ == '__main__':
    DIRECTORY.mkdir(exist_ok=True, mode=0o700)
    SOCKET.unlink(missing_ok=True)
    with socketserver.UnixStreamServer(str(SOCKET), Handler) as server:
        SOCKET.chmod(0o660)
        server.serve_forever()
