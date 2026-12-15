"""EURUSD M15 retest, M1 confirmation and fixed structural stop/2R.
Offline only. Zero-based tick offsets order events within the same minute.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

import numpy as np

from eur_breakouts import PAIR,MONTHS,ROOT,FOLDS,setup,engine,fx,frame_for,forecasts,proposals
from forex_router_fit import inputs

MONTH_LIST=('aug','sep','oct','nov','dec')
FOLD={'sep':'aug-for-sep','oct':'oct','nov':'nov-dec','dec':'nov-dec'}
COSTS=('quotes','stress')
ARMS=('technical','existing','retrained')
OUT=fx.DATA/'eurusd-retest-20261215'
LOT=.1
UNITS=10000
CAPITAL=10000


def retest(at,side,line,m15,m1):
    """Both input indices are bar opens. Decisions use only completed bars."""
    for wait in range(4):
        start=at+wait*900
        if start not in m15.index:
            return
        r=m15.loc[start]
        if side*(r.close-line)<=0:
            return
        if r.low<=line<=r.high:
            break
    else:
        return
    closed=start+900
    if closed-60 not in m1.index:
        return
    previous=m1.loc[closed-60]
    for k in range(5):
        minute=closed+60*k
        if minute not in m1.index:
            return
        b=m1.loc[minute]
        if side*(b.close-line)<=0:
            return
        threshold=previous.high if side==1 else previous.low
        if side*(b.close-b.open)>0 and side*(b.close-threshold)>0:
            return dict(at=int(minute+60),start=int(start),wait=wait+1,delay=k+1,
                        strength=float(side*(b.close-b.open)),level=float(line))
        previous=b


def candidates(frame,m15,m1,start,end):
    highs=m15.high.rolling(20).max().shift()
    lows=m15.low.rolling(20).min().shift()
    found={}
    count=Counter()
    for t,side in frame.breakout.items():
        if not side or not start<=t<end:
            continue
        count['breakouts']+=1
        prev=t-900
        line=highs.loc[prev] if side==1 else lows.loc[prev]
        assert side*(m15.at[prev,'close']-line)>0
        r=retest(t,int(side),line,m15,m1)
        if not r or r['at']>=end:
            continue
        count['confirmed']+=1
        # For coincident confirmations use the latest completed breakout.
        found[r['at']]=dict(r,side=int(side),signal=int(t))
    count['unique']=len(found)
    return [found[t] for t in sorted(found)],count


def levels(side,entry,extreme,point,digits,*,reward=2.):
    stop=round(extreme-side*point,digits)
    risk=side*(entry-stop)
    if risk<=0:
        raise ValueError('Invalid stop direction')
    if reward not in (1.5,2.,2.5):
        raise ValueError('Unexpected reward ratio')
    # Round half-ticks outwards. Reproduce the original 2R calculation exactly.
    if reward==2.:
        return stop,round(entry+2*side*risk,digits)
    ticks=int(round(risk/point))
    target_ticks=(ticks*int(reward*2)+1)//2
    return stop,round(entry+side*target_ticks*point,digits)


def first_exit(prices,i,side,sl,tp,slip):
    for a in range(i,len(prices),8192):
        p=prices[a:a+8192]
        hit=np.flatnonzero((side*(p-sl)<=1e-10)|(side*(p-tp)>=-1e-10))
        if len(hit):
            j=a+int(hit[0])
            if side*(prices[j]-sl)<=1e-10:
                return j,'SL',prices[j]-side*slip
            return j,'TP',tp
    return len(prices)-1,'END',prices[-1]-side*slip


def rollovers(start,end,spec,side):
    assert spec['swap_mode']==1
    for at in range(((start-79200)//86400+1)*86400+79200,end+1,86400):
        day=(datetime.fromtimestamp(at,timezone.utc).weekday()+1)%7
        if day in (0,6):
            continue
        rate=spec['swap_long' if side==1 else 'swap_short']
        yield at,rate*spec['point']*UNITS*(3 if day==spec['swap_rollover3days'] else 1)


def evaluate(r,tape,ms,spec,stress,bar,*,reward=2.):
    t,side=r['at'],r['side']
    if t not in tape.bounds or any(j not in tape.bounds for j in range(r['start'],t,60)):
        return None,'gap'
    i=int(tape.bounds[t][0])
    a=int(tape.bounds[r['start']][0])
    pt=spec['point']
    slip=2*pt if stress else 0.
    commission=6.*LOT if stress else 0.
    bid,ask=tape.bid[i],tape.ask[i]
    spread=ask-bid
    entry=(ask if side==1 else bid)+side*slip
    # Lowest bid for long stops and highest ask for short stops.
    prices=tape.bid if side==1 else tape.ask
    extreme=prices[a:i].min() if side==1 else prices[a:i].max()
    if side*(prices[i]-extreme)<0 or side*(bid-r['level'])<=0:
        return None,'invalidated'
    sl,tp=levels(side,entry,extreme,pt,spec['digits'],reward=reward)
    distance=abs(entry-sl)
    if spread>.2*distance+1e-10:
        return None,'spread'
    minimum=pt*max(spec['trade_stops_level'],spec['trade_freeze_level'])
    if min(side*(prices[i]-sl),side*(tp-prices[i]))<minimum-1e-10:
        return None,'broker'
    risk=distance*UNITS
    if risk+commission+slip*UNITS>CAPITAL*.015:
        return None,'risk'
    proxy=(spread+2*slip)*UNITS+commission
    x=inputs(PAIR,bar,r['signal'],side,spread,'breakout')
    angle=2*np.pi*(t%86400)/86400
    x.extend([r['wait'],r['delay'],r['strength']/bar.atr,distance/bar.atr,
              side*(bid-r['level'])/bar.atr,spread/distance,np.sin(angle),np.cos(angle)])
    assert np.isfinite(x).all()
    j,reason,price=first_exit(prices,i,side,sl,tp,slip)
    swaps=list(rollovers(int(ms[i]//1000),int(ms[j]//1000),spec,side))
    swap=sum(v for _,v in swaps)
    spread_cost=(spread+tape.ask[j]-tape.bid[j])*UNITS/2
    slippage=slip*UNITS*(1 if reason=='TP' else 2)
    net=side*(price-entry)*UNITS+swap-commission
    assert -1e-9<=side*(tp-entry)-reward*distance<=pt/2+1e-9
    return dict(**r,i=i,j=j,entry_ms=int(ms[i]),entry=entry,exit=price,exit_ms=int(ms[j]),sl=sl,tp=tp,
                risk=risk,net=net,swap=swap,swaps=swaps,commission=commission,
                slippage=slippage,spread_cost=spread_cost,reason=reason,proxy=proxy,x=x),None


def prepare(month):
    setup(month)
    market=fx.inputs()[1][PAIR]
    spec=market['specs']
    assert spec['trade_contract_size']*LOT==UNITS and spec['point']==spec['trade_tick_size']
    frame=frame_for(market,PAIR)
    m15=fx.read_bars(market['bars']['M15'])
    m1=fx.read_bars(market['bars']['M1'])
    root,window=MONTHS[month]
    start,end=map(fx.utc,window)
    events,counts=candidates(frame,m15,m1,start,end)
    with np.load(root/'EURUSD-quotes.npz') as f:
        ms=f['ms']
    assert np.all(np.diff(ms)>=0) and ms[0]>=start*1000 and ms[-1]<end*1000
    seconds,begins=np.unique(ms//60000*60,return_index=True)
    with np.load(root/'EURUSD-quotes.npz') as archive:
        bid=archive['bid']
        assert np.array_equal(bid[begins],m1.loc[seconds,'open'].to_numpy())
        assert np.array_equal(bid[np.r_[begins[1:]-1,len(ms)-1]],m1.loc[seconds,'close'].to_numpy())
    for event in events:
        for stamp in (event['signal']-900,event['start']):
            assert m15.at[stamp,'close']==m1.at[stamp+840,'close']
    for cost in COSTS:
        prior={}
        if month in FOLD:
            fold=FOLD[month]
            pred=forecasts(PAIR,frame,cost,market,validation=FOLDS[fold][1],output=ROOT/fold/PAIR)
            prior=proposals(*pred,'breakout')
        tape=engine.Quotes(PAIR,spec['point'],cost=='stress',None)
        rows=[]
        tally=counts.copy()
        for r in events:
            trade,reason=evaluate(r,tape,ms,spec,cost=='stress',frame.loc[r['signal']])
            if reason:
                tally[reason]+=1
            else:
                trade['existing']=prior.get(r['signal'])==('breakout',r['side'])
                rows.append(trade)
        tally['eligible']=len(rows)
        assert tally['gap']==0
        OUT.mkdir(exist_ok=True)
        (OUT/f'{month}-{cost}.json').write_text(json.dumps(dict(counts=tally,rows=rows),
                                                         default=float,allow_nan=False))
        print(month,cost,dict(tally),flush=True)


def load_events(month,cost):
    doc=json.loads((OUT/f'{month}-{cost}.json').read_text())
    for r in doc['rows']:
        for k in ('i','j'):
            assert int(r[k])==r[k]
            r[k]=int(r[k])
    return doc


def fit(fold):
    from xgboost import XGBRegressor
    training,validation=FOLDS[fold]
    cutoff=min(fx.utc(MONTHS[m][1][0]) for m in validation)*1000
    samples=[r for m in training for r in load_events(m,'quotes')['rows']
             if r['exit_ms']<cutoff and r['reason']!='END']
    assert not set(training)&set(validation) and samples
    x=np.array([r['x'] for r in samples],dtype=np.float32)
    y=np.array([(r['net']+r['proxy'])/r['risk'] for r in samples])
    model=XGBRegressor(n_estimators=40,max_depth=2,learning_rate=.04,min_child_weight=8,
                       reg_lambda=8,random_state=731,n_jobs=1)
    model.fit(x,y)
    model.save_model(OUT/f'{fold}.json')
    return model,dict(n=len(samples),months=training,last_exit_ms=max(r['exit_ms'] for r in samples))


def chosen(rows,model,arm):
    if arm=='technical':
        return rows
    if arm=='existing':
        return [r for r in rows if r['existing']]
    if arm!='retrained':
        raise ValueError(arm)
    if not rows:
        return []
    predictions=model.predict(np.asarray([r['x'] for r in rows],dtype=np.float32))
    assert np.isfinite(predictions).all()
    return [r for r,p in zip(rows,predictions) if p*r['risk']>r['proxy']]


def accounted(rows,ms,tape):
    """Apply the demo's cooldown and concurrency rules, then mark every quote."""
    active=[]
    accepted=[]
    day=None
    balance=CAPITAL
    last_time=-3600
    losses=0
    previous=0.
    for r in rows:
        at,i=r['at'],r['i']
        for p in sorted(active,key=lambda t:t['j']):
            if p['j']<i:
                balance+=p['net']
                losses=losses+1 if p['net']<0 else 0
                previous=p['net']
                active.remove(p)
        today=(at-14400)//86400
        if day!=today:
            day=today
            day_start=CAPITAL+sum(p['net'] for p in accepted
                                 if p['exit_ms']<(today*86400+14400)*1000)
        cooldown=3600 if losses>=3 else 1800 if previous<0 else 900
        if balance<=.95*day_start or at-last_time<cooldown or len(active)>=2:
            continue
        if any(p['side']!=r['side'] or p['side']*((tape.bid[i] if p['side']==1 else tape.ask[i])-p['entry'])<0
               for p in active):
            continue
        if r['risk']+r['commission']+(0.2 if r['commission'] else 0)>.015*balance:
            continue
        active.append(r)
        accepted.append(r)
        last_time=at

    increments=np.zeros(len(ms),dtype=float)
    for r in accepted:
        i,j,side=r['i'],r['j'],r['side']
        prices=tape.bid if side==1 else tape.ask
        path=(prices[i:j+1]-r['entry'])*side*UNITS-r['commission']
        for boundary,charge in r['swaps']:
            path[ms.searchsorted(boundary*1000)-i:]+=charge
        path[-1]=r['net']
        increments[i]+=path[0]
        increments[i+1:j+1]+=np.diff(path)
    return accepted,increments.cumsum()


def drawdown(equity):
    peak=np.maximum.accumulate(np.r_[0.,equity])[1:]
    return round(float((peak-equity).max()),2)


def summary(rows,path,minutes,*,reward=2.):
    net=sum(r['net'] for r in rows)
    assert abs(path[-1]-net)<1e-6 and abs(minutes[-1]-net)<1e-6
    for r in rows:
        assert -1e-9<=r['side']*(r['tp']-r['entry'])-reward*abs(r['sl']-r['entry'])<=.000005001
        assert abs(r['net']-(r['exit']-r['entry'])*r['side']*UNITS-r['swap']+r['commission'])<1e-7
    costs={k:sum(r[k] for r in rows) for k in ('spread_cost','commission','slippage','swap')}
    cost=costs['spread_cost']+costs['slippage']+costs['commission']-costs['swap']
    wins=[r['net'] for r in rows if r['net']>0]
    losses=[r['net'] for r in rows if r['net']<0]
    durations=[(r['exit_ms']-r['entry_ms'])/60000 for r in rows]
    overnight=[r['net'] for r in rows if r['swaps']]
    return dict(rollovers=len(overnight),rollover_net=round(sum(overnight),2),
                median_minutes=round(float(np.median(durations)),2) if rows else None,
                max_minutes=round(max(durations),2) if rows else None,
                n=len(rows),wins=len(wins),buys=sum(r['side']==1 for r in rows),
                reasons=dict(Counter(r['reason'] for r in rows)),
                net=round(net,2),cost=round(cost,2),dd=drawdown(path),dd_m1=drawdown(minutes),
                gross=round(net+cost,2),profit_factor=round(-sum(wins)/sum(losses),3) if losses else None,
                **{k:round(v,2) for k,v in costs.items()})


def cap_hour(r,ms,tape,stress):
    # Separate diagnostic. Close on first available quote after 60 minutes.
    j=int(ms.searchsorted(ms[r['i']]+3600000))
    if j>=r['j']:
        return r
    side=r['side']
    slip=.00002 if stress else 0.
    price=(tape.bid[j] if side==1 else tape.ask[j])-side*slip
    swaps=[(at,v) for at,v in r['swaps'] if at*1000<=ms[j]]
    swap=sum(v for _,v in swaps)
    spreads=(tape.ask[r['i']]-tape.bid[r['i']]+tape.ask[j]-tape.bid[j])*UNITS/2
    return dict(r,j=j,exit_ms=int(ms[j]),exit=price,reason='60min',swaps=swaps,swap=swap,
                spread_cost=spreads,slippage=2*slip*UNITS,
                net=side*(price-r['entry'])*UNITS+swap-r['commission'])


def joined(parts):
    rows,curves,minutes=[],[],[]
    offset=0.
    for trades,path,marks in parts:
        rows.extend(trades)
        curves.append(path+offset)
        minutes.append(marks+offset)
        offset+=path[-1]
    return summary(rows,np.concatenate(curves),np.concatenate(minutes))


def run():
    models={}
    training={}
    for fold in FOLDS:
        models[fold],training[fold]=fit(fold)
    print('training',training)
    data=dict(training=training,results={},counts={})
    for cost in COSTS:
        arms=(*ARMS,'cap')+(('existing_fixed','retrained_fixed') if cost=='stress' else ())
        hold={a:[] for a in arms}
        result={a:{} for a in arms}
        data['counts'][cost]={}
        for m in FOLD:
            engine.ROOT=MONTHS[m][0]
            with np.load(engine.ROOT/'EURUSD-quotes.npz') as f:
                ms=f['ms']
            tape=engine.Quotes(PAIR,.00001,cost=='stress',None)
            ends=np.r_[np.flatnonzero(np.diff(ms//60000)),len(ms)-1]
            doc=load_events(m,cost)
            data['counts'][cost][m]=doc['counts']
            for arm in arms:
                if arm=='cap':
                    signals=[cap_hour(r,ms,tape,cost=='stress') for r in doc['rows']]
                elif arm.endswith('_fixed'):
                    # Preserve the calibrated filter while still enforcing high-cost execution.
                    prior=chosen(load_events(m,'quotes')['rows'],models[FOLD[m]],arm[:-6])
                    keys={(r['at'],r['side']) for r in prior}
                    signals=[r for r in doc['rows'] if (r['at'],r['side']) in keys]
                else:
                    signals=chosen(doc['rows'],models[FOLD[m]],arm)
                accepted,path=accounted(signals,ms,tape)
                stats=summary(accepted,path,path[ends])
                stats['signals']=len(signals)
                result[arm][m]=stats
                (OUT/f'fills-{m}-{cost}-{arm}.json').write_text(json.dumps(accepted))
                hold[arm].append((accepted,path,path[ends]))
                print(m,cost,arm,stats['n'],stats['wins'],stats['net'],stats['dd'])
        for arm in arms:
            result[arm]['all']=joined(hold[arm][-2:])
            result[arm]['extended']=joined(hold[arm])
            for w in ('all','extended'):
                a=result[arm][w]
                print(w,arm,*(a[k] for k in ('n','wins','cost','net','dd','rollovers','rollover_net')),flush=True)
        data['results'][cost]=result
    Path(__file__).with_name('eurusd-reteste-2026.json').write_text(
        json.dumps(data,allow_nan=False,indent=1)+'\n',encoding='utf8')


if __name__=='__main__':
    if sys.argv[1:] == ['prepare']:
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(prepare,MONTH_LIST))
    elif sys.argv[1:] == ['run']:
        run()
    else:
        raise SystemExit('Use prepare or run')
