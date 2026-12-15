from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import gen518 as wf
from gen518_fit import CUTS, verify_boundaries, prefix_check
from gen51 import BEGIN, END, FEATURES


def sample(t):
    return SimpleNamespace(at_s=np.asarray(t))


def test_no_overlap():
    start=BEGIN+2000000
    cut=start-1000000
    verify_boundaries(sample([BEGIN,cut-86401]),sample([cut,start-86401]),cut,start)
    with pytest.raises(AssertionError):
        verify_boundaries(sample([cut-86400]),sample([cut]),cut,start)
    with pytest.raises(AssertionError):
        verify_boundaries(sample([BEGIN]),sample([start-86400]),cut,start)
    assert 'net' not in FEATURES and 'weight' not in FEATURES
    assert len(CUTS)==13 and min(np.diff(CUTS))>0 and CUTS[-1]==END


def test_top_ten_net_sorted_and_same_profit_tie():
    b=[dict(at=i,net=i,side=1) for i in range(-5,11)]
    b.append(dict(at=12,net=1,side=-1))
    top,x=wf.influential(b)
    assert len(top)==10 and top[-1]['at']==1
    assert x['top10']==55 and x['minus10']==-14 and x['share_net']>100
    _,x=wf.influential(b[:5])
    assert x['top10']==0 and x['share_net'] is None


def test_past_spread_and_extreme_independence():
    idx=pd.date_range('2024-01-01',periods=3,freq='15min',tz='UTC')
    df=pd.DataFrame(dict(open=10,high=10,low=10,close=10,spread=[1000,90000,500]),index=idx)
    spec=dict(trade_contract_size=1,currency_profit='USD',swap_mode=5,trade_tick_size=.001,point=.001,
              volume_step=.01,volume_min=.01,swap_long=-17.59,swap_short=-17.59)
    extreme=wf.market(df,spec,'extreme')
    assert (extreme.slip,extreme.fee,extreme.spec['swap_long'])==(6.,18.,-35.18)
    assert extreme.quotes[1:,4].tolist()==[75,90]
    assert wf.market(df,spec,'base').quotes[1,4]==1 and spec['swap_long']==-17.59


def test_no_current_bar_or_future_data_in_features():
    rng=np.random.default_rng(518)
    index=pd.date_range('2023-01-01',periods=1100,freq='h',tz='UTC',name='time')
    v=20000+np.cumsum(rng.normal(size=len(index)))
    h=pd.DataFrame(dict(open=v,close=v,low=v-1,high=v+1,volume=100),index=index)
    s=wf.sim.signals(h)
    t=s.index[len(s)//2]
    assert prefix_check(h,s,int(t.timestamp()))>0
    contaminated=s.copy()
    contaminated.loc[t,'r3']=500
    with pytest.raises(AssertionError):
        prefix_check(h,contaminated,int(t.timestamp()))


def test_quarter_exit_at_boundary():
    b=[dict(side=-1,net=1.,close_at=CUTS[1],legs=[dict(spread=.1,commission=0.,swap=0.,slippage=.2)])]
    q=wf.windows(b,*wf.PERIODS['2024'])
    assert [s['n'] for s in q]==[0,1,0,0] and q[1]['cost']==.3
