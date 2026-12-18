"""Isolated tests for the per-pair demo trial. No terminal, broker or saved weights."""
import hashlib
import json
import sqlite3
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT/'deployed/pilot/engine'
sys.path[:0] = [str(ROOT/'docs/backtests'), str(ENGINE)]
import market_history
from config.config import load_settings
from main import TradingEngine, signal_frame, trial_features
from modules import forex_trial as fx
from modules.ai_brain import AIBrain, MarketRegime
from modules.data_collector import DataPipeline
from modules.risk_manager import RiskManager


class TestForexTrial(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cfg = load_settings(ENGINE/'settings-demo.json')
        self.broker = Mock()
        self.account = NS(login=41356269, server='Deriv-Demo', trade_mode=0, currency='USD')
        self.broker.account_info.return_value = self.account
        ids = {}
        for pair, bias in zip(fx.HEADS, (2., -2., 0.)):
            raw = json.dumps(dict(symbol=pair, weights=dict(direction=[0.]*32+[bias]))).encode()
            ids[pair] = hashlib.sha256(raw).hexdigest()
            (self.root/(pair+'.json')).write_bytes(raw)
        heads = patch.dict(fx.HEADS, ids)
        heads.start()
        self.addCleanup(heads.stop)
        self.trial = fx.ForexTrial(self.root, ids, self.broker)
        self.trial.encoder = Mock(return_value=np.zeros((1,32)))
        self.x = np.zeros((1,60,11))
        self.brain = AIBrain(self.cfg)
        self.brain.forex_trial = self.trial
        self.worker = NS(brain=self.brain, collector=Mock(), _settings=self.cfg, pipeline=DataPipeline(self.cfg))

    def test_entry_veto_only_for_explicit_disagreement(self):
        for direction in ('BUY','SELL','NEUTRAL'):
            for vote in ('BUY','SELL','NEUTRAL'):
                self.assertEqual(fx.entry_conflict(direction,vote),{direction,vote}=={'BUY','SELL'})

    def test_trial_order_path_rejects_conflicts_before_execution(self):
        self.worker._last_trade_time={}
        self.worker._get_adaptive_cooldown=Mock(return_value=900)
        self.worker.orchestrator=Mock()
        self.worker.executor=Mock()
        frame=pd.DataFrame({'close':[1.]},index=[pd.Timestamp.now(tz='UTC').tz_localize(None)])
        for pair,side,vote in [('GBPUSD','SELL','BUY'),('USDJPY','BUY','SELL')]:
            signal=NS(direction=side,strength=.5,confidence=.4,regime=MarketRegime.TRENDING_DOWN,
                      sentiment_score=0.,metadata={'network_vote':vote})
            with patch('main.signal_frame',return_value=frame), \
                 patch('main.trial_features',return_value=(frame,self.x)), \
                 patch.object(self.brain,'generate_signal',return_value=signal), \
                 self.assertLogs('oracle_pro.main',level='INFO') as logs:
                TradingEngine._process_symbol(self.worker,pair,1)
            self.assertIn(f'{side} contra voto {vote}',logs.output[-1])
            self.worker.executor.open_position.assert_not_called()

    def test_stop_gap_and_early_exit_are_isolated(self):
        executor=Mock()
        manager=RiskManager(self.cfg,executor)
        manager.forex_trial_symbols={'USDJPY'}
        info=NS(trade_stops_level=20,trade_freeze_level=22,point=.001,digits=3)
        self.assertAlmostEqual(manager._stop_gap('USDJPY',info),.025)
        self.assertAlmostEqual(manager._stop_gap('XAUUSD',info),.020)
        p=NS(symbol='USDJPY',ticket=7,time=0,type=0,price_open=162.,profit=-3.)
        executor.get_open_positions.return_value=[p]
        rates=[dict(high=v+.01,low=v-.01,close=v) for v in 162.-np.arange(60)**3/1e6]
        broker=NS(**vars(market_history.mt5))
        broker.symbol_info=lambda s:info
        broker.symbol_info_tick=lambda s:NS(bid=161.78,ask=161.79)
        broker.copy_rates_from_pos=lambda *args:rates
        with patch.dict(sys.modules,{'MetaTrader5':broker}):
            for age in (179,180,190,300,599):
                with patch('time.time',return_value=age):
                    manager.smart_position_monitor()
                executor.close_position.assert_not_called()
            self.assertEqual(manager._early_seen,{(7,3),(7,5)})
            with patch('time.time',return_value=600):
                manager.smart_position_monitor()
            executor.close_position.assert_called_once_with(7,'USDJPY')

    def test_delayed_cut_is_not_backfilled_and_survives_restart(self):
        path=self.root/'windows.db'
        p=NS(ticket=4820969653,time=10000,symbol='EURUSD',profit=-5.20)
        for _ in range(2):
            manager=RiskManager(self.cfg,Mock())
            manager.forex_audit=path
            for age in (179,308,315,599):
                manager._forex_window(p,age,'emergency')
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute('select minute,status,pnl,age from windows order by minute').fetchall(),
                             [(3,'unobserved',None,308),(5,'simulated',-5.20,308)])
        db.close()

    def test_windows_expire_even_if_no_signal(self):
        manager=RiskManager(self.cfg,Mock())
        p=NS(ticket=7,time=0,symbol='USDJPY',profit=-1.)
        with self.assertLogs('oracle_pro.risk_manager',level='INFO') as logs:
            manager._forex_window(p,240,'signal')
            manager._forex_window(p,360,'signal')
        self.assertEqual(len(logs.output),2)
        self.assertNotIn('simulado',' '.join(logs.output))

    def test_routing_and_log_ids(self):
        self.brain._technical_signal = Mock(return_value=('NEUTRAL',0.))
        self.brain.adaptive.detect_regime = Mock(return_value=MarketRegime.TRENDING_UP)
        with patch.object(self.brain.lstm,'predict',return_value=(.5,0.)) as original:
            for pair, vote in zip(fx.HEADS, ('BUY','SELL','NEUTRAL')):
                with self.assertLogs('oracle_pro.ai_brain',level='INFO') as captured:
                    signal = self.brain.generate_signal(None,self.x,symbol=pair)
                self.assertEqual(signal.metadata['network_vote'],vote)
                self.assertEqual(signal.metadata['forex_candidate'],fx.HEADS[pair][:12])
                self.assertIn(fx.HEADS[pair][:12],captured.output[-1])
            original.assert_not_called()
            self.brain.generate_signal(None,self.x,symbol='BTCUSD')
            original.assert_called_once()

    def test_swap_tamper_and_account_restrictions(self):
        (self.root/'EURUSD.json').write_bytes((self.root/'GBPUSD.json').read_bytes())
        with self.assertLogs('oracle_pro.forex_trial',level='ERROR'):
            trial = fx.ForexTrial(self.root, fx.HEADS, self.broker)
        trial.encoder = self.trial.encoder
        self.brain.forex_trial = trial
        with patch.object(self.brain.lstm,'predict') as original, self.assertRaises(RuntimeError):
            self.brain.generate_signal(None,self.x,symbol='EURUSD')
        original.assert_not_called()
        self.assertLess(trial.predict('GBPUSD',self.x)[0],.47)
        self.account.trade_mode = 2
        with self.assertRaises(RuntimeError):
            trial.predict('GBPUSD',self.x)

    def test_closed_only_and_window(self):
        time = pd.date_range(end='2026-12-16 05:25', periods=800, freq='5min')
        close = np.arange(800)+100.
        frame = pd.DataFrame(dict(open=close,close=close,high=close+1,low=close-1,volume=0),index=time)
        self.worker.collector.fetch_ohlcv.return_value = frame
        with patch('main.time.time',return_value=time[-1].value//10**9+302):
            data = signal_frame(self.worker,'USDJPY')
            self.worker.collector.fetch_ohlcv.assert_called_once_with(
                symbol='USDJPY',timeframe='M5',bars=800,closed_only=True)
            _,x = trial_features(self.worker,data)
            self.assertEqual(x.shape,(1,60,11))
            self.assertAlmostEqual(x[0,0,0],421/480)
            self.assertEqual(x[0,-1,0],1.)
            self.assertFalse(x[0,:,3].any())
            self.worker.collector.fetch_ohlcv.return_value = frame.iloc[:-1]
            self.assertTrue(signal_frame(self.worker,'GBPUSD').empty)
        with self.assertRaises(ValueError):
            fx.sequence(frame.tail(450))

    def test_disabled_or_missing_selection(self):
        self.brain.forex_trial = None
        self.cfg.trading.symbols[:] = list(fx.HEADS)
        fx.install(self.worker,self.cfg,self.broker,self.root,None)
        self.assertIsNone(self.brain.forex_trial)
        (self.root/'demo-trial').write_text('fx-20261216')
        with self.assertLogs('oracle_pro.forex_trial',level='ERROR'):
            fx.install(self.worker,self.cfg,self.broker,self.root,None)
        with self.assertRaises(RuntimeError):
            self.brain.forex_trial.predict('GBPUSD',self.x)

    def test_live_input_matches_validator_without_target_candle(self):
        from shadow.market_models import forex_features
        rng = np.random.default_rng(20261216)
        t = 1797399000
        close = 1.1 + rng.normal(0,.0002,801).cumsum()
        raw = pd.DataFrame(dict(time=np.arange(t-800*300,t+300,300),open=close-.0001,
                                high=close+.0003,low=close-.0002,close=close,real_volume=0,spread=9))
        # The live engine cannot see the last target candle supplied to the validator.
        frame = raw.iloc[:-1].rename(columns={'real_volume':'volume'}).set_index('time')
        frame.index = pd.to_datetime(frame.index,unit='s')
        with patch('main.time.time',return_value=t+1):
            _,actual = trial_features(self.worker,frame)
        with patch.dict(sys.modules,{'data_collector':sys.modules['modules.data_collector']}):
            _,low,span,windows = forex_features(dict(columns=list(raw.columns),rows=raw.values.tolist()))
        block = windows[-2]-low[-2]
        expected = np.divide(block,span[-2],out=np.zeros_like(block),where=span[-2]!=0)
        np.testing.assert_allclose(actual[0],expected,atol=1e-6,rtol=0)
