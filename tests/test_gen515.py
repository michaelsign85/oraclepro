import numpy as np
import pytest
from gen5 import CAPITAL, Market
from gen52 import run_trade
from gen515 import context, effects


def ticket(bars,name,fee=0.,slip=0.):
    spec = dict(point=.001,swap_long=0.,swap_rollover3days=1,volume_max=5.,volume_min=.01,
                trade_stops_level=0,trade_freeze_level=0)
    quotes = np.array([[50000+a,50000+b,50000+c,50000+d,2.] for a,b,c,d in bars])
    m = Market(np.arange(len(bars))*900,quotes,900,spec,slip,fee)
    return run_trade(m,0,1,100,CAPITAL,len(bars)*900,'ORIGINAL',buy_exit=name)


@pytest.mark.parametrize('name,level',[('BE50',100),('BE75',150),('BE100',200)])
def test_breakeven_needs_close_and_starts_next_bar(name,level):
    path=[(-2,240,-80,level-1),(level-1,230,-100,level),(50,70,-50,-20)]
    t=ticket(path,name)
    assert t['updates']==[[900,50000.]] and t['close_at']==1800
    assert t['net']==pytest.approx(0)


def test_fee_and_slip_covered_but_gap_can_lose():
    path=[(-4,200,-10,150),(50,80,-20,0)]
    t=ticket(path,'BE50',6.,2.)
    assert t['updates']==[[0,50008.]] and t['net']==pytest.approx(0)
    assert ticket(path[:1]+[(-30,10,-50,0)],'BE50',6.,2.)['net']<0


def test_trailing_never_loosens():
    t=ticket([(-2,240,-90,205),(215,280,130,260),(260,265,180,185),(175,190,130,160)],'TRAIL')
    assert t['updates']==[[0,50105.],[900,50160.]]
    assert t['legs'][0]['price']==50160.


DECAY=[(-2,50,-30,0),(0,10,-70,-40),(-40,-10,-160,-100)]


@pytest.mark.parametrize('opening,expected,reason',[(-110,-110,'EARLY'),(-225,-225,'SL'),(305,300,'TP')])
def test_exit_at_next_open_before_bar_extremes(opening,expected,reason):
    t=ticket(DECAY+[(opening,350,-250,20)],'EARLY')
    assert t['close_at']==2700 and t['legs'][0]['price']==50000+expected
    assert t['legs'][0]['reason']==reason


def test_no_exit_on_rebound_or_before_threshold():
    for close in (-99,-30):
        t=ticket(DECAY[:2]+[(-40,0,-140,close),(-90,40,-190,0)],'EARLY')
        assert t['legs'][0]['reason']=='END'


def test_vol_filter_keeps_sell_and_preserves_targeting():
    a={0:-1,1:1,2:1}
    k={1:.6,2:1.}
    assert context('VOL',a,k)==({0:-1,1:1},{1:.9})
    assert context('EARLY',a,k)==(a,{1:.9,2:1.})


def test_compare_same_tickets():
    s=effects([dict(original=-3.,delta=2.),dict(original=2.,delta=-1.)])
    assert s['saved']==2 and s['surrendered']==1 and s['direct']==1
