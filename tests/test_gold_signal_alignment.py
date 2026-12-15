"""Regression tests against an in-memory MT5 replacement. No terminal required."""
import sys
import unittest
import json
import tempfile
from datetime import datetime
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT/'deployed/pilot/engine'
sys.path[:0] = [str(ROOT/'docs/backtests'),str(ENGINE)]
import market_history
from config.config import load_settings
from main import TradingEngine, prediction_input, signal_frame
from modules.ai_brain import AIBrain, MarketRegime
from modules.automatic_gold import AutomaticGoldEngine
from modules.data_collector import DataCollector, DataPipeline
from modules.execution import OrderResult


class TestGoldAlignment(unittest.TestCase):
    def setUp(self):
        self.cfg = load_settings(ENGINE/'settings-demo.json')
        self.cfg = replace(self.cfg, automatic_gold=replace(self.cfg.automatic_gold,
            enabled=True, tradingMode='automatic_gold', useNewsFilter=False, useSpreadFilter=False))
        self.worker = NS(_settings=self.cfg,collector=Mock(),pipeline=DataPipeline(self.cfg))
        self.gold = AutomaticGoldEngine(self.cfg,self.worker.collector,Mock())
        self.m5 = pd.date_range(end='2026-12-15 10:55', periods=500, freq='5min')
        self.now = pd.Timestamp('2026-12-15 11:00:02',tz='UTC').timestamp()

    def test_rsi_extremes(self):
        for slope, expected in ((1,100),(-1,0),(0,50)):
            close = 3500+slope*np.arange(100)
            df = pd.DataFrame(dict(close=close, high=close+1, low=close-1))
            self.assertAlmostEqual(self.gold._compute_indicators(df)['rsi'],expected)

    def test_retry_does_not_reintroduce_live_candle(self):
        mt5 = market_history.mt5
        rows = [dict(time=1200,close=1,real_volume=0)]
        with patch.object(mt5,'symbol_select',create=True), \
             patch.object(mt5,'copy_rates_from_pos',create=True,return_value=rows) as fetch:
            DataCollector(self.cfg).fetch_ohlcv('XAUUSD','M5',500,closed_only=True)
            self.assertEqual([c.args[2] for c in fetch.call_args_list],[1,1])

    def test_gold_requires_latest_closed_bar_other_markets_keep_live_feed(self):
        frame = pd.DataFrame(dict(close=np.arange(500)),index=self.m5)
        self.worker.collector.fetch_ohlcv.return_value = frame
        with patch('main.time.time',return_value=self.now):
            self.assertIs(signal_frame(self.worker,'XAUUSD'),frame)
            self.worker.collector.fetch_ohlcv.assert_called_with(
                symbol='XAUUSD',timeframe='M5',bars=500,closed_only=True)
            for shift in (-300,300):
                self.worker.collector.fetch_ohlcv.return_value = frame.shift(shift,freq='s')
                self.assertTrue(signal_frame(self.worker,'XAUUSD').empty)
            signal_frame(self.worker,'BTCUSD')
            self.worker.collector.fetch_ohlcv.assert_called_with(symbol='BTCUSD',bars=500)

    def test_latest_network_window_matches_replay(self):
        cfg = self.cfg.ai.lstm
        x = np.random.default_rng(54).normal(size=(481,len(cfg.features)))
        frame = pd.DataFrame(x,columns=cfg.features)
        _, expected = market_history.inference_sequences(frame,cfg.features,cfg.sequence_length)
        actual = prediction_input(self.worker,'XAUUSD',self.worker.pipeline.normalize(frame))
        np.testing.assert_allclose(actual,expected,rtol=1e-6,atol=1e-7)
        frame.iloc[-1,0] = np.nan
        with self.assertRaises(ValueError):
            prediction_input(self.worker,'XAUUSD',frame)

    def test_unsynchronized_h1_is_blocked_without_second_m5_fetch(self):
        self.worker.collector.fetch_ohlcv.return_value = pd.DataFrame(
            dict(close=np.arange(100)),index=pd.date_range(end='2026-12-15 09:00',periods=100,freq='h'))
        decision = self.gold.generate_decision(.5,'BUY',closed_m5=pd.DataFrame(dict(
            close=np.arange(500)),index=self.m5))
        self.assertFalse(decision.allowed)
        self.assertIn('H1',decision.blockReason)
        self.worker.collector.fetch_ohlcv.assert_called_once_with('XAUUSD','H1',bars=100,closed_only=True)

    def test_neutral_network_must_not_be_reported_as_confirming_buy(self):
        brain = AIBrain(self.cfg)
        brain.lstm.predict = Mock(return_value=(.48,.04))
        brain._technical_signal = Mock(return_value=('BUY',.47))
        brain.adaptive.detect_regime = Mock(return_value=MarketRegime.RANGING)
        with self.assertLogs('oracle_pro.ai_brain',level='INFO') as lines:
            signal = brain.generate_signal(None,None,symbol='XAUUSD')
        self.assertEqual(signal.direction,'BUY')
        self.assertEqual(signal.metadata['network_vote'],'NEUTRAL')
        self.assertEqual(signal.metadata['technical_vote'],'BUY')
        self.assertIn('Rede: NEUTRAL',lines.output[-1])
        ind = dict(price=100,ema8=99,ema21=98,ema55=97,macd_hist=-1,
                   macd_hist_prev=-1,rsi=15,bb_position=.3)
        self.assertEqual(self.gold._select_strategy('RANGE',ind,signal.direction)[:2],('COMBINED','BUY'))

    def test_invalid_model_output_cannot_reach_technical_fallback(self):
        brain = AIBrain(self.cfg)
        for score in [float('nan'),-1,2]:
            brain.lstm.predict = Mock(return_value=(score,0))
            with self.assertRaises(ValueError):
                brain.generate_signal(None,None,symbol='XAUUSD')

    def test_early_observation_cannot_close(self):
        w = self.worker
        w.brain = Mock()
        w.brain.generate_signal.return_value = NS(direction='SELL',confidence=.8,
            metadata={'network_vote':'SELL','technical_vote':'SELL'})
        w.executor = Mock()
        w.executor.get_open_positions.return_value = [
            NS(type=0,time=self.now-300,symbol='XAUUSD',profit=-5,ticket=11)]
        close = 3500+np.sin(np.arange(500))
        w.collector.fetch_ohlcv.return_value = pd.DataFrame(
            dict(open=close,close=close,high=close+1,low=close-1,tick_volume=1,volume=1),index=self.m5)
        with patch('main.time.time',return_value=self.now), self.assertLogs('oracle_pro.main') as log:
            TradingEngine._ai_position_reanalyze(w)
        self.assertIn('Sem enviar ordem',log.output[-1])
        w.executor.close_position.assert_not_called()
        self.assertEqual(w._last_aira_check,{})

    def test_rejected_result_is_false(self):
        self.assertFalse(OrderResult(False,1,'XAUUSD','CLOSE',.01,0,0,0,'error',0,None))
        self.assertTrue(OrderResult(True,1,'XAUUSD','CLOSE',.01,3600,0,0,'ok',0,None))

    def test_calendar_coverage_and_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'events.json'
            self.gold.ag_cfg = replace(self.gold.ag_cfg,useNewsFilter=True,
                highImpactCalendar=str(path),pauseOnHighImpactNewsMinutesBefore=15,
                pauseOnHighImpactNewsMinutesAfter=10)
            block = self.gold._calendar_block
            self.assertTrue(block(datetime(2026,12,15,10)))
            path.write_text(json.dumps(dict(as_of='2026-12-15T09:00:00Z',
                valid_until='2026-12-15T12:00:00Z',high_impact_usd=['2026-12-15T10:00:00Z'])))
            for h,m in [(8,59),(9,45),(10,10),(12,0)]:
                self.assertTrue(block(datetime(2026,12,15,h,m)))
            for h,m in [(9,44),(10,11)]:
                self.assertIsNone(block(datetime(2026,12,15,h,m)))

    def test_no_future_features_in_entry_and_exit_models(self):
        from gold_shadow_models import features
        for period in (60,300):
            index = np.arange(50)*period
            price = 3500 + np.arange(50)
            frame = pd.DataFrame(dict(open=price,high=price+1,low=price-1,close=price),index=index)
            args = (index[30],period,1,5,.1)
            history = features(frame,*args)
            frame.loc[index[30]:] = 99999
            for before, after in zip(history,features(frame,*args)):
                np.testing.assert_array_equal(before,after)
