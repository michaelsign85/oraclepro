"""Offline invariants of the BTC exit study. No network or real order adapter."""
import contextlib
import io
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

import quant  # Adds engine and simulator modules to the path.
import exit_study as study
from quantlab import research
from quantlab.report import render


def position(side=1):
    return dict(sign=side, entry=100., entry_at=600, initial_sl=100-10*side,
                sl=100-10*side, tp=100+15*side, swap=0.)


class ExcursionTests(unittest.TestCase):
    def test_signed_exit_and_costs(self):
        candle = NS(low=97., high=104.)
        for side, mfe, mae in [(1, 6., 8.), (-1, 2., 12.)]:
            with self.subTest(side=side):
                trade = position(side)
                study.observe(trade, candle, spread=1, slip=.5, units=2, fee=1, hit=None, gap=False)
                self.assertEqual((trade['mfe'], trade['mae']), (mfe, mae))
                trade['swap'] = -2.
                study.observe(trade, candle, 1, .5, 2, 1, None, True)
                study.settle(trade, -3.)
                self.assertEqual((trade['mfe'], trade['mae']), (mfe, mae+2))
                self.assertTrue(trade['crossed_gap'])
                self.assertEqual(study.summarize([trade | {'net': -3}])['positive_then_lost'], 1)

    def test_stop_bar_does_not_fabricate_profit(self):
        p = position()
        study.observe(p, NS(low=10, high=500), 0, 0, 1, 0, (90, 'SL'), False)
        study.settle(p, -10)
        self.assertEqual((p['mfe'], p['mae']), (0., 10))
        self.assertTrue(p['censored_exit'])
        self.assertEqual(study.summarize([p | {'net': -10}])['positive_then_lost'], 0)

    def test_target_fill_does_not_fabricate_adverse_move(self):
        p = position(-1)
        study.observe(p, NS(low=1, high=200), 1, 0, 1, 0, (85, 'TP'), False)
        study.settle(p, 12.5)
        self.assertEqual((p['mfe'], p['mae']), (12.5, 0.))

    def test_empty_run_has_no_median_or_invented_profit(self):
        info = study.summarize([])
        self.assertIsNone(info['median_mae'])
        self.assertIsNone(info['median_mfe'])
        self.assertEqual(info['positive_then_lost'], 0)
        html = render(dict(symbol='BTCUSD', model=None, policy='test', calls=0, tokens_in=0,
                           tokens_out=0, votes={}, exit_study=True, start='2026-10-13', end_exclusive='2026-10-21',
                           runs=[dict(costs='base', arm='PULLBACK', metrics={'excursions': info},
                                      summary=dict(trades=0, net=0, drawdown=0, profit_factor=None, expectancy=None),
                                      counts={}, decisions=[])]))
        self.assertIn('MFE mediana', html)
        self.assertIn('sem operações', html)


class ManagementTests(unittest.TestCase):
    def decide(self, rule, p, mark, now=660, minimum=1):
        return study.action(rule, p, now=now, mark=mark, slip=.2, units=2, fee=.5, tick=.1, minimum=minimum)

    def test_breakeven_covers_fee_swap_and_slip_both_directions(self):
        for side in (-1, 1):
            p = position(side)
            p['swap'] = -.4
            self.assertIsNone(self.decide('NET_BE', p, 100 + side*3.49))
            level = self.decide('NET_BE', p, 100 + side*3.5)
            self.assertAlmostEqual(level, 100 + side*.7)
            self.assertGreaterEqual(side * (level - p['entry']) * 2 - .4 - .5 - .4, -1e-8)
            self.assertIsNone(self.decide('NET_BE', p, 100 + side*3.5, minimum=3))

    def test_trailing_only_tightens_using_closed_prices(self):
        for side in (-1, 1):
            p = position(side)
            p['mfe'] = 1000  # Never use the same candle's extreme to trigger a trailing stop.
            self.assertIsNone(self.decide('TRAIL_R', p, 100 + side*4.9))
            level = self.decide('TRAIL_R', p, 100 + side*6)
            self.assertAlmostEqual(level, 100 + side*3)
            self.assertEqual(p['sl'], p['initial_sl'])
            p['sl'] = level
            self.assertIsNone(self.decide('TRAIL_R', p, 100 + side*5))
            self.assertIsNone(self.decide('TRAIL_R', p, 100 + side*8, now=p['entry_at']))
            self.assertIsNone(self.decide('PULLBACK', p, 100 + side*8))

    def test_time_exit_uses_elapsed_time_and_net_result(self):
        for side in (-1, 1):
            p = position(side)
            self.assertIsNone(self.decide('TIME_15', p, 100, now=1499))
            self.assertEqual(self.decide('TIME_15', p, 100 + .4*side, now=1500), 'close')
            self.assertIsNone(self.decide('TIME_15', p, 100 + .5*side, now=1500))

    def test_study_is_offline_only_and_not_training_data(self):
        args = ['quant.py', 'replay', '--symbol', 'BTCUSD', '--start', '2026-10-13', '--end', '2026-10-21',
                '--exit-study', '--out', 'unused', '--bundle', 'unused']
        for extra in (['--mode', 'astra'], ['--max-calls', '1'], ['--costs', 'base'], ['--plan-from', 'x']):
            with patch('sys.argv', args + extra), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
                quant.main()
            self.assertEqual(e.exception.code, 2)
        with self.assertRaises(ValueError):
            research.training_summary({'exit_study': True}, 'BTCUSD', None)
