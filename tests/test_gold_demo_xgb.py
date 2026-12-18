"""No broker connection. Test the deployed model pair and simulated execution."""
import sys
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'docs/backtests'),str(ROOT/'deployed/pilot/engine')]
import market_history
from gold_shadow_models import features
from modules.execution import OrderExecutor
from modules.gold_xgb import GoldDemo, Trees, vector
from modules import gold_xgb


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = ROOT/'docs/backtests/xgb-20261215'
        self.broker = Mock()
        self.account = NS(trade_mode=0,server='Deriv-Demo',login=41356269,currency='USD')
        self.broker.account_info.return_value = self.account
        self.broker.symbol_info.return_value = NS(point=.01,trade_contract_size=100)
        self.broker.positions_get.return_value = []
        self.policy = GoldDemo(self.root,Path(self.tmp.name),self.broker,202603)
        self.addCleanup(self.policy.db.close)
        self.at = 1800000000
        self.decision = NS(direction='BUY',symbol='XAUUSD',selectedStrategy='COMBINED',
                           stopLoss=3690,takeProfit=3715,recommendedLot=.04)
        self.tick = NS(time=self.at,ask=3700,bid=3699.85)
        self.clock = patch('modules.gold_xgb.time.time',return_value=self.at+2)
        self.timer = self.clock.start()
        self.addCleanup(self.clock.stop)

    def bars(self,period):
        close = 3700+np.sin(np.arange(13))
        t = self.at if period == 300 else self.at+180
        return pd.DataFrame(dict(open=close+.1,high=close+.5,low=close-.4,close=close),
                            index=pd.to_datetime(np.arange(t-13*period,t,period),unit='s'))

    def test_training_feature_parity(self):
        for period in (60,300):
            bars = self.bars(period)
            args = (self.at if period == 300 else self.at+180,period,-1,4.1,.15,180,-.2)
            actual = vector(bars,*args)
            bars.index = [t.value//10**9 for t in bars.index]
            seq,ctx = features(bars,*args)
            np.testing.assert_array_equal(actual,np.r_[seq.ravel(),ctx])

    def test_wrong_model_and_wrong_account_blocked(self):
        with self.assertRaises(ValueError):
            Trees(self.root/'entry.json','exit')
        self.account.trade_mode = 2
        with self.assertRaises(RuntimeError):
            self.policy.proposal(self.bars(300),self.decision,self.tick)

    def test_pinned_trial_and_reversion(self):
        from shadow import market_worker
        self.assertEqual(market_worker.TRIAL_ID,gold_xgb.TRIAL_ID)
        self.assertEqual(market_worker.TRIAL,gold_xgb.TRIAL_DIGEST)
        self.assertEqual(market_worker.AUDIT_VERSIONS,(gold_xgb.VERSION,gold_xgb.TRIAL_VERSION))
        root=Path(self.tmp.name)
        marker=root/'demo-trial'
        marker.write_text('unverified',encoding='ascii')
        with self.assertRaises(ValueError):
            GoldDemo(root,root,self.broker,202603)
        marker.write_text(gold_xgb.TRIAL_ID,encoding='ascii')
        self.account.trade_mode=2
        with self.assertRaises(RuntimeError):
            GoldDemo(root,root,self.broker,202603)
        self.account.trade_mode=0
        candidate=root/gold_xgb.TRIAL_ID
        candidate.mkdir()
        for file in ('entry.json','exit.json'):
            shutil.copyfile(self.root/file,root/file)
            shutil.copyfile(self.root/file,candidate/file)
        with self.assertRaises(ValueError):
            GoldDemo(root,root,self.broker,202603)
        with patch.object(gold_xgb,'TRIAL_DIGEST',gold_xgb.DIGEST):
            model=GoldDemo(root,root,self.broker,202603)
            self.addCleanup(model.db.close)
            self.assertIsInstance(model.reference,Trees)
            self.assertIsInstance(model.reference_exit,Trees)
            (root/'reference-review').write_text('second-opinion-v1')
            dual=GoldDemo(root,root,self.broker,202603)
            self.addCleanup(dual.db.close)
            self.assertIsInstance(dual.reference,Trees)
            model.filled(NS(ticket=44,price=3700,volume=.04,sl=3690,tp=3715),(1,.15,self.at))
            self.assertEqual(model.db.execute('SELECT version FROM fills').fetchone()[0],
                             gold_xgb.TRIAL_VERSION)
        marker.unlink()
        restored=GoldDemo(root,root,self.broker,202603)
        self.addCleanup(restored.db.close)
        self.assertIsNone(restored.reference)
        self.assertEqual(restored.version,gold_xgb.VERSION)
        restored.monitor(Mock(),Mock())
        self.broker.positions_get.assert_not_called()

    def test_gate_before_order(self):
        executor = OrderExecutor(NS(trading=NS(magic_number=202603)))
        executor._get_tick = Mock(return_value=self.tick)
        executor._validate_pre_trade = Mock(return_value=True)
        with patch.object(market_history.mt5,'order_send',create=True) as send:
            result = executor.open_position('BUY',.04,3690,3715,symbol='XAUUSD',
                                            entry_gate=lambda tick:False)
        self.assertFalse(result.success)
        self.assertEqual(result.retcode,-2)
        send.assert_not_called()

    def test_real_weights_and_veto(self):
        self.policy.proposal(self.bars(300),self.decision,self.tick)
        for score in (-.25,0,.25):
            self.policy.entry.score = Mock(return_value=score)
            result = self.policy.proposal(self.bars(300),self.decision,self.tick)
            self.assertEqual(bool(result),score>0)

    def test_reference_never_overrides_candidate_even_when_flat(self):
        self.policy.reference = Mock()
        for candidate, reference, positions, expected, used in (
                (-.04,.10,[],False,False), (-.04,.10,[NS(type=0)],False,False),
                (0,0,[],False,False), (-.03,-.05,[],False,False),
                (.02,-.09,[],True,False), (.02,.09,[],True,False)):
            self.policy.entry.score = Mock(return_value=candidate)
            self.policy.reference.score.return_value = reference
            self.broker.positions_get.return_value = positions
            result=self.policy.proposal(self.bars(300),self.decision,self.tick)
            self.assertEqual(bool(result), expected)
            row=self.policy.db.execute('SELECT detail FROM audit ORDER BY id DESC LIMIT 1').fetchone()
            detail=gold_xgb.json.loads(row[0])
            self.assertEqual(detail['reference_used'],used)
            self.assertEqual(detail['policy'],'candidate-only-v2')
            self.assertEqual(detail['reference_score'],reference)
            self.assertEqual(detail['score']>0,expected)
            self.assertEqual(detail['candidate_score'],candidate)
        self.policy.reference.score.return_value=float('nan')
        with self.assertRaises(ValueError):
            self.policy.proposal(self.bars(300),self.decision,self.tick)

    def test_shadow_exit_never_closes_candidate_position(self):
        self.policy.filled(NS(ticket=27,price=3700,volume=.04,sl=3690,tp=3715),(1,.15,self.at))
        self.policy.exit.score = Mock(return_value=-.01)
        self.policy.reference_exit = Mock()
        self.policy.reference_exit.score.return_value = .40
        self.broker.positions_get.return_value = [NS(ticket=27,time=self.at+1,profit=-4,
            volume=.04,type=0,swap=0,magic=202603,symbol='XAUUSD')]
        executor,collector=Mock(),Mock()
        collector.fetch_ohlcv.return_value=self.bars(60)
        self.timer.return_value=self.at+185
        self.policy.monitor(collector,executor)
        executor.close_position.assert_not_called()
        row=self.policy.db.execute("SELECT detail FROM audit WHERE event='review'").fetchone()
        self.assertEqual(gold_xgb.json.loads(row[0])['reference_score'],.40)

    def test_exit_one_shot_and_settlement(self):
        self.policy.filled(NS(ticket=21,price=3700,volume=.04,sl=3690,tp=3715),(1,.15,self.at))
        self.policy.exit.score = Mock(return_value=.07)
        self.policy.reference_exit = Mock()
        self.policy.reference_exit.score.return_value = -.40
        p = NS(ticket=21,time=self.at+2,profit=-10,volume=.04,type=0,
               swap=0,magic=202603,symbol='XAUUSD')
        self.broker.positions_get.return_value = [p]
        executor, collector = Mock(), Mock()
        executor.close_position.return_value = NS(success=True,retcode=10009)
        collector.fetch_ohlcv.return_value = self.bars(60)
        for age in (120,181,183,186,245):
            self.timer.return_value = self.at+age
            self.policy.monitor(collector,executor)
            if age < 182:
                executor.close_position.assert_not_called()
        executor.close_position.assert_called_once_with(21,'XAUUSD')
        self.broker.positions_get.return_value = []
        self.broker.history_deals_get.return_value = [
            NS(position_id=21,entry=1,symbol='XAUUSD',profit=-10,commission=-1,swap=0,fee=0,time=self.at+189)]
        self.timer.return_value = self.at+320
        self.policy.monitor(collector,executor)
        self.assertEqual(self.policy.db.execute('SELECT net FROM fills').fetchone()[0],-11)
