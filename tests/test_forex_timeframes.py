"""Tests that use only synthetic candles and the research calendar."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_timeframes import MONTHS, engine, fx, half_hour


class TimeframeTests(unittest.TestCase):
    def test_full_half_hours_only(self):
        payload=dict(columns=['time','open','high','low','close','tick_volume','spread','real_volume'],
                     rows=[[0,10,12,8,11,3,4,1],[900,11,13,9,12,4,2,2],
                           [1800,12,18,4,6,7,8,3],[4500,6,12,5,7,1,9,1]])
        frame=fx.read_bars(half_hour(payload))
        self.assertEqual(list(frame.index),[0])
        self.assertEqual(frame.iloc[0].to_dict(),
                         dict(open=10,high=13,low=8,close=12,tick_volume=7,spread=2,volume=3))
        payload['rows'][1][0]=901
        with self.assertRaises(ValueError):
            half_hour(payload)

    def test_guard_entry_timeframes(self):
        for options in (dict(entry_seconds=600),dict(entry_seconds=900,opening=True)):
            with self.assertRaisesRegex(ValueError,'Unsupported entry timeframe'):
                fx.replay(None,{},'EURUSD',None,0,100,costs='quotes',local_engine=True,
                          variant=False,forex=options)

    def test_frozen_weights_and_disjoint_windows(self):
        self.assertEqual(engine.REFERENCE,MONTHS['aug'][0])
        self.assertLess(fx.utc(engine.TRAIN[1]),fx.utc(MONTHS['aug'][1][0]))
        self.assertEqual(MONTHS['aug'][1][1],MONTHS['sep'][1][0])
