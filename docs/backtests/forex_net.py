"""Learn entry vetoes from the actual closed-trade outcomes of the mixed replay.

The labels include the bot's stops, discretionary exits and simulated costs.
The input API deliberately accepts no prices or state from after entry.
"""
from collections import Counter
import json

import numpy as np
import pandas as pd

from forex_entry_fit import predictors
from forex_entry_test import PERIODS, MONTHS, fx

OUT, WINDOW=MONTHS['nov']
TRAIN=('aug','sep','oct')
COSTS=('quotes','stress')


def label(row,start,end):
    if not start<=row['entry_at']<=row['exit_at']<=end or row['exit_at']>=fx.utc(WINDOW[0]):
        raise ValueError('Trade crosses the training cutoff')
    if row['volume']!=.1 or not np.isfinite(row['net']):
        raise ValueError('Incompatible FX training trade')
    return float(row['net'])


def feature_frame(bars,minutes):
    features=predictors(bars,minutes)
    close=bars.close.copy()
    close.index=close.index+minutes*60
    features['relative_atr']=features.atr/close
    return features


def features(pair,bar,at,side,spread):
    if side not in (-1,1) or spread<=0 or bar['atr']<=0:
        raise ValueError('Invalid entry state')
    angle=2*np.pi*(at%86400)/86400
    return dict(euro=int(pair=='EURUSD'),pound=int(pair=='GBPUSD'),yen=int(pair=='USDJPY'),
                side=side,spread_atr=spread/bar['atr'],time_sin=np.sin(angle),time_cos=np.cos(angle),
                impulse=side*bar['ret1'],momentum=side*bar['ret3'],trend=side*bar['ret12'],
                extension=side*bar['ma24'],body=side*bar['body'],location=side*(bar['location']-.5),
                amplitude=bar['range'],volatility=bar['vol'],relative_atr=bar['relative_atr'],
                activity=bar['activity'])


def records():
    datasets={c:[] for c in COSTS}
    for month in TRAIN:
        root,window=MONTHS[month]
        start,end=map(fx.utc,window)
        markets=fx.read_bundle(root/'deriv.json.gz')['markets']
        for pair,minutes in PERIODS.items():
            bars=fx.read_bars(markets[pair]['bars'][f'M{minutes}'])
            frame=feature_frame(bars,minutes)
            # EUR and GBP share M15 exposure. JPY is independent on M5.
            tag='combined-mixed' if month=='oct' else 'combined-M15' if minutes==15 else 'combined'
            for cost in COSTS:
                trades=json.loads((root/f'{tag}-{cost}-{pair}.json').read_text())['rows']
                for t in trades:
                    net=label(t,start,end)
                    at=t['entry_at']
                    row=features(pair,frame.loc[at],at,t['sign'],t['spread'])
                    datasets[cost].append((at,pair,row,net,t['reason'],t['exit_at']))
    return datasets


def train():
    from xgboost import XGBRegressor,XGBClassifier
    report={}
    for cost,rows in records().items():
        rows.sort()
        assert len({(r[0],r[1]) for r in rows})==len(rows)
        X=pd.DataFrame([r[2] for r in rows])
        y=np.array([r[3] for r in rows])
        assert np.isfinite(X.to_numpy()).all() and (y>0).any() and (y<0).any()
        params=dict(n_estimators=55,max_depth=2,learning_rate=.045,reg_lambda=6,
                    random_state=731,n_jobs=1)
        # Keep the leaves large for this small sample. No tuning on November.
        reg=XGBRegressor(min_child_weight=20,**params)
        reg.fit(X,y)
        clf=XGBClassifier(min_child_weight=5,**params)
        clf.fit(X,(y>0).astype(int))
        reg.save_model(OUT/f'net-{cost}.json')
        clf.save_model(OUT/f'prob-{cost}.json')
        by_pair={}
        for pair in PERIODS:
            pnl=y[[r[1]==pair for r in rows]]
            by_pair[pair]=dict(n=len(pnl),win_rate=float((pnl>0).mean()),
                               win=float(pnl[pnl>0].mean()),nonwin=float(pnl[pnl<=0].mean()))
        report[cost]=dict(examples=len(y),net=round(float(y.sum()),2),wins=int((y>0).sum()),
                          latest_exit=max(r[5] for r in rows),features=X.columns.tolist(),
                          exit_reasons=dict(Counter(r[4] for r in rows)),pairs=by_pair)
        print(cost,len(y),report[cost]['net'],by_pair,flush=True)
    (OUT/'net-training.json').write_text(json.dumps(report,indent=2,allow_nan=False))


def expectation(probability,stats):
    return probability*stats['win']+(1-probability)*stats['nonwin']


class Score:
    def __init__(self,pair,arm,cost):
        from xgboost import Booster
        if arm not in ('net','prob') or cost not in COSTS or fx.ROOT!=OUT:
            raise ValueError('Requires an isolated November replay')
        self.cfg=json.loads((OUT/'net-training.json').read_text())[cost]
        assert self.cfg['latest_exit']<fx.utc(WINDOW[0])
        self.pair=pair
        self.arm=arm
        self.model=Booster()
        self.model.load_model(OUT/f'{arm}-{cost}.json')
        self.model.set_param({'nthread':1})
        minutes=PERIODS[pair]
        bars=fx.read_bars(fx.inputs()[1][pair]['bars'][f'M{minutes}'])
        self.frame=feature_frame(bars,minutes)

    def predict(self,at,side,spread):
        row=features(self.pair,self.frame.loc[at],at,side,spread)
        assert list(row)==self.cfg['features']
        x=np.array([list(row.values())],dtype=np.float32)
        value=float(self.model.inplace_predict(x)[0])
        if not np.isfinite(value):
            raise ValueError('Invalid forecast')
        return value

    def __call__(self,at,side,spread):
        value=self.predict(at,side,spread)
        if self.arm=='prob':
            value=expectation(value,self.cfg['pairs'][self.pair])
        return None if value>0 else self.arm+'_veto'


def build_net_gate(pair,arm,cost):
    return Score(pair,arm,cost)


if __name__=='__main__':
    train()
