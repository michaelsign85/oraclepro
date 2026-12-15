from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from gen5 import Market
from gen56 import replay
from gen59 import PLAN, Policy, efficiency, paired


def budgets(name, values):
    policy = Policy(name,{})
    return [policy(i,[(i,i-1,x)]) for i,x in enumerate(values)]


def test_half_only_after_completed_losses_and_flat_reset():
    seq = [-1,-1,-1,0,-1,-1,1]
    assert [p.limit for p in budgets('HALF2',seq)] == [.5,.25,.25,.5,.5,.25,.5]
    assert [p.limit for p in budgets('HALF3',seq)] == [.5,.5,.25,.5,.5,.5,.5]
    assert budgets('RISK2',seq)[1]==replace(PLAN,risk=.01)
    with pytest.raises(ValueError):
        Policy('BASE',{})(8,[(9,0,-50)])


def test_dd_uses_realized_high_and_recovers():
    seq = [1000,-330,-330,31,630]
    assert [p.limit for p in budgets('DD',seq)] == [.5,.375,.25,.375,.5]


def test_ramp_restores_only_after_positive_closes():
    seq = [-1,-1,0,1,-1,1,1,-1]
    assert [p.limit for p in budgets('RAMP',seq)] == [.5,.25,.25,.375,.25,.375,.5,.5]


@pytest.mark.parametrize('hours',[12,24,48])
def test_pause_starts_at_settlement_and_expires_without_new_signals(hours):
    p = Policy('PAUSE'+str(hours),{})
    deadline = 3+hours*3600
    assert p(100,[(1,0,-1),(2,1,-1),(3,2,-1)]) is None
    assert p(deadline-1,[]) is None
    assert p(deadline,[])==PLAN
    assert p(deadline+1,[(deadline,7,-3)])==PLAN


def test_regime_excludes_current_bar_and_missing_history():
    ix = pd.date_range('2025-01-01',periods=27,freq='h',tz='UTC')
    f = pd.DataFrame({'close':np.arange(27,dtype=float)},index=ix)
    f.iloc[25,0]=0
    p = Policy('TREND',efficiency(f))
    assert [p(t,[]) for t in ix.as_unit('s').asi8[-3:]]==[None,PLAN,None]


def test_sizing_is_causal_when_two_stops_occur_together():
    spec = dict(point=.001,swap_long=0,swap_short=0,swap_rollover3days=1,
                volume_max=5.,volume_min=.01,trade_stops_level=0,trade_freeze_level=0)
    times = 3600+np.arange(8)*900
    quotes = np.tile([50000.,50001.,49999.,50000.,0.],(8,1))
    quotes[2,2]=45000
    tape = Market(times,quotes,900,spec,0.,0.)
    rows = pd.DataFrame(dict(at_s=times[:4],side=1,atr=[1800.,1800.,500.,500.]))
    _,t = replay(rows,tape,int(times[-1])+900,PLAN,policy=Policy('HALF2',{}))
    assert [r['at'] for r in t]==[times[0],times[1],times[3]]
    assert [r['exposure_cap'] for r in t]==[.5,.5,.25]
    assert [r['qty'] for r in t]==[.05,.05,.04]


def test_paired_samples_use_exact_horizon_and_identical_days():
    fixed = paired(np.ones(365),28,59,count=500)
    assert fixed['p05']==fixed['p95']==fixed['delta']==365
    x = np.arange(348)-180
    a,b = paired(x,7,5,count=300),paired(-x,7,5,count=300)
    assert a['p05']==-b['p95'] and a['p95']==-b['p05']
