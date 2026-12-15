"""Reconcile EURUSD exits, costs, M1 drawdown, and excursions against the tape."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from eur_breakouts import PAIR,MONTHS,MONTH_LIST,ARMS,PREFIX,simulation,fx
from forex_router_results import measure,drawdown

OUT=Path(__file__).with_name('eurusd-2026.json')


def checked(month,arm,cost):
    root,window=MONTHS[month]
    key=PREFIX+arm+'-'+cost+'-'+PAIR
    doc=json.loads((root/(key+'.json')).read_text())
    rows=doc['rows']
    stats=doc['stats']
    a=np.load(root/(key+'.npy'))
    assert len(rows)==stats['trades'] and len(a)==stats['m1_bars']
    assert (np.diff(a[:,0])>0).all()
    for p in rows:
        assert fx.utc(window[0])<=p['entry_at']<=p['exit_at']<=fx.utc(window[1])
        assert p['volume']==.1 and p['strategy']=='breakout' and p['entry_at']%900==0
        assert 0<p['spread']<=.2*abs(p['entry']-p['initial_sl'])+1e-10
        assert p['mfe']>=0>=p['mae'] and p['risk_usd']>0
        gross=p['sign']*(p['exit']-p['entry'])*p['volume']*1e5
        assert abs(gross+p['swap']-p['commission']-p['net'])<1e-6
        if p['reason']=='EUR_AI_EXIT':
            assert p['shadow']['at']==p['exit_at'] and p['net']<0
    net=sum(p['net'] for p in rows)
    assert round(net,2)==stats['net'] and drawdown(np.r_[a[:,1],net])==stats['max_drawdown']
    path=pd.Series(np.r_[a[:,1],net],index=pd.to_datetime(np.r_[a[:,0],a[-1,0]+1]-2,unit='s',utc=True))
    return rows,path


def summarize(rows,path):
    a=measure(rows,path)
    return {k:a[k] for k in ('trades','wins','losses','buys','cost','net','dd','average_win',
                              'average_loss','without_best_day','profit_factor','exits')}


def report(arm,cost):
    periods={}
    merged=[]
    curves=[]
    for month in MONTH_LIST:
        rows,path=checked(month,arm,cost)
        periods[month]=summarize(rows,path)
        if month!='oct':
            merged.extend(rows)
            curves.append(path+(curves[-1].iloc[-1] if curves else 0))
    full=pd.concat(curves)
    assert full.index.is_unique and full.index.is_monotonic_increasing
    periods['all']=summarize(merged,full)
    return periods


def diagnostics():
    def trades(arm):
        return {(t['entry_at'],t['sign']):t for m in ('nov','dec') for t in simulation(m,arm,'quotes')}
    ref=trades('original')
    assert len(ref)==33 and round(sum(t['net'] for t in ref.values()),2)==-5.4
    out={}
    for name,positive in [('wins',True),('losses',False)]:
        rows=[p for p in ref.values() if (p['net']>0)==positive]
        out[name]=dict(n=len(rows),mean_mfe=round(np.mean([p['mfe'] for p in rows]),2),
                       mean_mae=round(np.mean([p['mae'] for p in rows]),2),
                       positive_tick=sum(p['mfe']>1e-8 for p in rows),
                       reached_quarter=sum(p['mfe']>=.25*p['risk_usd']-1e-8 for p in rows),
                       reached_half=sum(p['mfe']>=.5*p['risk_usd']-1e-8 for p in rows),
                       adverse_half=sum(p['mae']<=-.5*p['risk_usd']+1e-8 for p in rows))
    for arm in (*ARMS,'timeout'):
        alt=trades(arm)
        common=ref.keys() & alt.keys()
        out[arm]=dict(shared=len(common),added=len(alt)-len(common),
            removed_wins=sum(p['net']>0 for k,p in ref.items() if k not in alt),
            removed_losses=sum(p['net']<0 for k,p in ref.items() if k not in alt),
            recovered=sum(ref[k]['net']<0<alt[k]['net'] for k in common),
            lost=sum(ref[k]['net']>0>alt[k]['net'] for k in common))
    return out


if __name__=='__main__':
    data={'diagnostics':diagnostics()}
    print(data['diagnostics'])
    for cost in ('quotes','stress'):
        data[cost]={}
        for arm in ('original' if cost=='quotes' else 'stress_gate',*ARMS,'timeout'):
            d=report(arm,cost)
            if arm in ('strong','base','timeout','london','ny','overlap','stress_gate','strong_technical'):
                d['sep']=summarize(*checked('sep',arm,cost))
            data[cost][arm]=d
            a=d['all']
            print(cost,arm,*(a[k] for k in ('trades','wins','cost','net','dd','without_best_day')),
                  *(d[m]['net'] for m in MONTH_LIST))
    OUT.write_text(json.dumps(data,allow_nan=False,indent=1)+'\n',encoding='utf8')
