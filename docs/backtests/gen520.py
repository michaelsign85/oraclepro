"""BTCUSD Gen 5.20. Local quote replay only. No MT5 connection or live state."""
import math
import sys
from dataclasses import dataclass, replace
from itertools import product

import numpy as np
import pandas as pd
import btc_stop_compare as ref

OUT=ref.WORK/'gen520-btc'
PREV=ref.WORK/'gen519-btc'
MAIN={'A':(None,None), **{f'BE{b}_T{t}':(b/100,t/100) for b,t in product([35,50],[75,100])}}
SINGLE={'BE35':(.35,None),'BE50':(.50,None),'T75':(None,.75),'T100':(None,1.)}


@dataclass
class Policy:
    name:str
    be:float|None
    trail:float|None
    widths:dict

    def position(self,at,side,atr,entry,qty):
        return Stop(self,side,entry,qty)


@dataclass
class Stop:
    policy:Policy
    sign:int
    entry:float
    qty:float
    be_on:bool=False
    trail_on:bool=False
    best:float=0.
    locked:float=-math.inf

    def check_stop(self,ts,opening,minimum,distance,swap,slip,fee):
        # Decisions see only the first tradable quote of this bucket, never its extremes.
        move=self.sign*(opening-self.entry)
        pol=self.policy
        self.best=max(self.best,move)
        if pol.be is not None and move+1e-8>=pol.be*distance:
            self.be_on=True
        if pol.trail is not None and move+1e-8>=pol.trail*distance:
            self.trail_on=True
        if not (self.be_on or self.trail_on):
            return None
        # Open price and closing side already reflect spread and entry slippage.
        floor=math.ceil(1000*(slip+fee+max(0.,-swap)/self.qty)-1e-7)/1000
        lock=floor if self.be_on else -math.inf
        if self.trail_on:
            width=max(minimum,pol.widths[ts//3600])
            lock=max(lock,math.floor(1000*(self.best-width)+1e-7)/1000)
        # No loosening. Preserve the minimum distance to the tradable price.
        lock=min(lock,math.floor(1000*(move-minimum)+1e-7)/1000)
        if lock<=self.locked or (self.be_on and lock<floor):
            return None
        self.locked=lock
        return self.entry+self.sign*lock

    def audit(self):
        return dict(be_hit=int(self.be_on),trail_hit=int(self.trail_on))


def widths(h):
    # The simulator's feature at time t uses true ranges through t-1.
    a=ref.gen5.sim.features(h).atr
    tr=pd.concat([h.high-h.low,(h.high-h.close.shift()).abs(),
                  (h.low-h.close.shift()).abs()],axis=1).max(axis=1)
    np.testing.assert_allclose(a,tr.shift(1).rolling(14).mean(),equal_nan=True)
    return dict(zip(a.index.as_unit('s').asi8//3600,(a.ffill()*.5).tolist()))


def controls():
    for side in (1,-1):
        p=Policy('test',.35,.75,{0:50,1:70,2:40}).position(0,side,100,1000,.1)
        def price(t,g,swap=0.):
            result=p.check_stop(t,1000+side*g,20.,200.,swap,.002,0.)
            return None if result is None else round(side*(result-1000),3)
        assert price(0,69.999) is None
        assert price(10,70)==.002
        assert price(20,110,-1)==10.002
        assert price(30,149.999,-1) is None
        assert price(40,150,-1)==100.
        assert price(3600,160,-1) is None
        assert price(7200,155,-1)==120.
        assert price(7210,130,-1) is None


def paired(book,events,modes,t,q,tape):
    signals={s:(side,atr) for s,side,atr in events}
    spec=ref.NS(**tape.spec)
    quotes=q.tolist()
    for r in book.itertuples():
        row=dict(year=r.year,at=pd.Timestamp(r.at,unit='s',tz='UTC'),side=r.side,qty=r.qty,
                 A=r.net,A_gap=r.max_gap,A_cost=r.cost,A_exit=r.reason)
        side,atr=signals[r.at]
        view=replace(tape,reserved=r.reserved,risk_rate=r.risk_rate,exposure_limit=r.limit)
        for label in list(MAIN)[1:]:
            trade=ref.trade(view,spec,t,q,quotes,r.at,side,atr,r.balance,
                            ref.TEST if r.year==2025 else ref.UNTIL,modes[label],0,r.qty)
            assert abs(trade['entry']-r.entry)<1e-7 and trade['qty']==r.qty
            row.update({label:trade['net'],label+'_gap':trade['max_gap'],
                        label+'_cost':trade['cost'],label+'_exit':trade['reason']})
        yield row


def main():
    controls()
    OUT.mkdir(exist_ok=True)
    spec,h,events,ctx=ref.inputs()
    data=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    t=data[:,0]
    assert len(t)==808276 and data[:,1].sum()==37272817
    raw=data[:,2:]/1000.
    gap=widths(h)
    assert all(gap[x]>0 for x in np.unique(t//3600))
    prev=pd.read_csv(PREV/'summary.csv')
    modes={k:Policy(k,*params,gap) for k,params in {**MAIN,**SINGLE}.items()}
    modes['A']='old'
    results,books,pairs=[],[],[]
    for case,delay in [('base',0),('stress',0),('base',10)]:
        primary=case=='base' and delay==0
        for year in [2025,2026]:
            idx=t<ref.TEST if year==2025 else t>=ref.TEST
            times=t[idx]
            q=raw[idx].copy()
            if case=='stress':
                q[:,4:]=np.maximum(q[:,4:],q[:,:4]+25.)
            tape=ref.gen5.Market.make(h,spec,3600,case=='stress')
            for label,mode in modes.items():
                if not primary and label in SINGLE:
                    continue
                s,b=ref.run(year,mode,case,times,q,events,ctx,tape,delay)
                if label=='A':
                    r=prev.query("year==@year and mode=='A' and case==@case and delay==@delay").iloc[0]
                    assert all(s[k]==r[k] for k in ('n','buy','net','cost','dd','dd_pct','wins'))
                    b['be_hit']=b['trail_hit']=np.nan
                    original=b.copy()
                else:
                    assert (b['updates']>0).eq((b.be_hit+b.trail_hit)>0).all()
                    assert ((b.side*(b.sl-b.entry)>=0)|(b['updates']==0)).all()
                    s.update(be_hits=int(b.be_hit.sum()),trail_hits=int(b.trail_hit.sum()))
                assert np.allclose(b.cost,b.spread+b.fee+b.slip-b.swap)
                s.update(mode=label,targets=int((b.reason=='target').sum()),
                         minutes=float(round((b.close-b['at']).median()/60,2)))
                b['mode']=label
                results.append(s)
                books.append(b)
                print(year,case,delay,label,s['n'],s['net'],s['cost'],s['dd_pct'],flush=True)
            if primary:
                pairs.extend(paired(original,events,modes,times,q,tape))
        if primary:
            assert len(pairs)==228
            pd.DataFrame(pairs).to_csv(OUT/'paired.csv',index=False,float_format='%.8f')
        pd.DataFrame(results).to_csv(OUT/'summary.csv',index=False)
    trades=pd.concat(books,ignore_index=True)
    for col in ('at','close'):
        trades[col]=pd.to_datetime(trades[col],unit='s',utc=True)
    trades.to_csv(OUT/'trades.csv',index=False,float_format='%.8f')
    assert len(results)==38


if __name__=='__main__':
    main()
