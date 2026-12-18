import json

import pytest
from shadow import backtest_factory as lab, factory_source as src
from deployed.dashboard.backend import ai_monitor


def flat(n, start=0):
    return [[start+300*i,100.,100.1,99.9,100.,10] for i in range(n)]


@pytest.mark.parametrize('side',[-1,1])
def test_costs_and_conservative_same_bar(side):
    bars=flat(16)
    j,a=lab.trade('XAUUSD',bars,1,1,2,side)
    assert j==12 and a['extra']==.14 and a['net']==-.14
    bars[1][2:4]=[105,95]
    j,a=lab.trade('XAUUSD',bars,1,1,2,side)
    assert j==1 and a['net']==-1.52
    assert lab.trade('XAUUSD',flat(4),1,1,2,side) is None


def test_gap_stop_and_jpy_conversion():
    bars=flat(16)
    bars[2][1:5]=[90,91,89,90]
    assert lab.trade('XAUUSD',bars,1,1,2,1)[1]['net']==-10.14
    assert lab.trade('USDJPY',flat(16),1,1,2,-1)[1]['net']==-.16


def test_signal_before_execution_and_grid():
    assert len(lab.GRID)==len(set(lab.GRID))==24
    bars=flat(100)
    bars[59][2]=bars[59][4]=101
    a=lab.features(bars,12)['Rompimento',1]
    assert a[0][0]==60
    bars[60][2:5]=[1100,1,200]
    assert lab.features(bars,12)['Rompimento',1][0]==a[0]
    assert all(i>=60 for i,atr in a)


def test_duplicate_and_unclosed_candles(monkeypatch):
    monkeypatch.setattr(src,'SIZE',4)
    bars=flat(5)
    assert src.merge([bars[2:],bars[:3]],[],1500)==bars[1:]
    with pytest.raises(ValueError):
        src.merge([bars],[],1499)
    with pytest.raises(ValueError):
        src.merge([bars],flat(2)[:-1]+[[300,100,100,100,100,5]],1500)
    with pytest.raises(ValueError):
        src.merge([bars[1:]],bars[:1],1500)


def test_reserve_not_used_for_selection(monkeypatch):
    observed=[]
    def select(symbol,train):
        observed.append(train[-1][0])
        return [],[]
    monkeypatch.setattr(lab,'select',select)
    bars=flat(lab.SIZE)
    a=lab.bootstrap('BTCUSD',bars,6000000)
    bars[lab.SPLIT][4]=101
    b=lab.bootstrap('BTCUSD',bars,6000000)
    assert observed==[a['split']-300,b['split']-300]
    assert a['source']!=b['source']


def test_strategy_killer_gates():
    key='A'
    row=lambda t:dict(start=t,net=1.,extra=.1,fees=0)
    base=dict(symbol='BTCUSD',first=0,last=99,split=70,cut=100,
              validation={key:[row(t) for t in range(70,100)]},
              trials=[dict(model=key,net=30,dsr=.99,selected=True)])
    assert lab.summarize(base,{})['rows'][0]['status']=='watch'
    future={key:[row(t) for t in range(100,110)]}
    a=lab.summarize(base,future)['rows'][0]
    assert a['status']=='pass' and a['new_n']==10 and a['stress']==36
    base['trials'][0]['net']=-10
    assert lab.summarize(base,future)['rows'][0]['status']=='fail'


def test_daily_replay_and_locked_selection(tmp_path,monkeypatch):
    monkeypatch.setattr(lab,'STATE',tmp_path)
    cut=100*lab.DAY
    calls=[]
    def pull(s,at,cache):
        calls.append(at)
        return flat(lab.SIZE,at-300*lab.SIZE)
    first=lab.research('EURUSD',cut,cut+100,pull)
    assert lab.research('EURUSD',cut,cut+200,pull)==first
    second=lab.research('EURUSD',cut+lab.DAY,cut+lab.DAY+100,pull)
    assert calls==[cut,cut+lab.DAY] and second['since']==cut+100
    assert second['split']==first['split'] and len(second['trials'])==24
    assert len(list((tmp_path/'EURUSD').glob('base-*')))==1


def test_failed_asset_isolated_and_stale(tmp_path,monkeypatch):
    monkeypatch.setattr(lab,'FEED',tmp_path/'factory.json')
    monkeypatch.setattr(ai_monitor,'FEED',tmp_path)
    def research(s,*args):
        if s=='BTCUSD':
            raise ValueError('no bars')
        return dict(symbol=s,rows=[dict(status='pass')],trials=[])
    monkeypatch.setattr(lab,'research',research)
    with pytest.raises(SystemExit):
        lab.run(100)
    d=json.loads(lab.FEED.read_bytes())
    assert d['errors']==['BTCUSD'] and len(d['assets'])==4
    assert ai_monitor.report(7,d['at']+27*3600)['factory']['assets'][0]['rows'][0]['status']=='stale'
