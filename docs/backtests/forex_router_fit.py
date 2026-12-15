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
    from xgboost import XGBRegressor
    from forex_august_summary import collect
    if (months!=TRAIN or validation!=TEST) and output==OUT:
        raise ValueError('A different training window needs a separate model directory')
    output.mkdir(exist_ok=True)
    rows=[]
    cutoff=fx.utc(MONTHS[validation[0]][1][0])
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
    x=np.array([r[0] for r in rows],dtype=np.float32)
    y=np.array([r[1] for r in rows])
    assert np.isfinite(x).all() and np.isfinite(y).all()
    model=XGBRegressor(n_estimators=80,max_depth=3,min_child_weight=35,
                       learning_rate=.04,reg_lambda=8,random_state=731,n_jobs=1)
    model.fit(x,y)
    model.save_model(output/'router.json')
    meta=dict(n=len(rows),by_strategy=dict(Counter(r[2] for r in rows)),
              distinct_times=len({(r[3],r[4]) for r in rows}),last_exit=max(r[5] for r in rows))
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
    from xgboost import Booster
    meta=json.loads((output/'training.json').read_text())
    start,end=map(fx.utc,engine.TEST)
    assert meta['last_exit']<start and engine.TEST in [MONTHS[m][1] for m in validation]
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
    if not candidates:
        return {}
    scores=model.inplace_predict(np.asarray(x,dtype=np.float32))-np.array(fees)
    if reserve:
        # Extra hurdle at selection only. Never charge this in the ledger.
        scores-=np.asarray(fees)
    return select(candidates,scores)


if __name__=='__main__':
    train()
