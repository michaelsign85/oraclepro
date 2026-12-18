from types import SimpleNamespace as NS
from unittest.mock import Mock
import sqlite3
import pytest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deployed/pilot/engine'))
from modules import btc529_demo as b


def sample(source='sell',run=-2):
    return dict(stamp=3600,done=False,until=90000,hours=[dict(at=3600,core=100 if source=='sell' else 0,br=120)],
                views={'529':dict(decisions=[dict(at=3600,decision='enter',source=source,enabled=True,run=run)],
                                  active=dict(at=3600,side=-1,qty=.1))})


def test_decision_integrity():
    assert b.candidate(sample(),3600)==('sell',100,.1)
    assert b.candidate(sample('break_sell'),3600)==('break_sell',120,.1)
    assert not b.candidate(sample('break_sell',-1),3600)
    assert not b.candidate(sample(),7200)
    d=sample()
    d['views']['529']['active']['side']=1
    assert not b.candidate(d,3600)
    assert not b.candidate(dict(sample(),done=True),3600)


def test_exposure_and_freshness():
    def allowed(qty=.1,now=3601,bid=45000,sl=45400,cap=10000):
        return b.valid_quote(NS(bid=bid,ask=bid+10,time=3600),3600,sl,44400,qty,cap,.0075,1.2,now)
    assert allowed()
    assert not allowed(qty=.11)
    assert not allowed(now=3616)
    assert not allowed(bid=56000,sl=56400)
    assert not allowed(sl=46000)
    assert not allowed(cap=8900)


def test_single_submission(monkeypatch):
    demo=b.Demo529.__new__(b.Demo529)
    demo.last_hour=None
    demo.db=sqlite3.connect(':memory:')
    demo.db.execute('CREATE TABLE signals(at INTEGER PRIMARY KEY, version TEXT, event TEXT, outcome TEXT,ticket INTEGER,distance REAL,net REAL,closed INTEGER)')
    demo.mt=Mock()
    demo.mt.account_info.return_value=NS(login=41356269,server='Deriv-Demo',trade_mode=0,currency='USD',trade_allowed=True,trade_expert=True,equity=10000,balance=10000)
    demo.mt.positions_get.return_value=()
    demo.mt.symbol_info_tick.return_value=NS(time=3600,bid=45000,ask=45010)
    demo.study=Mock()
    f=demo.study.f
    f.Counter.return_value.return_value=NS(risk=.02,limit=.5)
    f.gen5.Market.make.return_value.bracket.return_value=(45000,45400,44400,.1,40)
    demo.advance=Mock(return_value=(sample(),None,None))
    monkeypatch.setattr(b.time,'time',lambda:3602)
    cfg=NS(trading=NS(magic_number=202603,timeframe='M5',lot_size=.1),risk=NS(max_risk_per_trade_pct=1.5),
           ai=NS(signal_thresholds=NS(min_rr=1.2)))
    ex=Mock()
    ex.open_position.return_value=NS(success=True,ticket=25,price=45000)
    assert demo.enter(cfg,ex)
    assert ex.open_position.call_args.args==('SELL',)
    demo.last_hour=None
    assert not demo.enter(cfg,ex)
    assert ex.open_position.call_count==1
    demo.mt.account_info.return_value.trade_mode=2
    demo.last_hour=None
    with pytest.raises(RuntimeError):
        demo.enter(cfg,ex)
