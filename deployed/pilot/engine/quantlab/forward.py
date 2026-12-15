"""Lock a discovery choice before loading calibration, and a gate before the holdout."""
from hashlib import sha256
import json
import math

from .independent import CASH, COSTS, INITIAL, RULES
from .review import MODEL, ask_astra, encode

PROTOCOL = 'spot-hourly-v1'
YEARS = ('2022', '2023', '2024')
TASK = ('You are a research auditor, not a broker. Choose one predeclared BTCUSDT spot long-only '
        'hypothesis for subsequent testing, or CASH to abstain. You see only discovery year aggregates. '
        'BREAKOUT: close above prior 48-hour high with expanding ATR. REVERSION: z-score recovering '
        'from below -2 over 24 hours. TREND_4H: recovery above 12h mean with bullish 4h moving averages. '
        'All start at 10000 USDT with max 25% notional and 0.3% risk per position. Costs per side: '
        'base 12 bps, stress 23 bps. dd is maximum drawdown; p05 is 5th percentile of block-resampled net. '
        'Prefer CASH over weak, cost-sensitive or inconsistent evidence. Never invent statistics. '
        'Give a concise testable reason in Portuguese within 240 characters.')


def discovery(results):
    metrics = {}
    rankings = []
    for rule in RULES:
        metrics[rule] = {}
        scores = []
        healthy = True
        stress_years = 0
        for y in YEARS:
            metrics[rule][y] = {}
            for cost in COSTS:
                s = results[y][cost][rule]
                values = {k:s[k] for k in ('n','wins','net','dd','gap_trades')}
                values['p05'] = s['risk']['p05'] if s['risk'] else None
                metrics[rule][y][cost] = values
                healthy &= s['n'] >= 30 and s['gap_trades'] == 0 and s['dd'] <= 500
                if cost == 'stress':
                    stress_years += int(s['net'] > 0)
                    scores.append(s['net'] - .5*s['dd'])
        rankings.append(dict(rule=rule, score=round(sum(scores)/len(scores),2),
                             eligible=bool(healthy and stress_years >= 2 and sum(scores) > 0)))
    rankings.sort(key=lambda row: (-row['score'], row['rule']))
    return metrics, rankings


def frozen(path, identity, build):
    """Exclusive reservation prevents duplicate calls and accidental post-selection edits."""
    digest = sha256(encode(identity).encode()).hexdigest()
    if path.exists():
        saved = json.loads(path.read_text(encoding='utf-8'))
        if saved['digest'] != digest or 'value' not in saved:
            raise ValueError('Protocolo alterado ou tentativa pendente. Preserve esta pasta e investigue.')
        return saved['value']
    with path.open('x', encoding='utf-8') as out:
        json.dump({'digest':digest},out)
    result = build()
    temp = path.with_suffix('.json.part')
    temp.write_text(encode(dict(digest=digest,value=result)), encoding='utf-8')
    temp.replace(path)
    return result


def choose(results, train_hash, folder, reviewer):
    metrics, ranking = discovery(results)
    local = next((r['rule'] for r in ranking if r['eligible']), CASH)
    remote = reviewer.mode == 'astra'
    signature = [PROTOCOL, train_hash, metrics, ranking, MODEL if remote else None, TASK]
    def select():
        if not remote:
            return dict(choice=local, source='local', reason='Classificação local com critérios mínimos.')
        if reviewer.limit != 1 or not reviewer.key:
            raise ValueError('Não há plano salvo. Solicite explicitamente uma consulta ao Astra.')
        reviewer.calls += 1
        choice, reason, reviewer.tokens_in, reviewer.tokens_out = ask_astra(
            metrics, reviewer.key, TASK, (*RULES, CASH))
        if choice not in (*RULES, CASH):
            raise ValueError('Invalid choice')
        return dict(choice=choice, source=MODEL, reason=reason,
                    tokens_in=reviewer.tokens_in, tokens_out=reviewer.tokens_out)
    if remote and not reviewer.limit and not (folder/'choice.json').exists():
        raise ValueError('Sem plano Astra em cache')
    plan = frozen(folder/'choice.json', signature, select)
    if plan['choice'] not in (*RULES, CASH) or plan['source'] != (MODEL if remote else 'local'):
        raise ValueError('Plano inconsistente')
    return dict(**plan, local=local, ranking=ranking, training_sha256=train_hash)


def calibrate(plan, results, calibration_hash, folder):
    choice = plan['choice']
    reasons = []
    if choice == CASH:
        reasons.append('Abstenção na seleção')
    elif not next(row['eligible'] for row in plan['ranking'] if row['rule']==choice):
        reasons.append('Critérios de descoberta não atendidos')
    if choice != CASH:
        for cost in COSTS:
            row = results[cost][choice]
            if row['n'] < 30 or row['gap_trades'] or row['dd'] > 500:
                reasons.append(f'{cost}: amostra, cobertura ou risco insuficiente')
            if row['net'] <= 0 or not row['risk'] or row['risk']['p05'] <= 0:
                reasons.append(f'{cost}: líquido ou percentil 5 não positivo')
    decision = dict(rule=CASH if reasons else choice, reasons=reasons, calibration_sha256=calibration_hash)
    lock = frozen(folder/'gate.json', [PROTOCOL, plan, calibration_hash, results], lambda: decision)
    if lock != decision:
        raise ValueError('A decisão de calibração não confere')
    return lock


def buy_hold(bars, costs):
    """Buy once with 25% of starting cash, including fees, liquidate on final close."""
    entry = float(bars.open.iloc[0]) * (1+costs.slippage)
    last = float(bars.close.iloc[-1]) * (1-costs.slippage)
    if not all(math.isfinite(x) and x > 0 for x in (entry,last)):
        raise ValueError('Cannot price benchmark')
    units = math.floor(.25*INITIAL / (entry*(1+costs.fee)) * 1e5)/1e5
    return round(units*(last*(1-costs.fee) - entry*(1+costs.fee)),2)
