"""No live terminal is imported by this suite."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'deployed/pilot'),str(ROOT/'deployed/pilot/engine')]
from test_bull_bear import executor, NOW, TICK
from modules import head_trader as ht
from shadow import head_history
from oracle_runtime import DEFAULT
from test_risk_wall import pos, pair

SYM='EURUSD'
MODEL='CNN-GRU example'


def snapshot(n=6,net=2,status='watch'):
    return dict(at=NOW,pending=0,rows=[dict(symbol=SYM,model=MODEL,n=n,net=net,status=status,
                                           recent=None,prior=None)])


def setup(tmp_path,monkeypatch,net=2):
    ex,broker=executor(monkeypatch,tmp_path)
    a=NS(equity=10000,currency='USD',login=41356269,server='Deriv-Demo',trade_mode=0)
    mt=NS(account_info=Mock(return_value=a),positions_get=Mock(return_value=[]),
          orders_get=Mock(return_value=[]),history_deals_get=Mock(return_value=[]),
          order_calc_profit=Mock(return_value=-100))
    monkeypatch.setattr(ht,'load_runtime',lambda p:DEFAULT)
    head=ht.HeadTrader(mt,tmp_path,{SYM:MODEL},lambda:NOW)
    head.history.parent.mkdir()
    head.history.write_text(json.dumps(snapshot(net=net)))
    head.observe(SYM,'BUY',NOW,MODEL,'test','BUY')
    ex.head_trader=head
    return ex,broker,head


def test_history_scope_and_isolation():
    src=snapshot()
    with pytest.raises(ValueError):
        head_history.summary(dict(scope='another account'))
    d=head_history.summary(dict(scope=head_history.sha256(b'41356269').hexdigest(),at=NOW,
                                pending=0,windows={'30':src},cache={'sensitive':1}))
    assert d==src
    with pytest.raises(ht.wall.Block):
        ht.performance(d,SYM,'other',NOW)
    with pytest.raises(ht.wall.Block):
        ht.performance(d,'GBPUSD',MODEL,NOW)


def test_small_sample_and_negative_turn():
    d=snapshot(4,-10)
    assert ht.performance(d,SYM,MODEL,NOW)['share']==1
    d['rows'][0].update(n=5)
    assert ht.performance(d,SYM,MODEL,NOW)['minimum']==6
    d['rows'][0].update(n=10,net=20,prior=22,recent=-2)
    assert ht.performance(d,SYM,MODEL,NOW)['share']==.75


@pytest.mark.parametrize('case',['missing','old','pending','failed','network','stale','version','opposite',
                                 'not_demo','exposure','streak','orders','no_sl','risk','no_debate'])
def test_vetoes_before_broker(case,tmp_path,monkeypatch):
    ex,broker,h=setup(tmp_path,monkeypatch)
    d=snapshot()
    if case=='old': d['at']-=721
    if case=='missing': d['rows']=[]
    if case=='pending': d['pending']=1
    if case=='failed': d['rows'][0]['status']='fail'
    if case=='network': h.signals[SYM]['network']='SELL'
    if case=='stale': h.signals[SYM]['bar']-=300
    if case=='version': h.signals[SYM]['model']='other'
    if case=='opposite': h.signals[SYM]['side']='SELL'
    if case=='not_demo': h.mt.account_info.return_value.trade_mode=2
    if case=='exposure': h.mt.positions_get.return_value=[pos(symbol='GBPUSD')]
    if case=='streak':
        h.mt.history_deals_get.return_value=sum((pair(i,60*i,-4) for i in [1,2,3]),[])
    if case=='orders': h.mt.orders_get.return_value=[NS(symbol='XAUUSD')]
    if case=='no_sl': h.mt.positions_get.return_value=[pos(symbol='USDJPY',sl=0)]
    if case=='risk': h.mt.order_calc_profit.return_value=-151
    if case=='no_debate': ex.bull_bear=None
    h.history.write_text(json.dumps(d))
    assert ex.open_position('BUY',.01,130,150).retcode==-4
    broker.order_send.assert_not_called()
    broker.order_check.assert_not_called()


def test_tighter_risk_never_changes_volume(tmp_path,monkeypatch):
    ex,broker,h=setup(tmp_path,monkeypatch,-20)
    h.mt.order_calc_profit.return_value=-113
    assert not ex.open_position('BUY',.01,130,150)
    assert h.events[0]['available']==112.5
    broker.order_send.assert_not_called()
    h.mt.order_calc_profit.return_value=-112
    assert ex.open_position('BUY',.01,130,150)
    assert broker.order_send.call_args.args[0]['volume']==.01
    assert h.events[0]['outcome']=='Executada'
    h.scan([SYM],ex.bull_bear)
    assert h.board[0]['minimum']==6 and h.board[0]['available']==112.5


def test_history_threshold_and_broker_rejection(tmp_path,monkeypatch):
    ex,broker,h=setup(tmp_path,monkeypatch,-3)
    r=dict(choice='BUY',symbol=SYM,close=NOW,buy=dict(score=5))
    assert not h.authorize(SYM,'BUY',TICK,.01,130,r,True,202603)
    assert '6 pontos' in h.events[0]['reason']
    broker.order_check.return_value=NS(retcode=10027,comment='Risk Wall | teste')
    assert not ex.open_position('BUY',.01,130,150)
    assert h.events[0]['outcome'].startswith('Recusada')
    broker.order_send.assert_not_called()
    assert ex.modify_position(1,129,153) and ex.close_position(1)
    assert len(h.events)==2
