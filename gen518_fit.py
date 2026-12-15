"""Gen 5.18. Expanding XGB fits, chronological calibration and causality checks."""
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
import xgboost as xgb

import gen5 as sim
from gen51 import BEGIN, VALID, END, FEATURES, Shorter, fit, labeled
from gen52 import BASELINE
from gen55 import load
from gen58 import utc
from gen512 import factors, build_context
from gen513 import prepare, threshold
from gen514 import write_csv

FIRST=sim.utc('2024-02-08')
CUTS=[FIRST]+[sim.utc(f'{y}-{m:02}-01') for y in (2024,2025,2026) for m in (1,4,7,10)
              if sim.utc(f'{y}-{m:02}-01')>FIRST]+[END]
REF=BASELINE.with_name('quantlab-gen517-btc.json')


def date(t):
    return utc(t).date().isoformat()


def verify_boundaries(train,cal,cut,start):
    assert train.at_s.min()>=BEGIN and train.at_s.max()+86400<cut
    assert cal.at_s.min()>=cut and cal.at_s.max()+86400<start
    assert not set(FEATURES)&{'net','weight','at_s','close_at','target','ev','side'}


def prefix_check(hourly,signals,t):
    """Replace the whole entry bar with missing data, drop the rest and re-evaluate."""
    stub=hourly.loc[:utc(t)].copy()
    stub.iloc[-1]=np.nan
    keys=[*FEATURES,'atr','side','rule']
    before=sim.signals(stub)[keys]
    after=signals.loc[:utc(t),keys]
    pd.testing.assert_frame_equal(before,after,check_exact=True)
    return len(before)


def generate(archive,model_file,out):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    ref=json.loads(REF.read_bytes())
    for p in (archive,model_file):
        assert sha256(p.read_bytes()).hexdigest()==ref['inputs'][p.name]
    data=load(archive)
    h=sim.read_frame(data['H1'],3600)
    ts=h.index.as_unit('s').asi8
    frozen=json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB']
    out.mkdir(parents=True,exist_ok=False)
    proposals=sim.signals(h)
    proposals['at_s']=proposals.index.as_unit('s').asi8
    assert len(FEATURES)==len(set(FEATURES))
    labels=proposals.loc[proposals.side==1]
    diagnostics=[]
    events=[]
    for start,end in zip(CUTS,CUTS[1:]):
        tag=date(start)
        cut=int((pd.Timestamp(utc(start))-pd.DateOffset(years=1)).timestamp())
        past=h[ts<start]
        buys=sim.signals(past)
        buys=buys[buys.side==1].copy()
        buys['at_s']=buys.index.as_unit('s').asi8
        pd.testing.assert_frame_equal(buys,labels[labels.at_s<start],check_exact=True)
        tape=Shorter(sim.Market.make(past,data['specs'],3600,True),24)
        train=labeled(buys,tape,BEGIN,cut)
        cal=labeled(buys,tape,cut,start)
        verify_boundaries(train,cal,cut,start)
        path=out/(tag+'.json')
        predict,params=fit(train,cal,'XGB',path)
        model=xgb.XGBRegressor(n_jobs=1)
        model.load_model(str(path))
        assert model.get_booster().feature_names==FEATURES
        if start==VALID:
            assert params['sha256']==frozen['sha256']
            assert all(params[k]==frozen[k] for k in ('training','calibration','slope','offset'))
        known=h[ts<end]
        rows=prepare(known,model,params,start,end)
        buy=rows[rows.side==1]
        assert np.isfinite(buy.ev).all()
        assert rows.at_s.min()>=start and rows.at_s.max()<end
        # Full-sample precomputation must not give the scoring function extra information.
        pd.testing.assert_frame_equal(rows,prepare(h,model,params,start,end),check_exact=True)
        t=int(buy.at_s.iloc[len(buy)//2])
        prefix_check(h,proposals,t)
        signed,vol=factors(known)
        short=h.loc[:utc(t)].copy()
        short.iloc[-1]=np.nan
        s0,v0=factors(short)
        assert signed[t]==s0[t] and vol[t]==v0[t]
        filtered=threshold(rows,.75)
        accepted,_=build_context('XGB',filtered,signed,vol)
        for r in filtered.itertuples():
            events.append(dict(at_s=r.at_s,side=r.side,atr=r.atr,ev=r.ev,fold=tag))
        diagnostics.append(dict(start=tag,end=date(end),train_from=date(BEGIN),cal_from=date(cut),
            last_train_plus_24h=utc(int(train.at_s.max())+86400).isoformat(),
            last_cal_plus_24h=utc(int(cal.at_s.max())+86400).isoformat(),
            training=len(train),calibration=len(cal),slope=params['slope'],offset=params['offset'],
            raw_slope=params['raw_slope'],raw_buy=len(buy),buy=sum(v==1 for v in accepted.values()),
            sell=sum(v==-1 for v in accepted.values()),probe=utc(t).isoformat(),sha256=params['sha256']))
        print(tag,len(train),len(cal),round(params['slope'],4),round(params['offset'],4),
              diagnostics[-1]['buy'],diagnostics[-1]['sell'],flush=True)
    write_csv(out/'folds.csv',diagnostics)
    meta=dict(features=FEATURES,inputs=ref['inputs'],version=xgb.__version__,folds=diagnostics,
              events_sha=sim.save(out/'events.json',events))
    sim.save(out/'audit.json',meta)


if __name__=='__main__':
    generate(*(Path(p) for p in sys.argv[1:]))
