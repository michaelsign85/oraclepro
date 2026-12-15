"""Gen 5.17. Audit ledgers and resample matching blocks of net equity."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5
from gen55 import load
from gen56_audit import check
from gen58 import DAY, EPS, YEARS, history, money, quantiles
from gen512 import factors
from gen514 import COUNT, RUNS, cost, draw_indices, share, simulate, write_csv
from gen515_audit import verify_exit
from gen516_audit import prior_run
from gen517 import ARMS, CASES, CONTROL, COSTS, choose

SEED = 517015


def observations(book,tape,plan,metrics,start,end):
    trace=[]
    limits={t['at']:(t['risk_cap'],t['exposure_cap']) for t in book}
    check(book,tape,plan,metrics,trace=trace,budgets=limits,buy_stops=True)
    hist,daily=history(book,trace,start,end,metrics)
    assert hist['months']==metrics['months'] and hist['curve']==metrics['curve']
    obs=np.column_stack((daily[:,:4],np.zeros(len(daily))))
    opens=gen5.CAPITAL*np.r_[1.,np.cumprod(obs[:-1,0])]
    for t in book:
        i=(t['close_at']-start)//DAY
        obs[i,4]+=cost(t)/opens[i]
    actual=simulate(obs,np.arange(len(obs))[:,None])
    for x,k in zip(actual,('net','cost','dd_pct')):
        assert abs(x.item()-metrics[k]) < (.00051 if k=='dd_pct' else .00501)
    return obs


def comparison(paths,base):
    net,_,dd=paths
    other,_,risk=base
    return dict(delta=quantiles(net-other),dd_delta=quantiles(dd-risk),
                more=share(net>other+EPS),lower=share(dd<risk-EPS),
                both=share((net>other+EPS)&(dd<risk-EPS)))


def monte(series,runs=RUNS,count=COUNT):
    output=[]
    for i,(src,block) in enumerate(runs):
        years=YEARS if src=='pool' else (src,)
        sizes=[len(series[y,CONTROL+'/base']) for y in years]
        horizon=365 if src=='pool' else sizes[0]
        draws=draw_indices(sizes,horizon,block,count,SEED+i)
        group=dict(source=src,block=block,days=horizon,count=count,seed=SEED+i,metrics={})
        for c in COSTS:
            paths={}
            for a in ARMS:
                key=a+'/'+c
                data=np.vstack([series[y,key] for y in years])
                assert len(data)==sum(sizes)
                paths[a]=simulate(data,draws)
            for a,(net,fees,dd) in paths.items():
                group['metrics'][a+'/'+c]=dict(net=quantiles(net),cost=quantiles(fees),dd=quantiles(dd),
                    negative=share(net < -EPS),dd10=share(dd>=10),dd15=share(dd>=15),
                    paired={b:comparison(paths[a],paths[b]) for b in ARMS})
        output.append(group)
        print(src,block,'done',flush=True)
    return output


def export(groups):
    for group in groups:
        for key,m in group['metrics'].items():
            a,c=key.split('/')
            comp=m['paired'][CONTROL]
            q={f'{k}_{p}':v for k in ('net','cost','dd') for p,v in zip(('p05','p50','p95'),m[k])}
            yield dict(source=group['source'],days=group['days'],block=group['block'],count=group['count'],
                       seed=group['seed'],cost_case=c,arm=a,**q,negative=m['negative'],dd10=m['dd10'],
                       dd15=m['dd15'],more_vs_be=comp['more'],lower_dd_vs_be=comp['lower'],
                       both_vs_be=comp['both'],delta05=comp['delta'][0],delta50=comp['delta'][1],
                       delta95=comp['delta'][2])


def main(root,archive,old):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    d=json.loads((root/'report.json').read_bytes())
    frozen=(root/'selection.json').read_bytes()
    assert sha256(frozen).hexdigest()==d['selection_sha']
    assert json.loads(frozen)==dict(selection=d['selection'],config_sha=d['config_sha'],results=d['2025'])
    assert choose(d['2025']['metrics'])==d['selection']
    assert sha256((root/'config.json').read_bytes()).hexdigest()==d['config_sha']
    for path in (archive,old):
        assert sha256(path.read_bytes()).hexdigest()==d['inputs'][path.name]
    data=load(archive)
    _,scales=factors(gen5.read_frame(data['H1'],3600))
    series={}
    count=0
    for y,bars in [('2025',load(old)),('2026',data['M15'])]:
        raw=(root/(y+'-trades.json')).read_bytes()
        assert sha256(raw).hexdigest()==d[y]['ledger_sha']
        books=json.loads(raw)
        quotes=gen5.read_frame(bars,900)
        for c in COSTS:
            tape=gen5.Market.make(quotes,data['specs'],900,c=='stress')
            for arm in ARMS:
                book=books[arm+'/'+c]
                counter,gate,early=CASES[arm]
                ordered=sorted(book,key=lambda t:(t['close_at'],t['at']))
                for t in book:
                    closed=[q for q in ordered if q['close_at']<t['at']]
                    run=prior_run(closed,counter,t['side'])
                    k=.5 if run>=3 else 1.
                    if t['side']==1:
                        factor=scales[t['at']]
                        assert not gate or factor<1
                        k*=.75+.25*factor
                    assert abs(t['risk_cap']-.02*k)<1e-9 and abs(t['exposure_cap']-.5*k)<1e-9
                    verify_exit(t,tape,CONTROL,d[y]['end'],early=early)
                    count+=1
                key=arm+'/'+c
                series[y,key]=observations(book,tape,d['plan'],d[y]['metrics'][key],d[y]['start'],d[y]['end'])
    print(count,'positions audited',flush=True)
    d['mc']=monte(series)
    write_csv(root/'monte.csv',list(export(d['mc'])))
    gen5.save(root/'study.json',d)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
