"""Reconcile simulated positions, decision gates and minute equity; export aggregates."""
import json
import numpy as np
import pandas as pd

from forex_august_summary import collect,drawdown
from forex_entry_fit import build_gate,slot,SLOTS,HORIZON,first_mid,market,sample
from forex_entry_test import OUT,PERIODS,ARMS,MONTHS,configure,fx


def forecast_quality(pair):
    from market_history import session_allowed
    x,spec,(start,end)=market('oct',pair)
    mid=first_mid(OUT/f'{pair}-quotes.npz')
    eligible,_=sample(x,mid,start,end)
    settings,_=fx.inputs()
    at=eligible.index[[session_allowed(t,settings) for t in eligible.index]]
    with np.load(OUT/f'forecast-{pair}.npz') as f:
        prediction=pd.Series(f['delta'],index=f['at']).loc[at].to_numpy()
    actual=mid.loc[at+HORIZON].to_numpy()-mid.loc[at].to_numpy()
    moving=np.abs(actual)>spec['point']*.01
    mae=float(np.mean(np.abs(actual-prediction)))/spec['point']
    naive=float(np.mean(np.abs(actual)))/spec['point']
    return dict(n=len(at),moving=int(moving.sum()),
                sign_pct=round(float(np.mean((actual*prediction)[moving]>0))*100,2),
                mae_points=round(mae,3),zero_mae_points=round(naive,3),
                error_change_pct=round(100*(mae/naive-1),2))


def summarize(rows):
    return dict(n=len(rows),net=round(sum(t['net'] for t in rows),2))


def evaluate(arm,cost,month='oct'):
    root,window=MONTHS[month]
    key=('current' if arm=='current' else 'combined-'+arm)+'-'+cost
    result=collect(key,root,allow_empty=True)
    paths={}
    all_rows=[]
    for pair in PERIODS:
        rows=json.loads((root/f'{key}-{pair}.json').read_text())['rows']
        minutes=5 if arm in ('m5','current') else PERIODS[pair]
        assert all(r['entry_at']%(minutes*60)==0 and r['volume']==.1 for r in rows)
        if arm in ('hours','model','both','net','prob'):
            if arm in ('net','prob'):
                from forex_net import build_net_gate
                gate=build_net_gate(pair,arm,cost)
            else:
                gate=build_gate(pair,arm,cost,month)
            assert not any(gate(t['entry_at'],t['sign'],t['spread']) for t in rows)
        if arm=='mixed' and month=='oct':
            result[pair]['windows']={s:summarize([t for t in rows if slot(t['entry_at'])==s]) for s in SLOTS}
            for subset in ('hours','model','both'):
                gate=build_gate(pair,subset,cost)
                rejected=[t for t in rows if gate(t['entry_at'],t['sign'],t['spread'])]
                result[pair][subset+'_rejected']=summarize(rejected)
        all_rows.extend(dict(t,pair=pair) for t in rows)
        a=np.load(root/f'{key}-{pair}.npy')
        path=pd.Series(a[:,1],index=a[:,0].astype('int64'))
        path.at[int(a[-1,0])+1]=sum(t['net'] for t in rows)
        paths[pair]=path
    if arm!='current':
        for sign in (1,-1):
            intervals=sorted((t['entry_at'],t['exit_at']) for t in all_rows
                             if t['pair']!='USDJPY' and t['sign']==sign)
            assert all(b<=c for (_,b),(c,_) in zip(intervals,intervals[1:]))
    path=pd.concat(paths,axis=1).sort_index().ffill().fillna(0)
    path['total']=path.sum(axis=1)
    assert drawdown(path.total)==result['total']['drawdown']
    assert round(sum(r['net'] for r in all_rows),2)==result['total']['net']
    path.index=pd.to_datetime(path.index-2,unit='s',utc=True)
    daily=path.resample('D').last().ffill()
    assert len(daily)==(fx.utc(window[1])-fx.utc(window[0])+86399)//86400
    if month=='nov':
        # Nov 1 was Sunday and outside the sample. Align the calendar chart.
        daily.loc[pd.Timestamp('2026-11-01',tz='UTC')]=0.
        daily=daily.sort_index()
    for pair in path:
        rows=[t for t in all_rows if pair=='total' or t['pair']==pair]
        r=result[pair]
        r['curve']=[0]+daily[pair].round(2).tolist()
        assert r['curve'][-1]==r['net']
        r['first']=r['curve'][15]
        r['second']=round(r['net']-r['first'],2)
        r['wins']=sum(t['net']>0 for t in rows)
        r['buys']=sum(t['sign']==1 for t in rows)
        r['average_net']=round(r['net']/len(rows),3) if rows else None
        r['estimated_cost']=round(sum(t['spread_cost']+t['commission']+t['slippage']-t['swap'] for t in rows),2)
        r['without_best']=round(sum(t['net'] for t in rows)-max((t['net'] for t in rows),default=0),2)
    return result


def main():
    configure('oct')
    results={}
    for cost in ('quotes','stress'):
        for arm in ('current',*ARMS):
            metrics=evaluate(arm,cost)
            results[arm+'-'+cost]=metrics
            print(arm,cost,metrics['total']['trades'],metrics['total']['net'],metrics['total']['drawdown'])
    output=dict(training=json.loads((OUT/'training.json').read_text()),results=results,
                forecast_quality={p:forecast_quality(p) for p in PERIODS})
    (OUT/'metrics.json').write_text(json.dumps(output,indent=2,allow_nan=False),encoding='utf8')


if __name__=='__main__':
    main()
