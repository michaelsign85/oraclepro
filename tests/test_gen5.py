import numpy as np
import pandas as pd
import pytest

from gen5 import CAPITAL, HOUR, Market, read_frame, replay, rollover, signals, choose, FAMILIES, DIRECTIONS


SPEC = dict(trade_contract_size=1, currency_profit='USD', swap_mode=5,
            trade_tick_size=.001, point=.001, volume_min=.01, volume_max=5.,
            volume_step=.01, trade_stops_level=20000, trade_freeze_level=0,
            swap_long=-17.59, swap_short=-17.59, swap_rollover3days=1)


def tape(rows, stress=False):
    index = pd.date_range('2026-01-01', periods=len(rows), freq='h', tz='UTC')
    frame = pd.DataFrame(rows, columns='open high low close spread'.split(), index=index)
    return Market.make(frame, SPEC, HOUR, stress)


@pytest.mark.parametrize('side',[1,-1])
def test_costs_flat_and_sizing(side):
    q = tape([[50000,50000,50000,50000,2424]]*3, True)
    t = q.trade(q.times[1], side, 100, CAPITAL, q.times[-1]+HOUR)
    assert t['net'] == pytest.approx(-35*t['qty'])
    assert t['spread'] == pytest.approx(25*t['qty'])
    assert t['risk'] <= 30 and t['qty']*t['entry'] <= 2500
    assert q.bracket(50000, side, 25, 10, CAPITAL) is None
    assert q.bracket(50000, side, 25, 3000, CAPITAL) is None


@pytest.mark.parametrize('side',[1,-1])
def test_conflict_gap_and_previous_spread(side):
    first = [50000,50000,50000,50000,2424]
    q = tape([first, [50000,51000,49000,50000,20000]])
    t = q.trade(q.times[1], side, 100, CAPITAL, q.times[-1]+HOUR)
    assert t['reason']=='SL'
    assert t['spread']==pytest.approx(2.424*t['qty'])
    assert t['net']==pytest.approx(-t['risk'])
    price = 50000-side*800
    q = tape([first,first,[price,price,price,price,2424]])
    t = q.trade(q.times[1], side, 100, CAPITAL, q.times[-1]+HOUR)
    assert t['reason']=='SL' and t['net'] < -t['risk']


def test_short_target_needs_ask():
    q = tape([[50000,50000,50000,50000,2424],[50000,50000,49699,50000,2424]])
    t = q.trade(q.times[1],-1,100,CAPITAL,q.times[-1]+HOUR)
    assert t['reason']=='END'
    q.quotes[1,2] = 49697
    t = q.trade(q.times[1],-1,100,CAPITAL,q.times[-1]+HOUR)
    assert t['reason']=='TP' and t['net']==pytest.approx(300*t['qty'])


def test_rollover_utc_boundary():
    t = int(pd.Timestamp('2026-01-05 22:00Z').timestamp())
    assert rollover(t-900,t,50000,.04,-17.59,SPEC)==pytest.approx(-17.59/36000*2000*3)
    assert rollover(t,t+900,50000,.04,-17.59,SPEC)==0


def test_directions_one_position_and_drawdown():
    q = tape([[50000,50000,50000,50000,2424]]*4)
    rows = pd.DataFrame(dict(at_s=q.times[1:3],side=[1,-1],atr=[100.,100.],
                             ev=[1.,.99],rule=['BREAKOUT']*2))
    def run(d,a):
        return replay(rows,q,q.times[0],q.times[0]+86400,'BREAKOUT',d,a)[0]
    both = run('BOTH','CONTROL')
    assert both['n']==1 and both['buy']==1 and both['dd']==-both['net']
    assert run('SELL','CONTROL')['n']==1 and run('SELL','EV')['n']==0


def test_mirror_and_closed_candles():
    index = pd.date_range('2025-01-01',periods=500,freq='h',tz='UTC',name='time')
    c = np.random.default_rng(8).normal(size=len(index)).cumsum()+50000
    df = pd.DataFrame(dict(open=c,close=c,high=c+.2,low=c-.2,volume=50),index=index)
    r = signals(df)
    assert set(r.side)=={-1,1}
    at = r.index[8]
    df.loc[at-pd.Timedelta(hours=1):,'close'] += 1000
    pd.testing.assert_frame_equal(r.loc[:at],signals(df).loc[:at])


def test_invalid_archive():
    with pytest.raises(ValueError):
        read_frame(dict(columns=['time','open','high','low','close','spread'],
                        rows=[[0,100,50,10,50,20]]),3600)


def test_selection_requires_two_scenarios():
    stats = {f'{rule}/{side}/{arm}/{cost}':dict(n=0,net=0)
             for rule in FAMILIES for side in DIRECTIONS for arm in ('CONTROL','EV')
             for cost in ('base','stress')}
    k = 'BREAKOUT/BUY/EV/'
    stats[k+'base'] = dict(n=40,net=4,dd=3,gaps=0,p05=1,delta05=1)
    assert choose(stats)=='CASH'
    stats[k+'stress'] = stats[k+'base'].copy()
    assert choose(stats)=='BREAKOUT/BUY'
    stats[k+'stress']['delta05'] = 0.
    assert choose(stats)=='CASH'
