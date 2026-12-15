"""Regression checks for entry scoring, target cutoffs and first-touch ordering."""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_net import feature_frame, features, label, expectation, WINDOW, fx
from forex_net_barriers import touch


class TestNetFilters(unittest.TestCase):
    def test_label_uses_booked_result_once(self):
        end=fx.utc(WINDOW[0])
        row=dict(entry_at=end-600,exit_at=end-120,net=-1.37,volume=.1,commission=.6)
        self.assertEqual(label(row,end-1000,end),-1.37)
        for t in (end-660,end,end+60):
            with self.assertRaises(ValueError):
                label(dict(row,exit_at=t),end-1000,end)

    def test_decision_features_ignore_next_candle(self):
        prices=np.arange(1,71,dtype=float)
        bars=pd.DataFrame(dict(open=prices,close=prices+.3,low=prices-.5,
                               high=prices+1,tick_volume=100),index=np.arange(70)*900)
        def decision():
            return features('EURUSD',feature_frame(bars,15).loc[60*900],60*900,-1,.001)
        expected=decision()
        bars.loc[60*900:,'close']+=100
        self.assertEqual(expected,decision())

    def test_probability_break_even_depends_on_size(self):
        payoff={'win':3.,'nonwin':-5.}
        self.assertLess(expectation(.6,payoff),0)
        self.assertEqual(expectation(.625,payoff),0)
        self.assertGreater(expectation(.7,payoff),0)

    def test_first_touch_uses_original_levels_and_correct_side(self):
        ms=np.array([0,1000,2000,3000])
        bid=np.array([10.,10.9,8.9,11.3])
        ask=bid+.2
        long=dict(entry_at=0,sign=1,tp=11.,initial_sl=9.,sl=10.5)
        short=dict(entry_at=0,sign=-1,tp=9.,initial_sl=11.,sl=9.5)
        self.assertEqual(touch(ms,bid,ask,long,4),0)
        self.assertEqual(touch(ms,bid,ask,short,4),0)
        self.assertIsNone(touch(ms,bid,ask,long,2))
        self.assertEqual(touch(ms,bid,ask,dict(long,tp=10.8),2),1)
