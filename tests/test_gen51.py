import numpy as np
import pandas as pd
import pytest

from gen5 import CAPITAL, Market
from gen51 import Shorter, calibrate, eligible, labeled, score, MODELS


def make_market():
    spec = dict(trade_contract_size=1, currency_profit='USD', swap_mode=5,
                trade_tick_size=.001, point=.001, volume_min=.01, volume_max=5.,
                volume_step=.01, trade_stops_level=20000, trade_freeze_level=0,
                swap_long=-17.59, swap_short=-17.59, swap_rollover3days=1)
    index = pd.date_range('2026-01-01 11:00', periods=210, freq='15min', tz='UTC')
    frame = pd.DataFrame([[50000,50001,49999,50000,2424]]*len(index),index=index,
                         columns='open high low close spread'.split())
    return Market.make(frame,spec,900,False)


@pytest.mark.parametrize('side',[1,-1])
def test_exit_before_rollover_and_no_future_prices(side):
    m = make_market()
    at = int(m.times[4])
    end = at+48*3600
    def trade(hours):
        return Shorter(m,hours).trade(at,side,100,CAPITAL,end)
    t = trade(4)
    assert t['reason']=='TIME' and t['close_at']+900 == at+4*3600
    assert t['swap']==0 and trade(12)['swap']<0 and trade(48)['swap']<trade(12)['swap']
    m.quotes[20,1] = 51000
    m.quotes[20,2] = 49000
    assert trade(4)==t
    assert trade(12)['reason']=='SL'


def test_window_boundary_and_purge():
    m = Shorter(make_market(),4)
    at = int(m.market.times[4])
    assert m.trade(at,1,100,CAPITAL,at+3600)['reason']=='END'
    rows = pd.DataFrame(dict(at_s=[at,at+3600],side=1,atr=100))
    assert list(labeled(rows,m,at,at+5*3600).at_s)==[at]
    with pytest.raises(ValueError):
        Shorter(m.market,49)


def test_calibration_no_reversal():
    x = np.array([-2.,1.,2.])
    p = calibrate(x,-x,np.ones(3))
    assert p['raw_slope']==pytest.approx(-1) and p['slope']==0
    assert p['offset']==pytest.approx(-x.mean())


def test_buy_sell_models_never_cross():
    rows = pd.DataFrame(dict(side=[-1,1,-1],rule=['BREAKOUT']*3))
    pairs = {(s,kind):(lambda r: np.asarray(r.side),dict(slope=1,offset=10*s,q80={'BREAKOUT':s}))
             for s in (1,-1) for kind in MODELS}
    t = score(rows,pairs)
    for name in MODELS:
        assert list(t[name])==[-11,11,-11]
        assert list(t[name+'_R80'])==[0,0,0]


def test_no_rank_promotion_or_cost_override():
    good = dict(n=35, gaps=0, dd=100, net=25, p05=10, delta05=5)
    table = {f'4/BREAKOUT/SELL/{arm}/{cost}':dict(good,net=n)
             for arm,n in [('CONTROL',20),('XGB',25),('XGB_R80',500)] for cost in ('base','stress')}
    assert eligible(table)==['4/BREAKOUT/SELL/XGB']
    table['4/BREAKOUT/SELL/XGB/stress']['delta05']=0.
    assert eligible(table)==[]
