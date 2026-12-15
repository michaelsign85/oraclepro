"""Combine marked equity on synchronized minute clocks, preserving month-end P&L."""
from collections import Counter
from pathlib import Path
import json

import numpy as np
import pandas as pd
from forex_august_summary import collect, drawdown, PAIRS

DATA=Path(__file__).resolve().parents[3]/'oracle-backtest-data'
MONTHS={'ago':DATA/'forex-validacao-agosto','set':DATA/'forex-validacao-setembro'}
OUT=DATA/'forex-temporalidades-20261215'
COSTS=('quotes','stress')
PERIODS=(None,5,15,30)


def key(minutes,cost):
    if minutes is None:
        return f'current-{cost}'
    prefix='combined' if minutes==5 else f'combined-M{minutes}'
    return f'{prefix}-{cost}'


def month(root,minutes,cost):
    name=key(minutes,cost)
    measures=collect(name,root)
    values={}
    trades=[]
    for pair in PAIRS:
        data=json.loads((root/f'{name}-{pair}.json').read_text())
        a=np.load(root/f'{name}-{pair}.npy')
        assert all(row['entry_at']%((minutes or 5)*60)==0 for row in data['rows'])
        assert all(row['volume']==.10 for row in data['rows'])
        values[pair]=pd.Series(a[:,1],index=a[:,0].astype('int64'))
        trades.extend(dict(row,pair=pair) for row in data['rows'])
    for sign in ((1,-1) if minutes else ()):
        positions=sorted((p['entry_at'],p['exit_at']) for p in trades
                         if p['sign']==sign and p['pair']!='USDJPY')
        assert all(end<=start for (_,end),(start,_) in zip(positions,positions[1:]))
    path=pd.concat(values,axis=1).sort_index().ffill().fillna(0)
    # Include market closure at the sample boundary in the drawdown.
    path.loc[path.index[-1]+1]=[sum(r['net'] for r in trades if r['pair']==p) for p in PAIRS]
    path['total']=path.sum(axis=1)
    assert drawdown(path.total)==measures['total']['drawdown']
    return path,measures,trades


def combined(minutes,cost):
    parts=[]
    monthly={}
    all_rows=[]
    for label,root in MONTHS.items():
        path,stats,trades=month(root,minutes,cost)
        monthly[label]=stats
        all_rows.extend(trades)
        if parts:
            path=path+parts[-1].iloc[-1]
        parts.append(path)
    equity=pd.concat(parts)
    assert equity.index.is_monotonic_increasing
    results={}
    for pair in equity:
        positions=[t for t in all_rows if pair=='total' or t['pair']==pair]
        pnl=np.array([t['net'] for t in positions])
        fees=sum(t['spread_cost']+t['slippage']+t['commission']-t['swap'] for t in positions)
        assert abs(pnl.sum()-equity[pair].iloc[-1])<1e-6
        results[pair]=dict(trades=len(positions),wins=int((pnl>0).sum()),net=round(float(pnl.sum()),2),
            max_drawdown=drawdown(equity[pair]),estimated_cost=round(fees,2),
            average=round(float(pnl.mean()),3),profit_factor=round(float(pnl[pnl>0].sum()/-pnl[pnl<0].sum()),3)
            if (pnl<0).any() else None,
            median_minutes=float(np.median([(t['exit_at']-t['entry_at'])/60 for t in positions])),
            exit_reasons=dict(Counter(t['reason'] for t in positions)))
    return results,monthly,equity


def run():
    OUT.mkdir(exist_ok=True)
    metrics={}
    for cost in COSTS:
        for minutes in PERIODS:
            name=f'M{minutes}-{cost}' if minutes else f'current-{cost}'
            results,monthly,equity=combined(minutes,cost)
            metrics[name]=dict(total=results,months=monthly)
            print(name,'TRADES, NET, DRAWDOWN, COST, AUG, SEP')
            for pair,r in results.items():
                print(pair,r['trades'],r['net'],r['max_drawdown'],r['estimated_cost'],
                      monthly['ago'][pair]['net'],monthly['set'][pair]['net'])
            # The extra settlement point belongs to the preceding session.
            equity.index=pd.to_datetime(equity.index-2,unit='s',utc=True)
            daily=equity.resample('D').last().ffill()
            daily.to_csv(OUT/f'{name}.csv',float_format='%.2f')
    (OUT/'metrics.json').write_text(json.dumps(metrics,indent=2,allow_nan=False),encoding='utf8')


if __name__=='__main__':
    run()
