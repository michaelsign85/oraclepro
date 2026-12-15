"""Offline BTCUSD factorial replay. Keep signals and exits frozen at Gen 5.6."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import gen5 as sim
from gen53 import COSTS
from gen56 import Plan, main as replay_study

RISK_BP = (50, 75, 100, 150, 200)
LIMIT_PCT = (25, 50, 75, 100)
GRID = {f'R{r}E{e}P{p}': Plan(r/10000, e/100, p)
        for r in RISK_BP for e in LIMIT_PCT for p in (1, 2)}
PLANS = {'BASE': Plan(), **GRID}
PREVIOUS = Path(__file__).resolve().parent/'docs/backtests/quantlab-gen56-risco.json'
CONTROLS = {'BASE': 'BASE', **{f'R{r}E25P1': f'R{r}' for r in (50, 100, 150, 200)}}


def pick(metrics):
    """Pick by 2025 high-cost net, and independently by worst net/DD across costs."""
    def score(name):
        base, stress = (metrics[name+'/'+c] for c in ('base', 'stress'))
        plan = GRID[name]
        if min(base['dd'], stress['dd']) <= 0:
            raise ValueError('Undefined recovery factor')
        tie = (-max(base['dd'],stress['dd']),-plan.risk,-plan.limit,-plan.slots)
        return (stress['net'],min(row['net']/row['dd'] for row in (base,stress)),tie)

    ranked = {name:score(name) for name in GRID}
    return {title:max(GRID, key=lambda name:(ranked[name][col],ranked[name][2]))
            for col,title in enumerate(('profit','recovery'))}


def fingerprint(ledger):
    """Same entry, side, volume, stop and exit imply an identical executed path."""
    path = [(t['at'],t['side'],t['qty'],t['entry'],t['initial'],t['target'],t['close_at'],
             t['legs'][0]['price'],t['legs'][0]['reason'],t['net']) for t in ledger]
    return sha256(json.dumps(path,separators=(',',':')).encode()).hexdigest()


def record(report, year, out):
    previous = json.loads(PREVIOUS.read_text(encoding='utf8'))
    metrics = report[year]['metrics']
    for current, prior in CONTROLS.items():
        for c in COSTS:
            before = previous[year]['metrics'][prior+'/'+c]
            now = metrics[current+'/'+c]
            for key in ('n','wins','net','dd','dd_pct','cost','overlaps','buy_net','sell_net',
                        'swap','avg_risk','avg_exposure','limited'):
                if before[key] != now[key]:
                    raise ValueError((year,current,c,key,before[key],now[key]))
    if year == '2025':
        report['selection'] = pick(metrics)
        report['gen56_sha'] = sha256(PREVIOUS.read_bytes()).hexdigest()
        frozen = dict(selection=report['selection'], year=report[year], config_sha=report['config_sha'])
        report['selection_sha'] = sim.save(out/'selection.json', frozen)
    ledger = json.loads((out/(year+'-trades.json')).read_bytes())
    report[year]['paths'] = {key:fingerprint(book) for key,book in ledger.items()}
    print('Completed',year,report['selection'],flush=True)


if __name__ == '__main__':
    replay_study(*(Path(p) for p in sys.argv[1:]), plans=PLANS, version='5.7', after_year=record)
