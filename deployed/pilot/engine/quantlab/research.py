"""Pre-register one bounded experiment before opening the evaluation bundle."""
from datetime import date
import hashlib
import json
import math

from .review import MODEL, POLICY, AstraResponseError, ask_astra, ask_deepseek, encode, guard

OPTIONS = ('LOW_FRICTION', 'CONFIRM_TREND', 'NO_CHANGE')
TASK = ('Act as the research lead. Select exactly one hypothesis for a subsequent unseen window. '
        'You see aggregate historical USD statistics only. LOW_FRICTION rejects spread above 10% '
        'of stop distance. CONFIRM_TREND requires positive directional momentum on 3 and 12 M5 bars. '
        'NO_CHANGE retains the guard alone. Do not infer a guaranteed edge or change risk. '
        'Prefer NO_CHANGE if evidence is weak. Give a short falsifiable reason in Portuguese.')


SURVEY = ('LOW_FRICTION', 'CONFIRM_TREND', 'PULLBACK', 'REVERSAL', 'NO_CHASE', 'COST_TREND')
SURVEY_TASK = (TASK + ' Additional rules (directional momentum relative to the proposed side): '
               'PULLBACK requires positive 12-bar and non-positive 3-bar momentum. '
               'REVERSAL requires negative 12-bar and positive 3-bar momentum. '
               'NO_CHASE excludes absolute 3-bar momentum over twice the RMS one-bar move. '
               'COST_TREND combines LOW_FRICTION and CONFIRM_TREND. '
               'Each arm was replayed separately. Select one experiment, not a trading recommendation. '
               'Account for multiple testing, sample size, net per trade, drawdown and stressed costs. '
               'Zero trades are not evidence. Compare with guard (NO_CHANGE); distinguish smaller losses from profits. '
               'Keep the Portuguese reason to one line under 220 characters; name a testable criterion.')


def training_summary(data, symbol, start):
    if data.get('exit_study') or data.get('regime_study'):
        raise ValueError('Estudos de saídas e regimes não são referências para este seletor de entradas')
    if data.get('command') != 'replay' or data['symbol'] != symbol or data.get('policy') != POLICY:
        raise ValueError('Referência deve ser um replay do mesmo ativo e política')
    first, last = date.fromisoformat(data['start']), date.fromisoformat(data['end_exclusive'])
    if not first < last <= start:
        raise ValueError('A janela de pesquisa precisa terminar antes da avaliação, sem sobreposição')
    survey = data.get('survey') is True
    if survey and (data.get('mode') != 'local' or data.get('plan') or data.get('calls') != 0):
        raise ValueError('A pesquisa de filtros deve ser local, sem seleção prévia')
    stats = {}
    for run in data['runs']:
        if run['incomplete'] or run['costs'] not in ('base', 'stress'):
            raise ValueError('Referência incompleta')
        if survey:
            if run['arm'] not in ('motor', 'guard', *SURVEY):
                raise ValueError('Filtro desconhecido na pesquisa')
        elif run['arm'] not in ('motor', 'guard', 'local', 'astra'):
            continue
        key = run['costs'] + ':' + run['arm']
        if key in stats:
            raise ValueError('Cenário duplicado')
        values = {k: run['summary'][k] for k in ('trades', 'net', 'drawdown', 'wins')}
        if not all(type(v) in (int, float) and math.isfinite(v) for v in values.values()):
            raise ValueError('Métrica inválida')
        if survey:
            if (type(values['trades']) is not int or type(values['wins']) is not int
                    or not 0 <= values['wins'] <= values['trades'] or values['drawdown'] < 0):
                raise ValueError('Contagens ou queda inválidas')
            values['net_per_trade'] = round(values['net'] / values['trades'], 3) if values['trades'] else None
        stats[key] = values
    if survey and len(stats) != 2 * (len(SURVEY) + 2):
        raise ValueError('Pesquisa precisa de todos os filtros e controles em ambos os cenários')
    if not {'base:motor', 'base:guard'} <= stats.keys():
        raise ValueError('Faltam controles do cenário base')
    return {'symbol': symbol, 'stats': stats}


def prepare(path, symbol, start, reviewer):
    raw = path.read_bytes()
    data = json.loads(raw)
    context = training_summary(data, symbol, start)
    digest = hashlib.sha256(raw).hexdigest()
    task, choices = TASK, OPTIONS
    if data.get('survey') is True:
        task = SURVEY_TASK
        choices = tuple(rule for rule in SURVEY
                        if all(context['stats'][cost + ':' + rule]['trades'] > 0 for cost in ('base', 'stress')))
        choices += ('NO_CHANGE',)
    model = reviewer.model
    uid = hashlib.sha256(encode([task, choices, model or MODEL, POLICY, reviewer.mode, context, digest]).encode()).hexdigest()
    db = reviewer.db
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS plans (id TEXT PRIMARY KEY, plan TEXT)')
        saved = db.execute('SELECT plan FROM plans WHERE id=?', (uid,)).fetchone()
        if saved:
            if not saved[0]:
                raise ValueError('Plano reservado sem resposta. Revise a tentativa antes de criar outro experimento.')
            plan = json.loads(saved[0])
            if plan['rule'] not in choices:
                raise ValueError('Regra desconhecida')
            return plan
        if model and not reviewer.limit:
            raise ValueError('Sem plano em cache. Para escolher uma hipótese informe --max-calls 1')
        db.execute('INSERT INTO plans VALUES (?, NULL)', (uid,))
    if model:
        reviewer.calls += 1
        ask = ask_deepseek if reviewer.mode == 'deepseek' else ask_astra
        try:
            rule, reason, reviewer.tokens_in, reviewer.tokens_out = ask(context, reviewer.key, task, choices)
        except Exception as error:
            diagnostic = str(error) if isinstance(error, AstraResponseError) else type(error).__name__
            raise ValueError(f'Plano cancelado sem fallback: {diagnostic}.') from None
    else:
        base = context['stats']['base:guard']
        if base['trades'] < 30:
            rule, reason = 'NO_CHANGE', 'Amostra de controle menor que 30 entradas.'
        elif base['net'] < 0:
            rule, reason = 'LOW_FRICTION', 'Testar se reduzir o peso do spread reduz a perda do controle.'
        else:
            rule, reason = 'CONFIRM_TREND', 'Testar se confirmação nas duas janelas reduz a queda máxima.'
        if rule not in choices:
            rule, reason = 'NO_CHANGE', 'Filtro sem operações em um dos cenários de custo.'
    if rule not in choices:
        raise ValueError('Hipótese não habilitada para esta janela')
    plan = dict(rule=rule, reason=reason, source=model or 'local',
                training_sha256=digest, training_start=data['start'], training_end_exclusive=data['end_exclusive'])
    with db:
        db.execute('UPDATE plans SET plan=? WHERE id=?', (encode(plan), uid))
    return plan


def apply(plan, p):
    veto = guard(p)
    rule = plan['rule']
    if rule not in (*SURVEY, 'NO_CHANGE'):
        raise ValueError('Unknown experiment')
    if veto:
        return dict(vote='VETO', reason=veto, source='guard')
    short, long = p.momentum_3, p.momentum_12
    if rule in ('LOW_FRICTION', 'COST_TREND') and p.spread_r > .10:
        return dict(vote='VETO', reason='Spread acima de 10% do stop', source=rule)
    if rule in ('CONFIRM_TREND', 'COST_TREND') and min(short, long) <= 0:
        return dict(vote='VETO', reason='Falta confirmação nas duas janelas', source=rule)
    if rule == 'PULLBACK' and not (long > 0 and short <= 0):
        return dict(vote='VETO', reason='Sem recuo dentro da tendência', source=rule)
    if rule == 'REVERSAL' and not (long < 0 and short > 0):
        return dict(vote='VETO', reason='Sem reversão curta contra o movimento anterior', source=rule)
    if rule == 'NO_CHASE' and abs(short) > 2 * p.volatility:
        return dict(vote='VETO', reason='Impulso curto acima de duas vezes a volatilidade', source=rule)
    return dict(vote='FOLLOW', reason='Passou pela regra registrada', source=rule)
