import time
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from deployed.pilot.engine.modules.synthetic_protection import SyntheticGuard


@pytest.fixture
def demo(tmp_path):
    guard = SyntheticGuard(tmp_path / "protection.json", 202603)
    pos = NS(ticket=7, magic=202603, symbol="Volatility 75 Index", type=1,
             price_open=100., sl=110., tp=65., profit=0., time=int(time.time())-15)
    info = NS(trade_tick_size=.01, point=.01, digits=2,
              trade_stops_level=1000, trade_freeze_level=0)
    broker = Mock()
    broker.close_position.return_value = NS(success=True, price=99.)
    return guard, pos, info, broker


def quote(pos, gain, age=0):
    value = pos.price_open + (gain if pos.type == 0 else -gain)
    return NS(time=int(time.time())-age, bid=value-(.5 if pos.type else 0),
              ask=value+(0 if pos.type else .5))


@pytest.mark.parametrize("side", [0, 1])
def test_entry_virtual_without_permission_to_change_sl(demo, side):
    g, p, i, b = demo
    if side == 0:
        p.type, p.sl, p.tp = 0, 90., 135.
    for gain in [.99, -.2, 1, .01]:
        assert not g.check(p, quote(p, gain), i, b)
    b.modify_position.assert_not_called()
    assert g.check(p, quote(p, 0), i, b)
    b.close_position.assert_called_once_with(7)


@pytest.mark.parametrize("side", [0, 1])
def test_spacing_rounding_no_regression_and_fixed_risk(demo, side):
    g, p, i, b = demo
    sign = 1 if side == 0 else -1
    if side == 0:
        p.type, p.sl, p.tp = 0, 90., 135.
    i.trade_stops_level, i.trade_freeze_level, i.trade_tick_size = 40, 80, .05
    g.check(p, quote(p,.75), i, b)
    b.modify_position.assert_not_called()
    g.check(p, quote(p,.8), i, b)
    b.modify_position.assert_called_once_with(7, sl=100., tp=p.tp)
    p.sl = 100.
    g.check(p, quote(p,3.17), i, b)
    p.sl = 100 + sign*1.55
    b.modify_position.assert_called_with(7, sl=p.sl, tp=p.tp)
    g.check(p, quote(p,2.99), i, b)
    assert b.modify_position.call_count == 2
    assert g.states['7']['risk'] == 10
    assert g.check(p, quote(p,1.58), i, b)


def test_v75_recorded_profit_path_and_rejected_close(demo):
    g, p, i, b = demo
    p.price_open, p.sl, p.tp = 38882.24,39099.70,38302.33
    i.trade_stops_level = 10770
    for pl in [2.29,3.94,3.71,3.40,5.11,6.98,7.16,5.02,6.47,7.77,6.69,3.93]:
        assert not g.check(p, quote(p,pl/.112), i, b, atr=144.97)
    b.modify_position.assert_not_called()
    b.close_position.return_value = NS(success=False, retcode=10004)
    g = SyntheticGuard(g.path,202603)
    assert g.check(p, quote(p,1.25/.112), i, b)
    assert g.states['7']['exiting']
    b.close_position.return_value = NS(success=True,price=38874.)
    g = SyntheticGuard(g.path,202603)
    assert g.check(p, quote(p,6/.112), i, b)
    assert b.close_position.call_count == 2
    assert not SyntheticGuard(g.path,202603).states


def test_v100_no_trigger_for_small_peak(demo):
    g,p,i,b = demo
    p.symbol, p.price_open, p.sl = "Volatility 100 Index",431.52,434.67
    i.trade_stops_level=138
    for pl in [-.21,.06,-.15,.02,-1.4]:
        assert not g.check(p,quote(p,pl),i,b,atr=1.95)
    assert not b.mock_calls


def test_scope_stale_quote_and_boom(demo):
    g,p,i,b = demo
    for p.symbol, p.magic, age in [('BTCUSD',202603,0),('Boom 1000 Index',0,0),
                                   ('Boom 1000 Index',202603,12)]:
        assert not g.check(p,quote(p,6,age),i,b)
    assert not g.states and not b.mock_calls
    boom = NS(breakeven_atr_trigger=.8, trailing_start_atr=1.2, trailing_lock_pct=.45)
    g.check(p,quote(p,.4),i,b,atr=.3,boom=boom)
    assert g.check(p,quote(p,.1),i,b,atr=.3,boom=boom)


def test_rejected_physical_stop_does_not_disarm_virtual(demo):
    g,p,i,b = demo
    i.trade_stops_level = 30
    b.modify_position.return_value = False
    g.check(p,quote(p,3),i,b)
    b.modify_position.assert_called_once_with(7,sl=98.5,tp=p.tp)
    assert g.check(p,quote(p,1.5),i,b)
    b.close_position.assert_called_once_with(7)


@pytest.mark.parametrize('gain,fraction',[(1,0),(2,.30),(2.5,.50),(7.5,.60),(12.5,.70),(20,.75)])
def test_tiers(demo, gain, fraction):
    g,p,i,b = demo
    g.check(p,quote(p,gain),i,b)
    assert g.states['7']['floor'] == pytest.approx(gain*fraction)


@pytest.mark.parametrize("symbol",["Boom 1000 Index","Volatility 75 Index","Volatility 100 Index"])
def test_demo_monitor_real_config_no_btc(demo, symbol, monkeypatch, caplog):
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    engine = root/'deployed/pilot/engine'
    monkeypatch.syspath_prepend(str(engine))
    monkeypatch.syspath_prepend(str(root/'docs/backtests'))
    import market_history  # offline MT5 adapter
    from main import TradingEngine
    from config.config import load_settings
    g,p,i,b = demo
    worker = TradingEngine.__new__(TradingEngine)
    worker.executor, worker.synthetic_guard = b,g
    worker._settings = load_settings(engine/'settings-demo.json')
    p.symbol = symbol
    b.get_open_positions.return_value = [NS(symbol="BTCUSD", ticket=22),p]
    mt = NS(ORDER_TYPE_BUY=0,symbol_info=lambda name:i,
            account_info=lambda:NS(balance=9762),
            symbol_info_tick=Mock(side_effect=[quote(p,3),quote(p,1)]))
    monkeypatch.setitem(sys.modules,"MetaTrader5",mt)
    worker._monitor_synthetic_positions()
    worker._monitor_synthetic_positions()
    assert not [r for r in caplog.records if r.levelno >= 40]
    b.close_position.assert_called_once_with(7)
    assert mt.symbol_info_tick.call_count == 2
