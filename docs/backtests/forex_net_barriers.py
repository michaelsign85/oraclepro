"""Diagnostic only. Would the original TP or SL have been hit first in 24 hours?"""
import json
import numpy as np

from forex_net import TRAIN, OUT, MONTHS, PERIODS, fx, feature_frame, features
from forex_timeframes import engine


def touch(ms,bid,ask,row,horizon):
    # Fill on the opening tick. Include that tick in the first-touch scan.
    start=row['entry_at']*1000
    i,j=np.searchsorted(ms,[start,start+horizon*1000])
    if i==j or ms[i]>=start+60000:
        raise ValueError('Missing entry minute')
    side=row['sign']
    prices=(bid if side==1 else ask)[i:j]
    tp=side*(prices-row['tp'])>=-1e-10
    sl=side*(prices-row['initial_sl'])<=1e-10
    hits=np.flatnonzero(tp|sl)
    return int(tp[hits[0]]) if len(hits) else None


def data(month,pair):
    root,window=MONTHS[month]
    minutes=PERIODS[pair]
    name='combined-mixed' if month in ('oct','nov') else 'combined-M15' if minutes==15 else 'combined'
    rows=json.loads((root/f'{name}-quotes-{pair}.json').read_text())['rows']
    market=fx.read_bundle(root/'deriv.json.gz')['markets'][pair]
    bars=fx.read_bars(market['bars'][f'M{minutes}'])
    frame=feature_frame(bars,minutes)
    point=market['specs']['point']
    calibration=json.loads((engine.REFERENCE/f'{pair}-spread-calibration.json').read_text())
    pad=point*np.median([r[0]-r[1] for r in calibration])/2
    with np.load(root/f'{pair}-quotes.npz') as f:
        ms,bid,ask=f['ms'],f['bid']-pad,f['ask']+pad
    samples=[]
    for r in rows:
        at=r['entry_at']
        # Discard incomplete horizons independently of which level would win.
        outcome=None if at+86400>fx.utc(window[1]) else touch(ms,bid,ask,r,86400)
        x=features(pair,frame.loc[at],at,r['sign'],r['spread'])
        samples.append((list(x.values()),outcome,r['net'],pair))
    return samples


def main():
    from xgboost import XGBClassifier
    train=[r for m in TRAIN for p in PERIODS for r in data(m,p)]
    known=[r for r in train if r[1] is not None]
    model=XGBClassifier(n_estimators=55,max_depth=2,min_child_weight=5,learning_rate=.045,
                        reg_lambda=6,random_state=731,n_jobs=1)
    model.fit(np.array([r[0] for r in known]),np.array([r[1] for r in known]))
    model.save_model(OUT/'tp-first.json')
    test=[r for p in PERIODS for r in data('nov',p)]
    pred=model.predict_proba(np.array([r[0] for r in test]))[:,1]
    valid=np.array([r[1] is not None for r in test])
    outcomes=np.array([r[1] for r in test if r[1] is not None])
    base=np.mean([r[1] for r in known])
    result=dict(train=len(known),train_total=len(train),train_rate=float(base),
                n=len(outcomes),total=len(test),tp=int(outcomes.sum()),
                brier=float(np.mean((pred[valid]-outcomes)**2)),
                constant_brier=float(np.mean((base-outcomes)**2)))
    for group,mask in [('above_half',pred>.5),('others',pred<=.5)]:
        result[group]=dict(n=int(mask.sum()),managed_net=round(sum(t[2] for t,k in zip(test,mask) if k),2))
    print(result)
    (OUT/'barriers.json').write_text(json.dumps(result,allow_nan=False))


if __name__=='__main__':
    main()
