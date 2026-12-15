"""Configuração da conta demo compartilhada pelo motor e pelo painel."""

import json
import re
from pathlib import Path


FOREX_SYMBOLS = ('EURUSD', 'GBPUSD', 'USDJPY')
CLASSIC = ('XAUUSD', *FOREX_SYMBOLS, 'BTCUSD')
SYNTHETIC = tuple(f'{group} {step} Index' for group, steps in (
    ('Boom', (300, 500, 1000)), ('Crash', (300, 500, 1000)),
    ('Volatility', (10, 25, 50, 75, 100)),
) for step in steps)
SYMBOLS = frozenset((*CLASSIC, *SYNTHETIC))
MODES = ('classic', 'gold', 'forex', 'crypto', 'synthetic', 'crypto_synthetic')
DEFAULT = {'mode': 'classic', 'symbols': list(CLASSIC),
           'synthetics': ['Boom 1000 Index', 'Volatility 75 Index', 'Volatility 100 Index'],
           'timeframe': 'M5', 'lot': 0.1, 'daily_loss': 5.0, 'risk': 1.5,
           'gold_risk': 0.5, 'synthetic_risk': 0.5,
           'start': '00:00', 'end': '23:59', 'per_symbol': 2, 'total': 8,
           'breakeven': True, 'trailing': True, 'gold_mode': True}


def validate(data):
    if not isinstance(data, dict) or set(data) != set(DEFAULT):
        raise ValueError('Configuração incompleta ou inválida.')
    if data['mode'] not in MODES or data['timeframe'] not in ('M1', 'M5', 'M15', 'M30', 'H1', 'H4', 'D1'):
        raise ValueError('Escolha um mercado e um timeframe válidos.')
    for key, allowed in (('symbols', CLASSIC), ('synthetics', SYNTHETIC)):
        values = data[key]
        if not isinstance(values, list) or not values or any(value not in allowed for value in values):
            raise ValueError('Selecione pelo menos um ativo válido em cada perfil.')
        if len(set(values)) != len(values):
            raise ValueError('Ativos duplicados.')
    for key in ('start', 'end'):
        if not isinstance(data[key], str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', data[key]):
            raise ValueError('Informe horários no formato HH:MM.')
    for key, low, high, integer in (('lot', .01, 1, False), ('daily_loss', .1, 100, False),
                                     ('risk', .01, 100, False), ('gold_risk', .01, 100, False),
                                     ('synthetic_risk', .01, 100, False), ('per_symbol', 1, 10, True),
                                     ('total', 1, 50, True)):
        value = data[key]
        if type(value) not in ((int,) if integer else (int, float)) or not low <= value <= high:
            raise ValueError(f'Valor fora da faixa para {key}.')
    if data['per_symbol'] > data['total']:
        raise ValueError('O máximo por ativo deve caber no máximo total.')
    if any(type(data[key]) is not bool for key in ('breakeven', 'trailing', 'gold_mode')):
        raise ValueError('Selecione os controles de risco válidos.')
    return data


def load_runtime(state):
    path = Path(state) / 'engine-settings.json'
    return validate({**DEFAULT, **json.loads(path.read_text(encoding='utf-8'))}) if path.is_file() else DEFAULT.copy()


def selected_symbols(data):
    mode = data['mode']
    if mode == 'synthetic':
        return data['synthetics']
    if mode == 'crypto_synthetic':
        return ['BTCUSD', *data['synthetics']]
    if mode == 'classic':
        return data['symbols']
    return {'gold': ['XAUUSD'], 'forex': list(FOREX_SYMBOLS), 'crypto': ['BTCUSD']}[mode]


def engine_config(base, data, available, state):
    symbols = [symbol for symbol in selected_symbols(data) if symbol in available]
    classic = [symbol for symbol in symbols if symbol in CLASSIC]
    synthetics = [symbol for symbol in symbols if symbol in SYNTHETIC]
    selected = 'synthetic' if data['mode'] == 'synthetic' else 'forex_metal_crypto'
    base['trading_profiles']['active_profile'] = selected
    profile = base['trading_profiles']['profiles'][selected]
    profile['symbols'] = classic
    profile['symbols_synthetics'] = synthetics
    profile['enable_synthetics'] = bool(synthetics)
    profile['risk_per_trade_pct'] = data['risk']
    profile['daily_loss_limit_pct'] = data['daily_loss']
    profile['max_positions_total'] = data['total']
    base['trading'].update(symbols=symbols, timeframe=data['timeframe'], lot_size=data['lot'],
                           allowed_hours={'start': data['start'], 'end': data['end']},
                           max_positions_per_symbol=data['per_symbol'], max_positions_total=data['total'])
    base['automatic_synthetics'].update(enabled=bool(synthetics), active_symbols=synthetics,
                                        riskPerTradePct=data['synthetic_risk'])
    base['automatic_gold']['enabled'] = 'XAUUSD' in classic and data['gold_mode']
    base['automatic_gold']['riskPerTradePct'] = data['gold_risk']
    base['risk'].update(max_daily_loss_pct=data['daily_loss'], max_risk_per_trade_pct=data['risk'],
                        breakeven_enabled=data['breakeven'])
    base['risk']['trailing_stop']['enabled'] = data['trailing']
    base['resilience']['log_file'] = str(Path(state) / 'oracle-engine.log')
    return base
