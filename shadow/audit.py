"""Offline audit. Requires the original Gen 5.18 inputs, ledgers and XGBoost."""
from pathlib import Path
import json
import sys

import numpy as np
import xgboost as xgb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import btc_shadow as paper
import gen5
from gen52 import BASELINE
from gen55 import load
from gen512 import factors


def audit(archive, results):
    data = load(archive)
    hourly = gen5.read_frame(data['H1'],3600)
    minute = gen5.read_frame(data['M15'],900)
    tape = gen5.Market.make(minute,data['specs'],900,False)
    er, scale = factors(hourly)
    signals = gen5.signals(hourly)
    buys = signals[(signals.rule=='TREND_4H') & (signals.side==1)]
    models = {}
    for name, path, config in [
        ('F',results/'gen518-fit/2026-10-01.json',
         json.loads((results/'gen518-fit/audit.json').read_bytes())['folds'][-1]),
        ('E',results/'gen51-btc/24-BUY-XGB.json',json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB'])]:
        models[name] = paper.Trees(path.read_bytes(),config)
        native = xgb.XGBRegressor(n_jobs=1)
        native.load_model(str(path))
        expected = config['offset']+config['slope']*native.predict(buys[paper.FEATURES]).astype(float)
        result = [models[name].score(r) for _,r in buys.iterrows()]
        np.testing.assert_array_equal(result,expected)
        print(name,len(result),'identical predictions')
    history = []
    for dt,r in signals.iterrows():
        t = int(dt.timestamp())
        if not gen5.utc('2026-01-01')<=t<gen5.utc('2026-12-15'):
            continue
        if (r.side,r.rule) not in ((1,'TREND_4H'),(-1,'BREAKOUT')):
            continue
        ev = {k:model.score(r) for k,model in models.items()} if r.side==1 else {}
        history.append(dict(at_s=t,side=r.side,er=er[t],scale=scale[t],ev=ev,atr=r.atr,reason=r.rule))
    metrics, books = paper.evaluate(history,tape)
    paper.encode([metrics,books])
    for name in paper.ARMS:
        folder = 'gen518-frozen' if name=='E' else 'gen518-btc'
        previous = json.loads((results/folder/'2026-trades.json').read_bytes())[name+'/base']
        # Exclude the last candle, still open in this observation.
        closed = [(t['at'],t['net']) for t in previous if t['close_at']<tape.times[-1]]
        actual = [(t['at'],t['net']) for t in books[name] if t['legs']]
        if actual!=closed or len(previous)!=len(books[name]):
            raise ValueError('Ledger mismatch for '+name)
        print(name,len(closed),'identical settled trades')


if __name__=='__main__':
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
