"""Train one strategy-aware XGBoost model, then rank feasible entry signals."""
import json
from collections import Counter
import numpy as np
from forex_router import TRAIN,TEST,SINGLE,MONTHS,PERIODS,fx,engine,frame_for
from forex_net import features
from forex_entry_fit import threshold

OUT=fx.DATA/'forex-orquestrador-20261215'


def inputs(pair,bar,at,side,spread,name):
    row=features(pair,bar,at,side,spread)
    row.update(efficiency=bar['efficiency'],slope=side*bar['slope'],z=side*bar['z'],
               trending=int(bar['regime']=='trend'),ranging=int(bar['regime']=='range'))
    row.update({k:int(k==name) for k in SINGLE})
    return list(row.values())


def fee(pair,spec,bid,spread,stress):
    # Bid proxy uses the minute that just closed. Applies only to USDJPY conversion.
    contract=spec['trade_contract_size']
    yen=pair=='USDJPY'
    return threshold(spread,spec['point'],contract,bid,yen,stress)*.1*contract/(bid if yen else 1)


def train(*,months=TRAIN,validation=TEST,output=OUT):
    if (months!=TRAIN or validation!=TEST) and output==OUT:
        raise ValueError('A different training window needs a separate model directory')
    fit_router(training_rows(months,validation),output)


def training_rows(months,validation):
    from forex_august_summary import collect
    if not months or not validation or set(months)&set(validation):
        raise ValueError('Training and evaluation windows must be disjoint')
    rows=[]
    cutoff=min(fx.utc(MONTHS[m][1][0]) for m in validation)
    if any(fx.utc(MONTHS[m][1][1])>cutoff for m in months):
        raise ValueError('Training months must precede every evaluation window')
    for month in months:
        root,window=MONTHS[month]
        bundle=fx.read_bundle(root/'deriv.json.gz')['markets']
        for name in SINGLE:
            collect(f'combined-regime-{name}-quotes',root,allow_empty=True)
        for pair in PERIODS:
            market=bundle[pair]
            frame=frame_for(market,pair)
            bids=fx.read_bars(market['bars']['M1']).close.to_dict()
            for name in SINGLE:
                path=root/f'combined-regime-{name}-quotes-{pair}.json'
                for r in json.loads(path.read_text())['rows']:
                    at=r['entry_at']
                    assert fx.utc(window[0])<=at<=r['exit_at']<=fx.utc(window[1])<=cutoff
                    if r['exit_at']>=cutoff:
                        continue  # boundary mark unavailable before the next test
                    assert r['volume']==.1 and r['strategy']==name and r['sign']==frame.at[at,name]
                    x=inputs(pair,frame.loc[at],at,r['sign'],r['spread'],name)
                    cost=fee(pair,market['specs'],bids[at-60],r['spread'],False)
                    # Learn managed net plus the entry fee proxy. Deduct the
                    # scenario's proxy exactly once when ranking candidates.
                    rows.append((x,r['net']+cost,name,pair,at,r['exit_at']))
    return rows


def fit_router(rows,output,*,pair=None):
    if not rows or (pair is not None and (pair not in PERIODS or any(r[3]!=pair for r in rows))):
        raise ValueError('Missing or mixed pair training rows')
    if pair is not None and output==OUT:
        raise ValueError('Use a separate directory for each pair')
    from xgboost import XGBRegressor
    output.mkdir(exist_ok=True,parents=True)
    x=np.array([r[0] for r in rows],dtype=np.float32)
    y=np.array([r[1] for r in rows])
    assert np.isfinite(x).all() and np.isfinite(y).all()
    model=XGBRegressor(n_estimators=80,max_depth=3,min_child_weight=35,
                       learning_rate=.04,reg_lambda=8,random_state=731,n_jobs=1)
    model.fit(x,y)
    model.save_model(output/'router.json')
    meta=dict(n=len(rows),by_strategy=dict(Counter(r[2] for r in rows)),
              distinct_times=len({(r[3],r[4]) for r in rows}),last_exit=max(r[5] for r in rows))
    if pair is not None:
        meta['pair']=pair
    (output/'training.json').write_text(json.dumps(meta,indent=2))
    print(meta,flush=True)


def select(candidates,scores):
    if len(candidates)!=len(scores) or not np.isfinite(scores).all():
        raise ValueError('Invalid forecast set')
    result={}
    for (at,name,side),score in zip(candidates,scores):
        if score>0 and (at not in result or score>result[at][0]):
            result[at]=(score,name,side)
    return {at:(name,side) for at,(_,name,side) in result.items()}


def route(pair,frame,cost,market,*,reserve=False,validation=TEST,output=OUT):
    candidates,scores,fees=forecasts(pair,frame,cost,market,validation=validation,output=output)
    return select(candidates,scores-fees if reserve else scores)


def forecasts(pair,frame,cost,market,*,validation,output):
    meta=json.loads((output/'training.json').read_text())
    start,end=map(fx.utc,engine.TEST)
    if meta.get('pair',pair)!=pair or meta['last_exit']>=start or engine.TEST not in [MONTHS[m][1] for m in validation]:
        raise ValueError('Model does not match this pair or evaluation period')
    from xgboost import Booster
    model=Booster()
    model.load_model(output/'router.json')
    model.set_param({'nthread':1})
    spec=market['specs']
    tape=engine.Quotes(pair,spec['point'],cost=='stress',None)
    bids=fx.read_bars(market['bars']['M1']).close.to_dict()
    candidates,x,fees=[],[],[]
    for at,bar in frame.loc[(frame.index>=start)&(frame.index<end)].iterrows():
        if at not in tape.bounds or at-60 not in bids:
            continue
        for name in SINGLE:
            side=int(bar[name])
            if not side:
                continue
            i,_=tape.bounds[at]
            spread=tape.ask[i]-tape.bid[i]
            candidates.append((at,name,side))
            x.append(inputs(pair,bar,at,side,spread,name))
            fees.append(fee(pair,spec,bids[at-60],spread,cost=='stress'))
    fees=np.asarray(fees)
    if not candidates:
        return candidates,np.array([]),fees
    scores=model.inplace_predict(np.asarray(x,dtype=np.float32))-fees
    return candidates,scores,fees


if __name__=='__main__':
    train()
