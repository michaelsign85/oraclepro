import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

import numpy as np
import pandas as pd

import gen2
from quantlab import public_data as src, independent as sim, forward


def archive(month, *, invalid=False, short=False, duplicate=False):
    period = src.month_start(month)
    unit = 1000000 if period.year >= 2025 else 1000
    text = []
    for i, ts in enumerate(range(src.epoch(period),src.epoch(src.next_month(period)),3600)):
        t = (ts-3600 if duplicate and i==1 else ts)*unit
        finish = t + 3600*unit - 1 - (150 if short and i==0 else 0)
        text.append(f'{t},10,11,9,{"nan" if invalid else "10"},1,{finish},0,0,0,0,0')
    binary = io.BytesIO()
    with ZipFile(binary,'w') as z:
        z.writestr(f'BTCUSDT-1h-{month}.csv','\n'.join(text))
    raw = binary.getvalue()
    return raw,hashlib.sha256(raw).hexdigest()


def market(n=350):
    x = 100. + np.sin(np.arange(n) / 7) * 5
    return pd.DataFrame(dict(open=x, high=x+1, low=x-1, close=x, volume=1),
                        index=pd.date_range('2024-01-01', periods=n, freq='h', tz='UTC'))


class DataTests(unittest.TestCase):
    def test_time_units_and_short_candle(self):
        for month in ('2024-01','2025-01'):
            raw,digest = archive(month,short=True)
            candles = src.decode(raw,month,digest)
            self.assertEqual(len(candles),743)
            self.assertEqual(candles[0][0], src.epoch(src.month_start(month))+3600)

    def test_invalid_candles_and_integrity(self):
        for kwargs in [{'invalid':True},{'duplicate':True}]:
            raw,digest = archive('2025-01',**kwargs)
            with self.assertRaises(ValueError):
                src.decode(raw,'2025-01',digest)
        with self.assertRaises(ValueError):
            src.decode(raw,'2025-01','0'*64)
        with self.assertRaises(ValueError):
            list(src.months('2026-01','2999-01'))

    def test_download_once_without_sending_credentials(self):
        raw,digest = archive('2025-01')
        check = f'{digest}  BTCUSDT-1h-2025-01.zip'.encode()
        with tempfile.TemporaryDirectory() as tmp, patch.object(src,'fetch',side_effect=[check,raw]) as get:
            a,ma = src.load(tmp,'2025-01','2025-02',download=True)
            b,mb = src.load(tmp,'2025-01','2025-02',download=True)
            self.assertEqual(get.call_count,2)
            self.assertFalse(get.call_args.args[0].trust_env)
            self.assertTrue(a.equals(b))
            self.assertEqual(ma,mb)


class SimulationTests(unittest.TestCase):
    def test_no_signal_sees_current_bar_or_future_h4(self):
        bars = market()
        before = sim.features(bars)
        for i in [200,201,202,203]:
            changed = bars.copy()
            changed.iloc[i:] *= 5
            after = sim.features(changed)
            pd.testing.assert_frame_equal(before.iloc[:i+1],after.iloc[:i+1])
        self.assertFalse(before[list(sim.RULES)].iloc[:sim.WARMUP].any().any())

    def test_gap_disarms_entries_and_marks_open_trade(self):
        bars = market()
        bars.iloc[150] = np.nan
        signals = sim.features(bars)
        self.assertFalse(signals[list(sim.RULES)].iloc[151:295].any().any())
        signals['TREND_4H'] = False
        signals.loc[bars.index[149],'TREND_4H'] = True
        signals.loc[bars.index[149],'atr'] = 2.
        result = sim.run(bars,signals,'TREND_4H',sim.COSTS['base'])
        self.assertTrue(result['trades'][0]['crossed_gap'])
        self.assertEqual(result['missing'],1)

    def test_stop_priority_gap_and_time(self):
        p = dict(opened=0,stop=90,target=115)
        self.assertEqual(sim.trigger(p,3600,100,120,85),(90,'STOP'))
        self.assertEqual(sim.trigger(p,3600,85,120,80),(85,'STOP_GAP'))
        self.assertEqual(sim.trigger(p,48*3600,100,120,85),(100,'TIME'))

    def test_size_and_costs(self):
        for cost in sim.COSTS.values():
            p=sim.bracket(65000,500,10000,cost)
            self.assertLessEqual(p['risk'],30)
            self.assertLessEqual(p['units']*p['entry']*(1+cost.fee),2500)
        self.assertIsNone(sim.bracket(100,0,500,sim.COSTS['base']))
        bars=market(10); bars.loc[:,['open','high','low','close']]=100.
        signals=pd.DataFrame({'BREAKOUT':[True]+[False]*9,'atr':3.},index=bars.index)
        runs=[sim.run(bars,signals,'BREAKOUT',spec) for spec in sim.COSTS.values()]
        self.assertTrue(all(len(r['trades'])==1 for r in runs))
        self.assertLess(runs[1]['days'][0],runs[0]['days'][0])
        self.assertLess(runs[0]['days'][0],0)
        self.assertEqual(sim.summary(sim.run(bars,signals,'CASH',sim.COSTS['base']))['risk'],None)


class SelectionTests(unittest.TestCase):
    def scores(self):
        return {y:{c:{r:dict(n=52,wins=34,net=130.,dd=80.,gap_trades=0,risk={'p05':10.},
                         positions='private') for r in sim.RULES} for c in sim.COSTS} for y in forward.YEARS}

    def test_aggregate_only_and_gate_rejects_losses(self):
        results=self.scores()
        reviewer=Mock(mode='astra',limit=1,key='mock',calls=0)
        with tempfile.TemporaryDirectory() as tmp, patch.object(forward,'ask_astra',return_value=('BREAKOUT','Teste',90,23)) as api:
            plan=forward.choose(results,'past',Path(tmp),reviewer)
            self.assertEqual(forward.choose(results,'past',Path(tmp),reviewer),plan)
            api.assert_called_once()
            self.assertNotIn('private',str(api.call_args.args[0]))
            calibration = results['2024']
            calibration['stress']['BREAKOUT']['net']=-1
            self.assertEqual(forward.calibrate(plan,calibration,'c',Path(tmp))['rule'],'CASH')
            with self.assertRaises(ValueError):
                forward.choose(results,'other',Path(tmp),reviewer)

    def test_reservation_forbids_double_billing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'choice.json'
            action=Mock(side_effect=TimeoutError())
            with self.assertRaises(TimeoutError):forward.frozen(path,{},action)
            with self.assertRaises(ValueError):forward.frozen(path,{},action)
            action.assert_called_once()

    def test_rerun_keeps_initial_call_count_and_refuses_changed_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'study.json'
            gen2.save_or_verify(path,dict(result=0,new_calls=1),summary=True)
            initial=path.read_bytes()
            gen2.save_or_verify(path,dict(result=0,new_calls=0),summary=True)
            with self.assertRaises(ValueError):
                gen2.save_or_verify(path,dict(result=42,new_calls=0),summary=True)
            self.assertEqual(path.read_bytes(),initial)

    def test_cannot_reselect_after_cash(self):
        with tempfile.TemporaryDirectory() as tmp:
            gate=forward.calibrate({'choice':'CASH'},self.scores()['2024'],'c',Path(tmp))
            self.assertEqual(gate['rule'],'CASH')
