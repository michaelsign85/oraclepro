from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from v100_gen12 import accept, Lab, sessions, replay


def test_sell_filters_are_independent():
    assert not accept('H1',True,False,True,.90)
    assert accept('free',True,True,False,.50)
    assert accept('penalty',True,True,False,.75)
    assert not accept('penalty',True,True,True,.74)
    assert accept('M15',True,False,False,.60)
    assert not accept('M15',False,True,True,.70)
    assert accept('both',False,True,False,.50)
    assert not accept('both',True,True,True,.90)
    assert accept('M1',True,True,True,.50)
    assert not accept('M1',True,False,False,.80)
    assert not accept('sellEither',True,False,True,.90)
    assert not accept('sellEither',False,True,True,.90)


def test_weekend_and_discontinuity():
    s=replay.epoch('2026-11-14T04:00:00')
    rows=[[s-60],[s],[s+60],[s+180],[s+48*3600]]
    assert list(sessions({'bars':{'M1':{'rows':rows}}}))==[(s,s+120),(s+180,s+240)]


def test_protection_window_does_not_count_prior_weekend_or_flat_trades():
    lab=Lab('H1',0,{})
    trades=[{'closed':t,'net':v} for t,v in zip([1,100001,100002,100003],[-1,-1,0,-1])]
    assert lab.allowed(100004,trades)
    trades.append({'closed':100010,'net':-1})
    assert not lab.allowed(103609,trades)
    assert lab.allowed(103610,trades)
    trades.append({'closed':103700,'net':2})
    assert lab.allowed(103701,trades)
