import numpy as np
import pytest
from gen510 import ARMS, COSTS, Filter, LEVELS, SIDES, choose, directional
from gen510_check import max_test, returns


def test_full_grid_preserves_unfiltered_baselines():
    assert len(ARMS)-len(SIDES)==24 and len(SIDES)==6
    for key,(manager,level) in ARMS.items():
        f=Filter(key,{3:.20,4:float('nan')})
        assert bool(f(3,[]))==(level<=20)
        assert bool(f(4,[]))==(level==0)
        assert bool(f(5,[]))==(level==0)


def test_diagnostic_filter_only_applies_on_target_side():
    from types import SimpleNamespace
    split=directional({3:.1,4:.19},SimpleNamespace(at_s=[3,4,5],side=[1,-1,1]))
    for key,side in SIDES.items():
        f=Filter(key,split[side])
        assert bool(f(3,[]))==(side<0)
        assert bool(f(4,[]))==(side>0)
        assert bool(f(5,[]))==(side<0)


@pytest.mark.parametrize('m,after_two,after_one_win',[
    ('BASE',.50,.50),('HALF3',.50,.50),('RAMP',.25,.375)])
def test_filtered_events_still_update_budget(m,after_two,after_one_win):
    f=Filter(m+'_20',{4:.20,6:.20,7:.20})
    assert f(3,[(1,0,-1),(3,1,-2)]) is None
    assert f(4,[]).limit==after_two
    assert f(5,[(5,4,-1)]) is None
    assert f(6,[]).limit==(.50 if m=='BASE' else .25)
    assert f(7,[(7,6,2)]).limit==after_one_win


def test_selection_uses_worst_cost_trade_floor_and_lower_cut_tie():
    stats={f'RAMP_{l}/{c}':dict(n=80,dd=10,net=20) for l in LEVELS for c in COSTS}
    stats['RAMP_0/stress']['net']=1
    stats['RAMP_10/base']['n']=79
    stats['RAMP_20/base']['net']=1000
    assert choose(stats,'RAMP')==15
    for s in stats.values():
        s['n']=79
    with pytest.raises(ValueError):
        choose(stats,'RAMP')


def test_max_adjustment_reproducible_and_paired():
    x=np.array([0.,1.,2.,1.,-1.]*10)
    matrix=np.column_stack((x,x,-x,np.zeros_like(x)))
    a=max_test(matrix,7,56,500)
    assert np.array_equal(a,max_test(matrix,7,56,500))
    assert a[0]==a[1] and a[0]<a[2] and a[3]==1
    assert a[0]>=max_test(matrix[:,:1],7,56,500)[0]
    assert np.allclose(returns({'curve':[100,201]}),[.01,.01])
