"""Offline checks for Manaus trading windows and confirmed reversal fills."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
PILOT=ROOT/'deployed/pilot'
ENGINE=PILOT/'engine'
sys.path[:0]=[str(ROOT/'docs/backtests'),str(ENGINE),str(PILOT)]
import market_history
from config.config import load_settings
from main import TradingEngine
from modules.execution import session_open,OrderExecutor
from oracle_runtime import DEFAULT

class DemoHours(unittest.TestCase):
    def test_sessions(self):
        full={k:DEFAULT[k] for k in ('start','end')}
        old=dict(start='09:05',end='03:55')
        self.assertEqual(full,dict(start='00:00',end='23:59'))
        monday=datetime(2026,12,14,4,tzinfo=timezone.utc)
        for i in range(1440):
            t=monday+timedelta(minutes=i)
            for symbol in ('EURUSD','GBPUSD','USDJPY','XAUUSD'):
                self.assertTrue(session_open(symbol,full,t))
                self.assertEqual(session_open(symbol,old,t),i<=235 or i>=545)
            self.assertTrue(session_open('BTCUSD',old,t))
        for symbol in ('Boom 1000 Index','Crash 300 Index','Volatility 75 Index'):
            for offset,allowed in ((-2881,False),(-2880,True),(-1,True),(0,False)):
                self.assertEqual(session_open(symbol,full,monday+timedelta(minutes=offset)),allowed)

    def test_market_still_required(self):
        executor=OrderExecutor(load_settings(ENGINE/'settings-demo.json'))
        with patch.object(market_history.mt5,'positions_get',return_value=[],create=True), \
             patch.object(market_history.mt5,'symbol_info',create=True) as info:
            for mode in (0,3,4):
                info.return_value=NS(trade_mode=mode)
                self.assertEqual(executor._validate_pre_trade('BTCUSD'),mode==4)

    def test_scalp_execution_log_requires_fill(self):
        cfg=load_settings(ENGINE/'settings-demo.json')
        engine=TradingEngine.__new__(TradingEngine)
        engine._settings=cfg
        engine._last_trade_time={}
        engine._last_direction={}
        engine._get_adaptive_cooldown=Mock(return_value=0)
        engine._signal_quality_filter=Mock(return_value='REVERSAL')
        for key in ('orchestrator','pipeline','brain','risk','executor'):
            setattr(engine,key,Mock())
        signal=NS(direction='BUY',confidence=.5,strength=.5,metadata={},regime=NS(name='RANGING'),sentiment_score=0)
        engine.brain.generate_signal.return_value=signal
        df=pd.DataFrame({'atr':[.002,.002],'macd_hist':[.1,.1]},
                        index=pd.date_range(end=datetime.utcnow(),periods=2,freq='5min'))
        engine.pipeline.add_indicators.return_value=df
        engine.pipeline.normalize.return_value=df
        with patch('main.signal_frame',return_value=df),patch('main.prediction_input',return_value=[1]), \
             patch.object(market_history.mt5,'positions_get',return_value=[],create=True), \
             patch.object(market_history.mt5,'symbol_info_tick',return_value=NS(ask=1.1,bid=1.0999),create=True), \
             patch.object(market_history.mt5,'symbol_info',return_value=NS(spread=10,point=.00001),create=True):
            for rr,success in ((.87,False),(2.,False),(2.,True)):
                engine.risk.calculate_levels_atr.return_value=NS(method='ATR',risk_reward_ratio=rr,
                    stop_loss=1.098,take_profit=1.104,position_size=.1)
                engine.executor.open_position.reset_mock()
                engine.executor.open_position.return_value=NS(success=success,retcode=10009 if success else -1,comment='test')
                with self.assertLogs('oracle_pro.main',level='INFO') as logs:
                    engine._process_symbol('EURUSD',1)
                msg=' '.join(logs.output)
                self.assertNotIn('ERROR',msg)
                self.assertEqual(engine.executor.open_position.called,rr>1)
                self.assertEqual('SCALP contra-tendência executado' in msg,success)
                self.assertEqual('EURUSD' in engine._last_trade_time,success)
                if not success:
                    self.assertIn('[EURUSD] Sinal bloqueado',msg)
