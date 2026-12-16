"""BTC shadow selector v1. Only input is the read-only QuantLab panel projection."""
import json
import math
from pathlib import Path
import time

SOURCE = Path('/run/oracle-btc-input')
OUTPUT = Path('/var/lib/oracle-btc-selector/selection.json')
ARMS = ('SELL', 'F', 'E')  # Stable tie order for identical signals.
HOUR = 3600
BAR = 900


def regime(row):
    er = row['er']
    if er is None or not math.isfinite(er) or abs(er) > 1.000001:
        return 'indefinido'
    return 'alta' if er >= .20 else 'baixa' if er <= -.20 else 'lateral'


def index_study(study):
    history = study['history']
    if len(history) > 720 or study['until'] != study['start'] + 720*HOUR:
        raise ValueError('Unexpected study')
    if len(history) != max(0, min(720, 1+(study['stamp']-study['start'])//HOUR)):
        raise ValueError('Incomplete H1 projection')
    hours = {}
    for i, row in enumerate(history):
        at = row['at_s']
        if at != study['start'] + i*HOUR or row['side'] not in (-1, 0, 1):
            raise ValueError('Unexpected H1')
        hours[at] = row
    orders = {}
    for arm in ARMS:
        book = study['arms'][arm]
        for t in book['trades']:
            key = arm, t['at']
            row = hours[t['at']]
            if (key in orders or t['side'] != row['side'] or t['side'] not in (-1, 1)
                    or arm == 'SELL' and t['side'] != -1
                    or row['decision'][arm] != 'entrada virtual'
                    or not all(math.isfinite(t[k]) and t[k] > 0 for k in ('risk','qty','entry'))
                    or not math.isfinite(t['net'])):
                raise ValueError('Invalid entry')
            if 'close_at' in t and not t['at'] <= t['close_at'] <= study['stamp']-BAR:
                raise ValueError('Unconfirmed close')
            orders[key] = t
        if len(book['trades']) != sum(r['decision'][arm]=='entrada virtual' for r in history):
            raise ValueError('Book mismatch')
    return hours, orders


def score(settled, key, at):
    sample = [multiple for _, group, multiple in settled if group == key][-20:]
    mean = sum(sample)/len(sample) if sample else None
    pause = 0
    if len(settled) >= 3 and all(m < -1e-7 for _, _, m in settled[-3:]):
        pause = settled[-1][0] + 12*HOUR
    if pause > at:
        weight, why = 0, 'Pausa de 12 h após três perdas'
    elif len(sample) < 5:
        weight, why = 25, 'Menos de 5 saídas comparáveis'
    elif mean <= 0:
        weight, why = 0, 'Média líquida sem vantagem'
    elif len(sample) < 10 or mean < .15:
        weight, why = 50, 'Vantagem em observação'
    else:
        weight, why = 100, 'Média de pelo menos 0,15 R em 10 ou mais saídas'
    return dict(n=len(sample), mean=mean, weight=weight, why=why, pause=pause if pause>at else None)


def choose(row, orders, settled, busy, recorded):
    at, side = row['at_s'], row['side']
    trend = regime(row)
    key = trend, side
    out = dict(at=at, recorded=recorded, trend=trend, side=side, arm=None, weight=0)
    def skip(why):
        return dict(out, why=why)
    if row['reason']=='janela perdida' or not at <= recorded <= at+300:
        return skip('Fora da janela de cinco minutos')
    if not at <= row['seen'] <= recorded or trend == 'indefinido':
        return skip('Contexto H1 indisponível')
    if not side:
        return skip(row['reason'])
    if busy:
        return skip('Outra posição selecionada continua aberta')
    if (side==1 and trend=='baixa') or (side==-1 and trend=='alta'):
        return skip('Direção contrária ao regime H1')
    if not (0 < row['bid'] <= row['ask'] and row['model_spread'] > 0):
        return skip('Spread indisponível')
    spread = row['ask'] - row['bid']
    choices = []
    rejected = []
    for arm in ARMS:
        trade = orders.get((arm, at))
        if trade is None:
            continue
        stats = score(settled[arm], key, at)
        if not stats['weight']:
            rejected.append(arm+' · '+stats['why'])
            continue
        friction = spread*trade['qty']/trade['risk']
        if friction >= .20:
            rejected.append(arm+' · spread de pelo menos 20% do risco')
            continue
        cap = 100
        limits = []
        if trend == 'lateral':
            cap = 25
            limits.append('regime lateral')
        if friction >= .10 or spread > 2*row['model_spread']:
            cap = min(cap, 50)
            limits.append('spread alto')
        weight = min(cap, stats['weight'])
        why = ' · '.join([stats['why']] + limits)
        # An unproven arm never outranks one with positive, established evidence.
        rank = (weight, stats['mean'] if stats['n'] >= 5 else 0)
        choices.append((rank, dict(out, arm=arm, weight=weight, why=why,
                                   n=stats['n'], mean=stats['mean'])))
    if not choices:
        return skip(' / '.join(rejected) or 'Nenhuma carteira abriu posição')
    return max(choices, key=lambda c:c[0])[1]


def evaluate(study, previous, now):
    hours, orders = index_study(study)
    if previous and (previous['start'] != study['start'] or previous['version'] != 1
                     or previous['stamp'] > study['stamp']):
        raise ValueError('Study changed')
    # Skip pre-installation hours unless still within the first five minutes.
    first = previous['first'] if previous else max(study['start'], ((now+HOUR-301)//HOUR)*HOUR)
    prior = previous['log'] if previous else []
    settled = {arm:[] for arm in ARMS}
    exits = sorted((t['close_at']+BAR, at, arm, t) for (arm,at),t in orders.items() if 'close_at' in t)
    def settle(until):
        while exits and exits[0][0] <= until:
            end, at, arm, t = exits.pop(0)
            group = regime(hours[at]), t['side']
            settled[arm].append((end,group,t['net']/t['risk']))
    busy_until = 0
    log = []
    closed = 0
    net = cost = floating = 0.
    for at, row in hours.items():
        if at < first:
            continue
        settle(at)
        old = prior[len(log)] if len(log)<len(prior) else None
        item = choose(row, orders, settled, at < busy_until, old['recorded'] if old else now)
        if old and any(old.get(k)!=v for k,v in item.items()):
            raise ValueError('Prior decision changed')
        log.append(item)
        if item['arm']:
            t = orders[item['arm'],at]
            fraction = item['weight']/100
            if 'close_at' in t:
                busy_until = t['close_at']+BAR
                item.update(net=fraction*t['net'], end=busy_until)
                closed += 1
                net += item['net']
                cost += fraction*(t['spread']+t['slippage']+t['commission']-t['swap'])
            else:
                busy_until = math.inf
                floating = fraction*t['net']
        if old and 'net' in old and old != item:
            raise ValueError('Prior settlement changed')
    if len(log)<len(prior):
        raise ValueError('Incomplete decision record')
    settle(study['stamp'])
    table = []
    for trend in ('alta','lateral','baixa'):
        for side in (1,-1):
            for arm in ARMS:
                if arm=='SELL' and side==1:
                    continue
                stats = score(settled[arm], (trend,side), study['stamp'])
                if (trend,side) in (('alta',-1),('baixa',1)):
                    stats.update(weight=0,why='Contra o regime')
                if trend=='lateral':
                    stats['weight']=min(25,stats['weight'])
                table.append(dict(trend=trend, side=side, arm=arm, **stats))
    return dict(version=1, start=study['start'], stamp=study['stamp'], first=first, log=log,
                table=table, closed=closed, active=busy_until>study['stamp'], floating=floating,
                net=net, cost=cost, trend=regime(next(reversed(hours.values()))) if hours else None)


def read(path):
    return json.loads(path.read_bytes())


def publish(source=SOURCE, output=OUTPUT):
    pulse = read(source/'pulse.json')
    now = int(time.time())
    if pulse['phase'] not in ('ok','done') or not pulse['revision']:
        return
    if pulse['phase']!='done' and not (0<=now-pulse['published']<=60 and 0<=now-pulse['collector']<=1500):
        return
    previous = read(output) if output.exists() else None
    if previous and previous['revision']==pulse['revision']:
        return
    packet = read(source/'study.json')
    if pulse['revision']!=packet['revision']:
        return
    result = evaluate(packet['study'], previous, now)
    result['revision']=packet['revision']
    tmp=output.with_suffix('.tmp')
    tmp.write_text(json.dumps(result, allow_nan=False, separators=(',',':')), encoding='utf8')
    tmp.chmod(0o644)
    tmp.replace(output)


if __name__=='__main__':
    publish()
