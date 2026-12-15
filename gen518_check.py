"""Re-score every purchase proposal and reconcile net P&L, costs and top ten."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import xgboost as xgb

import gen5 as sim
from gen51 import FEATURES
from gen55 import load
from gen514 import write_csv


def check_scores(archive,folder):
    h=sim.read_frame(load(archive)['H1'],3600)
    frame=sim.signals(h)
    frame=frame[(frame.side==1)&(frame.rule=='TREND_4H')]
    events=json.loads((folder/'events.json').read_bytes())
    saved={e['at_s']:e['ev'] for e in events if e['side']==1}
    meta=json.loads((folder/'audit.json').read_bytes())
    anchor=next(x for x in meta['folds'] if x['start']=='2025-01-01')
    fixed=xgb.Booster(params={'nthread':1})
    fixed.load_model(str(folder/'2025-01-01.json'))
    scores=[]
    for row in meta['folds']:
        lo,hi=sim.utc(row['start']),sim.utc(row['end'])
        path=folder/(row['start']+'.json')
        assert sha256(path.read_bytes()).hexdigest()==row['sha256']
        model=xgb.Booster(params={'nthread':1})
        model.load_model(str(path))
        ts=frame.index.as_unit('s').asi8
        part=frame.loc[(ts>=lo)&(ts<hi)]
        x=xgb.DMatrix(part[FEATURES],nthread=1)
        raw=model.predict(x).astype(float)
        # Cross the two score components only after the frozen calibration ended.
        f_f=f_w=w_f=None
        if row['start']>=anchor['start']:
            original=fixed.predict(x).astype(float)
            f_f=int((original*anchor['slope']+anchor['offset']>=.75).sum())
            f_w=int((original*row['slope']+row['offset']>=.75).sum())
            w_f=int((raw*anchor['slope']+anchor['offset']>=.75).sum())
        ev=raw*row['slope']+row['offset']
        assert len(raw)==row['raw_buy'] and np.isfinite(ev).all()
        for at,value in zip(part.index.as_unit('s').asi8,ev):
            assert (value>=.75)==(at in saved)
            if at in saved:
                assert abs(saved[at]-value)<1e-9
        scores.append(dict(**row,ev_min=round(float(ev.min()),6),ev_max=round(float(ev.max()),6),
                           ev_avg=round(float(ev.mean()),6),passed=int((ev>=.75).sum()),
                           frozen_both=f_f,frozen_trees_only=f_w,frozen_cal_only=w_f))
    write_csv(folder/'scores.csv',scores)
    print('Scored',sum(s['raw_buy'] for s in scores),'passed',len(saved))
    for s in scores:
        print(s['start'],s['ev_max'],s['passed'])


def reconcile(folder):
    d=json.loads((folder/'study.json').read_bytes())
    n=0
    for y,results in d['history'].items():
        raw=(folder/(y+'-trades.json')).read_bytes()
        assert sha256(raw).hexdigest()==d['ledger_sha'][y]
        books=json.loads(raw)
        for key,m in results.items():
            pnl=[]
            expenses=0.
            for t in books[key]:
                leg=t['legs'][0]
                pnl.append(t['side']*(leg['price']-t['entry'])*t['qty']+leg['swap']-leg['commission'])
                expenses+=leg['spread']+leg['slippage']+leg['commission']-leg['swap']
                assert abs(pnl[-1]-t['net'])<1e-6
            assert len(pnl)==m['n'] and abs(sum(pnl)-m['net'])<.00501
            assert abs(expenses-m['cost'])<.00501
            assert m['removed_n']==10 and abs(sum(sorted(pnl)[:-10])-m['minus10'])<.00501
            n+=len(pnl)
    print(folder,n,'positions checked')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    archive,folder,*runs=map(Path,sys.argv[1:])
    check_scores(archive,folder)
    for root in runs:
        reconcile(root)
