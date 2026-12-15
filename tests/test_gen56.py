from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from gen5 import Market
from gen56 import PLANS, Plan, replay


def flat():
    spec = dict(point=.001, swap_long=0, swap_short=0, swap_rollover3days=1,
                volume_max=5., volume_min=.01, trade_stops_level=0, trade_freeze_level=0)
    return Market(3600+np.arange(6)*900,
                  np.tile([50000.,50001.,49999.,50000.,0.], (6,1)),900,spec,0.,0.)


def run(tape, sides, plan, atr=500.):
    rows = pd.DataFrame(dict(side=sides, at_s=tape.times[:len(sides)], atr=atr))
    return replay(rows,tape,int(tape.times[-1])+900,plan)


def test_experiments_are_separate():
    for plan in PLANS.values():
        assert sum([plan.risk != .003, plan.limit != .25, plan.slots != 1]) <= 1
    with pytest.raises(ValueError):
        Plan(limit=1.5)


def test_cap_blocks_extra_risk_and_rounds_down():
    tape = flat()
    for name in ('BASE','R50','R100','R150','R200'):
        s,t = run(tape,[1],PLANS[name],100.)
        assert t[0]['qty']==.05 and s['limited']==1
    assert run(tape,[1],PLANS['E50'],100.)[1][0]['qty']==.10
    assert run(tape,[1],PLANS['E100'],100.)[1][0]['qty']==.15
    assert run(tape,[1],PLANS['E10'],100.)[1][0]['qty']==.02
    assert run(tape,[1],PLANS['BASE'],560.)[1][0]['qty']==.02


def test_shared_cap_and_no_opposite_netting():
    tape = flat()
    s,t = run(tape,[1,-1,1],PLANS['TWO'])
    assert [r['qty'] for r in t] == [.03,.02]
    assert s['max_exposure']==25 and s['overlaps']==s['opposite']==s['busy']==1
    assert t[1]['balance']==10000 and t[1]['reserved']==1500
    s,t = run(tape,[1,-1,1],PLANS['SAME'])
    assert s['direction']==1 and s['opposite']==0 and s['overlaps']==1
    assert [r['side'] for r in t]==[1,1]
    assert run(tape,[1,1],PLANS['TWO'],100.)[0]['no_room']==1


def test_drawdown_synchronized_open_positions():
    tape = flat()
    tape.quotes[2]=[50000,50000,49900,49900,0]
    tape.quotes[3]=[49900,50000,49900,50000,0]
    assert run(tape,[1,1],PLANS['TWO'])[0]['dd']==5
    assert run(tape,[1,-1],PLANS['TWO'])[0]['dd']==1
    assert run(tape,[1,1],PLANS['BASE'])[0]['dd']==3


def test_exit_on_entry_bar_cannot_release_credit_or_slot():
    tape = flat()
    tape.quotes[1]=[50000,51600,50000,51500,0]
    tape.quotes[2:]=[51500,51500,51500,51500,0]
    s,t = run(tape,[1,1,1],PLANS['BASE'])
    assert t[0]['close_at']==tape.times[1]
    assert s['busy']==1 and t[1]['at']==tape.times[2]
    assert t[1]['balance']==10045
    _,t = run(tape,[1,1],PLANS['TWO'])
    assert t[1]['balance']==10000 and t[1]['reserved']==1500


def test_commission_and_slip_charged_to_both_positions():
    tape = replace(flat(),fee=6.,slip=2.)
    s,t = run(tape,[-1,1],PLANS['TWO'])
    assert s['n']==2 and s['overlaps']==1
    assert s['net']==-s['cost']==round(-10*sum(r['qty'] for r in t),2)
