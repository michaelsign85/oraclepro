"""Isolated tests of the same entry point used by Wine. No live MT5 import."""
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

import pytest
import numpy  # Load before temporarily replacing only the MetaTrader5 binding.

PILOT=Path(__file__).resolve().parents[1]/'deployed/pilot'
sys.path.insert(0,str(PILOT))
import risk_wall as wall
from oracle_runtime import DEFAULT

NOW=1797552360
MAGIC=202603


def pair(pid,age,net,symbol='EURUSD',magic=MAGIC,qty=.1):
    base=dict(symbol=symbol,volume=qty,position_id=pid,fee=0.,commission=0.,swap=0.)
    return [NS(**base,ticket=2*pid,time=NOW-age-60,type=0,entry=0,profit=0.,magic=magic),
            NS(**base,ticket=2*pid+1,time=NOW-age,type=1,entry=1,profit=net,magic=0)]


def pos(symbol='EURUSD',side=0,sl=99.,ticket=10):
    return NS(symbol=symbol,type=side,price_current=100.,volume=.1,sl=sl,ticket=ticket,
              identifier=ticket,magic=MAGIC,tp=110.)


def broker():
    return NS(history_deals_get=Mock(return_value=[]),orders_get=Mock(return_value=[]),
              order_calc_profit=Mock(side_effect=lambda side,symbol,qty,price,stop:-abs(price-stop)*qty*100))


def assess(mt, symbol='EURUSD',side=0,qty=.1,positions=(),stop=None):
    req=dict(symbol=symbol,type=side,volume=qty,price=100.,sl=(101. if side else 99.) if stop is None else stop)
    record={}
    wall.assess(mt,NS(equity=10000.,currency='USD'),DEFAULT,req,NS(bid=100.,ask=100.),positions,NOW,MAGIC,record)
    return record


@pytest.mark.parametrize('symbol,side',[('EURUSD',0),('GBPUSD',0),('USDJPY',1),('XAUUSD',0),('BTCUSD',0)])
def test_duplicate_usd_even_manual(symbol,side):
    p=pos()
    p.magic=0
    with pytest.raises(wall.Block,match='USD'):
        assess(broker(),symbol,side,positions=[p])


def test_opposite_legs_still_consume_risk():
    assert assess(broker(),'USDJPY',positions=[pos()])['used']==10.
    with pytest.raises(wall.Block,match='acima'):
        assess(broker(),'USDJPY',positions=[pos(sl=85.)])
    with pytest.raises(wall.Block,match='stop'):
        assess(broker(),'USDJPY',positions=[pos(sl=0.)])


@pytest.mark.parametrize('sym,limit',[('EURUSD',150),('BTCUSD',150),('XAUUSD',50),('Boom 1000 Index',50)])
def test_caps(sym,limit):
    assert assess(broker(),sym,stop=100-limit/10)['budget']==limit
    with pytest.raises(wall.Block,match='acima'):
        assess(broker(),sym,stop=100-limit/10-.01)


def test_synthetic_aggregate_and_cross_strategy():
    with pytest.raises(wall.Block,match='acima'):
        assess(broker(),'Boom 1000 Index',positions=[pos('Volatility 75 Index',sl=95.)])
    assert assess(broker(),'XAUUSD',positions=[pos('Boom 1000 Index',sl=90.)])['used']==0


def test_per_strategy_history_fees_manual_and_expiry():
    mt=broker()
    data=pair(1,320,-1)+pair(2,220,-1,'GBPUSD')+pair(3,120,.4,'USDJPY')
    data[-1].swap=-.1
    data[-2].commission=-.2
    data[-1].fee=-.2
    data+=pair(4,100,20,magic=0)+pair(5,90,0)+pair(6,80,10,'BTCUSD')
    mt.history_deals_get.return_value=data[::-1]
    for _ in range(2):
        with pytest.raises(wall.Block,match='3 perdas'):
            assess(mt,'GBPUSD')
    assert assess(mt,'XAUUSD')['losses']==0
    assert wall.streaks(mt,NOW+3480,[],MAGIC)['forex']['until']==NOW+3480
    mt.history_deals_get.return_value=data+pair(7,10,1)
    assert assess(mt)['losses']==0
    mt.history_deals_get.return_value=pair(8,86401,-1)
    assert assess(mt)['losses']==0


def test_overnight_and_partial_exits_count_once():
    mt=broker()
    first,last=pair(11,10,-2)
    last.volume=.05
    earlier=NS(**{**vars(last),'ticket':18,'time':NOW-500,'profit':1.})
    mt.history_deals_get.side_effect=lambda *a,**kw: [first,earlier,last] if kw else [last]
    assert assess(mt)['losses']==1
    assert wall.streaks(mt,NOW,[pos(ticket=11)],MAGIC)['forex']['losses']==0


def test_pending_orders_and_bad_data_fail_closed():
    mt=broker()
    mt.orders_get.return_value=[NS(symbol='GBPUSD')]
    with pytest.raises(wall.Block,match='pendente'):
        assess(mt,'XAUUSD')
    for field in ('history_deals_get','orders_get','order_calc_profit'):
        mt=broker()
        setattr(mt,field,Mock(return_value=None))
        with pytest.raises(wall.Block):
            assess(mt)


@pytest.fixture
def bridge(tmp_path):
    mt=broker()
    mt.ORDER_TYPE_BUY=0
    mt.ORDER_TYPE_SELL=1
    mt.POSITION_TYPE_BUY=0
    mt.POSITION_TYPE_SELL=1
    mt.TRADE_ACTION_DEAL=1
    mt.TRADE_ACTION_SLTP=6
    mt.ORDER_TIME_GTC=0
    mt.TRADE_RETCODE_DONE=10009
    mt.TRADE_RETCODE_TIMEOUT=10012
    mt.ACCOUNT_TRADE_MODE_DEMO=0
    mt.positions_get=Mock(return_value=[])
    mt.order_check=Mock(return_value=NS(retcode=0,comment='ok'))
    mt.order_send=Mock(return_value=NS(retcode=10009,order=40,deal=41,volume=.1,price=100.,comment='done'))
    info=NS(volume_min=.01,volume_max=1,volume_step=.01,trade_stops_level=1,trade_freeze_level=0,point=.001)
    mt.symbol_info=Mock(return_value=info)
    spec=importlib.util.spec_from_file_location('bridge_test',PILOT/'win_bridge.py')
    b=importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules,{'MetaTrader5':mt}):
        spec.loader.exec_module(b)
    b.STATE=tmp_path
    b.ORDER_SWITCH=tmp_path/'enabled'
    b.ORDER_SWITCH.touch()
    b.ORDER_AUDIT=tmp_path/'audit'
    b.fresh_quote=Mock(return_value=NS(time=NOW,bid=99.9,ask=100.))
    terminal=NS(connected=True,trade_allowed=True,tradeapi_disabled=False)
    account=NS(equity=10000.,login=41356269,server='Deriv-Demo',currency='USD',trade_mode=0,
               trade_allowed=True,trade_expert=True)
    b.demo_session=Mock(return_value=(terminal,account))
    req=dict(action=1,symbol='EURUSD',type=0,magic=MAGIC,volume=.1,price=100.,sl=99.,tp=110.,
             type_time=0,type_filling=0,comment='Oracle',deviation=3)
    return b,mt,terminal,account,req


def test_guard_rechecks_between_check_and_send(bridge):
    b,mt,tr,ac,req=bridge
    mt.positions_get.side_effect=[[],[],[],[pos('GBPUSD')]]
    assert 'Risk Wall' in b.submit('order_send',req,tr,ac)['comment']
    mt.order_send.assert_not_called()
    audit=[json.loads(x) for x in (b.STATE/'risk-wall.jsonl').read_text().splitlines()]
    assert [x['result'] for x in audit]==['pass','block']
    assert audit[-1]['conflict']=='GBPUSD'


def test_only_valid_demo_entries_can_pass(bridge):
    b,mt,tr,ac,req=bridge
    assert b.submit('order_check',req,tr,ac)['retcode']==0
    mt.order_send.assert_not_called()
    assert b.submit('order_send',req,tr,ac)['retcode']==10009
    ac.trade_mode=2
    assert b.submit('order_send',req,tr,ac)['retcode']==10027
    mt.order_send.assert_called_once()


def test_wall_never_blocks_exit_or_tighter_stop(bridge):
    b,mt,tr,ac,req=bridge
    mt.history_deals_get.return_value=None
    assert 'Risk Wall' in b.submit('order_check',req,tr,ac)['comment']
    mt.positions_get.return_value=[pos()]
    move=dict(action=6,symbol='EURUSD',position=10,magic=MAGIC,sl=99.5,tp=110.)
    assert b.submit('order_send',move,tr,ac)['retcode']==10009
    req.pop('sl')
    req.pop('tp')
    req.update(position=10,type=1)
    assert b.submit('order_send',req,tr,ac)['retcode']==10009
    assert mt.order_send.call_count==2
    mt.history_deals_get.assert_called_once()
