import copy
import sqlite3
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

import gen3
from quantlab import independent as sim, meta, prospective as shadow


def example(n=500):
    rng=np.random.default_rng(485)
    c=100*np.exp(np.cumsum(rng.normal(.0003,.006,n)))
    return pd.DataFrame(dict(open=c,close=c,high=c+1,low=c-1,volume=rng.random(n)+2),
                        index=pd.date_range('2024-01-01',periods=n,freq='h',tz='UTC'))


def frozen():
    models={}
    for name,cols in meta.INPUTS.items():
        models[name]=dict(columns=list(cols),mean=[0]*len(cols),scale=[1]*len(cols),coef=[0]*len(cols),
                          intercept=1.,slope=1.,offset=0.)
    model=dict(models=models,priors={r:.4 for r in sim.RULES},version=meta.VERSION)
    return model,dict(choice='CASH',model_sha256=meta.digest(model))


class MetaTests(unittest.TestCase):
    def test_predictions_do_not_see_open_hour_or_entry_prices(self):
        original=example()
        before=meta.design(original)
        for t in (260,261,262,263):
            after=original.copy()
            after.iloc[t-1:] *= 9
            pd.testing.assert_frame_equal(before.iloc[:t+1],meta.design(after).iloc[:t+1])

    def test_labels_purge_horizon_even_when_first_bar_hit(self):
        bars=example(200)
        bars.loc[:,['open','close','high','low']] = [100,100,110,90]
        events=pd.DataFrame({'atr':[1.,1.,1.]},index=bars.index[[20,151,152]])
        labels=meta.labeled(bars,events)
        self.assertEqual(list(labels.index),list(events.index[:2]))
        self.assertEqual(labels.win.tolist(),[0,0])

    def test_label_follows_executable_costs_and_disallows_gap(self):
        bars=example(60)
        bars.loc[:,['open','close','high','low']]=[100,100,101,99]
        bars.iloc[5,bars.columns.get_loc('high')]=110
        prices=bars[['open','high','low']].to_numpy()
        label=meta.outcome(prices,0,1.)
        signals=pd.DataFrame({'BREAKOUT':[True]+[False]*59,'atr':1.},index=bars.index)
        trade=sim.run(bars,signals,'BREAKOUT',meta.COST)['trades'][0]
        self.assertEqual((label['end'],label['win'],label['reason']),(5,1,'TARGET'))
        self.assertAlmostEqual(label['net'],trade['net'])
        prices[3,1]=np.nan
        self.assertIsNone(meta.outcome(prices,0,1.))

    def test_simultaneous_labels_have_half_weight(self):
        bars=example(180)
        events=pd.DataFrame({'atr':[1.,1.]},index=bars.index[[40,40]])
        self.assertEqual(meta.labeled(bars,events).weight.tolist(),[.5,.5])

    def test_overlap_rejected_and_training_isolated(self):
        bars=example(6000)
        rows=meta.labeled(bars,meta.events(meta.design(bars)))
        with self.assertRaises(ValueError):meta.fit(rows,rows,meta.PRICE)
        part1=rows[rows.index<bars.index[3500]]
        part2=rows[rows.index>bars.index[3600]]
        m=meta.fit(part1,part2,meta.PRICE)
        self.assertTrue(np.isfinite(meta.predict(part2,m)).all())
        self.assertFalse(set(m['columns']) & set(meta.VOLUME))
        self.assertAlmostEqual(m['mean'][0],np.average(part1.r3,weights=part1.weight))

    def test_gate_does_not_reward_inactivity(self):
        s={'net':100,'n':0,'dd':0,'gap_trades':0,'risk':None}
        q={k:{'brier':v} for k,v in [('price',.3),('prior',.25),('volume',.2)]}
        r={'quality':q,'costs':{k:dict(control={'net':-10},price={'net':2},volume=s) for k in sim.COSTS}}
        data={'model_sha256':'abc','results':{rule:copy.deepcopy(r) for rule in sim.RULES}}
        self.assertEqual(gen3.decide(data)['choice'],'CASH')
        for cost in sim.COSTS:
            data['results']['BREAKOUT']['costs'][cost]['volume'].update(n=42,risk={'p05':2,'delta05':1})
        self.assertEqual(gen3.decide(data)['choice'],'BREAKOUT')


class LivePaperTests(unittest.TestCase):
    def test_online_matches_history_with_correct_delay(self):
        bars=example(1000)
        frame=meta.design(bars)
        model,gate=frozen()
        event=meta.events(frame).iloc[-1]
        index=bars.index.get_loc(event.name)
        for i in (index,index-1):
            history=bars.iloc[i-1-shadow.WINDOW:i-1]
            obs=shadow.forecast(history,int(bars.index[i-1].timestamp()),model,gate)
            expected=meta.scored(meta.events(frame.iloc[i:i+1]),model)
            self.assertEqual([x['rule'] for x in obs['candidates']],expected.rule.tolist())
            self.assertEqual(obs['entry'],int(bars.index[i].timestamp()))
            self.assertAlmostEqual(obs['atr'],frame.atr.iloc[i])
            self.assertNotEqual(obs['state'],'PAPER_ONLY')
        with self.assertRaises(ValueError):shadow.forecast(history,obs['asof']+3600,model,gate)

    def test_no_incomplete_or_duplicate_candle(self):
        hour=1700002800//3600*3600
        times=[(hour-i*3600)*1000 for i in range(shadow.WINDOW,0,-1)]
        rows=[[t,100,101,99,100,5,t+3599999,0,0,0,0,0] for t in times]
        self.assertEqual(len(shadow.candles(rows,hour)),240)
        rows[-1]=rows[-2]
        with self.assertRaises(ValueError):shadow.candles(rows,hour)

    def test_reservations_detect_duplicates_conflicts_and_tampering(self):
        db=sqlite3.connect(':memory:'); self.addCleanup(db.close)
        bars=example(240);model,gate=frozen(); hour=int(bars.index[-1].timestamp())+3600
        proposal=shadow.forecast(bars,hour,model,gate)
        self.assertTrue(shadow.record(db,proposal,bars,hour+15)[1])
        self.assertFalse(shadow.record(db,proposal,bars,hour+60)[1])
        with self.assertRaises(ValueError):shadow.record(db,dict(proposal,atr=99),bars,hour+90)
        with self.assertRaises(ValueError):shadow.record(db,proposal,bars,hour+3550)
        changed = dict(proposal,entry=hour+7200,asof=hour+3600,model='other')
        with self.assertRaises(ValueError):shadow.record(db,changed,bars,hour+3620)
        db.execute("UPDATE forecasts SET signature='bad'")
        with self.assertRaises(ValueError):shadow.verify(db)

    def test_maturation_only_after_closed_horizon(self):
        db=sqlite3.connect(':memory:'); self.addCleanup(db.close)
        frame=example(500);model,gate=frozen()
        def add(i):
            bars=frame.iloc[i-240:i];hour=int(frame.index[i].timestamp())
            p=shadow.forecast(bars,hour,model,gate)
            p['candidates']=[{'rule':'BREAKOUT'}]
            return shadow.record(db,p,bars,hour+20)[2]
        self.assertEqual(add(250),0)
        self.assertEqual(add(299),0)
        self.assertEqual(add(300),1)
        self.assertEqual(add(301),0)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM outcomes').fetchone()[0],1)

    def test_invalid_endpoint_never_sent(self):
        with patch('requests.Session') as session:
            with self.assertRaises(ValueError):shadow.get_json(session,'not-an-allowed-resource')
            session.get.assert_not_called()
