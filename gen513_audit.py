"""Independent EV, budget, direction and P&L checks for the frozen Gen 5.13 grid."""
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

import gen5
from gen51 import FEATURES
from gen52 import BASELINE
from gen55 import load


def verify(root, archive, model_file):
    import xgboost
    if not __debug__:
        raise RuntimeError('Assertions required')
    d=json.loads((root/'report.json').read_bytes())
    for f in (archive,model_file):
        assert sha256(f.read_bytes()).hexdigest()==d['inputs'][f.name]
    frozen=(root/'selection.json').read_bytes()
    assert sha256(frozen).hexdigest()==d['selection_sha']
    assert json.loads(frozen)==dict(selection=d['selection'],results=d['2025'],config_sha=d['config_sha'])
    model=xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    params=json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB']
    assert params['sha256']==d['inputs'][model_file.name]
    hourly=gen5.read_frame(load(archive)['H1'],3600)
    ts=hourly.index.as_unit('s').asi8
    prices=hourly.close.to_numpy()
    vols=np.std(sliding_window_view(np.diff(np.log(prices)),24),axis=1,ddof=1)
    signals=gen5.signals(hourly)
    signals=signals[(signals.side==1)&(signals.rule=='TREND_4H')]
    raw=model.predict(signals[FEATURES]).astype(float)
    ev=dict(zip(signals.index.as_unit('s').asi8,raw*params['slope']+params['offset']))
    scale={}
    for t in ev:
        if t<d['2025']['start']:
            continue
        z=ts.searchsorted(t)-25
        prior=vols[z-743:z-23]
        scale[t]=1.
        if np.isfinite(prior).sum()>=648 and vols[z]>0:
            scale[t]=min(1.,np.nanmedian(prior)/vols[z])
    total=0
    for y in ('2025','2026'):
        raw=(root/(y+'-trades.json')).read_bytes()
        assert sha256(raw).hexdigest()==d[y]['ledger_sha']
        books=json.loads(raw)
        assert len(books)==2*len(d['arms'])
        for key,book in books.items():
            arm,c=key.split('/')
            cut,pct=d['arms'][arm]
            s=d[y]['metrics'][key]
            assert s['n']==len(book)
            total+=len(book)
            net=cost=0.
            exits=sorted((t['close_at']+900,t['at'],t['net']) for t in book)
            i=losses=count=0
            for t in book:
                at=t['at']
                while i<len(exits) and exits[i][0]<=at:
                    losses=losses+1 if exits[i][2]<-1e-7 else 0
                    i+=1
                k=.5 if losses>=3 else 1.
                if t['side']==1:
                    assert ev[at]>=cut and abs(t['ev']-ev[at])<1e-10
                    k*=(100-pct+pct*scale[at])/100
                    count+=pct>0 and scale[at]<1.
                else:
                    j=ts.searchsorted(at)
                    p=prices[j-25:j]
                    assert abs(p[-1]-p[0])/np.abs(np.diff(p)).sum()>=.2-1e-12
                assert abs(t['risk_cap']-.02*k)<1e-9
                assert abs(t['exposure_cap']-.5*k)<1e-9
                leg=t['legs'][0]
                net+=t['qty']*t['side']*(leg['price']-t['entry'])+leg['swap']-leg['commission']
                cost+=leg['spread']+leg['slippage']+leg['commission']-leg['swap']
            assert count==s['scaled']
            assert abs(net-s['net'])<.00501 and abs(cost-s['cost'])<.00501
            assert s['curve'][-1]==s['net']
    print(total,'positions verified')


if __name__=='__main__':
    verify(*(Path(p) for p in sys.argv[1:]))
