"""Boom / Crash drift scalps on historical Deriv MT5 quotes. No trading API."""
from pathlib import Path
import argparse
import base64, zlib, csv, json
from datetime import datetime, timezone
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT.parent/'oracle-backtest-data/boom-crash-gen1'
SOURCE=DATA/'ticks.txt'
# symbol, drift side, live spread snapshot, minimum SL distance, quote point, annual swap %
SPECS=[('Boom 1000',-1,1.7285,2.616,.0001,-32.5),
       ('Crash 1000',1,.677,.762,.0001,-16.2),
       ('Boom 500',-1,.539,1.173,.001,-20.5),
       ('Crash 500',1,.327,.927,.001,-41.5)]
FIRST=int(datetime(2026,10,24,4,tzinfo=timezone.utc).timestamp())
# Fixed before replaying the earlier eight weekends. All seven profitable
# variants under the demo spread, without a second optimization.
VALIDATION={
    'Crash 1000': [('cap_post',3),('cap_quiet',3)],
    'Boom 500': [('cap_drift',3)],
    'Crash 500': [('cap_drift',1),('cap_drift',2),('cap_drift',3),('cap_quiet',2)],
}

def unpack(s):
    return np.frombuffer(zlib.decompress(base64.b64decode(s)),dtype='<i4')

def read_days(wanted=None,source=SOURCE):
    with source.open() as f:
        for line in f:
            marker,k,s,n,dt,db,sp=line.split()
            assert marker=='BC'
            if wanted is not None and int(k)!=wanted:
                continue
            t=unpack(dt).cumsum()+int(s)*1000
            bid=unpack(db).cumsum()/10000
            spread=unpack(sp)/10000
            assert len(t)==len(bid)==len(spread)==int(n)
            assert (bid>0).all() and (np.diff(t)>=0).all() and (spread>=0).all()
            yield int(k),int(s),t,bid,spread

MODES=['drift','trend','post','quiet','aligned']
COSTS=['history','demo','stress']
DAY=86400000

def setup(t,mid,side,start):
    # Decisions at the minute boundary. The signal ends strictly before it.
    grid=(start*1000)+np.arange(30,1440)*60000
    prev=t.searchsorted(grid)-1
    entry=t.searchsorted(grid+1000)
    valid=(prev>0)&(entry<len(t))
    prev,entry,grid=prev[valid],entry[valid],grid[valid]
    signed=mid*side
    changes=np.diff(signed,prepend=signed[0])
    jumps=np.flatnonzero(changes<-.02)
    last=np.searchsorted(jumps,prev,side='right')
    age=np.full(len(prev),np.inf)
    hit=last>0
    age[hit]=(grid[hit]-t[jumps[last[hit]-1]])/1000
    times=start*1000+np.arange(1,1441)*60000
    closed=pd.Series(signed[np.maximum(0,t.searchsorted(times)-1)])
    fast=closed.ewm(span=8,adjust=False).mean()
    slow=closed.ewm(span=21,adjust=False).mean()
    trend=((fast>slow)&(fast>fast.shift(3))).to_numpy()
    ix=((grid-start*1000)//60000-1).astype(int)
    m5=closed.iloc[4::5].reset_index(drop=True)
    aligned=(m5.ewm(span=3,adjust=False).mean()>m5.ewm(span=6,adjust=False).mean()).to_numpy()
    good=(grid-t[prev]<=5000)&(t[entry]-grid<=5000)
    gaps=np.r_[0,np.flatnonzero(np.diff(t)>10000)+1]
    good &= grid-t[gaps[np.searchsorted(gaps,prev,side='right')-1]]>=30*60000
    drift=closed.diff().to_numpy()[ix]>0
    masks={'drift':drift,'trend':drift&trend[ix],
           'post':drift&(age>=60)&(age<180),
           'quiet':drift&(age>=300)&np.isfinite(age),
           'aligned':drift&trend[ix]&aligned[(ix+1)//5-1]}
    return {mode:entry[good&mask] for mode,mask in masks.items()},changes

def run(t,mid,sp,side,signals,changes,goal,point,spacing,swap,stress,limited=False):
    # USD P&L at one lot. Contract size 1. Target and loss cutoff are virtual.
    slip=(8 if stress else 2)*point
    p=side*mid
    enter=p+sp/2+slip
    leave=p-sp/2-slip
    max_age={1:300,2:420,3:600}[goal]*1000
    cut=2.
    trades=[]
    until=0
    losses=0
    daily_losses=0
    pnl=0.
    for i in signals:
        if pnl<=-300 or (limited and (len(trades)>=10 or daily_losses>=2)):
            break
        if t[i]<until or sp[i]+2*slip>=cut:
            continue
        end=t.searchsorted(t[i]+max_age)
        if end+1>=len(t):
            break
        # Stop is at least the venue minimum away from the closing quote.
        hard=max(cut,sp[i]+slip+spacing+point)
        rollover=(t[i]//DAY)*DAY+22*3600000
        if rollover<=t[i]:
            rollover+=DAY
        idx=slice(i+1,end+1)
        path=leave[idx]-enter[i]
        jump=changes[idx]<-.02
        hit=np.flatnonzero((path>=goal)|(path<=-cut)|jump|(path+slip<=-hard))
        reason='time'
        k=i+1+hit[0] if len(hit) else end
        if path[k-i-1]+slip<=-hard:
            reason='stop'
            j=k   # executable price after a jump, never the theoretical stop
        else:
            if jump[k-i-1]:reason='jump'
            elif path[k-i-1]>=goal:reason='target'
            elif path[k-i-1]<=-cut:reason='cut'
            j=k+1  # virtual exit fills at the following tick
        fee=mid[i]*(-swap)/36000 if t[j]>=rollover else 0.
        costs=(sp[i]+sp[j])/2+2*slip+fee
        net=leave[j]-enter[i]-fee
        assert abs(net-(p[j]-p[i]-costs))<1e-7
        pnl+=net
        daily_losses+=int(net<0)
        losses=losses+1 if net<0 else 0 if net>0 else losses
        until=t[j]+(3600000 if limited or losses>=3 else 600000 if net<0 else 180000)
        trades.append((t[i],t[j],net,costs,reason,bool((changes[i+1:j+1]<-.02).any()),
                       hard,bool((np.diff(t[i:j+1])>10000).any()),fee))
    return trades

def summary(rows,first=FIRST):
    arr=np.array([r[2] for r in rows])
    pos=arr[arr>0]
    neg=arr[arr<0]
    curve=np.r_[0,arr.cumsum()]
    dd=(np.maximum.accumulate(curve)-curve).max()
    weeks=[sum(r[2] for r in rows if (r[0]//1000-first)//604800==i) for i in range(8)]
    gross=arr.sum()+sum(r[3] for r in rows)
    mean=pos.mean() if len(pos) else 0
    worst=neg.min() if len(neg) else 0
    metrics=dict(n=len(arr),per_day=len(arr)/16,wins=len(pos),win_pct=100*len(pos)/max(1,len(arr)),
                 mean_win=mean,mean_loss=neg.mean() if len(neg) else 0,worst=worst,erased=-worst/mean if mean else None,
                 gross=gross,costs=sum(r[3] for r in rows),net=arr.sum(),dd=dd,
                 first4=sum(weeks[:4]),last4=sum(weeks[4:]),green=sum(v>0 for v in weeks),
                 hit_jump=sum(r[5] for r in rows),over_stop=sum(r[2]<-r[6]-.02 for r in rows),
                 gaps=sum(r[7] for r in rows),swap=sum(r[8] for r in rows),
                 targets=sum(r[4]=='target' for r in rows),seconds=np.mean([(r[1]-r[0])/1000 for r in rows]) if rows else 0)
    return {k:round(float(v),2) if v is not None else '' for k,v in metrics.items()}

def main(validation=False):
    table=[]
    first=FIRST-8*604800 if validation else FIRST
    source=DATA/'validation.txt' if validation else SOURCE
    suffix='-validacao' if validation else ''
    for k,(name,side,snap,spacing,point,swap) in enumerate(SPECS):
        books={(prefix+m,c,g):[] for m in MODES for c in COSTS for g in [1,2,3]
               for prefix in ('','cap_')
               if not validation or (prefix+m,g) in VALIDATION.get(name,())}
        ticks=0
        days=[]
        for _,start,t,bid,sp in read_days(k,source):
            assert t[0]>=start*1000 and t[-1]<(start+86400)*1000
            days.append(start)
            ticks+=len(t)
            if not books:
                continue
            mid=bid+sp/2
            signals,changes=setup(t,mid,side,start)
            for cost,spread in [('history',sp),('demo',np.full(len(t),snap)),('stress',np.full(len(t),snap*1.5))]:
                for mode,ids in signals.items():
                    for g in (1,2,3):
                        for prefix in ('','cap_'):
                            if (prefix+mode,cost,g) not in books:
                                continue
                            rows=run(t,mid,spread,side,ids,changes,g,point,spacing,swap,
                                     stress=cost=='stress',limited=bool(prefix))
                            books[prefix+mode,cost,g].extend(rows)
        assert days==[first+wk*604800+d*86400 for wk in range(8) for d in (0,1)]
        print(name,ticks,flush=True)
        for (m,c,g),rows in books.items():
            assert all(a[1]<b[0] for a,b in zip(rows,rows[1:]))
            table.append(dict(symbol=name,mode=m,scenario=c,target=g,**summary(rows,first)))
        (DATA/(name.replace(' ','')+suffix+'.json')).write_text(json.dumps(
            {'-'.join(map(str,key)):v for key,v in books.items()},default=lambda z:z.item()))
    with Path(__file__).with_name(f'2026-12-19-boom-crash-gen1{suffix}.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validation',action='store_true')
    main(parser.parse_args().validation)
