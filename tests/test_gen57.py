import pytest
from gen57 import GRID, PLANS, pick, fingerprint
from gen56 import PLANS as SINGLE


def scores():
    return {name+'/'+cost:dict(net=100,dd=100) for name in GRID for cost in ('base','stress')}


def test_full_grid_and_shared_limit():
    assert len(GRID)==40 and len(PLANS)==41 and PLANS['BASE']==SINGLE['BASE']
    assert {(p.risk, p.limit, p.slots) for p in GRID.values()}=={
        (r,e,s) for r in (.005,.0075,.01,.015,.02) for e in (.25,.5,.75,1.) for s in (1,2)}
    assert all(not p.same_side for p in GRID.values())


def test_selections_are_independent():
    table = scores()
    table['R100E50P2/stress'] = dict(net=500,dd=800)
    table['R75E50P1/base'] = dict(net=250,dd=40)
    table['R75E50P1/stress'] = dict(net=170,dd=50)
    table['R200E100P2/base'] = dict(net=900,dd=30)
    assert pick(table)==dict(profit='R100E50P2',recovery='R75E50P1')


def test_ties_prefer_lower_dd_then_smaller_limits():
    table = scores()
    assert set(pick(table).values())=={'R50E25P1'}
    table['R50E25P1/base']['dd']=150
    assert set(pick(table).values())=={'R50E25P2'}
    table['R50E25P2/base']['dd']=0
    with pytest.raises(ValueError):
        pick(table)


def test_equivalent_paths_ignore_budget_labels():
    trade = dict(at=3,side=-1,qty=.02,entry=200,initial=220,target=170,close_at=6,
                 legs=[dict(price=180,reason='TIME')],net=.4)
    assert fingerprint([trade])==fingerprint([dict(trade,limited=True)])
    assert fingerprint([trade])!=fingerprint([dict(trade,qty=.03)])
