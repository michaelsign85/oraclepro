"""Combine the two disjoint replay clocks without summing individual drawdowns."""
import json
from collections import Counter

import numpy as np
import pandas as pd

from forex_august_summary import collect,drawdown
from forex_router import SINGLE,ROUTERS,TEST,MONTHS,PERIODS,fx,frame_for
from forex_router_fit import OUT

ARMS=('current','mixed',*SINGLE,*ROUTERS)


def measure(rows,series):
    net=sum(t['net'] for t in rows)
    wins=[r['net'] for r in rows if r['net']>0]
    losses=[r['net'] for r in rows if r['net']<0]
    assert abs(net-series.iloc[-1])<1e-6
    costs=sum(t['spread_cost']+t['commission']+t['slippage']-t['swap'] for t in rows)
    strategy={}
    for name in SINGLE:
        part=[t for t in rows if t['strategy']==name]
        if part:
            strategy[name]=dict(n=len(part),net=round(sum(t['net'] for t in part),2))
    daily=series.resample('D').last().ffill()
    increments=daily.diff().fillna(daily.iloc[0])
    return dict(trades=len(rows),wins=len(wins),losses=len(losses),
                average_win=round(sum(wins)/len(wins),2) if wins else None,
                average_loss=round(sum(losses)/len(losses),2) if losses else None,
                profit_factor=round(-sum(wins)/sum(losses),3) if losses else None,
                buys=sum(t['sign']==1 for t in rows),net=round(net,2),
                average=round(net/len(rows),3) if rows else None,
                cost=round(costs,2),dd=drawdown(series),
                best_day=round(float(increments.max()),2),
                without_best_day=round(float(net-increments.max()),2),
                strategies=strategy,exits=dict(Counter(t['reason'] for t in rows)),
                multiple_signals=sum(t.get('alternatives',0)>1 for t in rows),
                curve=[0]+daily.round(2).tolist())


def month_path(month,arm,cost):
    root,window=MONTHS[month]
    prefix={'current':'current','mixed':'combined-mixed','current-full':'current-full'}.get(
        arm,'combined-'+arm if arm.startswith('full-') else 'combined-regime-'+arm)
    key=f'{prefix}-{cost}'
    expected=collect(key,root,allow_empty=True)
    all_rows=[]
    curves={}
    markets=fx.read_bundle(root/'deriv.json.gz')['markets'] if arm in ROUTERS else None
    for pair in PERIODS:
        path=root/f'{key}-{pair}'
        rows=json.loads(path.with_suffix('.json').read_text())['rows']
        a=np.load(path.with_suffix('.npy'))
        net=sum(t['net'] for t in rows)
        curves[pair]=pd.Series(a[:,1],index=a[:,0].astype('int64'))
        curves[pair].at[int(a[-1,0])+1]=net
        minutes=5 if arm in ('current','current-full') else PERIODS[pair]
        signals=frame_for(markets[pair],pair) if markets is not None else None
        for t in rows:
            assert fx.utc(window[0])<=t['entry_at']<=t['exit_at']<=fx.utc(window[1])
            assert t['volume']==.1 and t['entry_at']%(minutes*60)==0
            if arm in SINGLE:
                assert t['strategy']==arm
            if arm in ROUTERS:
                assert t['strategy'] in SINGLE
                bar=signals.loc[t['entry_at']]
                assert t['sign']==bar[t['strategy']]
                t['alternatives']=sum(int(bar[k]!=0) for k in SINGLE)
            all_rows.append(dict(t,pair=pair))
    if arm not in ('current','current-full'):
        for side in (-1,1):
            intervals=sorted((t['entry_at'],t['exit_at']) for t in all_rows
                             if t['pair']!='USDJPY' and t['sign']==side)
            assert all(b<=c for (_,b),(c,_) in zip(intervals,intervals[1:]))
    path=pd.concat(curves,axis=1).sort_index().ffill().fillna(0)
    path['total']=path.sum(axis=1)
    assert drawdown(path.total)==expected['total']['drawdown']
    assert round(float(path.total.iloc[-1]),2)==expected['total']['net']
    path.index=pd.to_datetime(path.index-2,unit='s',utc=True)
    assert path.index.is_unique
    return path,all_rows


def metrics(arm,cost):
    output={}
    full=[]
    combined=[]
    for month in TEST:
        path,rows=month_path(month,arm,cost)
        output[month]={p:measure([r for r in rows if p=='total' or r['pair']==p],path[p]) for p in path}
        if full:
            path=path+full[-1].iloc[-1]
        full.append(path)
        combined.extend(rows)
    curve=pd.concat(full)
    assert curve.index.is_monotonic_increasing and curve.index.is_unique
    output['all']={p:measure([r for r in combined if p=='total' or r['pair']==p],curve[p]) for p in curve}
    assert len(output['all']['total']['curve'])==44
    return output


def run():
    results={}
    for cost in ('quotes','stress'):
        for arm in ARMS:
            data=metrics(arm,cost)
            results[arm+'-'+cost]=data
            r=data['all']['total']
            print(arm,cost,r['trades'],r['net'],r['cost'],r['dd'],data['nov']['total']['net'],
                  data['dec']['total']['net'],r['strategies'])
    result=dict(training=json.loads((OUT/'training.json').read_text()),results=results)
    (OUT/'metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')


if __name__=='__main__':
    run()
