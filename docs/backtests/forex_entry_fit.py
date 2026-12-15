"""Fit no-lookahead, per-pair XGBoost price forecasts on August and September only."""
import json
import numpy as np
import pandas as pd

from forex_entry_test import OUT, PERIODS, MONTHS, fx

TRAIN=('aug','sep')
HORIZON=1800
SLOTS=('00-04','09-13','13-17','17-24')


def slot(at):
    hour=(int(at)//3600-4)%24
    return SLOTS[0] if hour<4 else SLOTS[1] if 9<=hour<13 else SLOTS[2] if 13<=hour<17 else SLOTS[3] if hour>=17 else None


def schedule(pair):
    # Use the same prior trades as the chosen timeframe, before any new vetoes.
    buckets={s:[] for s in SLOTS}
    for month in TRAIN:
        prefix='combined' if PERIODS[pair]==5 else 'combined-M15'
        file=MONTHS[month][0]/f'{prefix}-quotes-{pair}.json'
        for row in json.loads(file.read_text())['rows']:
            assert row['exit_at']<=fx.utc(MONTHS['oct'][1][0])
            buckets[slot(row['entry_at'])].append(row['net'])
    eligible=[s for s in SLOTS if len(buckets[s])>=8 and sum(buckets[s])<0]
    blocked=min(eligible,key=lambda s:np.mean(buckets[s]),default=None)
    return dict(blocked=blocked,windows={s:dict(n=len(b),net=round(sum(b),2)) for s,b in buckets.items()})


def predictors(bars,minutes):
    # Move timestamps to when the whole candle is observable.
    c=bars.close
    tr=pd.concat([bars.high-bars.low,(bars.high-c.shift()).abs(),
                  (bars.low-c.shift()).abs()],axis=1).max(axis=1)
    atr=tr.rolling(14).mean()
    x=pd.DataFrame(index=bars.index)
    for lag in (1,3,6,12,24):
        x[f'ret{lag}']=c.diff(lag)/atr
    for lag in (8,24,48):
        x[f'ma{lag}']=(c-c.rolling(lag).mean())/atr
    x['vol']=atr/tr.rolling(48).mean()
    x['body']=(c-bars.open)/atr
    x['range']=(bars.high-bars.low)/atr
    x['location']=(c-bars.low)/(bars.high-bars.low).replace(0,np.nan)
    x['activity']=bars.tick_volume/bars.tick_volume.rolling(48).mean()
    x['location']=x.location.fillna(.5)
    x['atr']=atr
    x.index=x.index+minutes*60
    return x.replace([np.inf,-np.inf],np.nan).dropna()


def first_mid(path):
    with np.load(path) as d:
        stamps=d['ms']//60000*60
        take=np.r_[True,stamps[1:]!=stamps[:-1]]
        return pd.Series((d['bid'][take]+d['ask'][take])/2,index=stamps[take])


def sample(x,mid,start,end):
    # Exclude gaps, market closures, and labels crossing the test boundary.
    at=x.index[(x.index>=start)&(x.index+HORIZON<end)]
    at=at[at.isin(mid.index)&(at+HORIZON).isin(mid.index)]
    continuous=(mid.index.to_series().diff(HORIZON//60)==HORIZON)
    at=at[continuous.reindex(at+HORIZON).to_numpy()]
    y=(mid.loc[at+HORIZON].to_numpy()-mid.loc[at].to_numpy())/x.loc[at,'atr'].to_numpy()
    return x.loc[at].drop(columns='atr'),np.clip(y,-4,4)


def market(month,pair):
    root,window=MONTHS[month]
    bundle=fx.read_bundle(root/'deriv.json.gz')['markets'][pair]
    bars=fx.read_bars(bundle['bars'][f'M{PERIODS[pair]}'])
    return predictors(bars,PERIODS[pair]),bundle['specs'],tuple(map(fx.utc,window))


def fit():
    from xgboost import XGBRegressor
    records={}
    for pair,minutes in PERIODS.items():
        blocks=[]
        for month in TRAIN:
            x,spec,(start,end)=market(month,pair)
            assert end<=fx.utc(MONTHS['oct'][1][0])
            mid=first_mid(MONTHS[month][0]/f'{pair}-quotes.npz')
            blocks.append(sample(x,mid,start,end))
        X=pd.concat([x for x,_ in blocks])
        y=np.concatenate([v for _,v in blocks])
        assert X.index.is_unique and X.index.is_monotonic_increasing
        assert X.index.max()+HORIZON<fx.utc(MONTHS['oct'][1][0])
        model=XGBRegressor(n_estimators=80,max_depth=3,learning_rate=.05,
                           min_child_weight=40,reg_lambda=5,random_state=731,n_jobs=1)
        model.fit(X,y)
        model.save_model(OUT/f'entry-{pair}.json')
        records[pair]=dict(minutes=minutes,examples=len(X),last_target=int(X.index.max()+HORIZON),
                           features=list(X.columns),**schedule(pair))
        print(pair,records[pair],flush=True)
    (OUT/'training.json').write_text(json.dumps(records,indent=2))


def predict(month='oct'):
    from xgboost import XGBRegressor
    for pair in PERIODS:
        x,spec,(start,end)=market(month,pair)
        x=x.loc[(x.index>=start)&(x.index<end)]
        model=XGBRegressor(n_jobs=1)
        model.load_model(OUT/f'entry-{pair}.json')
        forecast=model.predict(x.drop(columns='atr'))*x.atr.to_numpy()
        assert np.isfinite(forecast).all()
        np.savez(MONTHS[month][0]/f'forecast-{pair}.npz',at=x.index.to_numpy(),delta=forecast)


def threshold(spread,point,contract,bid,jpy,stress):
    # Current spread proxies the round trip. Two market fills in stress.
    return spread+(4*point+6*(bid if jpy else 1)/contract if stress else 0)


def build_gate(pair,arm,cost,month='oct'):
    cfg=json.loads((OUT/'training.json').read_text())[pair]
    assert cfg['last_target']<fx.utc(MONTHS['oct'][1][0])
    with np.load(MONTHS[month][0]/f'forecast-{pair}.npz') as f:
        forecasts=dict(zip(f['at'],f['delta']))
    market=fx.inputs()[1][pair]
    spec=market['specs']
    # For commission conversion only, use the last completed minute.
    last=fx.read_bars(market['bars']['M1']).close.to_dict()

    def gate(at,sign,spread):
        if arm in ('hours','both') and cfg['blocked'] and slot(at)==cfg['blocked']:
            return 'hours'
        if arm in ('model','both'):
            fee=threshold(spread,spec['point'],spec['trade_contract_size'],last[at-60],
                          pair=='USDJPY',cost=='stress')
            if sign*forecasts[at]<=fee:
                return 'forecast'
        return None
    return gate


if __name__=='__main__':
    fit()
    predict()
