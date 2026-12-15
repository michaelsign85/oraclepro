import numpy as np
import pandas as pd
import pytest

from gen5 import CAPITAL, Market
from gen52 import CONTROL, run_trade, replay, eligible, ARMS


def market(side, paths, fee=0., swap=-17.59):
    # Price paths are profits in USD per unit at executable bid/ask, from entry.
    spec = dict(point=.001, swap_long=swap, swap_short=swap, swap_rollover3days=1,
                volume_max=5., volume_min=.01, trade_stops_level=20000, trade_freeze_level=0)
    start = int(pd.Timestamp('2026-01-02 21:45Z').timestamp())
    data = []
    for first,best,worst,last in paths:
        a,b,c,d = [50000+side*x for x in (first,best,worst,last)]
        offset = 2. if side<0 else 0.
        data.append([a-offset,max(b,c)-offset,min(b,c)-offset,d-offset,2.])
    return Market(start+np.arange(len(data))*900, np.array(data), 900, spec, 0., fee)


def trade(m, side, arm, atr=100):
    return run_trade(m,int(m.times[0]),side,atr,CAPITAL,int(m.times[-1])+900,arm)


@pytest.mark.parametrize('side',[1,-1])
def test_close_only_next_bar_and_locked_trail(side):
    # Opening at -spread means an exact 50000 entry for either direction.
    q = market(side,[(-2,240,-170,220),(215,245,185,200),(198,199,-60,0)],swap=0)
    trail = trade(q,side,'TRAIL')
    assert trail['updates']==[[q.times[0],50000+side*120]]
    assert trail['close_at']==q.times[2] and trail['net']==pytest.approx(120*.05)
    be = trade(q,side,'BE')
    assert be['net']==pytest.approx(0)
    assert be['legs'][0]['reason']=='BE'


@pytest.mark.parametrize('side',[1,-1])
def test_no_intrabar_stop_update_and_conflict(side):
    q = market(side,[(-2,220,-100,170),(180,190,-250,0)])
    for arm in ('BE','TRAIL'):
        t = trade(q,side,arm)
        assert not t['updates'] and t['legs'][0]['reason']=='SL'
    q = market(side,[(-2,310,-210,0)])
    for arm in ARMS:
        assert [l['reason'] for l in trade(q,side,arm)['legs']]==['SL']


@pytest.mark.parametrize('side',[1,-1])
def test_partial_split_costs_and_rollover(side):
    q = market(side,[(-2,220,-10,210),(205,240,-220,-190)],fee=6.)
    t = trade(q,side,'PARTIAL')
    a,b = t['legs']
    assert t['qty']==.05 and a['volume']==.02 and b['volume']==.03
    assert a['reason']=='1R' and b['reason']=='SL' and a['swap']==0
    assert b['swap']==pytest.approx(q.quotes[0,3]*.03*(-17.59)/36000)
    assert a['commission']+b['commission']==pytest.approx(.3)
    assert t['net']==pytest.approx(.02*200-.03*200+b['swap']-.3)


def test_minimum_lot_cannot_split():
    t = trade(market(1,[(-2,3200,-2,3100)]),1,'PARTIAL',atr=1000)
    assert t['qty']==.01 and len(t['legs'])==1 and t['legs'][0]['reason']=='TP'


def test_gap_and_initial_limit_protection():
    q = market(1,[(-2,250,-80,210),(-100,100,-150,70)],swap=0)
    assert trade(q,1,'BE')['net']==pytest.approx(-5.)
    q = market(1,[(-2,320,-80,210)])
    assert trade(q,1,'PARTIAL')['net']==pytest.approx(200*.02+300*.03)


def test_single_book_and_conflicts():
    q = market(1,[(-2,20,-20,0)]*6)
    rows = pd.DataFrame(dict(side=[1,-1,1,-1],at_s=q.times[[0,0,1,3]],atr=100))
    s, ledger = replay(rows,q,int(q.times[-1])+900,CONTROL)
    assert s['conflict']==2 and s['occupied']==1 and len(ledger)==1
    assert ledger[0]['at']==q.times[1]


def test_selection_needs_positive_paired_improvement():
    v = {a+'/'+k:dict(n=50,gaps=0,dd=200,net=100,p05=1,delta05=-1)
         for a in ARMS for k in ('base','stress')}
    assert eligible(v)==CONTROL
    v[CONTROL+'/base']['p05']=-1
    assert eligible(v)=='CASH'
