"""Offline M15/M1 EURUSD retest. One entry filter at a time, three independent targets."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import numpy as np
import pandas as pd

from eur_retest import (PAIR,MONTHS,MONTH_LIST,COSTS,OUT,fx,frame_for,engine,load_events,
                        evaluate,accounted,summary,cap_hour)

FILTERS=('base','adx','atr','h1')
RATIOS=(1.5,2.,2.5)
CHECKS=('adx24','adx26')
REPORT=Path(__file__).with_name('eurusd-filtros-2026.json')
WORK=OUT.parent/'eurusd-filtros-20261215'
MAIN=('sep','oct','nov','dec')


def wilder(x,n):
    # Seed the recursion with an arithmetic mean.
    start=x.first_valid_index()
    if start is None:
        return x.copy()
    i=x.index.get_loc(start)+n-1
    seed=x.copy()
    seed.iloc[:i]=np.nan
    if i<len(x):
        seed.iloc[i]=x.iloc[i-n+1:i+1].mean()
    return seed.ewm(alpha=1/n,adjust=False).mean()


def strength(m15):
    c=m15.close.shift()
    tr=pd.concat([m15.high-m15.low,(m15.high-c).abs(),(m15.low-c).abs()],axis=1).max(axis=1)
    up=m15.high.diff()
    down=-m15.low.diff()
    plus=wilder(up.where((up>down)&(up>0),0.),14)
    minus=wilder(down.where((down>up)&(down>0),0.),14)
    # Same smoothed TR denominator cancels in DX.
    dx=(100*(plus-minus).abs()/(plus+minus)).mask((plus+minus)==0,0.)
    atr=tr.rolling(14).mean()
    table=pd.DataFrame(dict(atr=atr,median=atr.shift(1).rolling(1920).median(),adx=wilder(dx,14)))
    table.index=table.index+900
    return table


def h1_sign(bars,t):
    # Mirror the engine's EMA window and gap on completed hourly bars.
    end=bars.index.searchsorted(t-3600,side='right')
    prices=bars.close.iloc[max(0,end-100):end]
    if len(prices)<60 or t-prices.index[-1]>=7200:
        raise ValueError('Missing closed H1')
    fast=prices.ewm(span=20,adjust=False).mean()
    slow=prices.ewm(span=50,adjust=False).mean()
    gap=fast.iloc[-1]-slow.iloc[-1]
    slope=fast.iloc[-1]-fast.iloc[-3]
    if abs(gap)/prices.iloc[-1]>.00015 and slope*gap>0:
        return int(np.sign(gap))
    return 0


def context(r,table,h1):
    t=r['at']
    bar=table.loc[r['start']+900]
    assert r['start']+900<=t<r['start']+1800 and np.isfinite(bar).all()
    sign=h1_sign(h1,t)
    return dict(adx=float(bar.adx),atr=float(bar.atr*1e4),median=float(bar['median']*1e4),
                h1=sign,aligned=sign==r['side'])


def allow(f,r):
    if f=='base':
        return True
    if f in ('adx',*CHECKS):
        return r['adx']>=dict(adx=25,adx24=24,adx26=26)[f]
    if f=='atr':
        return r['atr']>r['median']
    if f=='h1':
        return r['aligned']
    raise ValueError(f)


def window_summary(trades,path,ends,rr):
    stats=summary(trades,path,path[ends],reward=rr)
    stats.update(peak=float(max(0,path.max())),bottom=float(min(0,path.min())),
                 exact=sum(t['net'] for t in trades),
                 up=sum(t['net'] for t in trades if t['net']>0),
                 down=sum(t['net'] for t in trades if t['net']<0),
                 costs=sum(t['commission']+t['slippage']+t['spread_cost']-t['swap'] for t in trades))
    return stats


def replay(m):
    root,_=MONTHS[m]
    engine.ROOT=root
    market=fx.read_bundle(root/'deriv.json.gz')['markets'][PAIR]
    spec=market['specs']
    table=strength(fx.read_bars(market['bars']['M15']))
    h1=fx.read_bars(market['bars']['H1'])
    frame=frame_for(market,PAIR)
    with np.load(root/'EURUSD-quotes.npz') as f:
        ms=f['ms']
    ends=np.r_[np.flatnonzero(np.diff(ms//60000)),len(ms)-1]
    all_stats={}
    WORK.mkdir(exist_ok=True)
    for cost in COSTS:
        doc=load_events(m,cost)
        stress=cost=='stress'
        tape=engine.Quotes(PAIR,spec['point'],stress,None)
        out={}
        for rr in RATIOS:
            possible=[]
            for r in doc['rows']:
                # Take only pre-execution fields. Recompute the exit from the full tape.
                event={k:r[k] for k in ('at','start','wait','delay','strength','level','side','signal')}
                t,reason=evaluate(event,tape,ms,spec,stress,frame.loc[r['signal']],reward=rr)
                assert not reason and (t['entry'],t['sl'],t['i'])==(r['entry'],r['sl'],r['i'])
                if rr==2:
                    assert (t['j'],t['net'],t['tp'])==(r['j'],r['net'],r['tp'])
                t.update(context(t,table,h1))
                possible.append(t)
            for arm in (*FILTERS,*CHECKS):
                eligible=[t for t in possible if allow(arm,t)]
                rows,path=accounted(eligible,ms,tape)
                label=f'{arm}-{rr:g}'
                stats=window_summary(rows,path,ends,rr)
                stats['eligible']=len(eligible)
                if arm=='base' and rr==2 and m!='aug':
                    reference=json.loads((OUT/f'fills-{m}-{cost}-technical.json').read_text())
                    assert [(t['at'],t['net']) for t in rows]==[(t['at'],t['net']) for t in reference]
                out[label]=stats
                # Separate 60-minute sensitivity test for the scalping objective.
                short=[cap_hour(t,ms,tape,stress) for t in eligible]
                capped,curve=accounted(short,ms,tape)
                out[label+'-cap']=window_summary(capped,curve,ends,rr)
                ledger=[{k:v for k,v in t.items() if k!='x'} for t in rows]
                (WORK/f'{m}-{cost}-{label}.json').write_text(json.dumps(ledger,allow_nan=False))
        all_stats[cost]=out
        print(m,cost,[out[f'{f}-2']['net'] for f in FILTERS],flush=True)
    (WORK/f'{m}.json').write_text(json.dumps(all_stats,allow_nan=False))


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(replay,MONTH_LIST))
