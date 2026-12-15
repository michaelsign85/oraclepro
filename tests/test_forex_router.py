"""Temporal and selection invariants for the research-only regime router."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_router import candidates,proposals,TRAIN,TEST,MONTHS,fx
from forex_router_fit import select,fee
from replay_pair import reuse_identical_window


class TestRegimes(unittest.TestCase):
    def test_repeated_observations_are_immutable(self):
        calls=[]
        def transform(frame):
            calls.append(1)
            return frame*2
        cached=reuse_identical_window(transform)
        bars=pd.DataFrame({'close':[1.,2.]},index=[1,2])
        first=cached(bars)
        first.iloc[0,0]=999.
        self.assertEqual(cached(bars.copy()).iloc[0,0],2.)
        bars.iloc[0,0]=10.
        self.assertEqual(cached(bars).iloc[0,0],20.)
        cached(bars.set_axis([2,3]))
        self.assertEqual(len(calls),3)

    def test_closed_candles_only(self):
        rng=np.random.default_rng(230)
        close=100+rng.normal(0,.3,130).cumsum()
        bars=pd.DataFrame(dict(close=close,open=close-.1,high=close+.2,low=close-.2,
                               tick_volume=100),index=np.arange(len(close))*900)
        first=candidates(bars,15)
        bars.loc[90*900:,'close']+=10.
        after=candidates(bars,15)
        pd.testing.assert_frame_equal(first.loc[:90*900],after.loc[:90*900])
        self.assertNotEqual(first.loc[91*900,'z'],after.loc[91*900,'z'])
        self.assertGreater(len(proposals(first,'breakout')),0)

    def test_rules_only_trade_matching_regimes(self):
        df=pd.DataFrame(dict(regime=['trend','range','transition','trend'],
                             breakout=[1,1,1,-1],pullback=[1,0,0,1],
                             reversal=[-1,-1,-1,-1],slope=[1,0,.5,1]))
        self.assertEqual(proposals(df,'rules'),
                         {0:('breakout',1),1:('reversal',-1),3:('pullback',1)})

    def test_router_declines_nonpositive_and_resolves_ties(self):
        decisions=[(1,'breakout',1),(1,'reversal',-1),(2,'pullback',1),
                   (3,'breakout',-1),(3,'pullback',-1),(4,'reversal',1)]
        self.assertEqual(select(decisions,[.4,.6,0,.3,.3,-.7]),
                         {1:('reversal',-1),3:('breakout',-1)})
        with self.assertRaises(ValueError):
            select(decisions,[np.nan]*len(decisions))

    def test_round_trip_estimator(self):
        spec=dict(trade_contract_size=100000,point=.00001)
        self.assertAlmostEqual(fee('GBPUSD',spec,1.2,.0001,False),1)
        self.assertAlmostEqual(fee('GBPUSD',spec,1.2,.0001,True),2)
        self.assertAlmostEqual(fee('USDJPY',dict(spec,point=.001),150,.015,False),1)

    def test_disjoint_months(self):
        self.assertLess(max(fx.utc(MONTHS[m][1][1]) for m in TRAIN),
                        min(fx.utc(MONTHS[m][1][0]) for m in TEST))
