"""Regenerate aggregated demo simulation measures without publishing individual trades."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]/'oracle-backtest-data'/'forex-validacao-agosto'
PAIRS=('EURUSD','GBPUSD','USDJPY')
VARIANTS=('current-quotes','closed-quotes','combined-quotes','current-stress','combined-stress')


def drawdown(curve):
    v=np.r_[0.,np.asarray(curve,float)]
    return round(float(np.max(np.maximum.accumulate(v)-v)),2)


def collect(key,root=ROOT,*,allow_empty=False):
    summary={}
    curves=[]
    for pair in PAIRS:
        stem=f'{key}-{pair}'
        doc=json.loads((root/f'{stem}.json').read_text())
        trades,stats=doc['rows'],doc['stats']
        assert len(trades)==stats['trades'] and (allow_empty or len(trades)>0)
        assert all(0<p['volume']<=.1 and p['entry_at']<=p['exit_at'] for p in trades)
        assert all(p['spread_cost']>0 for p in trades)
        if key.startswith('combined'):
            assert all(p['vote'] in ('NEUTRAL',p['direction']) for p in trades)
            assert all(p['spread'] <= .2*abs(p['entry']-p['initial_sl'])+1e-10 for p in trades)
        for p in trades:
            gross=p['sign']*(p['exit']-p['entry'])*p['volume']*1e5
            if pair=='USDJPY':
                gross/=p['exit']
            assert abs(gross+p['swap']-p['commission']-p['net'])<1e-6
            if p['reason']=='FX_MODEL_EXIT':
                assert pair=='USDJPY' and key.startswith('combined')
                assert p['shadow']['net']<0 and p['exit_at']==p['shadow']['at']
                assert 180<=p['exit_at']-p['entry_at']<600
        net=sum(p['net'] for p in trades)
        assert round(net,2)==stats['net']
        costs=sum(p['spread_cost']+p['slippage']+p['commission']-p['swap'] for p in trades)
        a=np.load(root/f'{stem}.npy')
        assert len(a)==stats['m1_bars']
        assert np.all(np.diff(a[:,0])>0)
        assert drawdown(np.r_[a[:,1],net])==stats['max_drawdown']
        curve=pd.Series(a[:,1],index=a[:,0].astype('int64'),name=pair)
        curve.at[int(a[-1,0])+1]=net
        curves.append(curve)
        summary[pair]={k:stats[k] for k in ('trades','wins','losses','win_pct','net','profit_factor',
            'max_drawdown','commission','slippage','spread_cost','swap','ticks','m1_bars','filters','exit_reasons')}
        summary[pair].update(estimated_cost=round(costs,2),average_net=round(net/len(trades),3) if trades else None,
            average_lot=round(float(np.mean([p['volume'] for p in trades])),4) if trades else None,
            buys=sum(p['sign']==1 for p in trades))
    curve=pd.concat(curves,axis=1).sort_index().ffill().fillna(0).sum(axis=1)
    day=(curve.index-14400)//86400
    start=curve.groupby(day).transform('first')
    daily_loss=float((start-curve).max())
    assert daily_loss<.05*(10000+start.min())
    summary['total']=dict(trades=sum(s['trades'] for s in summary.values()),
        net=round(float(curve.iloc[-1]),2),drawdown=drawdown(curve),max_daily_loss=round(daily_loss,2),
        estimated_cost=round(sum(s['estimated_cost'] for s in summary.values()),2))
    return summary


if __name__=='__main__':
    result={key:collect(key) for key in VARIANTS}
    (ROOT/'metrics.json').write_text(json.dumps(result,indent=2))
    for key,group in result.items():
        print(key,group['total'])
        for pair in PAIRS:
            s=group[pair]
            print(pair,s['trades'],s['net'],s['max_drawdown'],s['estimated_cost'],s['filters'])
