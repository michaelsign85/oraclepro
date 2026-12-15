import numpy as np
import pandas as pd
import pytest

from gen512 import ARMS, PLAN, Budget, factors, eligible, build_context


def test_buy_is_directional_and_sell_is_original():
    for name in ARMS:
        for er in [np.nan,-.4,-.19,0,.199,.2,.6]:
            assert eligible(name,-1,er)==(abs(er)>=.2)
            if name=='SELL_ONLY':
                assert not eligible(name,1,er)
            elif name in ('TECH_UP','XGB_UP'):
                assert eligible(name,1,er)==(er>=.2)
            else:
                assert eligible(name,1,er)


def test_conflicting_proposals_do_not_reenter_after_filter():
    rows=pd.DataFrame(dict(at_s=[1,1,2,3],side=[1,-1,1,-1]))
    allowed,_=build_context('TECH_UP',rows,{1:-.4,2:.5,3:-.3},{})
    assert allowed=={2:1,3:-1}


def test_volatility_uses_closed_nonoverlapping_windows():
    index=pd.date_range('2024-01-01',periods=850,freq='h',tz='UTC')
    changes=np.resize([.002,-.001],850)
    changes[800:824]*=4
    frame=pd.DataFrame({'close':np.exp(np.cumsum(changes))},index=index)
    er,scale=factors(frame)
    t=index.as_unit('s').asi8
    assert scale[t[824]]==pytest.approx(.25)
    assert scale[t[780]]==pytest.approx(1.)
    assert scale[t[10]]==1
    assert all(0<x<=1 for x in scale.values())
    window=frame.close.iloc[799:824]
    assert er[t[824]]==pytest.approx((window.iloc[-1]-window.iloc[0])/window.diff().abs().sum())
    frame.iloc[824:]=9.
    after,new=factors(frame)
    assert er[t[824]]==after[t[824]]
    assert scale[t[824]]==new[t[824]]


def test_vol_is_an_extra_cut_only_on_reference():
    ctx=({1:1,4:-1,6:1},{1:.4,4:.4,6:1.})
    for name in ('VOL','XGB'):
        policy=Budget(name,ctx)
        k=.4 if name=='VOL' else 1.
        assert policy(1,[]).risk==pytest.approx(k*PLAN.risk)
        assert policy(3,[(2,0,-20),(3,1,-30)]) is None
        plan=policy(4,[(4,2,-50)])
        assert plan.risk==pytest.approx(k*.01)
        assert plan.limit==pytest.approx(k*.25)
        assert policy(6,[(5,4,25)])==PLAN
    with pytest.raises(ValueError):
        Budget('VOL',({1:1},{1:1.01}))(1,[])


def test_directional_volatility_does_not_cut_other_side():
    ctx=({1:1,2:-1},{1:.25,2:.5})
    for name,buy,sell in [('VOL_BUY',.25,1.),('VOL_SELL',1.,.5),('VOL',.25,.5)]:
        p=Budget(name,ctx)
        assert p(1,[]).limit==PLAN.limit*buy
        assert p(2,[]).limit==PLAN.limit*sell
