"""Alpha Hunter. Offline, deterministic signal research on Factory snapshots."""
from collections import defaultdict
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import sys
import time

if __package__:
    from . import backtest_factory as lab
    from .factory_source import merge
else:
    import backtest_factory as lab
    from factory_source import merge

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent/'factory-v1'/'state'
STATE = ROOT/'state'
FEED = ROOT.parent/'feed'/'alpha.json'
FRAMES = {'M5':1, 'M15':3, 'H1':12}
FAMILIES = ('Tendência', 'Liquidez', 'Volatilidade')
WINDOWS = (8,16)
GRID = tuple(product(FRAMES, FAMILIES, (1,-1), WINDOWS, (1.5,2.0)))


def read_snapshot(symbol, cut):
    """Require the exact bytes committed by the current Factory run."""
    journal = json.loads((SOURCE/symbol/f'{cut}.json').read_bytes())
    payload = (SOURCE/f'{symbol}.bars').read_bytes()
    if sha256(payload).hexdigest()!=journal['source'] or journal['report']['symbol']!=symbol:
        raise ValueError('source mismatch')
    bars = json.loads(payload)
    if len(bars)!=lab.SIZE or merge([bars],[],cut)!=bars:
        raise ValueError('incomplete or unordered M5 history')
    return bars, journal['source']


def aggregate(bars, frame):
    """UTC-aligned OHLC, storing the index of the next M5 open for execution."""
    width = FRAMES[frame]
    for i in range(width,len(bars)):
        t = bars[i][0]
        if t%(300*width) or t-bars[i-width][0]!=300*width:
            continue
        group = bars[i-width:i]
        yield (i,t,group[0][1],max(r[2] for r in group),min(r[3] for r in group),group[-1][4])


def detect(seq, tr, j, n):
    _,_,o,h,l,c = seq[j]
    past = seq[j-n:j]
    top, bottom = max(x[3] for x in past), min(x[4] for x in past)
    anchor = sum(x[5] for x in past)/n
    drift = anchor-sum(x[5] for x in seq[j-2*n:j-n])/n
    slow = sum(tr[j-n:j])/n
    quick = sum(tr[j-4:j])/4
    if slow<=0 or h<=l:
        return
    # Directional impulse with a rising/falling baseline and decisive close.
    if drift>.35*slow and c>anchor and c-o>.6*slow and c>=h-.25*(h-l):
        yield 'Tendência',1
    if drift<-.35*slow and c<anchor and o-c>.6*slow and c<=l+.25*(h-l):
        yield 'Tendência',-1
    # Single-sided sweep with a rejection wick. Skip two-sided sweeps.
    if bottom<c<top:
        if l<bottom and h<=top and min(o,c)-l>=.35*(h-l):
            yield 'Liquidez',1
        if h>top and l>=bottom and h-max(o,c)>=.35*(h-l):
            yield 'Liquidez',-1
    # Compression must precede the expansion bar.
    if quick<.85*slow and tr[j]>1.3*slow:
        if c>top:
            yield 'Volatilidade',1
        if c<bottom:
            yield 'Volatilidade',-1


def signals(bars, frame, earliest):
    seq = list(aggregate(bars,frame))
    tr = [max(x[3],seq[j-1][5])-min(x[4],seq[j-1][5]) if j else x[3]-x[4]
          for j,x in enumerate(seq)]
    pool = defaultdict(list)
    for j in range(16,len(seq)):
        i,t = seq[j][:2]
        if t<earliest or not 7200<=t%lab.DAY<=19*3600:
            continue
        if t-seq[j-1][1]!=FRAMES[frame]*300:
            continue
        atr = sum(tr[j-13:j+1])/14
        if atr<=0:
            continue
        for n in WINDOWS:
            if j>=2*n:
                for family,side in detect(seq,tr,j,n):
                    pool[family,side,n].append((i,atr))
    return pool


def tag(cfg):
    frame,family,side,n,rr = cfg
    return f"{frame} · {family} {n} · {'BUY' if side>0 else 'SELL'} · {rr:g}R"


def replay(symbol, bars, configs, earliest=0):
    results = {}
    for frame in FRAMES:
        subset = [c for c in configs if c[0]==frame]
        if not subset:
            continue
        pool = signals(bars,frame,earliest)
        for cfg in subset:
            _,family,side,n,rr = cfg
            rows = results[tag(cfg)] = []
            last = -1
            for i,atr in pool[family,side,n]:
                if i<=last or i+lab.HOLD>len(bars):
                    continue
                result = lab.trade(symbol,bars,i,atr,rr,side)
                if result:
                    last,row = result
                    rows.append(row)
    return results


def select(symbol, train):
    samples = replay(symbol,train,GRID)
    dsr = lab.killer.deflated({k:lab.series(v,train[0][0],train[-1][0]) for k,v in samples.items()})
    groups = defaultdict(list)
    trials = []
    for cfg in GRID:
        name = tag(cfg)
        a = lab.evaluate(symbol,name,samples[name],train[0][0],dsr.get(name))
        trial = {k:a[k] for k in ('model','n','net','dd','cost','dsr')}
        trial.update(frame=cfg[0],family=cfg[1],selected=False)
        trials.append(trial)
        if a['n']>=20:
            groups[cfg[:3]].append((cfg,trial))
    picks = []
    for choices in groups.values():
        cfg,trial = max(choices,key=lambda pair:pair[1]['net']-pair[1]['dd'])
        trial['selected'] = True
        picks.append(cfg)
    return trials,picks


def bootstrap(symbol,bars,cut,since,source):
    trials,picks = select(symbol,bars[:lab.SPLIT])
    reserved = bars[lab.SPLIT:]
    return dict(symbol=symbol,cut=cut,since=since,source=source,
                first=bars[0][0],split=reserved[0][0],last=bars[-1][0],trials=trials,
                validation=replay(symbol,reserved,picks))


def research(symbol,cut,now):
    directory = STATE/symbol
    directory.mkdir(exist_ok=True)
    journal = directory/f'{cut}.json'
    bars,digest = read_snapshot(symbol,cut)
    if journal.exists():
        cached = json.loads(journal.read_bytes())
        if cached['source']!=digest:
            raise ValueError('snapshot changed after evaluation')
        return cached['report']
    prior = sorted(directory.glob('base-*.json'))
    base = json.loads(prior[-1].read_bytes()) if prior else None
    if base and cut<base['cut']:
        raise ValueError('clock regression')
    if not base or (cut-base['cut']>=lab.CYCLE and bars[lab.SPLIT][0]>=base['cut']):
        base = bootstrap(symbol,bars,cut,now,digest)
        lab.save(directory/f'input-{cut}.bars',bars)
        lab.save(directory/f'base-{cut}.json',base)
    if bars[0][0]>base['cut']:
        raise ValueError('missing forward history')
    # Warm up on a fixed prefix, never enter before the launch timestamp.
    fresh = [b for b in bars if b[0]>=base['since']-5*lab.DAY]
    forward = replay(symbol,fresh,GRID,base['since']) if cut>base['since'] else {}
    report = lab.summarize(base,forward)
    report.update(since=base['since'],through=bars[-1][0]+300)
    by_name = {r['model']:r for r in report['trials']}
    for r in report['rows']:
        src = by_name[r['model']]
        r.update(frame=src['frame'],family=src['family'])
        if r['status']=='watch' and (r['dsr'] is None or r['dsr']<.95):
            if not any('DSR' in x for x in r['reasons']):
                r['reasons'].append('DSR inconclusivo ou abaixo de 95%')
    for name,trial in by_name.items():
        xs = forward.get(name,[])
        trial.update(fresh_n=len(xs),fresh_net=round(sum(x['net'] for x in xs),2))
    lab.save(journal,dict(source=digest,report=report,forward=forward))
    return report


def run(now):
    cut = now//lab.DAY*lab.DAY
    assets,errors = [],[]
    for s in lab.SYMBOLS:
        try:
            assets.append(research(s,cut,int(time.time())))
        except Exception as exc:
            print(s,type(exc).__name__,str(exc)[:90],file=sys.stderr)
            errors.append(s)
    report = dict(version=1,cut=cut,at=int(time.time()),assets=assets,errors=errors)
    lab.save(FEED,report,True)
    print([(a['symbol'],len(a['trials']),len(a['rows'])) for a in assets],errors)
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    os.umask(0o077)
    run(int(time.time()))
