"""Temporal ordering, fills, costs and equity tests for EURUSD retests."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from eur_retest import retest,levels,first_exit,accounted,drawdown,rollovers,chosen,cap_hour,joined


class Retest(unittest.TestCase):
    def test_touch_then_m1_closes_before_entry(self):
        m15=pd.DataFrame(dict(close=[1.04],low=[.99],high=[1.05]),index=[900])
        m1=pd.DataFrame(dict(open=[1.04,1.03],high=[1.05,1.08],low=[1.03,1.01],
                             close=[1.03,1.06]),index=[1740,1800])
        self.assertEqual(retest(900,1,1.,m15,m1)['at'],1860)
        self.assertIsNone(retest(900,1,1.,m15,m1.iloc[:1]))
        m1.loc[1800,'close']=.999
        self.assertIsNone(retest(900,1,1.,m15,m1))
        m15.loc[900,'close']=1.
        self.assertIsNone(retest(900,1,1.,m15,m1))

    def test_sell_and_missing_bar(self):
        m15=pd.DataFrame(dict(close=[.97,.98],high=[.99,1.01],low=[.96,.95]),index=[0,900])
        m1=pd.DataFrame(dict(open=[.97,.98],high=[.98,.99],low=[.95,.94],
                             close=[.98,.94]),index=[1740,1800])
        self.assertEqual(retest(0,-1,1.,m15,m1)['at'],1860)
        self.assertIsNone(retest(0,-1,1.,m15.iloc[1:],m1))
        m1.loc[1800,'close']=.96
        self.assertIsNone(retest(0,-1,1.,m15,m1))

    def test_tick_order_gap_and_gross_ratio(self):
        for side in (1,-1):
            stop,tp=levels(side,1.1,1.1-side*.00099,1e-5,5)
            self.assertAlmostEqual(side*(tp-1.1),.002)
            tape=1.1+side*np.array([0,-.0014,.0021])
            j,reason,price=first_exit(tape,0,side,stop,tp,.00002)
            self.assertEqual((j,reason),(1,'SL'))
            self.assertAlmostEqual(price,tape[1]-side*.00002)
            self.assertEqual(first_exit(tape,2,side,stop,tp,.00002),(2,'TP',tp))

    def test_early_close_and_floating_dd(self):
        tape=SimpleNamespace(bid=np.array([1.0,.999,1.002,1.004]))
        p=dict(i=0,j=2,at=0,exit_ms=2000,net=20.,side=1,entry=1.,risk=10.,
               swaps=[],commission=0.)
        kept,equity=accounted([p,dict(p,i=3,at=3)],np.arange(4)*1000,tape)
        self.assertEqual(len(kept),1)
        np.testing.assert_allclose(equity,[0,-10,20,20],atol=1e-8)
        self.assertEqual(drawdown(equity),10.)

    def test_no_shortcut_with_future_pnl(self):
        model=SimpleNamespace(predict=lambda x:np.array([.15,.1]))
        row=dict(x=[1.],risk=10,proxy=1,existing=False)
        rows=[dict(row,net=-10),dict(row,net=20)]
        self.assertEqual(chosen(rows,model,'retrained'),rows[:1])
        self.assertEqual(chosen(rows,model,'existing'),[])

    def test_midweek_rollover(self):
        spec=dict(swap_mode=1,swap_rollover3days=3,swap_long=-10,point=1e-5)
        tick=6*86400+79200
        self.assertAlmostEqual(list(rollovers(tick-1,tick,spec,1))[0][1],-3.)
        self.assertEqual(list(rollovers(tick,tick+5,spec,1)),[])

    def test_hourly_cut_cannot_beat_earlier_stop(self):
        ms=np.array([0,3599999,3600000,3800000])
        tape=SimpleNamespace(bid=np.array([1.,1.,1.002,1.001]),
                             ask=np.array([1.0001,1.0001,1.0021,1.0011]))
        p=dict(i=0,j=3,side=1,entry=1.0001,swaps=[],commission=0.)
        clipped=cap_hour(p,ms,tape,False)
        self.assertEqual(clipped['j'],2)
        self.assertAlmostEqual(clipped['net'],19.)
        p['j']=1
        self.assertIs(cap_hour(p,ms,tape,False),p)

    def test_dd_spans_month_boundaries(self):
        def part(v):
            r=dict(net=v[-1],entry=0.,exit=v[-1]/10000,side=1,sl=-1,tp=2,
                   entry_ms=0,exit_ms=1000,swap=0,swaps=[],commission=0,
                   slippage=0,spread_cost=0,reason='END')
            return [r],np.array(v),np.array(v)
        r=joined([part([10.,6.]),part([-7.,-3.])])
        self.assertEqual(r['dd'],11.)
        self.assertEqual(r['net'],3.)
