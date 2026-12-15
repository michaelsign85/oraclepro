import json
import os
from dataclasses import asdict, replace
from pathlib import Path
from types import SimpleNamespace as NS
from datetime import date, datetime, timezone
import tempfile
import unittest
from unittest.mock import Mock, patch

import quant
from quantlab import capture, review
from quantlab.report import render


def proposal():
    return review.Proposal.build(1700000000, 'BTCUSD', 'TREND', 'BUY', 100, 98, 103,
                                 .1, 20, 10000, list(range(87, 100)))


class TestResearch(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'ORACLE_ASTRA_API_KEY': 'fake-test-key'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def reviewer(self, mode='astra', limit=1, path=':memory:'):
        judge = review.Reviewer(path, mode, limit)
        self.addCleanup(judge.close)
        return judge

    def test_cli_example_offline_and_one_call(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(review, 'ask_astra',
                return_value=('WAIT', 'Teste', 22, 3)) as api:
            inputs = Path(__file__).with_name('shadow_example.jsonl')
            argv = ['quant.py', 'shadow', '--input', str(inputs), '--out', folder]
            with patch('sys.argv', argv):
                self.assertEqual(quant.main(), 0)
            api.assert_not_called()
            with patch('sys.argv', argv + ['--mode', 'astra', '--max-calls', '1']):
                self.assertEqual(quant.main(), 0)
            api.assert_called_once()
            report = json.loads((Path(folder) / 'results.json').read_text(encoding='utf-8'))
            self.assertEqual(report['votes'], {'guard:VETO': 1, review.MODEL + ':WAIT': 1})
            self.assertTrue((Path(folder) / 'report.html').is_file())

    def test_local_and_cached_only_never_use_api(self):
        with patch.object(review, 'ask_astra') as api:
            self.assertEqual(self.reviewer('local', 0).review(proposal())['vote'], 'FOLLOW')
            self.assertEqual(self.reviewer(limit=0).review(proposal())['vote'], 'WAIT')
            api.assert_not_called()

    def test_limits_precede_api(self):
        judge = self.reviewer()
        with patch.object(review, 'ask_astra') as api:
            for change in [dict(risk_pct=.501), dict(reward_risk=.99), dict(spread_r=.251)]:
                result = judge.review(replace(proposal(), **change))
                self.assertEqual((result['vote'], result['source']), ('VETO', 'guard'))
            api.assert_not_called()

    def test_cached_vote_cannot_override_risk(self):
        judge = self.reviewer()
        risky = replace(proposal(), risk_pct=9)
        judge.review(risky)
        with judge.db:
            judge.db.execute("UPDATE votes SET vote='FOLLOW',source='astra'")
        self.assertEqual(judge.review(risky)['vote'], 'VETO')

    def test_bad_numeric_inputs(self):
        for change in [dict(risk_pct=float('nan')), dict(spread_r=float('inf')), dict(at=False),
                       dict(direction='REVERSE'), dict(reward_risk=0), dict(symbol='a\nb')]:
            with self.assertRaises(ValueError):
                replace(proposal(), **change)

    def test_idempotent_across_processes_and_capped(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(review, 'ask_astra', return_value=('FOLLOW', 'ok', 80, 4)) as api:
            path = Path(folder) / 'audit.sqlite3'
            first = self.reviewer(path=path)
            result = first.review(proposal())
            self.assertEqual(result['vote'], 'FOLLOW')
            self.assertEqual(first.review(replace(proposal(), at=1700000001))['vote'], 'WAIT')
            first.close()
            cached = self.reviewer(limit=0, path=path)
            self.assertEqual(cached.review(proposal()), result)
            self.assertNotIn('fake-test-key', str(cached.db.execute('SELECT * FROM votes').fetchall()))
            cached.close()
            api.assert_called_once()
            features = api.call_args.args[0]
            self.assertFalse({'at', 'net', 'equity', 'entry', 'volume', 'ticket'} & features.keys())

    def test_structured_contract_rejects_extra_fields_and_incomplete(self):
        reply = {'status': 'completed', 'output': [{'type': 'message', 'content': [
            {'type': 'output_text', 'text': '{"vote":"WAIT","reason":"incerto"}'}]}]}
        with patch('requests.Session') as factory:
            post = factory.return_value.__enter__.return_value.post
            post.return_value.status_code = 200
            post.return_value.json.return_value = reply
            self.assertEqual(review.ask_astra({}, 'test')[0], 'WAIT')
            payload = post.call_args.kwargs['json']
            self.assertFalse(payload['store'])
            self.assertEqual(payload['model'], 'gpt-6.3-astra')
            self.assertNotIn('tools', payload)
            self.assertFalse(post.call_args.kwargs['allow_redirects'])
            for text in ['{"vote":"BUY","reason":"x"}', '{"vote":"FOLLOW","reason":"ok","lot":20}', '{}']:
                reply['output'][0]['content'][0]['text'] = text
                with self.assertRaises(ValueError):
                    review.ask_astra({}, 'test')
            reply['status'] = 'incomplete'
            with self.assertRaises(ValueError):
                review.ask_astra({}, 'test')

    def test_planning_response_diagnostics_do_not_expose_http_body(self):
        with patch('requests.Session') as factory:
            post = factory.return_value.__enter__.return_value.post
            post.return_value.status_code = 403
            post.return_value.text = 'sensitive'
            with self.assertRaisesRegex(review.AstraResponseError, '^HTTP 403$'):
                review.ask_astra({}, 'test', 'test', ('NO_CHANGE',))
            post.return_value.status_code = 200
            post.return_value.json.return_value = {'status': 'incomplete', 'incomplete_details': {'reason':'max_output_tokens'}}
            with self.assertRaisesRegex(review.AstraResponseError, 'Limite de saída'):
                review.ask_astra({}, 'test', 'test', ('NO_CHANGE',))
            post.return_value.json.return_value = {'status': 'completed', 'output': [{'type':'message', 'content':[
                {'type':'output_text', 'text':json.dumps(dict(vote='NO_CHANGE', reason='a\nb'))}]}]}
            self.assertEqual(review.ask_astra({}, 'test', 'test', ('NO_CHANGE',))[:2], ('NO_CHANGE', 'a b'))

    def test_timeout_opens_circuit(self):
        with patch.object(review, 'ask_astra', side_effect=TimeoutError('do not persist')) as api:
            judge = self.reviewer(limit=10)
            self.assertEqual(judge.review(proposal())['source'], 'error')
            self.assertEqual(judge.review(replace(proposal(), at=1700000001))['source'], 'unavailable')
            self.assertNotIn('do not persist', str(judge.db.execute('SELECT * FROM votes').fetchall()))
            api.assert_called_once()

    def test_shadow_duplicate_invalid_and_escaped_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            events = Path(tmp) / 'source.jsonl'
            events.write_text((json.dumps(asdict(proposal())) + '\n') * 2 + 'invalid\n')
            judge = self.reviewer()
            with patch.object(review, 'ask_astra', return_value=('FOLLOW', '<script>bad</script>', 1, 1)):
                data = quant.shadow(events, judge)
            self.assertEqual((len(data['events']), data['invalid']), (1, 1))
            html = render(dict(data, model=review.MODEL, votes=judge.counts, calls=1, tokens_in=1, tokens_out=1, policy='test'))
            self.assertNotIn('<script>', html)
            self.assertIn('&lt;script&gt;', html)

    def test_research_plan_is_frozen_and_keeps_guard(self):
        from quantlab import research
        data = dict(start='2026-01-01', end_exclusive='2026-01-12', symbol='BTCUSD', policy=review.POLICY,
                    command='replay', runs=[dict(arm=arm, costs='base', incomplete=0,
                    summary=dict(net=-2, trades=43, drawdown=50, wins=22), trades=[{'private': True}])
                    for arm in ('guard', 'motor')])
        with tempfile.TemporaryDirectory() as tmp, patch.object(research, 'ask_astra',
                return_value=('LOW_FRICTION', 'Custo elevado', 16, 7)) as api:
            path = Path(tmp) / 'results.json'
            path.write_text(json.dumps(data))
            judge = self.reviewer()
            start = date(2026, 1, 12)
            for symbol, when in [('XAUUSD', start), ('BTCUSD', date(2026, 1, 11))]:
                with self.assertRaises(ValueError):
                    research.prepare(path, symbol, when, judge)
            api.assert_not_called()
            plan = research.prepare(path, 'BTCUSD', start, judge)
            self.assertEqual(plan, research.prepare(path, 'BTCUSD', start, judge))
            api.assert_called_once()
            self.assertNotIn('private', str(api.call_args.args[0]))
            self.assertEqual(research.apply(plan, replace(proposal(), spread_r=.11))['vote'], 'VETO')
            self.assertEqual(research.apply(plan, replace(proposal(), risk_pct=.51))['source'], 'guard')
            self.assertEqual(research.apply(plan, proposal())['vote'], 'FOLLOW')
            data['runs'][0]['incomplete'] = 1
            with self.assertRaises(ValueError):
                research.training_summary(data, 'BTCUSD', start)

    def test_survey_rule_boundaries_and_guard(self):
        from quantlab import research
        p = replace(proposal(), momentum_3=2., momentum_12=1., volatility=1., spread_r=.10)
        def follows(rule, **changes):
            return research.apply({'rule': rule}, replace(p, **changes))['vote'] == 'FOLLOW'
        for rule in research.SURVEY:
            self.assertFalse(follows(rule, risk_pct=.51))
        self.assertTrue(follows('COST_TREND'))
        self.assertFalse(follows('COST_TREND', spread_r=.101))
        self.assertFalse(follows('COST_TREND', momentum_12=-1))
        self.assertTrue(follows('NO_CHASE'))
        self.assertFalse(follows('NO_CHASE', momentum_3=-2.1))
        self.assertTrue(follows('PULLBACK', momentum_3=-1))
        self.assertFalse(follows('PULLBACK', momentum_12=-1))
        self.assertTrue(follows('REVERSAL', momentum_12=-1))
        self.assertFalse(follows('REVERSAL', momentum_3=0))

    def test_deepseek_plan_uses_its_endpoint_and_reuses_its_saved_answer(self):
        from quantlab import research
        data = dict(start='2026-01-01', end_exclusive='2026-01-12', symbol='BTCUSD', policy=review.POLICY,
                    command='replay', runs=[dict(arm=arm, costs='base', incomplete=0,
                    summary=dict(net=-2, trades=43, drawdown=50, wins=22)) for arm in ('guard', 'motor')])
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, DEEPSEEK_API_KEY='deepseek-test-key'), \
                patch('requests.Session') as factory:
            path = Path(tmp) / 'reference.json'
            path.write_text(json.dumps(data))
            post = factory.return_value.__enter__.return_value.post
            post.return_value.status_code = 200
            post.return_value.json.return_value = {
                'status': 'completed', 'usage': {'input_tokens': 24, 'output_tokens': 7},
                'output': [{'type': 'message', 'content': [
                    {'type': 'output_text', 'text': '{"vote":"LOW_FRICTION","reason":"Custos altos"}'}]}],
            }
            judge = self.reviewer(mode='deepseek')
            start = date(2026, 1, 12)
            plan = research.prepare(path, 'BTCUSD', start, judge)
            self.assertEqual(plan, research.prepare(path, 'BTCUSD', start, judge))
            self.assertEqual((plan['rule'], plan['source']), ('LOW_FRICTION', 'deepseek-v4-pro'))
            self.assertEqual((judge.calls, judge.tokens_in, judge.tokens_out), (1, 24, 7))
            post.assert_called_once()
            self.assertEqual(post.call_args.args[0], 'https://api.deepseek.com/responses')
            self.assertEqual(post.call_args.kwargs['headers']['Authorization'], 'Bearer deepseek-test-key')
            self.assertEqual(post.call_args.kwargs['json']['model'], 'deepseek-v4-pro')
            self.assertFalse(post.call_args.kwargs['allow_redirects'])

    def test_astra_survey_needs_complete_matrix_and_nonempty_arms(self):
        from quantlab import research
        data = dict(start='2026-01-01', end_exclusive='2026-01-12', symbol='BTCUSD', policy=review.POLICY,
                    mode='local', survey=True, calls=0, command='replay', runs=[
                        dict(arm=arm, costs=costs, incomplete=0, summary=dict(net=12, trades=6, drawdown=8, wins=4))
                        for costs in ('base', 'stress') for arm in ('motor', 'guard', *research.SURVEY)])
        start = date(2026, 1, 12)
        with tempfile.TemporaryDirectory() as tmp, patch.object(research, 'ask_astra',
                return_value=('REVERSAL', 'Teste', 10, 6)) as api:
            path = Path(tmp) / 'reference.json'
            judge = self.reviewer()
            omitted = data['runs'].pop()
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                research.prepare(path, 'BTCUSD', start, judge)
            api.assert_not_called()
            omitted['summary'] = dict(net=0, trades=0, drawdown=0, wins=0)
            data['runs'].append(omitted)
            path.write_text(json.dumps(data))
            plan = research.prepare(path, 'BTCUSD', start, judge)
            self.assertEqual(plan['rule'], 'REVERSAL')
            self.assertEqual(research.prepare(path, 'BTCUSD', start, judge), plan)
            api.assert_called_once()
            stats, _, _, choices = api.call_args.args
            self.assertEqual(len(stats['stats']), 16)
            self.assertEqual(stats['stats']['base:guard']['net_per_trade'], 2)
            self.assertNotIn(omitted['arm'], choices)
            self.assertIn('NO_CHANGE', choices)

    def test_simulated_prices_have_no_lookahead(self):
        import market_history
        import pandas as pd
        frame = pd.DataFrame({'price': list(range(500))})
        _, before = market_history.inference_sequences(frame, ['price'], 5)
        frame.loc[499, 'price'] = 1000000
        _, after = market_history.inference_sequences(frame, ['price'], 5)
        self.assertTrue((before[:-1] == after[:-1]).all())
        self.assertFalse((before[-1] == after[-1]).all())
        both = NS(open=100, high=105, low=90)
        self.assertEqual(market_history.stop_or_target({'sl': 95, 'tp': 102, 'direction': 'BUY'}, both, .2, .1), (94.9, 'SL'))

    def test_passive_capture_excludes_open_and_future_bars(self):
        now = 1700000100
        broker = Mock()
        broker.order_calc_profit.return_value = -20
        broker.account_info.return_value = NS(equity=10000)
        bars = [dict(time=now + i * 300, close=100+i) for i in range(-13, 3)]
        broker.copy_rates_from_pos.return_value = bars
        args = (broker, 'BTCUSD', 'BTCUSD', 'BUY', 'TREND', now, 100, 98, 103, .1, .1)
        event = capture.snapshot(*args)
        bars[-3]['close'] = 1e8
        self.assertEqual(capture.snapshot(*args), event)
        broker.order_send.assert_not_called()


class TestEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import market_history
        from main import TradingEngine
        from modules.execution import OrderExecutor
        from modules.automatic_synthetics import SyntheticDecision
        cls.trading = TradingEngine
        cls.order = OrderExecutor
        cls.decision = SyntheticDecision
        cls.mt5 = market_history.mt5

    def setUp(self):
        self.mt5.TRADE_ACTION_DEAL = 1
        self.mt5.ORDER_TIME_GTC = 0
        self.mt5.TRADE_RETCODE_DONE = 10009
        self.mt5.positions_get = Mock(return_value=())
        self.mt5.order_send = Mock()
        self.mt5.order_check = Mock()
        self.engine = self.order(NS(trading=NS(symbol='XAUUSD', magic_number=1, lot_size=.01, deviation=10),
                                    resolve_broker_symbol=lambda symbol: symbol))
        self.engine._validate_pre_trade = Mock(return_value=True)
        self.engine._get_filling_mode = Mock(return_value=0)
        self.engine._get_tick = Mock(return_value=NS(ask=101, bid=100, time=1700000000))

    def test_no_fallback_size_no_inverted_brackets(self):
        for args in [('BUY', 0, 99, 106), ('BUY', .01, 101, 106), ('SELL', .01, 99, 105),
                     ('BUY', .01, float('nan'), 110)]:
            self.assertFalse(self.engine.open_position(*args).success)
        self.mt5.order_check.assert_not_called()
        self.mt5.order_send.assert_not_called()

    def test_reject_check_instead_of_widening_stop(self):
        for check in [None, NS(retcode=10016), NS(retcode=10019)]:
            self.mt5.order_check.return_value = check
            result = self.engine.open_position('BUY', .01, 99, 106)
            self.assertFalse(result.success)
            self.assertEqual(result.sl, 99)
        self.mt5.order_send.assert_not_called()

    def test_failed_observer_cannot_change_successful_fill(self):
        self.mt5.order_check.return_value = NS(retcode=0)
        self.mt5.order_send.return_value = NS(retcode=10009, order=1, price=101, comment='ok')
        with patch.object(capture, 'observe', side_effect=RuntimeError('unavailable')):
            self.assertTrue(self.engine.open_position('BUY', .01, 99, 106).success)
        self.mt5.order_send.assert_called_once()

    def test_rejected_synthetic_does_not_consume_cooldown(self):
        worker = self.trading.__new__(self.trading)
        worker._settings = self.engine._settings
        worker._settings.automatic_synthetics = NS(weekend_only=False)
        worker._track_closed_trades = lambda: True
        worker._last_trade_time = {}
        worker.auto_synth_engine = Mock()
        worker.auto_synth_engine.generate_decision.return_value = self.decision(True, symbol='Boom 1000 Index',
            direction='SELL', recommendedLot=.1, stopLoss=110, takeProfit=90, entryATR=5)
        worker.executor = Mock()
        worker.orchestrator = Mock()
        worker.executor.open_position.side_effect = [NS(success=False), NS(success=True)]
        worker._process_synthetic_symbol('Boom 1000 Index', 1)
        self.assertFalse(worker._last_trade_time)
        worker.auto_synth_engine.record_open.assert_not_called()
        worker.orchestrator.on_signal.assert_not_called()
        worker._process_synthetic_symbol('Boom 1000 Index', 2)
        worker.auto_synth_engine.record_open.assert_called_once()
        self.assertEqual(worker._entry_atr['Boom 1000 Index'], 5)

    def test_synthetic_weekend_uses_manaus_midnight(self):
        worker = self.trading.__new__(self.trading)
        worker._settings = NS(resolve_broker_symbol=lambda symbol: symbol,
                              automatic_synthetics=NS(weekend_only=True))
        worker._track_closed_trades = lambda: True
        worker.auto_synth_engine = Mock()
        worker.auto_synth_engine.generate_decision.return_value = self.decision(
            True, symbol='Boom 1000 Index', direction='SELL', recommendedLot=.1, stopLoss=110, takeProfit=90)
        worker.executor = Mock()
        worker.executor.open_position.return_value = NS(success=False)
        for day, hour, minute, allowed in ((19, 3, 59, False), (19, 4, 0, True),
                                           (21, 3, 59, True), (21, 4, 0, False)):
            with self.subTest(day=day, hour=hour, minute=minute):
                utc = datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)
                worker.executor.reset_mock()
                with patch('main.datetime') as clock:
                    clock.now.side_effect = utc.astimezone
                    worker._process_synthetic_symbol('Boom 1000 Index', 1)
                self.assertEqual(worker.executor.open_position.call_count, int(allowed))


if __name__ == '__main__':
    unittest.main()
