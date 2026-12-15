import numpy as np
import pandas as pd
import pytest

from gen5 import CAPITAL, Market
from gen52 import run_trade
from gen54 import conditions, gates, indicators, smooth


def bars():
    index = pd.date_range('2025-01-01', periods=800, freq='h', tz='UTC')
    close = np.arange(2000., 1200., -1.)
    return pd.DataFrame(dict(high=close+1., low=close-1., close=close), index=index)


def test_thresholds_independent_and_missing_fail_closed():
    data = pd.DataFrame(dict(fast=[1,2,2,np.nan], slow=[2,2,1,2],
                             relative=[1,2,1,np.nan], median=[1,1,2,1],
                             adx=[24.99,0,25,np.nan]))
    assert conditions(data).values.tolist() == [
        [True,False,False], [False,True,False], [False,False,True], [False,False,False]]


def test_seed_warmup_and_gap_reset():
    s = smooth(pd.Series([1.,2.,3.,6.,np.nan,7.,8.,9.]), 3, 1/3)
    np.testing.assert_allclose(s, [np.nan,np.nan,2.,10/3,np.nan,np.nan,np.nan,8.])
    data = bars()
    v = indicators(data)
    assert v.adx.iloc[-1] == 100
    assert v.relative.iloc[-1] == pytest.approx(2/data.close.iloc[-1])
    assert v['median'].iloc[-1] == pytest.approx(v.relative.iloc[-721:-1].median())
    data.iloc[-1] = np.nan
    assert not conditions(indicators(data)).iloc[-1].any()


def test_h1_gate_not_available_before_close():
    data = bars()
    data.iloc[-1] = [100000,99998,99999]
    start = int(data.index[-1].timestamp())
    f = gates(data)
    assert f['TREND'](start+3599)
    assert not f['TREND'](start+3600)
    assert not f['TREND'](start+7200)
    pd.testing.assert_frame_equal(indicators(data).iloc[:-1], indicators(data.iloc[:-1]))


def falling_market():
    spec = dict(point=.001, swap_long=0, swap_short=0, swap_rollover3days=1,
                volume_max=5., volume_min=.01, trade_stops_level=20000, trade_freeze_level=0)
    return Market(np.arange(4)*900+3600, np.array([
        [50000,50005,49770,49778,2],
        [49778,49800,49750,49758,2],
        [49758,49780,49730,49738,2],
        [49738,50000,49725,49998,2],
    ], dtype=float), 900, spec, 0., 0.)


def test_wait_for_confirmation_and_keep_trailing_afterwards():
    seen = []
    def gate(close):
        seen.append(close)
        return close == 5400
    t = run_trade(falling_market(),3600,-1,100,CAPITAL,7200,'TRAIL',sell_gate=gate)
    assert seen == [4500,5400]
    assert t['updates'] == [[4500,49860.],[5400,49840.]]
    assert t['legs'][0]['reason'] == 'TRAIL'
    assert t['net'] == pytest.approx(.05*160)


def test_gate_off_reproduces_original_and_gate_on_reproduces_trailing():
    m = falling_market()
    for side in (1,-1):
        for allow in (False,True):
            arm = 'TRAIL' if allow or side == 1 else 'ORIGINAL'
            expected = run_trade(m,3600,side,100,CAPITAL,7200,arm)
            actual = run_trade(m,3600,side,100,CAPITAL,7200,'TRAIL',sell_gate=lambda _:allow)
            assert expected == actual
