import sys
from pathlib import Path

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployed/dashboard/backend'))
from strategy_alerts import report, summarize


def score(values):
    return summarize('F',[(100+i,i,x,100) for i,x in enumerate(values)])


def projection(values):
    trades = [dict(at=i*3600,close_at=i*3600,net=x,risk=100) for i,x in enumerate(values)]
    stamp = 3600*len(values)
    arms = {k:dict(trades=[],closed=0,realized=0) for k in ['F','SELL','E']}
    arms['F']=dict(trades=trades,closed=len(values),realized=sum(values))
    study=dict(start=0,until=720*3600,stamp=stamp,seen=stamp+80,missed=0,arms=arms)
    selector=dict(start=0,stamp=stamp,closed=len(values),net=sum(values)/4,log=[
        dict(at=t['at'],arm='F',end=t['close_at']+900,weight=25,net=t['net']/4) for t in trades])
    return dict(now=stamp+90,phase='ok',study=study,selector=selector,tick={})


def test_warmup_no_trend_and_no_repeated_alert():
    row, events=score([10]*10+[-10]*4)
    assert row['prior'] is None and len(events)==1
    assert events[0]['rule']=='streak' and events[0]['start']==112
    row, events=score([10]*10+[-10]*5+[0])
    assert len(events)==1 and events[0]['maximum']==2 and events[0]['resolved']==115
    assert not row['level']


@pytest.mark.parametrize('prior,expected',[(14,0),(15,1),(40,2)])
def test_drop_threshold_and_negative_mean(prior,expected):
    row,events=score([prior]*10+[-10,0,-20,0,-20])
    assert row['level']==expected
    assert len(events)==bool(expected)
    assert not score([200]*10+[10]*5)[1]


def test_peak_drawdown_and_recovery():
    row, events=score([1000,-220,-330,400])
    assert events[0]['maximum']==2 and events[0]['rule']=='drawdown'
    assert events[0]['resolved']==103 and row['dd']==pytest.approx(150/110)
    assert not row['level']


def test_same_bar_has_one_equity_observation():
    row, events=summarize('F',[(200,1,-600,100),(200,2,600,100)])
    assert row['dd']==0 and events==[]


def test_realized_only_and_risk_scaling_for_selector():
    d=projection([50]*10+[-20]*5)
    d['study']['arms']['F']['trades'].append(dict(at=15*3600,net=-6000,risk=100))
    out=report(d)
    assert len(out['rows'])==4 and len(out['alerts'])==4
    f, _, _, selector=out['rows']
    assert f['recent']==selector['recent']==-.2 and f['prior']==selector['prior']==.5
    assert f['closed']==15 and f['dd']>selector['dd']
    assert report(d)==out
    d['selector']['log'][0]['net']=123
    assert len(report(d)['rows'])==3 and len(report(d)['issues'])==1


def test_feed_failure_and_grace():
    d=projection([-5]*3)
    d['selector']=None
    assert report(d)['pending'] and not report(d)['issues']
    d['now']+=200
    assert not report(d)['pending'] and len(report(d)['issues'])==1
    d['now']+=2000
    out=report(d)
    assert not out['rows'] and not out['alerts'] and out['issues']
    d['phase']='done'
    assert report(d)['alerts']
    d['phase']='stale'
    assert not report(d)['rows']


def test_bad_trade_isolated():
    d=projection([10])
    d['study']['arms']['F']['trades'][0]['risk']=0
    out=report(d)
    assert [r['arm'] for r in out['rows']]==['SELL','E']
    assert len(out['issues'])==2
