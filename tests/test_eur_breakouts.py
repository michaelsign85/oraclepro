"""Checks for the archived EURUSD study without terminal or network access."""
from datetime import datetime,timezone
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from eur_breakouts import window,filter_entries,exit_policy,boundaries,engine


class EuroStudy(unittest.TestCase):
    def test_quote_extremes_stop_at_fill_both_directions(self):
        for side in (1,-1):
            tape=engine.Quotes.__new__(engine.Quotes)
            tape.track_eur=True
            tape.i,tape.j=0,4
            tape.ask=tape.bid=1+side*np.array([-.0001,.0003,-.0005,.0010])
            p=dict(entry=1,sign=side,volume=.1,sl=1-side*.0005,tp=1+side*.002,stop_source='SL')
            self.assertEqual(tape.hit(p,0)[1],'SL')
            self.assertAlmostEqual(p['mfe'],3.)
            self.assertAlmostEqual(p['mae'],-5.)

    def test_only_closed_prior_range_and_delayed_entry(self):
        df=pd.DataFrame(dict(high=[1.]*20+[1.2,1.3],low=[.9]*22,
                             close=[.95]*20+[1.18,1.1]),index=np.arange(22)*900)
        bars=boundaries(df)
        t=21*900
        self.assertEqual(bars.loc[t,'top'],1.)
        s={t:('breakout',1)}
        self.assertEqual(filter_entries(s,bars,'strong'),s)
        self.assertFalse(filter_entries(s,bars.loc[:t],'hold'))
        self.assertEqual(filter_entries(s,bars,'hold'),{t+900:('breakout',1)})
        bars.loc[t+900,'close']=.99
        self.assertFalse(filter_entries(s,bars,'hold'))

    def test_negative_after_five_minutes_without_progress(self):
        check=exit_policy('timeout',None,None,None)
        p=dict(entry_at=900,risk_usd=8,mfe=1.9)
        self.assertFalse(check(p,1140,-1))
        self.assertFalse(check(p,1200,1))
        self.assertEqual(check(p,1200,-1),'NO_PROGRESS')
        self.assertFalse(check(p,1260,-1))
        p['mfe']=2
        self.assertFalse(check(p,1200,-1))

    def test_sessions_follow_daylight_boundaries(self):
        def at(day,hour):
            return datetime(2026,10,day,hour,tzinfo=timezone.utc).timestamp()
        self.assertTrue(window(at(23,7),'london'))
        self.assertFalse(window(at(26,7),'london'))
        self.assertTrue(window(at(26,12),'overlap'))
        self.assertFalse(window(datetime(2026,11,3,12,tzinfo=timezone.utc).timestamp(),'overlap'))

    def test_tracking_isolated(self):
        with self.assertRaises(ValueError):
            engine.simulate_path('GBPUSD','combined','quotes',None,track_eur=True,
                                 proposals={},output_label='combined-full-exit-eur-base')
