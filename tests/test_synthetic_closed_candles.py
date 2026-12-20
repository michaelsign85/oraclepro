"""Regressão: decisões dos sintéticos não podem ler a vela em formação."""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'deployed/pilot/engine/modules/automatic_synthetics.py'


class TestSyntheticClosedCandles(unittest.TestCase):
    def test_all_synthetic_ohlcv_reads_use_closed_candles(self):
        tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'fetch_ohlcv'
        ]
        self.assertEqual(len(calls), 11)
        for call in calls:
            keywords = {keyword.arg: keyword.value for keyword in call.keywords}
            self.assertIn('closed_only', keywords, ast.unparse(call))
            self.assertIsInstance(keywords['closed_only'], ast.Constant, ast.unparse(call))
            self.assertIs(keywords['closed_only'].value, True, ast.unparse(call))


if __name__ == '__main__':
    unittest.main()
