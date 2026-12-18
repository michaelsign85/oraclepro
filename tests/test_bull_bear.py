"""Pure evidence, supervisor feed, and dry-run order integration."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'docs/backtests'),str(ROOT/'deployed/pilot/engine')]
import market_history  # offline MT5 stand-in
from modules import bull_bear as bb, execution
from deployed.dashboard.backend import ai_monitor

NOW=1797552900  # M15 boundary with a valid prior day on Windows.
TICK=NS(bid=140,ask=140.05,time=NOW)


def candles(side=1):
    out=[]
    for i in range(24):
        o=120+side*i
        c=o+side*.8
        out.append([NOW-7200+i*300,o,max(o,c)+.1,min(o,c)-.1,c])
    return out


def gate(tmp_path,side=1):
    (tmp_path/'dashboard-feed').mkdir(exist_ok=True)
    rpc=Mock(return_value=dict(columns=['time','open','high','low','close'],rows=candles(side)))
    return bb.BullBear(NS(rpc=rpc,symbol_info_tick=lambda _:TICK),tmp_path,lambda:NOW)


def test_side_symmetry_and_closed_only():
    def run(rows):
        return bb.analyze('BTCUSD',rows,NOW,100,100.02,NOW)
    bull,bear=run(candles()),run(candles(-1))
    assert bull['choice']=='BUY' and bear['choice']=='SELL'
    assert bull['buy']==bear['sell'] and bull['sell']==bear['buy']
    assert run(candles()+[[NOW,5,7000,1,6000]])==bull
    assert bull['buy']['score']<=10
    assert run(candles(0))['choice']=='FLAT'


@pytest.mark.parametrize('buy,sell,spread,choice',[
    (6,4,.1,'FLAT'),(5,4,.1,'FLAT'),(4,0,.1,'FLAT'),(8,0,.31,'FLAT'),
    (5,3,.30,'BUY'),(2,6,.05,'SELL'),(5,5,.05,'FLAT')])
def test_consensus(buy,sell,spread,choice):
    assert bb.judge(buy,sell,spread)[0]==choice


@pytest.mark.parametrize('fault',['gap','stale','future','invalid','short','flat','quote'])
def test_bad_input(fault):
    rows=candles()
    if fault=='gap': del rows[-3]
    if fault=='stale': rows=[ [r[0]-300,*r[1:]] for r in rows ]
    if fault=='invalid': rows[-1][2]=float('nan')
    if fault=='short': rows=rows[4:]
    if fault=='flat': rows=[[r[0],2,2,2,2] for r in rows]
    tick=NOW+6 if fault=='future' else NOW-16 if fault=='quote' else NOW
    assert bb.analyze('EURUSD',rows,NOW,1,1.01,tick)['choice']=='FLAT'


def test_monitor_preserves_veto_and_invalidates_stale(tmp_path,monkeypatch):
    obj=gate(tmp_path)
    obj.scan(bb.ASSETS)
    assert len(obj.latest)==5 and not obj.checks
    assert not obj.permits('EURUSD','SELL',TICK)
    assert obj.permits('BTCUSD','BUY',TICK)
    assert obj.permits('Boom 1000 Index','SELL',TICK)
    obj.mt.rpc.side_effect=TimeoutError()
    assert not obj.permits('USDJPY','BUY',TICK)
    monkeypatch.setattr(ai_monitor,'DEBATE',obj.path)
    assert not ai_monitor.report(1,NOW)['debate']['rows'][0]['expired']
    assert ai_monitor.report(1,NOW+300)['debate']['rows'][0]['expired']
    assert len(gate(tmp_path).checks)==3


def executor(monkeypatch,tmp_path):
    mt=NS(ORDER_TYPE_BUY=0,ORDER_TYPE_SELL=1,TRADE_ACTION_DEAL=1,TRADE_ACTION_SLTP=6,
          ORDER_TIME_GTC=0,TRADE_RETCODE_DONE=10009,order_check=Mock(return_value=NS(retcode=0)),
          positions_get=Mock(return_value=[NS(type=0,symbol='EURUSD',volume=.01)]),
          order_send=Mock(return_value=NS(retcode=10009,order=1,price=140,comment='ok')))
    monkeypatch.setattr(execution,'mt5',mt)
    cfg=NS(trading=NS(magic_number=202603,deviation=5,symbol='EURUSD'),resolve_broker_symbol=lambda x:x)
    ex=execution.OrderExecutor(cfg)
    ex._get_tick=lambda s:TICK
    ex._get_filling_mode=lambda s:1
    ex._validate_pre_trade=lambda s:True
    ex.bull_bear=gate(tmp_path)
    return ex,mt


def test_gate_only_vetoes_new_orders_and_never_flips(tmp_path,monkeypatch):
    ex,mt=executor(monkeypatch,tmp_path)
    assert ex.open_position('SELL',.01,150,130).retcode==-3
    assert ex.open_position('BUY',.01,130,150,entry_gate=lambda q:False).retcode==-2
    mt.order_check.assert_not_called()
    mt.order_send.assert_not_called()
    assert ex.open_position('BUY',.01,130,150)
    assert mt.order_send.call_args.args[0]['type']==0
    mt.order_check.return_value=NS(retcode=10027,comment='Risk Wall | limite')
    assert not ex.open_position('BUY',.01,130,150)
    assert mt.order_send.call_count==1
    ex.bull_bear.permits=Mock(side_effect=RuntimeError())
    assert not ex.open_position('BUY',.01,130,150)
    assert ex.modify_position(12,130,150)
    assert ex.close_position(12)
    assert mt.order_send.call_count==3 and ex.bull_bear.permits.call_count==1
