"""Safety and temporal tests for pair-only FX experiments."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_pair_choice import choice,exploratory
from forex_pairs import ARMS,proposals,engine
from forex_router_fit import OUT,training_rows,fit_router,forecasts
from forex_router import MONTHS,fx


class PairModels(unittest.TestCase):
    def test_no_cross_pair_or_shared_file(self):
        rows=[([1.],1.,'breakout','EURUSD',1,2),([1.],1.,'breakout','GBPUSD',1,2)]
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                fit_router(rows,Path(temp),pair='EURUSD')
        with self.assertRaises(ValueError):
            fit_router(rows[:1],OUT,pair='EURUSD')

    def test_no_overlapping_or_reversed_windows(self):
        for train,test in [(('nov',),('oct',)),(('sep','oct'),('oct',))]:
            with self.assertRaises(ValueError):
                training_rows(train,test)

    def test_model_identity_and_cutoff(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(engine,'TEST',MONTHS['oct'][1]):
            start=fx.utc(engine.TEST[0])
            for code,last in [('EURUSD',start),('USDJPY',start-1)]:
                Path(temp,'training.json').write_text(json.dumps(dict(pair=code,last_exit=last)))
                with self.assertRaises(ValueError):
                    forecasts('EURUSD',None,'quotes',None,validation=('oct',),output=Path(temp))

    def test_scoring_precedes_selection_and_reserve_is_extra(self):
        c=[(1,'reversal',1),(1,'breakout',-1),(2,'pullback',1)]
        scores=np.array([.3,.4,-.1])
        fees=np.array([.1,.4,.1])
        self.assertEqual(proposals(c,scores,fees,'all'),{1:('breakout',-1)})
        self.assertEqual(proposals(c,scores,fees,'reserve'),{1:('reversal',1)})
        self.assertEqual(proposals(c,scores,fees,'reversal'),{1:('reversal',1)})
        self.assertEqual(proposals(c,scores,fees,'pullback'),{})
        with self.assertRaises(ValueError):
            proposals(c,scores,fees,'other')
        with self.assertRaises(ValueError):
            proposals(c,scores,fees*np.nan,'all')

    def test_skip_fragile_total_and_rank_by_net_without_best_day(self):
        stats={a:dict(trades=10,without_best_day=0) for a in ARMS}
        stats['reversal'].update(trades=9,without_best_day=40.)
        self.assertEqual(choice(stats),'skip')
        stats['reserve'].update(without_best_day=5.)
        stats['breakout'].update(without_best_day=6.)
        self.assertEqual(choice(stats),'breakout')

    def test_exploratory_selection_is_not_robustness_check(self):
        stats={a:dict(net=-1,trades=10,without_best_day=-2) for a in ARMS}
        stats['all']['net']=99
        self.assertEqual(exploratory(stats),'skip')
        stats['pullback'].update(trades=9,net=16.7,without_best_day=7.3)
        self.assertEqual(exploratory(stats),'pullback')
        self.assertEqual(choice(stats),'skip')
