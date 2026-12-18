"""Recheck the nightly EURUSD candidate with different spread/slippage assumptions. Offline only."""
import sys,json,gzip,csv
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'oraclepro'))
from shadow import alpha_hunter as ah
src=json.load(gzip.open(ROOT/'oracle-backtest-data'/'eurusd-10'/'alpha.gz'))
out=ROOT/'quantlab-results'/'eurusd-10'
out.mkdir(exist_ok=True)
a=src['asset']
b=src['bars']
def ts(t):return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%d %H:%M')
print('UTC',ts(a['first']),ts(a['split']),ts(a['cut']),len(a['trials']),len(a['rows']))
assert len(b)==18000 and b[ah.lab.SPLIT][0]==a['split']
print([r for r in a['rows'] if r['status']!='fail'])
x=('M15','Tendência',-1,8,2.)
name=ah.tag(x)
ref=next(r for r in a['rows'] if r['model']==name)
assert ref['new_n']==0
def summary(rows):
    peak=dd=bal=cost=0
    for r in rows:
        bal+=r['net'];peak=max(peak,bal);dd=max(dd,peak-bal);cost+=r['extra']
    return dict(n=len(rows),wins=sum(r['net']>0 for r in rows),cost=round(cost,2),net=round(bal,2),
                dd=round(dd,2),ex1=round(bal-max(r['net'] for r in rows),2))
results=[]
past={}
for month in ('agosto','setembro'):
    raw=json.load(gzip.open(ROOT/'oracle-backtest-data'/('forex-validacao-'+month)/'deriv.json.gz'))
    for item in raw['markets']['EURUSD']['bars']['M5']['rows']:
        if item[0]>=a['first']:continue
        row=item[:5]+[item[6]]
        assert past.setdefault(item[0],row)==row
early=sorted(past.values())
assert early[-1][0]+300==b[0][0]
print('Earlier',len(early),ts(early[0][0]),ts(early[-1][0]))
for phase,subset in [('Anterior',early),('Seleção',b[:ah.lab.SPLIT]),('Reserva',b[ah.lab.SPLIT:])]:
    for tag,floor,slip in [('Original',1,3),('Spread mínimo 0,8 sem derrapagem',8,0),('Spread mínimo 0,8 com derrapagem',8,3),('Spread mínimo 1,2 com derrapagem',12,3)]:
        bars=[r[:5]+[max(floor,r[5])] for r in subset]
        with patch.dict(ah.lab.SPECS,{'EURUSD':(.00001,100000,slip)}):
            rows=ah.replay('EURUSD',bars,[x])[name]
        s=summary(rows)
        if tag=='Original':
            if phase=='Reserva':
                for k in ('n','net','dd','cost'):assert s[k]==ref[k],(s,ref)
            elif phase=='Seleção':assert s['net']==ref['train']
        results.append(dict(phase=phase,case=tag,slip_points=slip,**s))
        print(phase,tag,s)
        if tag=='Original':
            print('monthly',[(k,summary([z for z in rows if ts(z['start'])[:7]==k])) for k in sorted(set(ts(r['start'])[:7] for r in rows))])
with (out/'alpha.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(results[0]))
    w.writeheader();w.writerows(results)
