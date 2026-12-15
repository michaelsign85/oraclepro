import numpy as np
import pandas as pd
import pytest

from gen511 import ARMS, COSTS, Filter, LEVELS, choose, directional, efficiency, verify_filter


def test_every_threshold_uses_only_sell_and_includes_equality():
    assert len(ARMS)==10
    rows=pd.DataFrame({'side':[1,-1,-1,-1],'at_s':[1,2,3,4]})
    for key,(_,level) in ARMS.items():
        ratio=level/100
        f=Filter(key,directional({1:0.,2:ratio,3:ratio-.00001,4:np.nan},rows)[-1])
        assert [bool(f(t,[])) for t in range(1,5)]==[True,True,not level,not level]


def test_filter_from_closed_hourly_history_and_tied_proposals():
    ix=pd.date_range('2024-12-28',periods=30,freq='h',tz='UTC')
    times=ix.as_unit('s').asi8
    hourly=pd.DataFrame({'close':np.arange(30,dtype=float)},index=ix)
    hourly.iloc[25,0]=0.
    rows=pd.DataFrame({'side':[1,-1,-1,1,-1],'at_s':times[[24,25,26,27,27]]})
    sell=directional(efficiency(hourly),rows)[-1]
    eligible=verify_filter(hourly,rows,sell)
    assert len(eligible[0])==3 and len(eligible[30])==2
    assert (times[25],-1) in eligible[30]
    assert (times[26],-1) not in eligible[15]
    with pytest.raises(AssertionError):
        verify_filter(hourly,rows,{**sell,times[25]:0.})


@pytest.mark.parametrize('manager',['HALF3','RAMP'])
def test_reference_allowed_and_floor_applied_in_both_costs(manager):
    stats={f'{manager}_{l}/{c}':dict(n=100,net=100-l,dd=5) for l in LEVELS for c in COSTS}
    assert choose(stats,manager,levels=LEVELS)==0
    stats[manager+'_0/stress']['n']=79
    assert choose(stats,manager,levels=LEVELS)==15
