"""EURUSD 2.5R. Historical quotes only, no terminal access or order submission."""
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path

import numpy as np

from eur_filters import WORK,MONTH_LIST,COSTS,MONTHS,fx,PAIR,engine,frame_for,strength
from eur_retest import load_events,evaluate,cap_hour,CAPITAL,UNITS,LOT

OUT=WORK.parent/'eurusd-risco-fixo-20261215'
BUDGET=10.
FILTERS=('none','adx25','rising','both')
CHECKS=('adx24','adx26')
SIZES=('lot','fixed','exact')
SIDES={'all':0,'buy':1,'sell':-1}


def passes(arm,adx,prior):
    if not np.isfinite([adx,prior]).all():
        raise ValueError('Missing ADX')
    return {'none':True,'adx24':adx>=24,'adx25':adx>=25,'adx26':adx>=26,'rising':adx>prior,
            'both':adx>=25 and adx>prior}[arm]


def size(r,spec,policy):
    # Entry already includes the live side of the spread and any entry slippage.
    # Budget for the market stop fill and the entire round-trip fee.
    per_lot=r['risk']/LOT+(6+2*spec['point']*spec['trade_contract_size'] if r['commission'] else 0)
    if policy=='lot':
        volume=LOT
    elif policy=='exact':
        volume=BUDGET/per_lot
    elif policy=='fixed':
        step=spec['volume_step']
        volume=round(math.floor(min(BUDGET/per_lot,spec['volume_max'])/step+1e-9)*step,8)
        if volume<spec['volume_min']:
            raise ValueError('Lot minimum above budget')
    else:
        raise ValueError(policy)
    planned=volume*per_lot
    if policy!='lot':
        assert planned<=BUDGET+1e-7
    return volume,planned


def fraction(volume,spec,policy):
    if policy=='exact':
        return .5
    step=spec['volume_step']
    first=math.floor(volume/step/2+1e-9)*step
    if min(first,volume-first)<spec['volume_min']-1e-10:
        raise ValueError('Cannot split this order')
    return first/volume


def one_r(r,tape):
    i,j,side=r['i'],r['j'],r['side']
    limit=r['entry']+side*abs(r['entry']-r['sl'])
    marks=tape.bid if side==1 else tape.ask
    hits=np.flatnonzero(side*(marks[i:j+1]-limit)>=-1e-10)
    return (i+int(hits[0]),limit) if len(hits) else (None,limit)


def make_trade(r,ms,tape,spec,policy,partial):
    volume,planned=size(r,spec,policy)
    scale=volume/LOT
    i,j,side=r['i'],r['j'],r['side']
    q,limit=one_r(r,tape) if partial else (None,None)
    first=fraction(volume,spec,policy) if q is not None else 0.
    # Each leg carries only its own volume's costs and swaps. Limit fills at
    # the requested price, including a tick that crosses both targets.
    legs=[]
    splits=[(j,r['exit'],1-first,r['reason'])]
    if first:
        splits.insert(0,(q,limit,first,'1R'))
    for stop,price,portion,label in splits:
        ratio=scale*portion
        commission=ratio*r['commission']
        swaps=[(int(ms.searchsorted(t*1000)),value*ratio)
               for t,value in r['swaps'] if t*1000<=ms[stop]]
        swap=sum(v for _,v in swaps)
        spread=(tape.ask[i]-tape.bid[i]+tape.ask[stop]-tape.bid[stop])*UNITS*ratio/2
        slip=(.00002*UNITS*ratio if r['commission'] else 0)*(1 if label in ('1R','TP') else 2)
        net=side*(price-r['entry'])*UNITS*ratio-commission+swap
        legs.append(dict(j=stop,ratio=ratio,price=price,net=net,commission=commission,
                         spread=spread,slip=slip,swaps=swaps,swap=swap,cost=spread+slip+commission-swap))
    net=sum(l['net'] for l in legs)
    assert abs(sum(l['ratio'] for l in legs)-scale)<1e-8
    if not first:
        assert abs(net-r['net']*scale)<1e-6
    return dict(at=r['at'],i=i,j=j,side=side,entry=r['entry'],volume=volume,
                planned=planned,legs=legs,net=net,cost=sum(l['cost'] for l in legs),
                first=first,delta=net-r['net']*scale,reason=r['reason'],
                adx=r['adx'],prior=r['prior'],exit_ms=int(ms[j]),entry_ms=int(ms[i]))


def select(trades,ms,tape):
    # Only completed positions determine the loss streak. Book any partial
    # proceeds separately for the account's daily limit.
    accepted=[]
    for r in trades:
        i,at=r['i'],r['at']
        midnight=(at-14400)//86400*86400+14400
        closed=sorted([p for p in accepted if p['j']<i],key=lambda p:p['j'])
        active=[p for p in accepted if p['j']>=i]
        realized=[l for p in accepted for l in p['legs'] if l['j']<i]
        balance=CAPITAL+sum(l['net'] for l in realized)
        opening=CAPITAL+sum(l['net'] for l in realized if ms[l['j']]<midnight*1000)
        cooldown=900
        if closed and closed[-1]['net']<-1e-7:
            cooldown=3600 if len(closed)>=3 and all(p['net']<-1e-7 for p in closed[-3:]) else 1800
        if (accepted and at-accepted[-1]['at']<cooldown) or len(active)>=2:
            continue
        if balance<=.95*opening or r['planned']>.015*balance:
            continue
        if any(p['side']!=r['side'] or p['side']*((tape.bid[i] if p['side']==1 else tape.ask[i])-p['entry'])<0
               for p in active):
            continue
        accepted.append(r)
    return accepted


def mark(trade,tape):
    i,j,side=trade['i'],trade['j'],trade['side']
    prices=tape.bid if side==1 else tape.ask
    path=np.zeros(j-i+1)
    for leg in trade['legs']:
        n=leg['j']-i
        path[:n]+=side*(prices[i:i+n]-trade['entry'])*UNITS*leg['ratio']-leg['commission']
        for start,value in leg['swaps']:
            path[start-i:n]+=value
        path[n:]+=leg['net']
    assert abs(path[-1]-trade['net'])<1e-7
    return path


def curve_stats(trades,tape):
    # Adjacent or overlapping lifetimes share an equity segment. Flat gaps
    # have no effect on peaks, troughs or drawdowns.
    balance=peak=low=dd=0.
    idx=0
    while idx<len(trades):
        a=idx
        start=trades[a]['i']
        end=trades[a]['j']
        while idx<len(trades) and trades[idx]['i']<=end:
            end=max(end,trades[idx]['j'])
            idx+=1
        curve=np.full(end-start+1,balance)
        for p in trades[a:idx]:
            curve[p['i']-start:p['j']-start+1]+=mark(p,tape)
            curve[p['j']-start+1:]+=p['net']
        dd=max(dd,float(np.max(np.maximum.accumulate(np.r_[peak,curve])[1:]-curve)))
        peak=max(peak,float(curve.max()))
        low=min(low,float(curve.min()))
        balance=float(curve[-1])
    assert abs(balance-sum(t['net'] for t in trades))<1e-6
    return dict(peak=peak,bottom=low,dd=dd,exact=balance)


def ledger(t):
    entry={k:v for k,v in t.items() if k not in ('legs','i','j')}
    entry['exits']=[dict(price=l['price'],volume=LOT*l['ratio'],net=l['net']) for l in t['legs']]
    for k in ('spread','slip','commission','swap'):
        entry[k]=sum(l[k] for l in t['legs'])
    return entry


def simulate(m):
    root,_=MONTHS[m]
    engine.ROOT=root
    market=fx.read_bundle(root/'deriv.json.gz')['markets'][PAIR]
    spec=market['specs']
    assert (spec['volume_min'],spec['volume_step'],spec['trade_contract_size'])==(.01,.01,100000)
    table=strength(fx.read_bars(market['bars']['M15']))
    frame=frame_for(market,PAIR)
    with np.load(root/'EURUSD-quotes.npz') as f:
        ms=f['ms']
    OUT.mkdir(exist_ok=True)
    for cost in COSTS:
        tape=engine.Quotes(PAIR,spec['point'],cost=='stress',None)
        rows=[]
        for raw in load_events(m,cost)['rows']:
            event={k:raw[k] for k in ('at','start','wait','delay','strength','level','side','signal')}
            t,reason=evaluate(event,tape,ms,spec,cost=='stress',frame.loc[raw['signal']],reward=2.5)
            assert not reason
            t.update(adx=table.at[t['start']+900,'adx'],prior=table.at[t['start'],'adx'])
            rows.append(t)
        data={}
        for capped in (False,True):
            events=[cap_hour(t,ms,tape,cost=='stress') for t in rows] if capped else rows
            for policy in SIZES:
                if capped and policy!='fixed':
                    continue
                for partial in (False,True):
                    trades=[make_trade(t,ms,tape,spec,policy,partial) for t in events]
                    for arm in (*FILTERS,*CHECKS):
                        signals=[p for p in trades if passes(arm,p['adx'],p['prior'])]
                        combined=select(signals,ms,tape)
                        for name,side in SIDES.items():
                            chosen=select([p for p in signals if p['side']==side],ms,tape) if side else combined
                            key=f'{policy}-{arm}-{"partial" if partial else "whole"}-{name}'+('-cap' if capped else '')
                            data[key]=dict(trades=[ledger(p) for p in chosen],**curve_stats(chosen,tape))
                            if side:
                                joint=[p for p in combined if p['side']==side]
                                data[key]['joint_n']=len(joint)
                                data[key]['joint_net']=sum(p['net'] for p in joint)
                        if not capped and policy=='lot' and not partial and arm in ('none','adx25'):
                            ref='base' if arm=='none' else 'adx'
                            old=json.loads((WORK/f'{m}-{cost}-{ref}-2.5.json').read_text())
                            assert [(p['at'],p['side']) for p in combined]==[(p['at'],p['side']) for p in old]
                            assert all(abs(p['net']-q['net'])<1e-7 for p,q in zip(combined,old))
        (OUT/f'{m}-{cost}.json').write_text(json.dumps(data,allow_nan=False))
        print(m,cost,len(rows),'checked',flush=True)


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(simulate,MONTH_LIST))
