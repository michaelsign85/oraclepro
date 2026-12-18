"""No network or live orders. Exercise the isolated BTCUSD demo routing."""
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
import tempfile
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'deployed/pilot/engine'))
from modules import btc_demo as btc
import btc_shadow
from gen513 import scaled


class BitcoinTrial(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.at=1800000000
        self.bet=NS(trading=NS(timeframe='M5',magic_number=202603,lot_size=.1),
                    risk=NS(max_risk_per_trade_pct=1.5),ai=NS(signal_thresholds=NS(min_rr=1.2)))
        self.account=NS(login=41356269,server='Deriv-Demo',trade_mode=0,currency='USD',
                        trade_allowed=True,trade_expert=True,balance=10000,equity=9900)
        self.spec=dict(trade_contract_size=1,currency_profit='USD',swap_mode=5,point=.001,
                       trade_tick_size=.001,volume_step=.01,volume_min=.01,volume_max=5.,
                       trade_stops_level=20000,trade_freeze_level=0)
        self.pack=dict(columns=['time','open','high','low','close','spread'],
                       rows=[[self.at-i*3600,45000.,46000.,44000.,45000.,5000] for i in (1,0)])
        self.mt=Mock()
        self.mt.positions_get.return_value=[]
        self.mt.account_info.return_value=self.account
        self.mt.rpc.side_effect=lambda method,*args:self.spec if method=='symbol_info' else self.pack
        self.q=NS(bid=45000.,ask=45020.,time=self.at+5)
        self.mt.symbol_info_tick.return_value=self.q
        self.event=dict(side=1,at_s=self.at,ev={'F':1.},reason='TREND_4H',er=.1,scale=.7,atr=200.)
        self.executor=Mock()
        self.executor.open_position.return_value=NS(ticket=123,success=True,price=self.q.ask)
        for p in [patch.object(btc,'load',return_value=(btc_shadow,scaled,Mock())),
                  patch.object(btc_shadow,'decide',return_value=self.event),
                  patch('time.time',return_value=self.at+5)]:
            p.start()
            self.addCleanup(p.stop)

    def engine(self):
        a=btc.BitcoinDemo(self.mt,self.root,self.root)
        self.addCleanup(a.db.close)
        return a

    def test_buy_and_no_duplicate_after_restart(self):
        self.assertTrue(self.engine().enter(self.bet,self.executor))
        self.assertFalse(self.engine().enter(self.bet,self.executor))
        self.executor.open_position.assert_called_once()
        call=self.executor.open_position.call_args
        self.assertEqual(call.args,('BUY',))
        self.assertEqual(call.kwargs['volume'],.1)
        self.assertTrue(call.kwargs['sl']<self.q.bid<self.q.ask<call.kwargs['tp'])
        self.assertTrue(call.kwargs['entry_gate'](self.q))
        self.q.time-=30
        self.assertFalse(call.kwargs['entry_gate'](self.q))

    def test_sell_and_filters(self):
        self.assertIsNone(btc.vote(dict(self.event,scale=1))[0])
        self.assertIsNone(btc.vote(dict(self.event,ev={'F':.749}))[0])
        self.event.update(side=-1,reason='BREAKOUT',ev={},er=-.199)
        self.assertIsNone(btc.vote(self.event)[0])
        self.event.update(er=-.20)
        self.assertTrue(self.engine().enter(self.bet,self.executor))
        call=self.executor.open_position.call_args
        self.assertEqual(call.args,('SELL',))
        self.assertTrue(call.kwargs['tp']<self.q.bid<self.q.ask<call.kwargs['sl'])

    def test_real_account_and_late_signal_rejected(self):
        a=self.engine()
        self.account.trade_mode=2
        with self.assertRaises(RuntimeError):
            a.enter(self.bet,self.executor)
        self.account.trade_mode=0
        with patch('time.time',return_value=self.at+300):
            self.assertFalse(a.enter(self.bet,self.executor))
        self.executor.open_position.assert_not_called()

    def test_opposite_or_unmanaged_position_prevents_entry(self):
        self.mt.positions_get.return_value=[NS(symbol='BTCUSD',magic=0)]
        self.assertFalse(self.engine().enter(self.bet,self.executor))
        self.executor.open_position.assert_not_called()

    def test_broker_timeout_does_not_retry_same_hour(self):
        self.executor.open_position.side_effect=TimeoutError
        with self.assertRaises(TimeoutError):
            self.engine().enter(self.bet,self.executor)
        self.assertFalse(self.engine().enter(self.bet,self.executor))
        self.executor.open_position.assert_called_once()

    def test_only_tracked_positions_use_m15_and_costs_are_realized_once(self):
        a=self.engine()
        self.assertTrue(a.enter(self.bet,self.executor))
        p=NS(symbol='BTCUSD',magic=202603,comment=btc.TAG,ticket=123)
        self.assertTrue(a.managed(p))
        p.comment='other'
        self.assertFalse(a.managed(p))
        self.mt.history_deals_get.return_value=[
            NS(entry=0,symbol='BTCUSD',position_id=123,profit=0,swap=0,commission=-.4,fee=0,time=self.at),
            NS(entry=1,symbol='BTCUSD',position_id=123,profit=4,swap=-.5,commission=-.4,fee=-.1,time=self.at+90)]
        with patch('time.time',return_value=self.at+902):
            a.review(self.executor)
            a.review(self.executor)
        self.assertFalse(a.pending())
        self.assertAlmostEqual(a.db.execute('SELECT net FROM signals').fetchone()[0],2.6)
        self.mt.history_deals_get.assert_called_once_with(position=123)

    def test_m15_exits(self):
        p=NS(type=0,price_open=45000.,sl=44600.,swap=0.,volume=.01)
        self.assertIsNone(btc.exit_reason(p,self.at,400,[45200],self.at+900))
        self.assertEqual(btc.exit_reason(p,self.at,400,[44900,44850,44800],self.at+2700),'deterioração')
        self.assertEqual(btc.exit_reason(p,self.at,400,[],self.at+86400),'prazo')
        p.type,p.sl=1,45400
        self.assertEqual(btc.exit_reason(p,self.at,400,[],self.at+43200),'prazo')

    def test_executable_side_costs_and_monotonic_stops(self):
        info=NS(**self.spec,digits=3)
        for side,sign in [(0,1),(1,-1)]:
            p=NS(type=side,price_open=45000.,sl=45000.-sign*1000,swap=-.2,volume=.1)
            def update(gain):
                out=45000.+sign*gain
                q=NS(bid=out if side==0 else out-20,ask=out+20 if side==0 else out)
                return btc.protective_stop(p,1000,q,info)
            self.assertIsNone(update(99))
            self.assertEqual(update(100),('breakeven',45000+sign*2.002))
            self.assertEqual(update(150),('trailing',45000+sign*75))
            p.sl=update(200)[1]
            self.assertIsNone(update(180))
            self.assertIsNone(update(200))
            self.assertEqual(update(600),('trailing',45000+sign*350))
            info.trade_freeze_level=300000
            self.assertIsNone(update(250))
            info.trade_freeze_level=0

    def test_live_sell_same_quarter_retry_and_restart(self):
        a=self.engine()
        with a.db:
            a.db.execute("INSERT INTO signals(at,version,ticket,distance) VALUES(?,?,?,?)",
                         (self.at,btc.ID,123,1065.035))
        p=NS(symbol='BTCUSD',magic=202603,comment=btc.TAG,ticket=123,type=1,
             price_open=42847.9,sl=43912.935,tp=41241.657,volume=.1,swap=0.)
        self.mt.positions_get.return_value=[p]
        self.mt.symbol_info.return_value=NS(**self.spec,digits=3)
        self.q.ask,self.q.bid=42700.,42680.
        p.comment='manual'
        a.review(self.executor)
        self.executor.modify_position.assert_not_called()
        p.comment=btc.TAG
        self.executor.modify_position.side_effect=[False,True,True]
        a.review(self.executor)
        a.review(self.executor)
        self.assertEqual(self.executor.modify_position.call_count,2)
        self.executor.modify_position.assert_called_with(123,42847.898,p.tp)
        p.sl=42847.898
        self.q.ask,self.q.bid=42647.9,42627.9
        a.review(self.executor)
        self.executor.modify_position.assert_called_with(123,42747.9,p.tp)
        p.sl=42747.9
        self.q.ask,self.q.bid=42700.,42680.
        self.engine().review(self.executor)
        self.assertEqual(self.executor.modify_position.call_count,3)
        self.mt.copy_rates_from_pos.assert_not_called()
        self.executor.close_position.assert_not_called()
        self.account.trade_mode=2
        with self.assertRaises(RuntimeError):
            a.review(self.executor)
