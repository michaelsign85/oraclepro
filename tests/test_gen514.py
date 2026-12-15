import numpy as np
import pytest
from gen514 import draw_indices, simulate, stats, trend, detail
import pandas as pd


def test_blocks_are_paired_reproducible_and_never_cross_year():
    a = draw_indices([5,7],11,4,50,31)
    assert np.array_equal(a,draw_indices([5,7],11,4,50,31))
    assert a.shape==(11,50) and a.min()==0 and a.max()==11
    for i in (0,4,8):
        x = a[i:i+4]
        assert ((x<5)==(x[0]<5)).all()
        np.testing.assert_array_equal(x[1:],np.where(x[:-1]==4,0,np.where(x[:-1]==11,5,x[:-1]+1)))
    with pytest.raises(ValueError):
        draw_indices([3],11,4,3,0)


def test_cost_embedded_once_and_intraday_drawdown():
    a = np.array([[1.1,1.2,.99,1-1.1/1.2,.01],[.9,1.,.8,.2,.02]])
    net,cost,dd = simulate(a,np.array([[0,1],[1,0]]))
    np.testing.assert_allclose(net,[-100,-100])
    np.testing.assert_allclose(cost,[320,290])
    np.testing.assert_allclose(dd,[100*(1-1.1*.8/1.2),20])


def test_high_before_trough_matters():
    data=np.array([[1.,1.15,.90,1-.90/1.15,.01],[1.,1.15,.90,1-1/1.15,.01]])
    _,_,dd=simulate(data,np.array([[0,1]]))
    np.testing.assert_allclose(dd,[100*(1-.90/1.15),100*(1-1/1.15)])


def test_loss_classification():
    def row(gross,cost):
        return dict(gross=gross,net=gross-cost,cost=cost,half_r=1,one_r=0,swap=0.)
    s=stats([row(1.,2.),row(-4.,1.),row(10.,3.)])
    assert (s['n'],s['loss'],s['flipped'],s['lost'],s['loss_cost'],s['net'])==(3,2,1,6,3,1)


def test_exit_bar_high_excluded():
    frame=pd.DataFrame({'high':[105.,130.]},index=pd.to_datetime([0,900],unit='s',utc=True))
    t=dict(at=0,close_at=900,entry=100.,initial=90.,ev=.9,second=False,gap=False,qty=1.,net=-10.,
           legs=[dict(reason='SL',swap=0.,commission=0.,spread=0.,slippage=0.)])
    r=detail(t,{0:-.2},{0:.9},frame)
    assert r['half_r'] and not r['one_r'] and r['trend']=='down' and r['vol']=='high'
    t['close_at']=0
    assert not detail(t,{0:-.2},{0:.9},frame)['half_r']
    assert [trend(x) for x in (.2,-.19,np.nan)]==['up','range','missing']
