"""Offline checks for the FX training and evaluation boundaries."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_study import WINDOWS, matrix, utc
from forex_summary import summary


class ForexSimulationTests(unittest.TestCase):
    def test_no_overlap(self):
        self.assertLess(utc(WINDOWS['train'][1]),utc(WINDOWS['test'][0]))

    def test_open_candle_is_excluded_for_both_models(self):
        for interval in (60,300):
            ts=np.arange(15)*interval
            price=np.linspace(1,1.01,15)
            frame=pd.DataFrame(dict(close=price,open=price,high=price+.001,low=price-.001),index=ts)
            args=(ts[-1],interval,1,.01,.0001)
            before=matrix('GBPUSD',frame,*args)
            frame.iloc[-1]=99
            after=matrix('GBPUSD',frame,*args)
            np.testing.assert_array_equal(before,after)
            np.testing.assert_array_equal(after[-3:],[0,1,0])
            with self.assertRaises(ValueError):
                matrix('GBPUSD',frame.drop(ts[-2]),*args)

    def test_vetoed_path_has_no_wins_or_losses(self):
        report=summary({'stats':{'trades':0,'net':0},'rows':[]})
        self.assertEqual(report['groups']['buy'],[0,0])
        self.assertEqual(report['groups']['sell'],[0,0])

    def test_exit_cannot_see_later_prices(self):
        row=dict(entry_at=0,exit_at=300,net=-2,volume=.1,risk_usd=10,
                 shadow=dict(at=180,net=-1),reason='FX_MODEL_EXIT')
        with self.assertRaises(AssertionError):
            summary({'stats':{'trades':1,'net':-2},'rows':[row]})
