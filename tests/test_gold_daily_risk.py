"""The Automatic Gold budget counts its positions and costs without pooling other markets."""

from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'deployed' / 'pilot' / 'engine'))
sys.path.insert(0, str(ROOT / 'docs' / 'backtests'))


class TestGoldDailyRisk(unittest.TestCase):
    def setUp(self):
        import market_history
        from modules.risk_manager import RiskManager

        self.assertIs(sys.modules['MetaTrader5'], market_history.mt5)
        self.gold = SimpleNamespace(type=0, symbol='XAUUSD-demo', magic=202603,
                                    profit=-275.0, swap=-2.0, commission=-2.0, fee=-1.0)
        forex = SimpleNamespace(type=0, symbol='EURUSD-demo', magic=202603,
                                profit=400.0, swap=0.0, commission=0.0, fee=0.0)
        manual = SimpleNamespace(type=0, symbol='XAUUSD-demo', magic=99,
                                 profit=10.0, swap=0.0, commission=0.0, fee=0.0)
        self.position = SimpleNamespace(magic=202603, profit=-19.0, swap=-1.0)
        self.broker = SimpleNamespace(
            DEAL_TYPE_BALANCE=2, DEAL_TYPE_CREDIT=3, DEAL_TYPE_CORRECTION=5, DEAL_TYPE_BONUS=6,
            history_deals_get=Mock(return_value=[self.gold, forex, manual]),
            account_info=Mock(return_value=SimpleNamespace(balance=10130.0, profit=80.0)),
            positions_get=Mock(return_value=[self.position, SimpleNamespace(magic=99, profit=30.0, swap=0.0)]),
        )
        settings = SimpleNamespace(risk=SimpleNamespace(max_daily_loss_pct=5.0),
                                   trading=SimpleNamespace(magic_number=202603),
                                   resolve_broker_symbol=lambda symbol: symbol + '-demo')
        self.risk = RiskManager(settings, Mock())
        broker = patch.dict(sys.modules, {'MetaTrader5': self.broker})
        broker.start()
        self.addCleanup(broker.stop)

    def test_gold_limit_includes_fees_and_floating_with_its_own_magic(self):
        self.assertTrue(self.risk.check_daily_loss_limit())
        with self.assertLogs('oracle_pro.risk_manager', level='WARNING'):
            self.assertFalse(self.risk.check_daily_loss_limit(symbol='XAUUSD', limit_pct=3.0))
        self.broker.positions_get.assert_called_once_with(symbol='XAUUSD-demo')
        self.assertEqual(self.risk._daily_pnl, 210.0)
        self.position.profit = -18.0
        self.assertTrue(self.risk.check_daily_loss_limit(symbol='XAUUSD', limit_pct=3.0))

    def test_unavailable_positions_block_gold_entries(self):
        self.broker.positions_get.return_value = None
        with self.assertLogs('oracle_pro.risk_manager', level='WARNING'):
            self.assertFalse(self.risk.check_daily_loss_limit(symbol='XAUUSD', limit_pct=3.0))

    def test_early_emergency_keeps_the_normal_cooldown_for_forex(self):
        import numpy as np

        self.risk._settings.automatic_gold = SimpleNamespace(
            symbol='XAUUSD', enabled=True, tradingMode='automatic_gold', earlyEmergencyExit=False)
        self.risk._bb_profit_lock = Mock(return_value=set())
        self.risk._get_mt5_timeframe = Mock(return_value=5)
        close = [100.0, 99.98] * 26 + [100.08, 100.03, 100.13, 100.28, 100.33, 100.53, 100.73, 101.03]
        self.broker.ORDER_TYPE_BUY = 0
        self.broker.symbol_info = Mock(return_value=SimpleNamespace(digits=2, trade_stops_level=0, point=0.01))
        self.broker.symbol_info_tick = Mock(return_value=SimpleNamespace(bid=101.03, ask=101.18))
        self.broker.copy_rates_from_pos = Mock(return_value=np.rec.fromarrays(
            [close, np.asarray(close) + 0.25, np.asarray(close) - 0.25], names='close,high,low'))
        gold = SimpleNamespace(ticket=101, symbol='XAUUSD-demo', type=1, price_open=100.0, profit=-30.0, time=9820)
        forex = SimpleNamespace(ticket=102, symbol='EURUSD-demo', type=1, price_open=100.0, profit=-30.0, time=9820)
        self.risk._executor.get_open_positions.return_value = [gold, forex]
        with patch('time.time', return_value=10000):
            self.risk.smart_position_monitor()
            self.risk._executor.close_position.assert_not_called()
            self.risk._settings.automatic_gold.earlyEmergencyExit = True
            self.risk.smart_position_monitor()
        self.risk._executor.close_position.assert_called_once_with(101, 'XAUUSD-demo')


if __name__ == '__main__':
    unittest.main()
