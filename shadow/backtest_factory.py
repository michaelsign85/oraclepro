"""Nightly research only. No connection to the order path or model deployment."""
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import sys
import time

if __package__:
    from . import strategy_killer as killer
    from .factory_source import SYMBOLS, SIZE, SPECS, fetch
else:
    import strategy_killer as killer
    from factory_source import SYMBOLS, SIZE, SPECS, fetch

ROOT = Path(__file__).resolve().parent
STATE = ROOT/'state'
FEED = ROOT.parent/'feed'/'factory.json'
DAY = 86400
CYCLE = 30*DAY
FAMILIES = ('Rompimento', 'Retomada', 'Reversão')
GRID = tuple(product(FAMILIES, (12,24), (1.5,2.0), (1,-1)))
SPLIT = SIZE*7//10
HOLD = 12


def encode(obj):
    return json.dumps(obj, allow_nan=False, separators=(',',':'), sort_keys=True).encode()


def save(path, obj, public=False):
    tmp = path.with_name(path.name+'.tmp')
    tmp.write_bytes(encode(obj))
    tmp.chmod(0o644 if public else 0o600)
    tmp.replace(path)


def features(bars, n):
    """Entries at i only see bars strictly before i."""
    signals = defaultdict(list)
    for i in range(2*n+1, len(bars)):
        t = bars[i][0]
        if not 2*3600 <= t%DAY <= 19*3600 or t-bars[i-2*n-1][0] != (2*n+1)*300:
            continue
        prior = bars[i-n-1:i-1]
        px, prev = bars[i-1][4], bars[i-2][4]
        avg = sum(x[4] for x in prior)/n
        slow = sum(x[4] for x in bars[i-2*n-1:i-1])/(2*n)
        atr = sum(max(bars[j][2],bars[j-1][4])-min(bars[j][3],bars[j-1][4])
                  for j in range(i-14,i))/14
        if atr<=0:
            continue
        high, low = max(r[2] for r in prior), min(r[3] for r in prior)
        for side in (1,-1):
            if (px>high if side==1 else px<low):
                signals['Rompimento',side].append((i,atr))
            if side*(avg-slow)>0 and side*(prev-avg)<=0<side*(px-avg):
                signals['Retomada',side].append((i,atr))
            if side*(prev-avg)<-1.5*atr<=side*(px-avg):
                signals['Reversão',side].append((i,atr))
    return signals


def trade(symbol, bars, i, atr, rr, side):
    point, contract, slip = SPECS[symbol]
    # Entry spread proxy is known before the bar opens. Exit spread is historical.
    entry_spread = max(1,bars[i-1][5])*point
    slip *= point
    entry = bars[i][1] + (entry_spread if side==1 else 0) + side*slip
    distance = 1.5*atr
    stop, target = entry-side*distance, entry+side*distance*rr
    for j in range(i,min(i+HOLD,len(bars))):
        t,o,h,l,c,points = bars[j]
        gap = t!=bars[j-1][0]+300
        adj = max(1,points)*point if side<0 else 0
        opening = o+adj
        bad = (l if side==1 else h)+adj
        good = (h if side==1 else l)+adj
        if side*(opening-stop)<=0:
            price = opening
        elif side*(opening-target)>=0:
            price = target
        elif gap:
            price = opening
        elif side*(bad-stop)<=0:  # adverse first on an ambiguous candle
            price = stop
        elif side*(good-target)>=0:
            price = target
        elif j==i+HOLD-1:
            price = c+adj
        else:
            continue
        scale = contract*.01/(price if symbol=='USDJPY' else 1)
        net = (side*(price-entry)-slip)*scale
        cost = ((entry_spread if side>0 else adj)+2*slip)*scale
        return j, dict(start=bars[i][0],end=t+300,net=round(net,2),extra=round(cost,5),fees=0)
    return None


def simulate(symbol, bars, configs):
    pools = {n:features(bars,n) for n in {c[1] for c in configs}}
    results = {}
    for family,n,rr,side in configs:
        name = f"{family} {n} · {rr:g}R · {'BUY' if side==1 else 'SELL'}"
        rows = results[name] = []
        last = -1
        for i,atr in pools[n][family,side]:
            if i<=last:
                continue
            result = trade(symbol,bars,i,atr,rr,side)
            if result:
                last,row = result
                rows.append(row)
    return results


def series(rows, start, end):
    daily = [0.]*(end//DAY-start//DAY+1)
    for r in rows:
        daily[(r['end']-1)//DAY-start//DAY] += r['net']
    return daily


def evaluate(symbol, name, rows, since, dsr):
    stats = killer.assess((symbol,name), rows, since, dsr, 0)
    stats['cost'] = round(sum(x['extra'] for x in rows),2)
    return stats


def select(symbol, train):
    samples = simulate(symbol,train,GRID)
    scores = killer.deflated({k:series(v,train[0][0],train[-1][0]) for k,v in samples.items()})
    trials = [evaluate(symbol,k,v,train[0][0],scores.get(k)) for k,v in samples.items()]
    chosen = []
    for family,side in product(FAMILIES,(1,-1)):
        eligible = [(c,a) for c,a in zip(GRID,trials) if c[0]==family and c[3]==side and a['n']>=20]
        if eligible:
            cfg, winner = max(eligible,key=lambda item:item[1]['net']-item[1]['dd'])
            chosen.append(cfg)
            winner['selected'] = True
    return chosen,trials


def bootstrap(symbol, bars, cut):
    if len(bars)!=SIZE:
        raise ValueError('incomplete sample')
    chosen,trials = select(symbol,bars[:SPLIT])
    # Parameters are locked before the unused 30% is opened.
    validation = simulate(symbol,bars[SPLIT:],chosen)
    return dict(symbol=symbol,cut=cut,first=bars[0][0],split=bars[SPLIT][0],
                last=bars[-1][0],source=sha256(encode(bars)).hexdigest(),
                trials=trials,validation=validation)


def summarize(base, forward):
    symbol = base['symbol']
    finalists = []
    for trial in base['trials']:
        if not trial.get('selected'):
            continue
        name = trial['model']
        reserved = base['validation'][name]
        rows = reserved+forward.get(name,[])
        a = evaluate(symbol,name,rows,base['cut'],trial['dsr'])
        a.update(train=trial['net'],reserved=round(sum(r['net'] for r in reserved),2),held=len(reserved))
        # Extra gates cannot upgrade a Killer verdict. Forward profit cannot hide
        # a failure in the frozen M5 test, or vice versa.
        if trial['net']<=0 or (len(reserved)>=20 and a['reserved']<=0):
            a['status'] = 'fail'
            a['reasons'].append('Seleção ou reserva sem lucro')
        elif len(reserved)<20 or a['reserved']<.5*trial['net']*3/7:
            if a['status']=='pass':
                a['status'] = 'watch'
            a['reasons'].append('Reserva pequena ou retorno por vela abaixo da metade')
        finalists.append(a)
    return dict(symbol=symbol,first=base['first'],split=base['split'],cut=base['cut'],
                last=base['last'],rows=finalists,trials=base['trials'])


def research(symbol, cut, now, source=fetch):
    # The daily journal is immutable. Repeating a completed date is idempotent.
    directory = STATE/symbol
    directory.mkdir(exist_ok=True)
    log = directory/f'{cut}.json'
    if log.exists():
        return json.loads(log.read_bytes())['report']
    cache = STATE/(symbol+'.bars')
    old = json.loads(cache.read_bytes()) if cache.exists() else []
    bars = source(symbol,cut,old)
    save(cache,bars)
    cycles = sorted(directory.glob('base-*.json'))
    base = json.loads(cycles[-1].read_bytes()) if cycles else None
    if not base or (cut-base['cut']>=CYCLE and bars[SPLIT][0]>=base['cut']):
        base = bootstrap(symbol,bars,cut)
        base['since'] = now
        save(directory/f'input-{cut}.bars',bars)
        save(directory/f'base-{cut}.json',base)
    if bars[0][0]>base['cut']:
        raise ValueError('incomplete forward window')
    # A rolling replay from the fixed launch date, never cumulative addition
    # of overlapping periods. A full 02-20 UTC session fits inside one day.
    fresh = [b for b in bars if b[0]>=base['since']]
    forward = simulate(symbol,fresh,GRID)
    result = summarize(base,forward)
    result.update(since=base['since'],through=bars[-1][0]+300)
    for trial in result['trials']:
        xs = forward[trial['model']]
        trial.update(fresh_n=len(xs),fresh_net=round(sum(x['net'] for x in xs),2))
    save(log,dict(report=result,forward=forward,source=sha256(encode(bars)).hexdigest()))
    return result


def run(now):
    cut = now//DAY*DAY
    results,errors = [],[]
    for symbol in SYMBOLS:
        try:
            results.append(research(symbol,cut,int(time.time())))
        except Exception as exc:
            print(symbol,type(exc).__name__,str(exc)[:80],file=sys.stderr)
            errors.append(symbol)
    # Do not silently replace failed assets with old results.
    stamp = int(time.time())
    report = dict(at=stamp,cut=cut,errors=errors,assets=results,version=1)
    save(FEED,report,True)
    print(stamp,[(r['symbol'],len(r['trials']),len(r['rows'])) for r in results],errors)
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    os.umask(0o077)
    run(int(time.time()))
