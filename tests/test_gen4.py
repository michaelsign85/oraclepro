import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np
import pandas as pd

import gen4
import gen4_report
import gen4_watch
from quantlab import expected as ev, funding, independent as sim, meta, public_data, review


def bars(n=600):
    rng=np.random.default_rng(32)
    close=100+rng.normal(0,.5,n).cumsum()
    return pd.DataFrame(dict(open=close,high=close+1,low=close-1,close=close,volume=100.,taker_buy=70.,trade_count=100),
                        index=pd.date_range('2024-01-01',periods=n,tz='UTC',freq='h'))


class SourceTests(unittest.TestCase):
    def test_reject_invalid_flow_without_altering_legacy_schema(self):
        def source(buys):
            stream=io.BytesIO()
            with zipfile.ZipFile(stream,'w') as z:
                z.writestr('BTCUSDT-1h-2024-01.csv','\n'.join(f'{t},10,12,9,11,90,{t+3599999},999,7,{buys},0,0'
                           for t in range(1704067200000,1706745600000,3600000)))
            raw=stream.getvalue()
            return raw,'2024-01',hashlib.sha256(raw).hexdigest()
        self.assertEqual(public_data.decode(*source(10),with_flow=True)[0][-2:],(10,7))
        self.assertEqual(len(public_data.decode(*source(10))[0]),6)
        with self.assertRaises(ValueError):public_data.decode(*source(91),with_flow=True)

    def test_funding_schema_integrity_and_interval(self):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as z:
            z.writestr('BTCUSDT-fundingRate-2024-01.csv','calc_time,funding_interval_hours,last_funding_rate\n1704067200000,4,0.0001\n')
        raw=stream.getvalue()
        self.assertEqual(funding.decode(raw,'2024-01',hashlib.sha256(raw).hexdigest()),[(1704067200000,2.)])
        with self.assertRaises(ValueError):funding.decode(raw,'2024-01','broken')

    def test_funding_cutoff_milliseconds_and_staleness(self):
        index=bars().index
        rates=pd.Series([2., 3.],index=[index[10],index[18]+pd.Timedelta(milliseconds=5)])
        joined=funding.align(rates,index)
        self.assertTrue(pd.isna(joined.iloc[34].funding))
        self.assertEqual(joined.iloc[35].funding,2.)
        self.assertEqual(joined.iloc[43].funding,2.)
        self.assertEqual(joined.iloc[44].funding,3.)
        self.assertTrue(pd.isna(joined.iloc[56].funding))
        with self.assertRaises(ValueError):funding.align(rates.iloc[::-1], index)

    def test_no_current_or_future_flow_or_funding(self):
        frame=bars(); rates=pd.Series(1.,index=frame.index[::8]); t=267
        prior=ev.design(frame,rates)
        changed=frame.copy();changed.iloc[t-1:]*=1.5;changed.loc[frame.index[t-1]:,'taker_buy']=40.
        rates.loc[frame.index[t-24]:]=10
        after=ev.design(changed,rates)
        pd.testing.assert_frame_equal(prior.iloc[:t+1],after.iloc[:t+1])
        self.assertAlmostEqual(prior.iloc[t]['imbalance_6'],.4)
        self.assertFalse(np.isclose(prior.iloc[t+1].imbalance_1,after.iloc[t+1].imbalance_1))


class ObservationTests(unittest.TestCase):
    def test_no_private_or_stale_data(self):
        now=1700000000000
        item=dict(openInterest='1000',symbol='BTCUSDT',time=now-5000)
        self.assertEqual(gen4_watch.context(item,now)['btc'],1000)
        for changes in [dict(time=now+10),dict(time=now-120001),dict(symbol='other'),dict(openInterest='nan')]:
            with self.assertRaises(ValueError):gen4_watch.context(item|changes,now)
        with patch('requests.Session') as session:
            with self.assertRaises(ValueError):gen4_watch.derivatives(session,'account')
            session.get.assert_not_called()

    def test_reject_irregular_or_future_funding(self):
        now=1700000000000
        items=[dict(symbol='BTCUSDT',fundingTime=now-i*28800000,fundingRate='.0001') for i in range(12)]
        self.assertEqual(len(gen4_watch.funding_series(items,now)),12)
        with self.assertRaises(ValueError):gen4_watch.funding_series(items,now-1)
        with self.assertRaises(ValueError):gen4_watch.funding_series(items[:3]+items[4:],now)

    def test_rank_and_paired_error_have_known_signs(self):
        index=pd.date_range('2025-01-01',periods=40,freq='12h',tz='UTC')
        returns=np.tile([2.,-1.],20)
        sample=pd.DataFrame(dict(net=returns,SPOT=0.,FLOW=returns,FUNDING=returns,RANK80=returns>0),index=index)
        result=gen4_report.paired(sample,index[0],20)
        self.assertEqual(result['rank_edge']['p05'],3.)
        self.assertEqual(result['flow_mse']['p95'],-2.5)
        self.assertEqual(result['funding_mse']['mean'],0.)
        sample['RANK80']=False
        self.assertIsNone(gen4_report.paired(sample,index[0],20)['rank_edge'])


class ExpectedTests(unittest.TestCase):
    def test_target_uses_net_not_just_sign(self):
        frame=bars(); p=pd.DataFrame({'atr':[1.,1.,1.]},index=frame.index[[30,30,-40]])
        labels=meta.labeled(frame,p,with_net=True)
        self.assertEqual(len(labels),2)
        self.assertEqual(labels.weight.tolist(),[.5,.5])
        self.assertNotIn('net',meta.labeled(frame,p))
        self.assertEqual(labels.win.tolist(),(labels.net>0).astype(int).tolist())
        tape=frame[['open','high','low']].to_numpy()
        self.assertAlmostEqual(labels.iloc[0].net,meta.outcome(tape,30,1.)['net'])

    def test_fit_reproduces_json_and_purges_boundaries(self):
        rng=np.random.default_rng(44)
        t=pd.DataFrame({'feature':rng.normal(size=600),'rule':list(sim.RULES)*200,'weight':1.},
                       index=pd.date_range('2022-01-01',periods=600,freq='h',tz='UTC'))
        t['net']=t.feature*5
        with self.assertRaises(ValueError): ev.fit_one(t[:350],t[351:],('feature',))
        m=ev.fit_one(t[:350],t[400:],('feature',))
        self.assertEqual(len(m['trees']),80)
        self.assertTrue(0<=m['slope']<=1)
        np.testing.assert_equal(ev.raw_predict(t,m), ev.raw_predict(t,json.loads(json.dumps(m))))
        t.iloc[0,0]=np.nan
        self.assertTrue(np.isnan(ev.raw_predict(t,m)[0]))

    def test_cutoff_and_research_only_arm(self):
        table=pd.DataFrame({'FLOW':[.999,1,np.nan], 'RANK80':[True,False,False]})
        self.assertEqual(ev.accept(table,'FLOW').tolist(),[False,True,False])
        self.assertEqual(ev.accept(table,'RANK80').tolist(),[True,False,False])
        self.assertEqual(ev.eligible({},'FUNDING'),['diagnostic_only'])
        self.assertEqual(ev.eligible({},'RANK80'),['diagnostic_only'])

    def test_astra_cannot_override_local_gate_or_receive_individual_trades(self):
        entry=dict(n=0,wins=0,net=0.,dd=0.,risk=None,gap_trades=0,avg=None,private='sensitive')
        r=dict(quality=dict(reference_mse=3.,FLOW={'mse':1.},SPOT={'mse':2.}),
               costs={c:{a:entry for a in ev.ARMS} for c in sim.COSTS})
        validation=dict(results={name:r for name in sim.RULES})
        with tempfile.TemporaryDirectory() as tmp, patch.dict('os.environ',{'ORACLE_ASTRA_API_KEY':'example'}), \
                patch.object(gen4,'ask_astra',return_value=('BREAKOUT:FLOW','Teste',8,2)) as ask:
            reviewer=review.Reviewer(':memory:','astra',1)
            self.addCleanup(reviewer.close)
            plan=gen4.choose(validation,Path(tmp),reviewer)
            self.assertEqual(plan['rule'],'CASH')
            self.assertEqual(plan,gen4.choose(validation,Path(tmp),reviewer))
            self.assertNotIn('sensitive',str(ask.call_args.args[0]))
            self.assertTrue(all('FUNDING' not in name and 'RANK80' not in name for name in ask.call_args.args[3]))
            ask.assert_called_once()
