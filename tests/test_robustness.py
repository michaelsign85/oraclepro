import json
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
import tempfile
import unittest

import numpy as np

import quant
from quantlab import regimes as rg, robustness as risk
from quantlab.review import Proposal


def grid():
    epoch = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
    rows = []
    for cost in risk.COSTS:
        for name in ('guard', 'motor', *rg.GRID):
            pnl = 2 if name == 'REG_100' else 1
            if cost == 'stress' and name == 'REG_075':
                pnl = -1
            trades = [dict(entry_at=epoch+86400*i, exit_at=epoch+86400*i+60, net=pnl) for i in range(6)]
            rows.append(dict(costs=cost, arm=name, incomplete=0, trades=trades,
                             summary=dict(trades=6, wins=6 if pnl > 0 else 0, net=6*pnl, drawdown=0),
                             decisions=[dict(vote='FOLLOW', at=t['entry_at']) for t in trades]))
    return dict(start='2026-01-01', end_exclusive='2026-01-09', symbol='BTCUSD', regime_study=rg.VERSION,
                runs=rows, command='replay', mode='local', calls=0, plan=None, hashes={'model':'test'})


class TestRobustness(unittest.TestCase):
    def test_regimes_and_local_risk_always_first(self):
        p = Proposal(1700000000, 'BTCUSD', 'TREND', 'BUY', 1.5, .05, .25, 1, 4, 1)
        self.assertEqual(rg.classify(p, 1), 'ALIGNED')
        self.assertEqual(rg.classify(p, 1.5), 'RANGE')
        self.assertEqual(rg.classify(replace(p, momentum_12=-4), 1), 'OPPOSED')
        self.assertEqual(rg.evaluate(replace(p, momentum_12=-1), 'REG_100')['vote'], 'FOLLOW')
        self.assertEqual(rg.evaluate(replace(p, volatility=0), 'REG_100')['vote'], 'VETO')
        for rule in rg.GRID:
            self.assertEqual(rg.evaluate(replace(p, risk_pct=.51), rule)['source'], 'guard')

    def test_daily_series_accounts_for_zero_days_and_end_close(self):
        data = grid()
        run = data['runs'][0]
        run['trades'][-1]['exit_at'] = risk.calendar(data)[0] + 8*86400
        self.assertEqual(risk.series(data, run).tolist(), [1,1,1,1,1,0,0,1])
        run['trades'][-1]['exit_at'] += 1
        with self.assertRaises(ValueError):
            risk.series(data, run)

    def test_blocks_are_paired_adjacent_and_deterministic(self):
        a = risk.blocks(7)
        self.assertTrue(np.array_equal(a, risk.blocks(7)))
        self.assertTrue(((a[:, 1::2]-a[:, :6:2]) % 7 == 1).all())
        v = np.arange(-3., 4.)
        result = risk.bootstrap(v,v,a,7)
        self.assertEqual((result['delta05'], result['delta95']), (0,0))
        self.assertIsNone(risk.bootstrap(v,v,a,0))
        losses = risk.bootstrap(np.full(7,-100.),v,a,7)
        self.assertEqual((losses['loss_pct'], losses['dd95'], losses['drop500_pct']), (100,700,100))

    def test_selection_uses_training_only_and_requires_coverage(self):
        data = grid()
        with tempfile.TemporaryDirectory() as folder:
            ref = Path(folder)/'train.json'
            ref.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                rg.load_plan(ref,'BTCUSD',date(2026,1,8))
            plan = rg.load_plan(ref,'BTCUSD',date(2026,1,9))
            self.assertEqual(plan['rule'], 'REG_100')
            for row in data['runs']:
                row.update(summary=dict(net=0, drawdown=0, wins=0, trades=0), trades=[], decisions=[])
            self.assertEqual(risk.rank(data), [])
            data['runs'].pop()
            with self.assertRaises(ValueError):
                risk.rank(data)

    def test_inconsistent_profit_or_votes_rejected(self):
        data = grid()
        row = data['runs'][0]
        row['summary']['net'] = 100
        with self.assertRaises(ValueError):
            risk.series(data, row)
        row['summary']['net'] = 6
        row['decisions'].pop()
        with self.assertRaises(ValueError):
            risk.series(data, row)

    def test_validation_is_bound_to_plan_and_astra_controls(self):
        from quantlab.review import MODEL
        train = dict(grid(), policy='test')
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / f'{n}.json' for n in ('selection','validation','astra')]
            paths[0].write_text(json.dumps(train))
            plan = rg.load_plan(paths[0], 'BTCUSD', date(2026,1,9))
            test = dict(grid(), start='2026-01-09', end_exclusive='2026-01-17', policy='test', plan=plan)
            test['runs'] = [r for r in test['runs'] if r['arm'] in ('motor','guard',plan['rule'])]
            for row in test['runs']:
                for d, t in zip(row['decisions'],row['trades']):
                    d['at'] += 8 * 86400
                    t['entry_at'] += 8 * 86400
                    t['exit_at'] += 8 * 86400
            paths[1].write_text(json.dumps(test))
            other = json.loads(json.dumps(test))
            other.update(mode='astra', plan=dict(source=MODEL, rule='PULLBACK',training_end_exclusive='2026-01-09'))
            for row in other['runs']:
                if row['arm'] == plan['rule']:
                    row['arm'] = 'PULLBACK'
            paths[2].write_text(json.dumps(other))
            report = risk.assess(*paths)
            self.assertEqual(len(report['rows']),8)
            self.assertIn('SMALL_SAMPLE',report['flags'])
            other['runs'][0]['trades'][0]['net'] += 1
            paths[2].write_text(json.dumps(other))
            with self.assertRaises(ValueError):
                risk.assess(*paths)
            test['plan']['rule'] = 'REG_075'
            paths[1].write_text(json.dumps(test))
            with self.assertRaises(ValueError):
                risk.assess(*paths[:2])

    def test_synthetic_cache_keys_on_identity_and_symbol(self):
        from replay_synthetics import cache_closed_signal
        calls = []
        read = cache_closed_signal(lambda symbol,frame: calls.append((symbol,frame)) or len(calls))
        a, b = object(), object()
        self.assertEqual([read('A',a),read('A',a),read('B',a),read('B',b)], [1,1,2,3])

    def test_late_weights_blocked(self):
        with self.assertRaises(ValueError):
            rg.weights('XAUUSD', b'', quant.ENGINE, date(2026,1,1))
