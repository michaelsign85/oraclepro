"""Isolated EURUSD M15 breakouts. Research only, using archived quotes."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import json
import sys
from zoneinfo import ZoneInfo

import numpy as np

from forex_pairs import FOLDS as PAIR_FOLDS,ROOT,engine,forecasts,fx,frame_for,proposals,setup
from forex_router import MONTHS

from forex_router_fit import training_rows,fit_router

PAIR='EURUSD'
FOLDS={**PAIR_FOLDS,'aug-for-sep':(('aug',),('sep',))}
MONTH_LIST=('oct','nov','dec')
PREFIX='combined-full-exit-eur-'
LONDON=ZoneInfo('Europe/London')
NEW_YORK=ZoneInfo('America/New_York')
ARMS=('base','strong','hold','tight','target','london','ny','overlap','failed','ai_exit','technical','strong_technical')


def prepare_september():
    rows=training_rows(*FOLDS['aug-for-sep'])
    fit_router([row for row in rows if row[3]==PAIR],ROOT/'aug-for-sep'/PAIR,pair=PAIR)


def window(at,arm):
    london=8<=datetime.fromtimestamp(at,LONDON).hour<17
    ny=8<=datetime.fromtimestamp(at,NEW_YORK).hour<17
    return {'london':london,'ny':ny,'overlap':london and ny}[arm]


def boundaries(bars):
    # Keyed by the first tradable instant following each completed candle.
    out=bars[['low','high','close']].copy()
    out['top']=bars.high.rolling(20).max().shift(1)
    out['floor']=bars.low.rolling(20).min().shift(1)
    out.index=out.index+900
    return out


def level(bar,side):
    return bar.top if side==1 else bar.floor


def filter_entries(signals,bars,arm):
    result={}
    for at,(name,side) in signals.items():
        row=bars.loc[at]
        line=level(row,side)
        if not np.isfinite(line) or side*(row.close-line)<=0:
            raise ValueError('Invalid breakout')
        if arm in ('london','ny','overlap') and not window(at,arm):
            continue
        if arm in ('strong','strong_technical'):
            # Close in the outer third, at least one fifth of the bar past the level.
            span=row.high-row.low
            wick=row.high-row.close if side==1 else row.close-row.low
            if span<=0 or wick>span/3 or side*(row.close-line)<span*.2:
                continue
        if arm=='hold':
            # Order at the next M15 boundary only after the extra close.
            if at+900 not in bars.index or side*(bars.at[at+900,'close']-line)<=0:
                continue
            at+=900
        result[at]=(name,side)
    return result


def read(root,key):
    return json.loads((root/(key+'.json')).read_text())['rows']


def original(month):
    return read(MONTHS[month][0],'combined-full-pair-breakout-quotes-EURUSD')


def simulation(month,arm,cost):
    return read(MONTHS[month][0],PREFIX+arm+'-'+cost+'-'+PAIR)


def train_exit(fold):
    from xgboost import XGBRegressor
    train,validation=FOLDS[fold]
    cutoff=fx.utc(MONTHS[validation[0]][1][0])
    data=[]
    for month in train:
        root,_=MONTHS[month]
        market=fx.read_bundle(root/'deriv.json.gz')['markets'][PAIR]
        minutes=fx.read_bars(market['bars']['M1'])
        for p in read(root,'combined-regime-breakout-quotes-EURUSD'):
            if 'shadow' not in p or p['exit_at']>=cutoff:
                continue
            at,net=p['shadow']['at'],p['shadow']['net']
            assert net<0 and 180<=at-p['entry_at']<600 and at<=p['exit_at']
            x=fx.matrix(PAIR,minutes,at,60,p['sign'],abs(p['entry']-p['initial_sl']),
                        p['spread'],at-p['entry_at'],net/p['risk_usd'])
            data.append((x,(net-p['net'])/p['risk_usd']))
    x,y=map(np.asarray,zip(*data))
    estimator=XGBRegressor(n_estimators=60,max_depth=2,min_child_weight=20,
                           learning_rate=.04,random_state=731,n_jobs=1)
    estimator.fit(x,y)
    return estimator.get_booster(),len(data)


def exit_policy(arm,bars,m1,model):
    def monitor(p,now,net):
        if arm=='timeout':
            if now-p['entry_at']==300 and net<0 and p['mfe']<.25*p['risk_usd']-1e-8:
                return 'NO_PROGRESS'
        elif arm=='failed':
            if now-60 in m1.index:
                line=level(bars.loc[p['entry_at']],p['sign'])
                if p['sign']*(m1.at[now-60,'close']-line)<=0:
                    return 'BACK_INSIDE'
        elif arm=='ai_exit' and p.get('shadow',{}).get('at')==now:
            x=fx.matrix(PAIR,m1,now,60,p['sign'],abs(p['entry']-p['initial_sl']),
                        p['spread'],now-p['entry_at'],net/p['risk_usd'])
            if model.inplace_predict(x[None,:])[0]>0:
                return 'EUR_AI_EXIT'
    return monitor


def run_month(month,arms):
    setup(month)
    settings,markets=fx.inputs()
    market=markets[PAIR]
    frame=frame_for(market,PAIR)
    bars=boundaries(fx.read_bars(market['bars']['M15']))
    minutes=fx.read_bars(market['bars']['M1'])
    fold={'oct':'oct','sep':'aug-for-sep'}.get(month,'nov-dec')
    def signals(cost):
        f=forecasts(PAIR,frame,cost,market,validation=FOLDS[fold][1],output=ROOT/fold/PAIR)
        return proposals(*f,'breakout')
    entries=signals('quotes')
    spec=settings.risk
    stop,target=spec.atr_sl_multiplier,spec.atr_tp_multiplier
    assert (stop,target)==(1.8,2.5)
    model=None
    if 'ai_exit' in arms:
        model,n=train_exit(fold)
        print(month,'exit training',n,flush=True)
    for cost in ('quotes','stress'):
        for arm in arms:
            selected=entries
            if arm=='original':
                if cost!='quotes':
                    continue
                selected={p['entry_at']:('breakout',p['sign']) for p in original(month)}
                assert selected.items()<=entries.items()
            if arm=='stress_gate':
                if cost!='stress':
                    continue
                selected=signals(cost)
            if arm in ('technical','strong_technical'):
                selected={t:('breakout',int(side)) for t,side in frame.breakout.items()
                          if side and fx.utc(engine.TEST[0])<=t<fx.utc(engine.TEST[1])}
            selected=filter_entries(selected,bars,arm)
            levels=(1.2 if arm=='tight' else stop,3.6/1.05 if arm=='target' else target)
            review=exit_policy(arm,bars,minutes,model) if arm in ('ai_exit','failed','timeout') else None
            result=engine.simulate_path(PAIR,'combined',cost,None,15,proposals=selected,
                     output_label=PREFIX+arm,exit_check=review,track_eur=True,eur_levels=levels)
            rows=simulation(month,arm,cost)
            if arm=='original':
                keys=('entry_at','sign','entry','exit_at','exit','initial_sl','tp','net','reason')
                def signature(trades):
                    return sorted(tuple(t[k] for k in keys) for t in trades)
                assert signature(rows)==signature(original(month))
            print(month,cost,arm,*result[1:],flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['compare']:
        with ProcessPoolExecutor(max_workers=4) as pool:
            jobs=[pool.submit(run_month,m,['strong_technical']) for m in ('sep',*MONTH_LIST)]
            for job in jobs:
                job.result()
        raise SystemExit
    if sys.argv[1:]==['sep']:
        prepare_september()
        run_month('sep',['base','timeout','strong','london','ny','overlap','stress_gate','strong_technical'])
        raise SystemExit
    arms=sys.argv[1:] or ['original','stress_gate','timeout',*ARMS]
    if not set(arms)<=set(('original','stress_gate','timeout',*ARMS)):
        raise ValueError('Unknown EURUSD trial')
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(run_month,m,arms) for m in MONTH_LIST]
        for job in jobs:
            job.result()
