"""Small deterministic tests for the Forex experiment without broker access."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_entry_fit import HORIZON, predictors, sample, slot, threshold


class TestEntry(unittest.TestCase):
    def test_bar_is_only_visible_on_close(self):
        prices=np.arange(1,71,dtype='float64')
        bars=pd.DataFrame(dict(open=prices,close=prices+.3,low=prices-.5,
                               high=prices+1,tick_volume=100),index=np.arange(70)*900)
        x=predictors(bars,15)
        self.assertEqual(x.index.min(),48*900)
        bars.loc[60*900:,'close']+=100
        other=predictors(bars,15)
        pd.testing.assert_frame_equal(x.loc[:60*900],other.loc[:60*900])
        self.assertNotEqual(x.loc[61*900,'body'],other.loc[61*900,'body'])

    def test_purge_boundary_and_missing_minutes(self):
        x=pd.DataFrame({'atr':1.,'body':.2},index=[0,300,600])
        mid=pd.Series(np.arange(50)*.01,index=np.arange(50)*60)
        data,y=sample(x,mid,0,HORIZON+600)
        self.assertEqual(list(data.index),[0,300])
        np.testing.assert_allclose(y,[.3,.3])
        data,_=sample(x,mid.drop(240),0,HORIZON+600)
        self.assertEqual(list(data.index),[300])

    def test_commission_currency_and_round_trip(self):
        self.assertAlmostEqual(threshold(.0001,.00001,100000,1.1,False,False),.0001)
        self.assertAlmostEqual(threshold(.0001,.00001,100000,1.1,False,True),.0002)
        self.assertAlmostEqual(threshold(.01,.001,100000,150,True,True),.023)

    def test_manaus_sessions(self):
        self.assertEqual(slot(4*3600),'00-04')
        self.assertIsNone(slot(10*3600))
        self.assertEqual(slot(13*3600),'09-13')
        self.assertEqual(slot(17*3600),'13-17')
        self.assertEqual(slot(0),'17-24')
