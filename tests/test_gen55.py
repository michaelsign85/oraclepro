import numpy as np
import pandas as pd
import pytest

from gen5 import CAPITAL, Market
from gen52 import run_trade
from gen55 import PARAMS, REFERENCE, pick, stitch, period_info


def market(seconds=60):
    spec = dict(point=.001, swap_long=0, swap_short=0, swap_rollover3days=1,
                volume_max=5., volume_min=.01, trade_stops_level=20000, trade_freeze_level=0)
    t = 3600 + np.arange(18)*seconds
    quotes = np.tile([49880.,49890.,49848.,49858.,2.], (len(t), 1))
    quotes[0] = [50000.,50010.,49848.,49858.,2.]
    quotes[-1] = [49860.,50000.,49848.,49998.,2.]
    return Market(t, quotes, seconds, spec, 0., 0.)


def trade(tape, rule, side=-1):
    return run_trade(tape,3600,side,100,CAPITAL,int(tape.times[-1])+tape.seconds,
                     'TRAIL' if side==-1 else 'ORIGINAL',sell_trail=rule)


def test_exact_grid_and_original_controls():
    assert len(PARAMS)==17 and len(set(PARAMS.values()))==17
    assert PARAMS[REFERENCE]==(1.,.5)
    for seconds in (60,300,900):
        tape = market(seconds)
        assert trade(tape,None) == trade(tape,(1.,.5,seconds))
        assert trade(tape,None,1) == trade(tape,(.5,.25,seconds),1)


@pytest.mark.parametrize('cadence',[60,300,900])
def test_activation_after_completed_boundary(cadence):
    tape = market()
    t = trade(tape,(.5,.25,cadence))
    assert t['updates']==[[3600+cadence-60,49910.]]
    assert t['net']==pytest.approx(90*.05)
    assert not trade(tape,(.75,.25,cadence))['updates']


def test_early_activation_can_leave_loss():
    t = trade(market(),(.5,1.,60))
    assert t['updates'][0][1] == 50060
    assert t['updates'][0][1] > t['entry']


def test_old_stop_can_execute_before_next_update():
    tape = market()
    tape.quotes[1,1]=50200
    assert trade(tape,(.5,.25,60))['net']>0
    assert trade(tape,(.5,.25,300))['net']<0
    with pytest.raises(ValueError):
        trade(market(300),(.5,.5,60))


def test_validation_requires_both_cost_scenarios():
    rows = {k+'/'+c:dict(net=80,dd=50) for k in PARAMS for c in ('base','stress')}
    rows['A50D25/stress']['net']=100
    rows['A75D75/stress']['net']=90
    assert pick(rows)=='A50D25'
    rows['A50D25/base']['dd']=51
    assert pick(rows)=='A75D75'
    rows['A75D75/base']['net']=79
    assert pick(rows)==REFERENCE


def test_stitch_rejects_revision_and_window_requires_preceding_quote():
    index = pd.date_range('2026-01-01',periods=4100,freq='min',tz='UTC')
    frame = pd.DataFrame(dict(open=np.arange(4100)),index=index)
    joined, n = stitch(frame.iloc[:4050],frame.iloc[50:])
    assert n==4000 and len(joined)==4100
    start = int(index[0].timestamp())
    with pytest.raises(ValueError):
        period_info(frame,start,start+3600,60,300)
    other = frame.copy()
    other.iloc[50,0] = 0
    with pytest.raises(ValueError):
        stitch(frame,other)
