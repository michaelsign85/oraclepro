import numpy as np
import pandas as pd
import pytest

from gen513 import ARMS, CONTROL, COSTS, CUTS, INTENSITIES, label, policy, scaled, select, threshold


def test_grid_and_boundaries():
    assert len(ARMS)==35 and len(set(ARMS.values()))==35
    assert ARMS[CONTROL]==(1,0)
    frame=pd.DataFrame(dict(side=[1,-1,1,1],ev=[1.,0.,.999,2.]))
    assert threshold(frame,1.).index.tolist()==[0,1,3]
    assert threshold(frame,2.).index.tolist()==[1,3]
    assert threshold(frame,0.).index.tolist()==[0,1,2,3]


def test_intensity_is_fraction_of_original_cut():
    assert [scaled(.6,p) for p in INTENSITIES]==pytest.approx([1.,.9,.8,.7,.6])
    for p in INTENSITIES:
        assert scaled(1.,p)==1.
    for k,p in [(0,50),(1.01,50),(.8,101),(.7,-1)]:
        with pytest.raises(ValueError):
            scaled(k,p)


def test_only_buy_scaled_after_losses():
    for arm,(_,pct) in ARMS.items():
        k=scaled(.5,pct)
        rule=policy(arm,({4:-1,5:1},{5:k}))
        sell=rule(4,[(1,0,-10),(2,1,-1),(3,2,-1)])
        buy=rule(5,[])
        assert (sell.risk,sell.limit)==(.01,.25)
        assert (buy.risk,buy.limit)==pytest.approx((.01*k,.25*k))


def test_selection_requires_both_costs_and_buy_count():
    metrics={a+'/'+c:dict(net=100,dd=50,buy=40) for a in ARMS for c in COSTS}
    for c in COSTS:
        metrics[label(2,0)+'/'+c]['net']=9999
        metrics[label(.5,25)+'/'+c]['net']=150
        metrics[label(1,50)+'/'+c]['dd']=20
    metrics[label(2,0)+'/stress']['buy']=39
    metrics[label(0,0)+'/base']['net']=10000
    assert select(metrics)==dict(ratio=label(1,50),profit=label(.5,25))
    for m in metrics.values():
        m['buy']=39
    with pytest.raises(ValueError):
        select(metrics)
