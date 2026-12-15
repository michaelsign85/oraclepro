"""Troca o perfil da Deriv Demo quando Forex e Ouro voltam a receber cotações."""

import argparse
import json
from pathlib import Path
import socket
import time
from urllib.request import Request, urlopen

from oracle_runtime import CLASSIC, FOREX_SYMBOLS


STATE = Path('/state')
MARKETS = (*FOREX_SYMBOLS, 'XAUUSD')
MAX_TICK_AGE = 90


def control(action, **params):
    with socket.socket(socket.AF_UNIX) as conn:
        conn.settimeout(12)
        conn.connect(str(STATE / 'dashboard-feed/control.sock'))
        conn.sendall(json.dumps(dict(action=action, **params)).encode() + b'\n')
        with conn.makefile('rb') as stream:
            result = json.loads(stream.readline())
    if 'error' in result:
        raise RuntimeError(result['error'])
    return result


def fresh_quotes():
    fresh = []
    for symbol in MARKETS:
        body = json.dumps({'method': 'symbol_info_tick', 'args': [symbol]}).encode()
        request = Request('http://127.0.0.1:18743/mt5', body,
                          headers={'Content-Type': 'application/json'})
        with urlopen(request, timeout=6) as response:
            tick = json.load(response).get('result') or {}
        if -5 <= time.time() - tick.get('time', 0) <= MAX_TICK_AGE and 0 < tick.get('bid', 0) < tick.get('ask', 0):
            fresh.append(symbol)
    return fresh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Consultar cotações sem alterar o perfil')
    args = parser.parse_args()
    if args.check:
        print('Cotações recentes:', ', '.join(fresh_quotes()) or 'nenhuma', flush=True)
        return

    while True:
        try:
            status = control('status')
            settings = status['settings']
            if status.get('paused') or settings['mode'] != 'crypto_synthetic':
                print('Transição cancelada: perfil combinado não está ativo.', flush=True)
                return
            if status.get('connected') and status.get('execution_enabled') and status.get('running'):
                fresh = fresh_quotes()
                if len(fresh) == len(MARKETS) and set(CLASSIC).issubset(status['available']):
                    break
                print('Aguardando Forex e Ouro. Cotações recentes:', ', '.join(fresh) or 'nenhuma', flush=True)
        except (OSError, ValueError) as error:
            print(f'Aguardando MT5 e controle: {type(error).__name__}.', flush=True)
        time.sleep(45)

    status = control('status')
    settings = status['settings']
    if status.get('paused') or settings['mode'] != 'crypto_synthetic' or not status.get('execution_enabled'):
        print('O perfil mudou durante a verificação. Transição cancelada.', flush=True)
        return

    control('save', settings={**settings, 'mode': 'classic', 'symbols': list(CLASSIC), 'gold_mode': True})
    for _ in range(30):
        time.sleep(2)
        status = control('status')
        effective = json.loads((STATE / 'engine-effective.json').read_text())
        if (status.get('running') and status.get('execution_enabled')
                and set(effective['trading']['symbols']) == set(CLASSIC)
                and effective['automatic_gold']['enabled'] and not effective['automatic_synthetics']['enabled']):
            print('Perfil confirmado:', ', '.join(status['active_symbols']), flush=True)
            return
    raise RuntimeError('O perfil foi salvo, mas o novo motor não confirmou a configuração.')


if __name__ == '__main__':
    main()
