"""Isolated checks of exit triggers and replay safeguards. No MT5 connection."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from forex_exit_session import monitor
from forex_august import simulate_path


class TestExitSession(unittest.TestCase):
    def test_half_uses_initial_risk_and_age(self):
        check=monitor('half')
        p=dict(entry_at=0,risk_usd=10)
        self.assertIsNone(check(p,120,-6))
        self.assertIsNone(check(p,180,-4.99))
        self.assertEqual(check(p,240,-5),'FX_HALF')

    def test_two_needs_consecutive_marks_and_deterioration(self):
        check=monitor('two')
        p=dict(entry_at=0,risk_usd=10)
        for t,net in ((60,-4),(120,-5),(240,-6),(300,-4)):
            self.assertIsNone(check(p,t,net))
        self.assertEqual(check(p,360,-4.5),'FX_TWO')

    def test_giveback_no_cross_talk(self):
        check=monitor('giveback')
        a=dict(entry_at=0,risk_usd=10)
        b=dict(entry_at=60,risk_usd=10)
        self.assertIsNone(check(a,60,5))
        self.assertIsNone(check(b,120,-2))
        self.assertEqual(check(a,120,1),'FX_GIVEBACK')

    def test_experiments_cannot_overwrite_control(self):
        with self.assertRaises(ValueError):
            simulate_path('EURUSD','combined','quotes',None,proposals={},
                          exit_check=monitor('half'),output_label='combined-full-router')
        with self.assertRaises(ValueError):
            simulate_path('EURUSD','current','quotes',None,fixed_entries=True)
