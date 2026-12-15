"""Read-only, owner-only rendering of the public QuantLab summary, never the trading state."""
from datetime import date
import json
import math
import os
from pathlib import Path

from flask import make_response, render_template

SYMBOLS = {'XAUUSD', 'BTCUSD', 'Volatility 75 Index', 'Volatility 100 Index', 'Boom 1000 Index'}
RULES = {'REG_075', 'REG_100', 'REG_150', 'guard'}
ASTRA = {'ASTRA_' + s for s in ('NO_CHANGE', 'PULLBACK', 'REVERSAL', 'NO_CHASE', 'COST_TREND',
                                'LOW_FRICTION', 'CONFIRM_TREND')}
FLAGS = {'SMALL_SAMPLE': 'Amostra curta', 'NO_CANDIDATE': 'Sem candidato elegível',
         'NONPOSITIVE_BASE': 'Sem lucro na base', 'NONPOSITIVE_STRESS': 'Sem lucro no estresse',
         'NO_EDGE_BASE': 'Não supera os controles na base', 'NO_EDGE_STRESS': 'Não supera os controles no estresse',
         'UNCERTAIN_BASE': 'Vantagem incerta na base', 'UNCERTAIN_STRESS': 'Vantagem incerta no estresse'}


def number(v, low=-1e10, high=1e10):
    if type(v) not in (int, float) or not math.isfinite(v) or not low <= v <= high:
        raise ValueError('Invalid metric')
    return v


def project(data):
    if (data['schema'] != 'quantlab-risk-v1' or data['paths'] != 10000 or data['block'] != 2
            or not 1 <= len(data['studies']) <= len(SYMBOLS)):
        raise ValueError('Invalid report')
    result = []
    symbols = set()
    for item in data['studies']:
        symbol, selected = item['symbol'], item['choice']
        if symbol not in SYMBOLS or symbol in symbols or selected not in RULES:
            raise ValueError('Unexpected study')
        symbols.add(symbol)
        begin, end = date.fromisoformat(item['start']), date.fromisoformat(item['end'])
        first, last = date.fromisoformat(item['training_start']), date.fromisoformat(item['training_end'])
        if not first < last <= begin < end or not 1 <= (end-begin).days <= 366:
            raise ValueError('Invalid period')
        rows = []
        seen = set()
        for raw in item['rows']:
            name, cost = raw['arm'], raw['cost']
            if (name not in {'motor', 'guard', selected} | ASTRA or cost not in ('base', 'stress')
                    or (cost, name) in seen):
                raise ValueError('Unexpected arm')
            seen.add((cost, name))
            count = raw['trades']
            if type(count) is not int or not 0 <= count <= 1000000:
                raise ValueError('Invalid count')
            row = dict(arm=name, cost=cost, trades=count, net=number(raw['net']),
                       drawdown=number(raw['drawdown'], 0), risk=None)
            if count:
                risk = raw['risk']
                row['risk'] = {k: number(risk[k]) for k in ('p05','p50','p95','delta05','delta95')}
                row['risk'].update(loss_pct=number(risk['loss_pct'],0,100), dd95=number(risk['dd95'],0),
                                   drop500_pct=number(risk['drop500_pct'],0,100))
                if not risk['p05'] <= risk['p50'] <= risk['p95'] or risk['delta05'] > risk['delta95']:
                    raise ValueError('Invalid percentiles')
            elif raw['risk'] is not None or row['net'] != 0:
                raise ValueError('Metrics without trades')
            rows.append(row)
        names = {name for _, name in seen}
        if (not {'guard','motor',selected} <= names or len(names & ASTRA) > 1
                or len(seen) != 2*len(names)):
            raise ValueError('Incomplete comparison')
        result.append(dict(symbol=symbol, choice=selected, days=(end-begin).days,
                           date_range=f'{begin:%d/%m/%Y} → {end:%d/%m/%Y}',
                           train=f'{first:%d/%m/%Y} → {last:%d/%m/%Y}',
                           flags=[FLAGS[flag] for flag in item['flags']],
                           rows=sorted(rows, key=lambda r:r['cost'])))
    return result


def serve(user):
    if not user:
        response = make_response('Sessão inválida.', 401)
    elif not os.getenv('ORACLE_MT5_DEMO_OWNER_ID') or str(user.id) != os.getenv('ORACLE_MT5_DEMO_OWNER_ID'):
        response = make_response('Acesso restrito ao titular.', 403)
    else:
        try:
            with Path(os.environ['ORACLE_QUANTLAB_REPORT']).open('rb') as stream:
                raw = stream.read(131073)
            if len(raw) > 131072:
                raise ValueError('Oversized report')
            studies = project(json.loads(raw))
        except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError, AttributeError):
            response = make_response('Relatório indisponível.', 503)
        else:
            response = make_response(render_template('quantlab_risk.html', studies=studies))
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['Content-Security-Policy'] = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'; base-uri 'none'"
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response
