"""Serve the real dashboard routes against fake identity and no broker/database clients."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

import risk_report


def snapshot():
    risk = dict(p05=-10, p50=0, p95=30, loss_pct=41, dd95=20, drop500_pct=0, delta05=-2, delta95=8)
    rows = [dict(cost=c, arm=a, trades=6, net=8.35, drawdown=4.8, risk=risk)
            for c in ('base','stress') for a in ('motor','guard','REG_100')]
    return dict(schema='quantlab-risk-v1', block=2, paths=10000, studies=[dict(
        start='2026-01-09', end='2026-01-17', training_start='2026-01-01', training_end='2026-01-09',
        symbol='BTCUSD', choice='REG_100', flags=['SMALL_SAMPLE'], rows=rows, raw='private-not-for-output')])


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        auth = Mock()
        auth.get_authenticated_user.side_effect = lambda token: NS(id=token) if token in ('owner','other') else None
        services = {'config': NS(ORACLE_PUBLIC_ORIGIN='http://localhost'), 'auth_service': auth,
                    'settings_service': Mock(), 'deriv_service': Mock(), 'ai_service': Mock()}
        spec = importlib.util.spec_from_file_location('test_dashboard_app', risk_report.BACKEND / 'app.py')
        mod = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {**services, 'test_dashboard_app': mod}):
            spec.loader.exec_module(mod)
            cls.monitor = sys.modules['lab_monitor']
            cls.capital = sys.modules['capital']
            cls.evaluator = sys.modules['ai_monitor']
        mod.app.testing = True
        cls.client = mod.app.test_client()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.report = Path(folder.name) / 'risk.json'
        self.report.write_text(json.dumps(snapshot()))
        env = patch.dict(os.environ, ORACLE_QUANTLAB_REPORT=str(self.report), ORACLE_MT5_DEMO_OWNER_ID='owner')
        env.start()
        self.addCleanup(env.stop)

    def fetch(self, token):
        return self.client.get('/quantlab/risk', headers={'Authorization':'Bearer '+token})

    def test_owner_only_and_no_cache(self):
        for token, expected in [('',401), ('expired',401), ('other',403), ('owner',200)]:
            res = self.fetch(token)
            self.assertEqual(res.status_code, expected)
            self.assertIn('no-store', res.headers['Cache-Control'])
            self.assertEqual('BTCUSD' in res.text, expected == 200)
            self.assertNotIn('private-not-for-output', res.text)
        self.assertEqual(self.client.post('/quantlab/risk').status_code,405)
        os.environ.pop('ORACLE_MT5_DEMO_OWNER_ID')
        self.assertEqual(self.fetch('owner').status_code,403)

    def test_candidate_access_and_failure_isolation(self):
        import time
        feed=self.report.parent
        def example(symbol,age=0):
            return dict(symbol=symbol,at=int(time.time())-age,status='ok',items=[dict(symbol=symbol)])
        with patch.object(self.monitor,'MARKETS',feed):
            for key,item in [('XAUUSD',example('XAUUSD')),('EURUSD',example('GBPUSD')),
                             ('GBPUSD',example('GBPUSD',6200)),('USDJPY',dict(example('USDJPY'),weights='private'))]:
                (feed/(key+'.json')).write_text(json.dumps(item))
            for token,code in [('',401),('other',403),('owner',200)]:
                res=self.client.get('/research/candidates',headers={'Authorization':'Bearer '+token})
                self.assertEqual(res.status_code,code)
                self.assertIn('no-store',res.headers['Cache-Control'])
                self.assertNotIn('private',res.text)
            self.assertEqual([k for k,v in res.json['markets'].items() if v['status']=='ok'],['XAUUSD'])
            self.assertEqual(self.client.post('/research/candidates').status_code,405)

    def test_ai_dashboard_owner_only(self):
        with patch.object(self.evaluator,'report',return_value={'gold':None}) as read:
            for token,code in [('',401),('expired',401),('other',403),('owner',200)]:
                res=self.client.get('/ai/monitor?days=7',headers={'Authorization':'Bearer '+token})
                self.assertEqual(res.status_code,code)
                self.assertIn('no-store',res.headers['Cache-Control'])
                self.assertEqual('gold' in res.json,code==200)
            self.assertEqual(read.call_count,1)
        self.assertEqual(self.client.post('/ai/monitor').status_code,405)
        self.assertEqual(self.client.get('/ai/monitor?days=-1',headers={'Authorization':'Bearer owner'}).status_code,400)
        self.assertIn('id="page-ai-monitor"',self.client.get('/').text)

    def test_capital_get_only_and_private(self):
        with patch.object(self.capital,'read_snapshot',return_value={'budget':100}) as read, patch.object(self.capital,'paper',return_value=None):
            for token,code in [('',401),('expired',401),('other',403),('owner',200)]:
                res=self.client.get('/risk/capital',headers={'Authorization':'Bearer '+token})
                self.assertEqual(res.status_code,code)
                self.assertIn('no-store',res.headers['Cache-Control'])
                self.assertEqual('budget' in res.json,code==200)
            self.assertEqual(read.call_count,1)
        self.assertEqual(self.client.post('/risk/capital').status_code,405)
        self.assertEqual(self.client.get('/risk/capital',headers={'Authorization':'Bearer owner'}).status_code,503)

    def test_btc_private_incremental_and_stale(self):
        from shadow.panel_feed import project
        import time
        now=int(time.time())
        feed=self.report.parent
        path=feed/'pulse.json'
        summary=dict(opened=0,closed=0,wins=0,realized=0,floating=0,buy=0,sell=0,cost=0,dd=0,dd_pct=0)
        state=dict(start=now,until=now+30*86400,seen=now,stamp=now,missed=0,done=False,
                   history=[],books={k:[] for k in ['F','SELL','E']},summaries={k:summary for k in ['F','SELL','E']},
                   bars=['private'],identity='secret')
        published=project(state)
        (feed/'study.json').write_text(json.dumps(dict(revision='a',study=published)))
        pulse=dict(phase='ok',revision='a',published=now,collector=now,tick=dict(time=now,bid=10,ask=11))
        path.write_text(json.dumps(pulse))
        def read(token='owner',suffix=''):
            return self.client.get('/quantlab/btc'+suffix,headers={'Authorization':'Bearer '+token})
        with patch.object(self.monitor, 'FEED', feed):
            for token,status in [('',401),('expired',401),('other',403),('owner',200)]:
                r=read(token)
                self.assertEqual(r.status_code,status)
                self.assertIn('no-store',r.headers['Cache-Control'])
                self.assertEqual('study' in r.json,status==200)
                self.assertNotIn('secret',r.text)
                self.assertNotIn('bars',r.text)
            self.assertEqual(set(r.json['study']['arms']),{'F','SELL','E'})
            for token,status in [('',401),('expired',401),('other',403),('owner',200)]:
                res=self.client.get('/quantlab/alerts?since=a&observer=a',headers={'Authorization':'Bearer '+token})
                self.assertEqual(res.status_code,status)
                self.assertIn('no-store',res.headers['Cache-Control'])
                self.assertNotIn('study',res.json)
                self.assertNotIn('secret',res.text)
            self.assertEqual(len(res.json['rows']),3)
            with patch.object(self.monitor,'ADAPTIVE',feed/'adaptive.json'):
                for stamp,expected in [(now-5500,'stale'),(now,'ok')]:
                    (feed/'adaptive.json').write_text(json.dumps(dict(at=stamp,status='ok',items=[])))
                    response=self.client.get('/quantlab/alerts',headers={'Authorization':'Bearer owner'})
                    self.assertEqual(response.json['adaptive']['status'],expected)
            self.assertEqual(self.client.post('/quantlab/alerts').status_code,405)
            with patch.object(self.monitor, 'SELECTION', feed/'selection.json'):
                current=feed/'selection.json'
                for raw in ['{','{}',json.dumps(dict(revision='old', version=1))]:
                    current.write_text(raw)
                    self.assertIsNone(read().json['selector'])
                current.write_text(json.dumps(dict(revision='a',version=1,stamp=now)))
                self.assertEqual(read(suffix='?since=a').json['selector']['stamp'],now)
                self.assertNotIn('selector',read(suffix='?since=a&observer=a').json)
                self.assertNotIn('selector',read('other').json)
            self.assertNotIn('study',read(suffix='?since=a').json)
            self.assertEqual(self.client.post('/quantlab/btc').status_code,405)
            pulse.update(published=now-70)
            path.write_text(json.dumps(pulse))
            self.assertEqual(read().json['phase'],'stale')
            self.assertIsNone(read().json['tick'])
            path.write_text('{')
            self.assertEqual(read().status_code,503)
            path.unlink()
            self.assertEqual(read().status_code,503)

    def test_offline_and_authenticated_view_share_template(self):
        response = self.fetch('owner')
        self.assertEqual(response.text.strip(), risk_report.render_report(snapshot()).strip())
        self.assertIn('Amostra curta',response.text)
        self.assertNotIn('<script',response.text)
        page = self.client.get('/').text
        self.assertIn('id="page-quantlab"',page)
        self.assertIn('id="page-btc-lab"',page)
        self.assertIn('data-oracle-page="btc-lab"',page)
        self.assertIn('/static/btc-lab.js',page)
        self.assertIn('data-oracle-page="quantlab"',page)
        self.assertIn('sandbox=""',page)
        self.assertNotIn('BTCUSD · REG_100',page)

    def test_invalid_oversized_or_missing_report_is_not_served(self):
        bad = snapshot()
        bad['studies'][0]['rows'][0]['arm'] = '<img onerror=alert(1)>'
        for value in ['{', 'x'*131073, json.dumps(bad)]:
            self.report.write_text(value)
            response = self.fetch('owner')
            self.assertEqual(response.status_code, 503)
            self.assertNotIn('onerror',response.text)
            self.assertNotIn(str(self.report),response.text)
        os.environ.pop('ORACLE_QUANTLAB_REPORT')
        self.assertEqual(self.fetch('owner').status_code,503)

    def test_duplicate_and_nonfinite_metrics_rejected(self):
        data = snapshot()
        data['studies'][0]['rows'][1]['risk']['loss_pct'] = float('nan')
        with self.assertRaises(ValueError):
            risk_report.render_report(data)
        data = snapshot()
        data['studies'][0]['rows'].append(data['studies'][0]['rows'][0])
        with self.assertRaises(ValueError):
            risk_report.render_report(data)
