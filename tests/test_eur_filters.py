"""Offline invariants for EURUSD filter and reward variants."""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from eur_filters import strength,h1_sign,allow,context
from eur_filter_results import combine
from eur_retest import levels


class Filters(unittest.TestCase):
    def test_each_filter_independent_including_equal_thresholds(self):
        self.assertTrue(allow('adx',dict(adx=25)))
        self.assertFalse(allow('adx26',dict(adx=25.07)))
        self.assertTrue(allow('adx24',dict(adx=24)))
        self.assertFalse(allow('atr',dict(atr=5,median=5)))
        self.assertTrue(allow('h1',dict(aligned=True)))
        self.assertFalse(allow('h1',dict(aligned=False)))
        with self.assertRaises(ValueError):
            allow('mix',{})

    def test_m15_only_through_retest(self):
        n=2050
        t=np.arange(n)*900
        close=1+np.arange(n)*.0001
        frame=pd.DataFrame(dict(close=close,high=close+.0002,low=close-.0002),index=t)
        old=strength(frame)
        self.assertAlmostEqual(old.adx.iloc[-1],100.)
        self.assertAlmostEqual(old.atr.iloc[-1],.0004)
        frame.loc[t[-2]:,'high']+=.1
        new=strength(frame)
        pd.testing.assert_frame_equal(old.loc[:t[-2]],new.loc[:t[-2]])
        self.assertEqual(old.loc[t[-1],'median'],new.loc[t[-1],'median'])
        self.assertGreater(new.loc[t[-1],'atr'],old.loc[t[-1],'atr'])

    def test_h1_no_current_candle_and_neutral(self):
        idx=np.arange(102)*3600
        df=pd.DataFrame(dict(close=1+np.arange(102)*.0001),index=idx)
        df.iloc[-1]=.5
        self.assertEqual(h1_sign(df,idx[-1]+120),1)
        self.assertEqual(h1_sign(df,idx[-1]+3600),-1)
        self.assertEqual(h1_sign(df*0+1,idx[-1]+120),0)
        with self.assertRaises(ValueError):
            h1_sign(df,idx[20])

    def test_half_tick_is_conservative_distance_on_each_side(self):
        for side in (1,-1):
            for rr in (1.5,2.,2.5):
                sl,tp=levels(side,1.,1.-side*.00050,.00001,5,reward=rr)
                self.assertAlmostEqual(side*(1.-sl),.00051)
                self.assertAlmostEqual(side*(tp-1.)*1e5,np.ceil(51*rr))
        with self.assertRaises(ValueError):
            levels(1,1.,.9995,.00001,5,reward=3.)

    def test_previous_equity_peak_is_carried(self):
        def part(net,high,low,dd):
            return dict(exact=net,peak=high,bottom=low,dd=dd,n=1,wins=int(net>0),
                        up=max(0,net),down=min(0,net),costs=0.)
        total=combine([part(6,10,0,4),part(-3,0,-7,7)])
        self.assertEqual(total['net'],3.)
        self.assertEqual(total['dd'],11.)
