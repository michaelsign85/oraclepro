import numpy as np
import pytest

from gen517 import ARMS, VARIANTS, CASES, COSTS, choose, policy, context
from gen517_mc import comparison, monte, export


def test_crossed_design():
    assert [CASES[a] for a in VARIANTS]==[
        (rule,vol,early) for rule in ('NEUTRAL','RECOVER')
        for vol,early in [(True,False),(False,True),(True,True)]]


@pytest.mark.parametrize('a',list('ABCDEF'))
def test_controls_are_orthogonal(a):
    counter,vol,early=CASES[a]
    ctx=context('VOL' if vol else 'BE50',{0:1,1:-1,2:1,3:1,4:-1},{0:.8,2:.9,3:1.})
    trial=policy(a,ctx)
    assert (trial(3,[]) is None)==vol
    cap=trial(4,[(1,0,-2.),(2,1,0.),(3,2,-2.),(4,3,-3.)] if not vol else
              [(1,0,-2.),(2,1,0.),(3,2,-2.),(4,1,-3.)])
    assert cap.risk==(.01 if counter=='NEUTRAL' else .02)
    assert early==(a in 'BCEF')


def test_selection_uses_worst_case_over_both_costs():
    results={a+'/'+c:dict(net=1,dd_pct=4) for a in ARMS for c in COSTS}
    results['A/base']['net']=100
    results['A/base']['dd_pct']=1
    for c in COSTS:
        results['E/'+c]['net']=2
        results['C/'+c]['dd_pct']=2
        results['VOL/'+c]=dict(net=10000,dd_pct=.001)
    assert choose(results)==dict(profit='E',drawdown='C')


def test_joint_probability_needs_two_improvements():
    n=np.array([2.,0.,1.,1.])
    risk=np.array([1.,1.,2.,3.])
    p=comparison((n,None,risk),(np.zeros(4),None,np.full(4,2.)))
    assert (p['more'],p['lower'],p['both'])==(75.,50.,25.)


def test_matched_draws_and_reproducibility():
    obs=np.array([[1.01,1.02,.99,.02,.001],[.99,1.,.99,.01,.001]]*4)
    s={('2025',a+'/'+c):obs for a in ARMS for c in COSTS}
    runs=[('2025',2)]
    result=monte(s,runs,50)
    assert result==monte(s,runs,50)
    rows=list(export(result))
    assert len(rows)==18
    for row in rows:
        assert row['delta95']==row['delta05']==row['both_vs_be']==0.
        assert row['cost_p50']>0.
