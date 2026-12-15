import pytest
from gen516 import Counter, update, override
from gen516_audit import prior_run
from gen52 import run_trade
from gen5 import Market, CAPITAL
import numpy as np


@pytest.mark.parametrize('v',[0.,.00007,-.00007])
def test_before_and_after_cut(v):
    assert update('NEUTRAL',2,v)==2
    assert update('NEUTRAL',3,v)==3
    assert update('RECOVER',3,v)==3
    assert update('RECOVER',2,v)==update('BE50',2,v)


@pytest.mark.parametrize('name',['RECOVER','NEUTRAL'])
def test_real_losses_and_wins(name):
    assert update(name,3,-2.3)==4
    assert update(name,4,.005)==0
    assert update(name,2,-.005)==3


def test_separate_losses_and_volatility():
    ctx=({0:1,1:1,2:1,3:-1,4:1,5:-1},{0:1.,1:1.,2:1.,4:.9})
    s=Counter('SPLIT',ctx)
    assert s(3,[(1,0,-1),(2,1,-1),(3,2,-1)]).risk==.02
    assert s(4,[(4,3,10)]).risk==pytest.approx(.009)
    assert s(5,[]).limit==.5


@pytest.mark.parametrize('arm',['RECOVER','NEUTRAL','SPLIT','BE50'])
def test_independent_audit(arm):
    pnl=[-5,-8,0,-3,.00004,-2,-2,-5,0,-3,.003,.02]
    ctx=({i:1 if i%3 else -1 for i in range(14)},{i:1. for i in range(14)})
    manager=Counter(arm,ctx)
    closed=[]
    for i,x in enumerate(pnl):
        closed.append(dict(net=x,side=ctx[0][i]))
        assert manager(i+1,[(i+1,i,x)]).risk==(.01 if prior_run(closed,arm,ctx[0][i+1])>=3 else .02)


def test_combination_can_protect_and_exit_early():
    spec=dict(point=.001,swap_long=0.,swap_rollover3days=1,volume_max=5.,volume_min=.01,
              trade_stops_level=0,trade_freeze_level=0)
    def simulate(rows):
        q=np.array([[50000+a,50000+b,50000+c,50000+d,2.] for a,b,c,d in rows])
        m=Market(np.arange(len(rows))*900,q,900,spec,0.,0.)
        return run_trade(m,0,1,100,CAPITAL,900*len(rows),'ORIGINAL',buy_exit=override('EARLY'))
    t=simulate([(-2,120,-20,105),(100,120,-140,-100)])
    assert t['legs'][0]['reason']=='BE' and t['net']==pytest.approx(0.)
    t=simulate([(-2,50,-30,0),(0,10,-70,-40),(-40,-10,-160,-100),(-120,50,-140,0)])
    assert t['legs'][0]['reason']=='EARLY' and t['legs'][0]['price']==49880
