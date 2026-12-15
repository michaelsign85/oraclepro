"""Offline replay. Original Deriv snapshot stays outside the repository."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path
import json
import logging
import sys
import tempfile

from gold_edge_study import ENGINE, DATA, np, read_bars, read_bundle, replay, utc
from gold_shadow_models import features
from market_history import inference_sequences

ROOT = DATA/'forex-20261215'
PAIRS = ('EURUSD','GBPUSD','USDJPY')
WINDOWS = {'train':('2026-09-10','2026-10-30T20:45'),
           'test':('2026-11-02','2026-12-15T06:35')}


@lru_cache(maxsize=1)
def inputs():
    from config.config import load_settings
    logging.disable(logging.CRITICAL)
    bundle = read_bundle(ROOT/'deriv.json.gz')
    doc = json.loads((ENGINE/'settings-demo.json').read_text(encoding='utf8'))
    doc.update(bundle['settings'])
    with tempfile.TemporaryDirectory() as temp:
        cfg = Path(temp)/'settings.json'
        cfg.write_text(json.dumps(doc),encoding='utf8')
        settings = load_settings(cfg)
    return settings, bundle['markets']


def predict():
    from tensorflow.keras.models import load_model
    from modules.data_collector import DataPipeline
    settings, markets = inputs()
    model = load_model(ENGINE/'models/lstm_forex.keras',compile=False)
    pipe = DataPipeline(settings)
    for pair in PAIRS:
        bars = read_bars(markets[pair]['bars']['M5'])
        enriched = pipe.add_indicators(pipe.clean(bars))
        cfg = settings.ai.lstm
        t,x = inference_sequences(enriched,cfg.features,cfg.sequence_length)
        scores = model.predict(x,batch_size=512,verbose=0).reshape(-1)
        assert len(t) == len(scores) and np.isfinite(scores).all()
        np.savez(ROOT/f'{pair}.npz',times=t+300,scores=scores)
        print(pair,len(t),np.quantile(scores,[.05,.50,.95]),flush=True)


def matrix(pair, bars, at, period, sign, distance, spread, age=0, result=0):
    sequence,state = features(bars,at,period,sign,distance,spread,age,result)
    return np.r_[sequence.ravel(),state,[int(p==pair) for p in PAIRS]]


def fit():
    from xgboost import XGBRegressor
    data = {'entry':[], 'exit':[]}
    _, markets = inputs()
    for pair in PAIRS:
        m5,m1 = (read_bars(markets[pair]['bars'][period]) for period in ('M5','M1'))
        rows = json.loads((ROOT/f'train-{pair}-original-stress.json').read_text())['rows']
        for p in rows:
            dist = abs(p['entry']-p['initial_sl'])
            risk = p['risk_usd']
            args = (p['sign'],dist,p['spread'])
            x = matrix(pair,m5,p['entry_at'],300,*args)
            data['entry'].append((x,p['net']/risk))
            if 'shadow' in p:
                at,net = p['shadow']['at'],p['shadow']['net']
                x = matrix(pair,m1,at,60,*args,at-p['entry_at'],net/risk)
                data['exit'].append((x,(net-p['net'])/risk))
    for name,items in data.items():
        x,y = map(np.asarray,zip(*items))
        model = XGBRegressor(n_estimators=60,max_depth=2,min_child_weight=20,
                            learning_rate=.04,random_state=731,n_jobs=1)
        model.fit(x,y)
        model.save_model(ROOT/f'fx-{name}.json')
        print(name,len(x),round(float(np.mean(y)),4),flush=True)


def run(window,pair,rule,cost):
    from modules.ai_brain import LSTMPredictor
    # Predictions were exported by predict(). Workers never use a live model.
    LSTMPredictor._setup_gpu = lambda self: None
    if rule not in ('original','neutral','spread','entry','exit','both','veto'):
        raise ValueError('Unknown FX test')
    settings, markets = inputs()
    market = markets[pair]
    scores = None
    if rule != 'neutral':
        with np.load(ROOT/f'{pair}.npz') as d:
            scores = dict(zip(d['times'],d['scores']))
    if rule in ('entry','exit','both'):
        from xgboost import Booster
        models = {}
        for name in ('entry','exit'):
            models[name] = Booster()
            models[name].load_model(ROOT/f'fx-{name}.json')
            models[name].set_param({'nthread':1})
        m5,m1 = (read_bars(market['bars'][period]) for period in ('M5','M1'))

    def allow(at,sign,distance,spread):
        if rule == 'veto':
            return sign*(float(scores[at])-.5) >= -settings.ai.signal_thresholds.prob_offset-1e-9
        if rule == 'spread':
            return spread <= .20*distance
        if rule in ('entry','both'):
            x = matrix(pair,m5,at,300,sign,distance,spread)
            return models['entry'].inplace_predict(x[None,:])[0] > 0
        return True

    def cut(p,at,net):
        if rule not in ('exit','both'):
            return False
        x = matrix(pair,m1,at,60,p['sign'],abs(p['entry']-p['initial_sl']),p['spread'],
                   at-p['entry_at'],net/p['risk_usd'])
        return models['exit'].inplace_predict(x[None,:])[0] > 0

    key = '-'.join((window,pair,rule,cost))
    stats,rows = replay(settings,market,pair,None,*map(utc,WINDOWS[window]),
                        costs=cost,local_engine=True,variant=False,
                        forex=dict(scores=scores,allow=allow,cut=cut))
    (ROOT/f'{key}.json').write_text(json.dumps(dict(stats=stats,rows=rows),default=float))
    return key,stats['trades'],stats['net'],stats['max_drawdown']


if __name__=='__main__':
    if sys.argv[1:]==['predict']:
        predict()
    elif sys.argv[1:]==['fit']:
        fit()
    else:
        window,*rules=sys.argv[1:]
        if window=='measured':
            window,costs='test',['measured']
        else:
            costs = ['stress'] if window=='train' else ['base','stress']
        with ProcessPoolExecutor(max_workers=3) as pool:
            jobs=[pool.submit(run,window,p,r,c) for r in rules for c in costs for p in PAIRS]
            for job in as_completed(jobs):
                print(*job.result(),flush=True)
