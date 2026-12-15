"""FX simulation checks without an MT5 terminal or live services."""
from pathlib import Path
from collections import deque
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_august import Quotes,coordinate,TEST,TRAIN,fx
from forex_opening import opening_frame


class Channel:
    def __init__(self,*events):
        self.events=deque([*events,None])
        self.answers=[]

    def poll(self,_timeout):
        return True

    def recv(self):
        return self.events.popleft()

    def send(self,data):
        self.answers.append(data)


class FXExecutionTests(unittest.TestCase):
    def test_training_precedes_test(self):
        self.assertLess(fx.utc(TRAIN[1]),fx.utc(TEST[0]))
        self.assertLess(fx.utc(TEST[1]),fx.utc('2026-09-10'))

    def test_entry_cannot_see_intrabar_extremes(self):
        frame=pd.DataFrame([dict(open=100.,high=120.,low=90.,close=110.,
                                 tick_volume=100,volume=22,spread=12)])
        row=opening_frame(frame).iloc[-1]
        self.assertEqual((row.high,row.low,row.close,row.volume),(100.,100.,100.,0.))

    def test_bid_and_ask_stop_order_within_minute(self):
        q=Quotes.__new__(Quotes)
        q.bid=np.array([100.,102.,97.])
        q.ask=q.bid+.2
        q.i,q.j=0,3
        long=dict(sign=1,sl=99,tp=101,stop_source='SL')
        short=dict(sign=-1,sl=102.1,tp=99,stop_source='SL')
        self.assertEqual(q.hit(long,.05)[:2],(101,'TP'))
        price,label,_=q.hit(short,.05)
        self.assertAlmostEqual(price,102.25)
        self.assertEqual(label,'SL')
        q.j=1
        self.assertIsNone(q.hit(long,.05))

    def test_exposure_only_freed_after_close(self):
        # Phase 2 means a stop was hit after that minute's entries.
        eur=Channel((60,1,-1),(120,2,-1),(180,1,1),(360,0,1))
        gbp=Channel((120,1,-1),(180,1,-1),(240,0,-1),(360,1,1),(420,0,1))
        coordinate(dict(EURUSD=eur,GBPUSD=gbp))
        self.assertEqual(eur.answers,[True,True])
        self.assertEqual(gbp.answers,[False,True,True])

    def test_simultaneous_entries_use_fixed_priority(self):
        eur=Channel((60,1,1),(120,0,1))
        gbp=Channel((60,1,1))
        coordinate(dict(GBPUSD=gbp,EURUSD=eur))
        self.assertEqual(eur.answers,[True])
        self.assertEqual(gbp.answers,[False])
