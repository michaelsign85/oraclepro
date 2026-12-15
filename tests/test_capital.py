import json
import random
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest

from shadow import capital_read

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployed/dashboard/backend'))
import capital


def demo():
    return dict(at=123,day=0,execution=False,
        account=dict(balance=9865.83,equity=9865.83,profit=0,margin=0,margin_free=9865.83),
        ledger=[dict(net=20.96,gold=False)],positions=[],pending=0,gold_daily=3,
        instruments={s:dict(rate=1.5,auto=False,group='Forex') for s in ('EURUSD','GBPUSD','USDJPY')},
        limits=dict(daily_loss=5,total=8,per_symbol=2))


def position(**overrides):
    return {**dict(symbol='EURUSD',bot=False,qty=.1,side=0,stop=1.05,floating=-15,
                   risk=36.,gross=11000,issue=None),**overrides}


def test_joint_allocation_conserves_daily_budget():
    d=capital.allocate(demo())
    assert (d['limit'],d['reference'],d['requested'],d['allocated'])==(49224,984487,88788,49224)
    assert [r['per_entry'] for r in d['rows']]==[8204]*3
    assert not d['execution']
    d=capital.allocate(demo(),{'EURUSD':1},100)
    assert d['allocated']==14798 and d['remaining']==34326


def test_remaining_from_current_not_entry():
    s=demo()
    s['positions']=[position()]
    s['account'].update(profit=-35,equity=9830.83)
    d=capital.allocate(s,buffer=500)
    assert d['risk']==3600 and d['pnl']==-1404 and d['gross']==1100000
    assert d['budget']==49224-1404-3600-500
    assert d['rows'][0]['slots']==1 and d['slots']==7
    assert capital.allocate(s,{'EURUSD':2})['allocated']==0


def test_conservative_rounding_and_profile():
    s=demo()
    s['positions']=[position(risk=1.001)]
    d=capital.allocate(s)
    assert d['risk']==101
    s['limits']['total']=2
    assert capital.allocate(s,{'GBPUSD':1,'USDJPY':1})['allocated']==0
    with pytest.raises(ValueError):
        capital.allocate(s,{'other':1})


@pytest.mark.parametrize('case',['no-sl','pending','daily','margin','reserve','unpriced'])
def test_suspension(case):
    s=demo()
    if case=='no-sl':s['positions']=[position(stop=0,risk=None)]
    if case=='unpriced':s['positions']=[position(risk=None)]
    if case=='pending':s['pending']=1
    if case=='daily':s['account']['profit']=-513.20
    if case=='margin':s['account']['margin_free']=0
    result=capital.allocate(s,buffer=49224 if case=='reserve' else 0)
    assert result['issues'] and result['allocated']==result['budget']==0


def test_gold_limit_never_increases_budget():
    s=demo()
    s['instruments']['XAUUSD']=dict(group='Ouro',rate=.5,auto=True)
    s['ledger']=[dict(net=-290,gold=True),dict(net=310.96,gold=False)]
    d=capital.allocate(s,{'XAUUSD':2})
    assert d['rows'][-1]['gold_left']==534 and d['allocated']==534


def test_order_calc_profit_from_current_both_sides():
    for side,sl in [(0,99),(1,101)]:
        p=dict(symbol='BTCUSD',price_current=100,type=side,sl=sl,volume=.3,magic=1,profit=3,swap=-1)
        with patch.object(capital_read,'read',side_effect=[{'trade_contract_size':1,'currency_profit':'USD'},-.3]) as read:
            result=capital_read.open_risk(p,1,{'BTCUSD'})
            read.assert_called_with('order_calc_profit',side,'BTCUSD',.3,100,sl)
            assert result['risk']==.3 and result['floating']==2
    with pytest.raises(ValueError):
        capital_read.read('order_send',{})


def test_random_scenarios():
    rng=random.Random(518)
    for _ in range(2000):
        s=demo()
        s['account']['profit']=rng.randint(-700,700)
        s['positions']=[position(risk=rng.randint(1,300))]
        s['limits']['daily_loss']=rng.choice([.1,1,2.5,5,10])
        d=capital.allocate(s,{sym:rng.randrange(3) for sym in s['instruments']},rng.randrange(10000))
        assert d['allocated']==sum(r['count']*r['per_entry'] for r in d['rows'])
        assert all(0<=r['per_entry']<=r['unit'] for r in d['rows'])
        assert 0<=d['allocated']<=d['budget']<=d['limit']
        if d['allocated']:
            assert d['allocated']+d['buffer']+d['risk']+max(-d['pnl'],0)<=d['limit']


def test_expired_and_new_day(tmp_path,monkeypatch):
    source=tmp_path/'capital.json'
    monkeypatch.setattr(capital,'SOURCE',source)
    now=int(time.time())
    for at,day in [(now,now-86400),(now-90,now-300),(now+10,now-300)]:
        source.write_text(json.dumps({**demo(),'at':at,'day':day}))
        with pytest.raises(ValueError):
            capital.read_snapshot({})
