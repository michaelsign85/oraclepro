"""Paired circular block bootstrap of daily realized P&L, not a forecast or order policy."""
from collections import Counter
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from .regimes import VERSION, GRID

PATHS = 10_000
SEED = 49671
BLOCK = 2
CAPITAL = 10_000
COSTS = ('base', 'stress')


def calendar(data):
    start = date.fromisoformat(data['start'])
    days = (date.fromisoformat(data['end_exclusive']) - start).days
    if not 1 <= days <= 366:
        raise ValueError('Janela inválida')
    return int(datetime.combine(start, datetime.min.time(), timezone.utc).timestamp()), days


def series(data, run):
    start, days = calendar(data)
    end = start + days * 86400
    amounts = np.zeros(days)
    rows, summary = run['trades'], run['summary']
    if run['incomplete'] or summary['trades'] != len(rows):
        raise ValueError('Contagem de operações incompleta')
    if run['arm'] != 'motor':
        follows = [v['at'] for v in run['decisions'] if v['vote'] == 'FOLLOW']
        opened = [t.get('opened', t.get('entry_at')) for t in rows]
        if sorted(follows) != sorted(opened):
            raise ValueError('Entradas não conciliadas com os votos')
    for row in rows:
        entry = row.get('opened', row.get('entry_at'))
        close = row.get('closed', row.get('exit_at'))
        net = row['net']
        if (type(entry) is not int or type(close) is not int or not start <= entry < end
                or not entry <= close <= end or type(net) not in (float, int) or not math.isfinite(net)):
            raise ValueError('Operação fora da janela ou não finita')
        amounts[min((close - start) // 86400, days - 1)] += net
    if (not math.isfinite(summary['net']) or not math.isfinite(summary['drawdown']) or summary['drawdown'] < 0
            or abs(amounts.sum() - summary['net']) > .00501
            or sum(t['net'] > 0 for t in rows) != summary['wins']):
        raise ValueError('Métricas divergentes do extrato')
    return amounts


def blocks(days):
    if not 1 <= days <= 366:
        raise ValueError('Invalid horizon')
    rng = np.random.default_rng(SEED)
    starts = rng.integers(0, days, size=(PATHS, math.ceil(days / BLOCK)))
    return ((starts[:, :, None] + np.arange(BLOCK)) % days).reshape(PATHS, -1)[:, :days]


def bootstrap(values, reference, indices, trades):
    if not trades:
        return None  # inactivity is not evidence of safety
    paths = values[indices].cumsum(axis=1)
    peak = np.maximum.accumulate(np.maximum(0., paths), axis=1)
    dd = (peak - paths).max(axis=1)
    terminal = paths[:, -1]
    delta = terminal - reference[indices].sum(axis=1)
    def q(a, pct):
        return round(float(np.quantile(a, pct)), 2)
    return dict(p05=q(terminal, .05), p50=q(terminal, .5), p95=q(terminal, .95),
                loss_pct=round(float((terminal < 0).mean() * 100), 2), dd95=q(dd, .95),
                drop500_pct=round(float((dd >= CAPITAL * .05).mean() * 100), 2),
                delta05=q(delta, .05), delta95=q(delta, .95))


def matrix(data, arms):
    if data.get('regime_study') != VERSION or data['mode'] != 'local' or data['calls'] != 0:
        raise ValueError('Somente estudos de regimes locais e completos')
    indexed = {(r['costs'], r['arm']): r for r in data['runs']}
    if len(indexed) != len(data['runs']) or set(indexed) != {(c, a) for c in COSTS for a in arms}:
        raise ValueError('Cenário ausente, duplicado ou inesperado')
    arrays = {key: series(data, r) for key, r in indexed.items()}
    _, days = calendar(data)
    draws = blocks(days)
    findings = {}
    for (cost, name), run in indexed.items():
        s = run['summary']
        stats = bootstrap(arrays[cost, name], arrays[cost, 'guard'], draws, s['trades'])
        regimes = Counter(v['regime'] for v in run['decisions'] if v['vote'] == 'FOLLOW' and 'regime' in v)
        findings[cost, name] = dict(cost=cost, arm=name, trades=s['trades'], net=s['net'],
            drawdown=s['drawdown'], wins=s['wins'], risk=stats, regimes=dict(regimes))
    return findings


def rank(data):
    # Fixed before validation: lower-tail result, intraday drawdown and scarcity penalty, in USD.
    results = matrix(data, ['motor', 'guard', *GRID])
    choices = []
    for name in GRID:
        both = [results[c, name] for c in COSTS]
        if min(r['trades'] for r in both) < 5:
            continue
        score = min(r['risk']['p05'] - .5 * r['drawdown'] - 100 * max(0, 1 - r['trades']/30) for r in both)
        choices.append(dict(rule=name, score=round(score, 2)))
    return sorted(choices, key=lambda c: (-c['score'], c['rule']))


def assess(train_path, test_path, astra_path=None):
    raw = Path(train_path).read_bytes()
    train = json.loads(raw)
    test = json.loads(Path(test_path).read_bytes())
    plan = test['plan']
    if (not plan or train['plan'] is not None or train['symbol'] != test['symbol']
            or train['hashes'] != test['hashes'] or train['end_exclusive'] > test['start']
            or plan.get('source') != 'local' or train['policy'] != test['policy']
            or plan['training_start'] != train['start'] or plan['training_end_exclusive'] != train['end_exclusive']
            or plan['model_sha256'] != test['hashes'].get('model')
            or plan['training_sha256'] != hashlib.sha256(raw).hexdigest()):
        raise ValueError('Períodos, dados ou proveniência divergentes')
    ranking = rank(train)
    choice = ranking[0]['rule'] if ranking else 'guard'
    if plan['rule'] != choice or plan['ranking'] != ranking:
        raise ValueError('Plano diferente da classificação prévia')
    arms = ['motor', 'guard'] + ([choice] if ranking else [])
    results = matrix(test, arms)
    _, days = calendar(test)
    if astra_path is not None:
        # Comparator only: never feed its test-window results back into selection.
        from .review import MODEL
        from .research import SURVEY
        other = json.loads(Path(astra_path).read_bytes())
        external = other.get('plan') or {}
        label = external.get('rule')
        if (other.get('mode') != 'astra' or external.get('source') != MODEL or label not in (*SURVEY, 'NO_CHANGE')
                or any(other[k] != test[k] for k in ('symbol', 'start', 'end_exclusive', 'hashes', 'policy'))
                or date.fromisoformat(external['training_end_exclusive']) > date.fromisoformat(test['start'])):
            raise ValueError('Comparador Astra incompatível')
        pairs = {(r['costs'], r['arm']): r for r in other['runs']}
        if len(other['runs']) != 6 or len(pairs) != 6:
            raise ValueError('Comparador incompleto')
        draws = blocks(days)
        for cost in COSTS:
            for control in ('motor', 'guard'):
                original = next(r for r in test['runs'] if r['arm'] == control and r['costs'] == cost)
                if pairs[cost, control]['trades'] != original['trades']:
                    raise ValueError('Controles Astra divergentes')
            candidate = pairs[cost, label]
            amounts = series(other, candidate)
            baseline = series(other, pairs[cost, 'guard'])
            s = candidate['summary']
            name = 'ASTRA_' + label
            results[cost, name] = dict(cost=cost, arm=name, trades=s['trades'], net=s['net'],
                drawdown=s['drawdown'], wins=s['wins'], regimes={}, risk=bootstrap(amounts, baseline, draws, s['trades']))
    flags = []
    if not ranking:
        flags.append('NO_CANDIDATE')
    if days < 20 or any(results[c, choice]['trades'] < 30 for c in COSTS):
        flags.append('SMALL_SAMPLE')
    for cost in COSTS:
        row = results[cost, choice]
        if row['net'] <= 0:
            flags.append('NONPOSITIVE_' + cost.upper())
        if row['net'] <= max(results[cost, a]['net'] for a in ('guard','motor')):
            flags.append('NO_EDGE_' + cost.upper())
        if not row['risk'] or row['risk']['delta05'] <= 0:
            flags.append('UNCERTAIN_' + cost.upper())
    return dict(symbol=test['symbol'], start=test['start'], end=test['end_exclusive'],
                training_start=train['start'], training_end=train['end_exclusive'], days=days,
                choice=choice, flags=flags, ranking=ranking, rows=list(results.values()))
