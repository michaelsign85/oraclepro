"""Gen 5.18. Annual books with quarterly out-of-sample updates, extreme costs and influence."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import gen5 as sim
from gen51 import VALID, TEST, END
from gen55 import load
from gen56 import replay
from gen58 import EPS, money, utc
from gen59 import PLAN, audit
from gen512 import factors, build_context
from gen514 import cost, write_csv
from gen515 import context
from gen515_audit import verify_exit
from gen516 import Counter
from gen516_audit import prior_run
from gen517 import CASES
from gen518_fit import FIRST, CUTS, REF, date

ARMS=('B','E','F','SELL')
COSTS=('base','stress','extreme')
PERIODS={'2024':(FIRST,VALID),'2025':(VALID,TEST),'2026':(TEST,END)}


def market(frame,spec,c):
    assert c in COSTS
    base=sim.Market.make(frame,spec,900,c!='base')
    if c!='extreme':
        return base
    quotes=base.quotes.copy()
    quotes[:,4]=np.maximum(quotes[:,4],75.)
    return replace(base,quotes=quotes,slip=6.,fee=18.,
                   spec=dict(spec,swap_long=spec['swap_long']*2,swap_short=spec['swap_short']*2))


def influential(book):
    winners=sorted((t for t in book if t['net']>EPS),key=lambda t:(-t['net'],t['at']))
    top=winners[:10]
    profit=sum(t['net'] for t in top)
    total=sum(t['net'] for t in book)
    gross=sum(t['net'] for t in winners)
    return top,dict(top10=money(profit),minus10=money(total-profit),top_buy=sum(t['side']==1 for t in top),
                    share_win=round(100*profit/gross,2) if gross else None,
                    share_net=round(100*profit/total,2) if total>0 else None)


def manager(a,ctx):
    return Counter('RECOVER' if a=='SELL' else CASES[a][0],ctx)


def confirm(book,tape,arm,start,end,ctx,metrics):
    ordered=sorted(book,key=lambda t:(t['close_at'],t['at']))
    for t in book:
        assert ctx[0][t['at']]==t['side']
        run=prior_run([r for r in ordered if r['close_at']<t['at']],
                      'NEUTRAL' if arm=='B' else 'RECOVER',t['side'])
        assert (t['risk_cap']<=.01000001)==(run>=3)
        verify_exit(t,tape,'BE50',end,early=True)
    return audit(book,arm,ctx,tape,metrics,start,end,policy_factory=manager,buy_stops=True)


def windows(book,start,end):
    parts=[]
    for lo,hi in zip(CUTS,CUTS[1:]):
        if not start<=lo<end:
            continue
        batch=[t for t in book if lo<=t['close_at']<hi]
        parts.append(dict(start=date(lo),end=date(hi),n=len(batch),buy=sum(t['side']==1 for t in batch),
                       cost=money(sum(cost(t) for t in batch)),net=money(sum(t['net'] for t in batch)),
                       buy_net=money(sum(t['net'] for t in batch if t['side']==1))))
    assert sum(m['n'] for m in parts)==len(book)
    return parts


def run_period(rows,tapes,signed,scale,start,end):
    permitted,_=build_context('XGB',rows,signed,scale)
    assert not rows.at_s.duplicated().any()
    contexts={a:context('VOL' if a=='F' else 'BE50',
                {t:v for t,v in permitted.items() if a!='SELL' or v==-1},scale) for a in ARMS}
    results,ledgers={},{}
    for c,tape in tapes.items():
        for arm in ARMS:
            ctx=contexts[arm]
            def run(skip):
                events=rows.loc[~rows.at_s.isin(skip)]
                return replay(events,tape,end,PLAN,policy=manager(arm,ctx),buy_exit='BE50_EARLY')
            metrics,book=run(set())
            hist=confirm(book,tape,arm,start,end,ctx,metrics)
            top,info=influential(book)
            skipped={t['at'] for t in top}
            revised,remaining=run(skipped)
            assert not skipped.intersection(r['at'] for r in remaining)
            confirm(remaining,tape,arm,start,end,ctx,revised)
            gaps=set()
            clean,path=metrics,book
            while clean['gaps']:
                bad={t['at'] for t in path if t['gap']}
                assert bad and not (bad & gaps)
                gaps.update(bad)
                clean,path=run(gaps)
            key=arm+'/'+c
            metrics.update(info)
            metrics.update(removed_n=len(skipped),replay_net=revised['net'],replay_cost=revised['cost'],
                           replay_dd=revised['dd_pct'],replay_n=revised['n'],
                           clean_net=clean['net'],clean_dd=clean['dd_pct'],
                           eligible_buy=sum(v==1 for v in ctx[0].values()),positive=hist['positive'],
                           months=hist['months'],windows=windows(book,start,end),
                           top=[dict(at=t['at'],side=t['side'],net=money(t['net'])) for t in top])
            results[key],ledgers[key]=metrics,book
    return results,ledgers


def alignment(h,frames):
    proof={}
    for y,frame in frames.items():
        left,right=h.open.dropna(),frame.open.dropna()
        common=left.index.intersection(right.index)
        assert len(common)>7500 and np.allclose(left.loc[common],right.loc[common],rtol=0,atol=.001)
        proof[y]=len(common)
    for a,b in [('2024','2025'),('2025','2026')]:
        left,right=frames[a].dropna(),frames[b].dropna()
        common=left.index.intersection(right.index)
        assert len(common)>=90
        pd.testing.assert_frame_equal(left.loc[common],right.loc[common])
        proof[a+'-'+b]=len(common)
    return proof


def main(archive,old15,extra,folder,out):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    meta=json.loads((folder/'audit.json').read_bytes())
    ref=json.loads(REF.read_bytes())
    for file in (archive,old15):
        assert sha256(file.read_bytes()).hexdigest()==meta['inputs'][file.name]==ref['inputs'][file.name]
    raw=(folder/'events.json').read_bytes()
    assert sha256(raw).hexdigest()==meta['events_sha']
    rows=pd.DataFrame(json.loads(raw))
    assert rows.at_s.is_monotonic_increasing
    assert (rows.loc[rows.side==1,'ev']>=.75).all()
    data=load(archive)
    h=sim.read_frame(data['H1'],3600)
    frames={y:sim.read_frame(bars,900) for y,bars in [('2024',load(extra)),('2025',load(old15)),('2026',data['M15'])]}
    proof=alignment(h,frames)
    signed,scales=factors(h)
    report=dict(version='5.18',inputs={**meta['inputs'],extra.name:sha256(extra.read_bytes()).hexdigest()},
                fit=meta,alignment=proof,arms=ARMS,costs=COSTS,history={},ledger_sha={})
    out.mkdir(parents=True,exist_ok=False)
    summary,byfold=[],[]
    combined={}
    for y,(start,end) in PERIODS.items():
        subset=rows[(rows.at_s>=start)&(rows.at_s<end)]
        assert frames[y].index[0]<utc(start) and frames[y].index[-1]>=utc(end-900)
        tapes={c:market(frames[y],data['specs'],c) for c in COSTS}
        metrics,ledgers=run_period(subset,tapes,signed,scales,start,end)
        report['history'][y]=metrics
        report['ledger_sha'][y]=sim.save(out/(y+'-trades.json'),ledgers)
        for key,m in metrics.items():
            arm,c=key.split('/')
            combined.setdefault(key,[]).extend(ledgers[key])
            summary.append(dict(year=y,arm=arm,scenario=c,**{k:v for k,v in m.items() if not isinstance(v,list)}))
            byfold.extend(dict(arm=arm,scenario=c,**q) for q in m['windows'])
        print(y,'reconciled',sum(len(b) for b in ledgers.values()),flush=True)
    report['combined']={key:influential(book)[1] for key,book in combined.items()}
    sim.save(out/'study.json',report)
    write_csv(out/'annual.csv',summary)
    write_csv(out/'quarter.csv',byfold)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
