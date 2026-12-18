"""Entrada do supervisor da VPS para o motor completo do Oracle Pro."""

import json
import logging
import signal
import sys
from pathlib import Path

import MetaTrader5 as mt5

sys.path.insert(0, '/pilot')
from gold_models import selected_candidate
from oracle_runtime import FOREX_SYMBOLS, engine_config, load_runtime
from main import TradingEngine, load_settings
from modules.resilience import setup_logging
from modules.bull_bear import BullBear
from modules.head_trader import HeadTrader, installed


STATE = Path('/state')


def main():
    restored = load_runtime(STATE)
    available = mt5.rpc('available_symbols')
    base = json.loads(Path('settings-demo.json').read_text(encoding='utf-8'))
    config = engine_config(base, restored, available, STATE)
    trials = {}
    active = set(config['trading']['symbols'])
    for market, label, symbols in (('gold', 'Automatic Gold', ('XAUUSD',)), ('forex', 'Forex', FOREX_SYMBOLS)):
        monitored = [symbol for symbol in symbols if symbol in active]
        if market == 'gold' and config['automatic_gold']['enabled'] and config['automatic_gold'].get('xgbDemo'):
            continue  # Retain the prior CNN selection on disk for rollback.
        candidate = selected_candidate(STATE, market) if monitored else None
        if candidate:
            job, path = candidate
            for symbol in monitored:
                config['symbol_strategies'][symbol]['lstm_model'] = str(path)
            trials[label] = job, path, monitored
    prepared = STATE / 'engine-effective.json'
    prepared.write_text(json.dumps(config), encoding='utf-8')
    settings = load_settings(prepared)
    setup_logging(settings)
    engine = TradingEngine(settings)
    engine.executor.bull_bear = BullBear(mt5, STATE)
    for label, (job, path, monitored) in trials.items():
        if engine.brain.lstm._load_cached(str(path)) is None:
            raise RuntimeError(f'Falha ao carregar o candidato de {label}. Volte ao modelo original no painel.')
        logging.getLogger('oracle_pro.main').info('%s · modelo candidato %s carregado para %s',
                                                 label, job, ', '.join(monitored))

    from modules.forex_trial import install
    install(engine, settings, mt5, Path(__file__).parent/'forex-demo', trials.get('Forex'))
    engine.executor.head_trader = HeadTrader(mt5, STATE, installed(engine))
    if engine.risk.forex_trial_symbols:
        engine.risk.forex_audit = STATE/'forex-windows-v2.sqlite3'
        logging.getLogger('oracle_pro.main').info('Forex v2 | janelas independentes de 3 e 5 min em observação')

    def stop(*_):
        engine.stop()
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    if not settings.trading.symbols:
        logging.warning('O perfil escolhido está sem ativos disponíveis na Deriv Demo.')
        return
    engine.start()


if __name__ == '__main__':
    main()
