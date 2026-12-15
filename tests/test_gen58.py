import numpy as np
import pytest

from gen58 import DAY, drawdowns, history, indices, mc, observation, paths, streaks


def deals(values):
    return [dict(at=i,close_at=i,net=v,side=1) for i,v in enumerate(values)]


def test_episode_from_first_low_to_recovery_and_censored_tail():
    p = [(DAY*i,v) for i,v in enumerate([100,100,80,80,90,100,150,120])]
    d = drawdowns(p,10*DAY)
    assert d['largest_pct']['peak']==DAY
    assert d['largest_pct']['recovered']==DAY*5
    assert d['largest_pct']['underwater']==4 and d['largest_pct']['from_low']==3
    assert d['ongoing']==d['deepest'] and d['ongoing']['recovered'] is None
    assert d['ongoing']['underwater']==4
    assert d['deepest']['depth']==30


def test_exit_ties_and_largest_money_loss():
    book=deals([-1,-2,1,-2,-2,0,-60])
    book[2]['close_at']=book[1]['close_at']
    s=streaks(book)
    assert s['minimum']==2 and s['maximum']==3 and s['ambiguous']==1
    assert s['worst']['loss']==60 and s['longest']['n']==2
    assert streaks([])['longest']['n']==0


def test_blocks_stay_inside_year_and_reproducible():
    d=indices([12,9],10,4,100,99)
    assert d.shape==(10,100)
    assert np.array_equal(d,indices([12,9],10,4,100,99))
    for block in (d[:4],d[4:8],d[8:]):
        assert np.all(np.diff(block,axis=0)==1)
        assert np.all((block[0]<12)==(block[-1]<12))
    with pytest.raises(ValueError):
        indices([5,12],30,7,100,100)


def test_prior_peak_and_intraday_damage():
    series = np.array([observation([100,130,125],deals([-2,-1])),
                       observation([125],[]),
                       observation([125,90,150,140],deals([-1,1,-1]))])
    net,dd,loss,wait=paths(series,np.array([[0],[1],[2]]))
    assert net[0]==pytest.approx(4000)
    assert dd[0]==pytest.approx(100*(1-90/130))
    assert loss[0]==3 and wait[0]==3
    # Intraday high after an earlier low must not count as a prior peak.
    a=observation([100,70,200,180],[])
    assert paths(np.array([a]),np.array([[0]]))[1][0]==pytest.approx(30)


def test_declining_path_and_boundary_runs():
    data=np.array([observation([100,99],deals([-1]))]*10)
    result=mc([data],12,3,58,count=20)
    assert result['negative']==100 and result['dd10']==100
    assert result['dd20']==0 and result['streak']==[12]*3
    assert result['net'][0]==round(10000*(.99**12-1),2)


def test_trade_exit_and_equity_across_month_boundary():
    start=1738281600  # Jan 31, 2025 UTC
    trace=[(start,10000,9990,9990),(start+DAY,9990,9980,9980)]
    tr=dict(at=start,close_at=start+DAY,legs=[dict(spread=1,commission=0,slippage=0,swap=0)],
            net=-20,side=1)
    stats,_=history([tr],trace,start,start+2*DAY,dict(net=-20,n=1,cost=1,dd=20,dd_pct=.2,gaps=0))
    assert [m['net'] for m in stats['months']]==[0,-20]
    assert [m['equity_change'] for m in stats['months']]==[-10,-10]
