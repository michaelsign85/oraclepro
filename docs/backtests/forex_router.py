"""Offline strategy tournament. Only the proposal generator changes across new arms."""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import sys

import numpy as np
import pandas as pd

from forex_timeframes import MONTHS,configure,engine,fx
from forex_entry_test import PERIODS
from forex_net import feature_frame

TRAIN=('aug','sep','oct')
TEST=('nov','dec')
SINGLE=('breakout','reversal','pullback')
ROUTERS=('rules','router')


def candidates(bars,minutes):
    """Features become available only at the closing boundary."""
    c=bars.close
    high=bars.high.rolling(20).max().shift()
    low=bars.low.rolling(20).min().shift()
    mid=c.rolling(20).mean()
    sd=c.rolling(20).std(ddof=0)
    z=(c-mid)/sd.replace(0,np.nan)
    fast=c.ewm(span=12,adjust=False).mean()
    slow=c.ewm(span=36,adjust=False).mean()
    up=(fast>slow)&(slow>slow.shift(4))
    down=(fast<slow)&(slow<slow.shift(4))
    eff=c.diff(12).abs()/c.diff().abs().rolling(12).sum().replace(0,np.nan)
    raw=pd.DataFrame(index=c.index)
    raw['efficiency']=eff.fillna(0)
    raw['z']=z.fillna(0)
    raw['breakout']=np.select([(c>high)&(c.shift()<=high.shift()),
                               (c<low)&(c.shift()>=low.shift())],[1,-1],0)
    raw['reversal']=np.select([(z.shift()<=-2)&(z>-2)&(c>c.shift()),
                               (z.shift()>=2)&(z<2)&(c<c.shift())],[1,-1],0)
    raw['pullback']=np.select([up&(bars.low<=fast)&(c>fast)&(c>bars.open),
                               down&(bars.high>=fast)&(c<fast)&(c<bars.open)],[1,-1],0)
    raw['slope']=fast-slow
    raw.index=raw.index+60*minutes
    f=feature_frame(bars,minutes).join(raw)
    f['slope']/=f.atr
    f['regime']=np.select([(f.efficiency>=.3)&(f.slope.abs()>=.6),
                           (f.efficiency<=.2)&(f.slope.abs()<.6)],['trend','range'],'transition')
    return f


def proposals(frame,arm):
    if arm in SINGLE:
        return {t:(arm,int(s)) for t,s in frame[arm].items() if s}
    if arm!='rules':
        raise ValueError(arm)
    out={}
    for row in frame.itertuples():
        if row.regime=='range':
            if row.reversal:
                out[row.Index]=('reversal',row.reversal)
        elif row.regime=='trend':
            for name in ('breakout','pullback'):
                sign=getattr(row,name)
                if sign*row.slope>0:
                    out[row.Index]=(name,sign)
                    break
    return out


def frame_for(market,pair):
    minutes=PERIODS[pair]
    return candidates(fx.read_bars(market['bars'][f'M{minutes}']),minutes)


def job(pair,arm,cost,channel):
    try:
        market=fx.inputs()[1][pair]
        if arm=='mixed':
            return engine.simulate_path(pair,'combined',cost,channel,PERIODS[pair],
                                        output_label='combined-mixed')
        frame=frame_for(market,pair)
        if arm=='router':
            from forex_router_fit import route
            signals=route(pair,frame,cost,market)
        else:
            signals=proposals(frame,arm)
        return engine.simulate_path(pair,'combined',cost,channel,PERIODS[pair],
                                    proposals=signals,output_label='combined-regime-'+arm)
    finally:
        if channel:
            channel.send(None)
            channel.close()


def batch(month,arms,costs):
    if month not in TRAIN+TEST or not set(arms)<=set((*SINGLE,*ROUTERS,'mixed')):
        raise ValueError('Unknown simulation')
    if month in TRAIN and not set(arms)<=set(SINGLE):
        raise ValueError('Train only on single-strategy replays')
    with ProcessPoolExecutor(max_workers=3,initializer=configure,initargs=(month,)) as pool:
        for cost in costs:
            for arm in arms:
                conns={}
                futures=[]
                for pair in PERIODS:
                    worker=None
                    if pair!='USDJPY':
                        conns[pair],worker=mp.Pipe()
                    futures.append(pool.submit(job,pair,arm,cost,worker))
                engine.coordinate(conns)
                print(month,cost,arm,[f.result()[1:] for f in futures],flush=True)
                for conn in conns.values():
                    conn.close()


if __name__=='__main__':
    for month in sys.argv[1:]:
        if month in TRAIN:
            batch(month,SINGLE,['quotes'])
        elif month in TEST:
            arms=[*SINGLE,'rules']
            if month=='dec':
                arms.insert(0,'mixed')
            batch(month,arms,['quotes','stress'])
        elif month=='router':
            for target in TEST:
                batch(target,['router'],['quotes','stress'])
        else:
            raise ValueError(month)
