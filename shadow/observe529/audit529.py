"""Offline checks of the observer artifact, including real archived Deriv decisions."""
import sys, runpy, json
from pathlib import Path
import package529 as pkg
from types import ModuleType
from gen529 import inputs, PERIODS, PLANS
from gen528 import gen520, make_tape, play
import pandas as pd
import numpy as np

f=ModuleType('frozen')
sys.modules['frozen']=f
exec(pkg.build(),f.__dict__)
import study as s
tests=runpy.run_path(str(pkg.ROOT/'tests/test_btc_shadow.py'))
T=tests['T']
snap=tests['snapshot']
point=s.point
x=s.advance(None,snap(T-900),'test')
assert not x['hours']
x=s.advance(x,snap(T),'test')
assert len(x['hours'])==1
assert s.advance(x,snap(T),'test') is x
y=s.advance(x,snap(T+7200),'test')
assert y['hours'][1]['miss']=='late'
s.point=lambda h:dict(at=int(h.index[-1].timestamp()),core=100.,br=0.)
x=s.advance(None,snap(T),'test')
for key in s.ARMS:
    assert x['views'][key]['active'] and x['views'][key]['n']==0
for hour in range(2):
    y=snap(T+hour*3600+900)
    y['m']['rows'][-2][2]=46000
    x=s.advance(x,y,'test')
    assert len(x['closed']['524'])==hour+1
    if hour==0:
        x=s.advance(x,snap(T+3600),'test')
s.point=lambda h:dict(at=int(h.index[-1].timestamp()),core=0.,br=100.)
x=s.advance(x,snap(T+7200),'test')
assert x['views']['529']['active']['source']=='break_sell'
assert not x['views']['524']['active'] and not x['views']['528']['active']
assert x['views']['529']['active']['total_pct']<=.75
try:
    s.advance(x,snap(T+7200+160*900),'test')
    raise AssertionError('Missing gap detection')
except ValueError:
    pass
s.point=point
print('Snapshots, rejection of gaps, missed hour and two-loss trigger OK',flush=True)
spec,h,m,core,br,_=inputs(regime_out=None)
lo,hi=PERIODS[2026]
chart=h.loc[:pd.Timestamp(hi,unit='s',tz='UTC')]
z=f.gen5.signals(chart)
er=f.factors(chart)[0]
test=z[((z.rule=='BREAKOUT')&(z.side==-1))|((z.rule=='TREND_4H')&(z.side==1))]
valid=test[~test.index.duplicated(keep=False)]
got={int(ix.timestamp()):float(row.atr) for ix,row in valid[valid.side==-1].iterrows()
     if lo<=ix.timestamp()<hi and abs(er[int(ix.timestamp())])>=.20}
expected={a:v for a,v in core.items() if lo<=a<hi}
print('SELL signals',len(got),len(expected),'difference',len(got.keys()^expected.keys()),flush=True)
assert got.keys()==expected.keys()
np.testing.assert_allclose(list(got.values()),list(expected.values()))
print('Max raw ATR variation against saved events',max(abs(got[k]-expected[k]) for k in got),flush=True)
for at in sorted(got.keys()|{a for a in br if lo<a<hi})[::29]:
    row=point(chart.loc[:pd.Timestamp(at,unit='s',tz='UTC')].tail(800))
    np.testing.assert_allclose([row['core'],row['br']],[got.get(at,0),br.get(at,0)])
tape,t,q,quotes=make_tape(m,spec,False)
policy=f.Policy('35',.35,.75,f.widths(h))
start=lo
# Match the live feed contract: include the next opening as a sentinel. No
# future OHLC is exposed. All exits are settled on or before the study cut.
t2=np.r_[t[t<hi],hi]
q2=np.vstack([q[t<hi],np.repeat(q[t<hi][-1,[3,7]],4)])
quotes2=q2.tolist()
book=[]
for key,arm in zip(s.ARMS,['sell','complement','loss2']):
    events={}
    for at in sorted(got.keys()|{a for a in br if lo<=a<hi}):
        if at in got:
            events[at]=('sell',got[at])
        elif f.features(book,at)[arm]:
            events[at]=('break_sell',br[at])
    trades,_=f.play('sell','R075_35',events,tape,t2,q2,quotes2,policy,hi)
    if key=='524':
        book=trades
    prev=pd.read_csv(pkg.ROOT.parent/'quantlab-results/gen529-btc/trades.csv')
    prev=prev[prev.tag=='2026_M15_base_R075_35_'+arm]
    print(key,len(trades),len(prev),round(sum(x['net'] for x in trades),2),flush=True)
    for a,b in zip(prev.itertuples(),trades):
        if abs(a.net-b['net'])>1e-6:
            print('mismatch',a.at,a.reason,b['reason'],a.exit,b['exit'],a.net,b['net'],flush=True)
    np.testing.assert_allclose(prev.net,[x['net'] for x in trades],atol=1e-6)
