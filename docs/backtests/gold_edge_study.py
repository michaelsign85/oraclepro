"""Offline XAUUSD study. All times UTC, no broker connection or live orders."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import product
import json
import logging
import os
from pathlib import Path
import sys
import tempfile

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','TF_NUM_INTRAOP_THREADS','TF_NUM_INTEROP_THREADS'):
    os.environ[name] = '1'
import numpy as np
from market_history import read_bars
from replay_pair import replay, read_bundle, utc

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT.parent / 'oracle-backtest-data'
OUT = DATA / 'ouro-estudo-2026-12-15'
ENGINE = ROOT / 'deployed/pilot/engine'
sys.path.insert(0, str(ENGINE))
DEC = DATA / 'ouro-retreino-2026-12-15'
WINDOWS = {
    'aug': (DATA/'ouro-modelos-2026-08/deriv-xau-2026-08-verificado.json.gz','2026-08-10','2026-08-21T19:00'),
    'sep': (DATA/'ouro-validacao-2026-09/xau-2026-09.json.gz','2026-09-07','2026-10-01'),
    'oct': (OUT/'octnov.json.gz','2026-10-01','2026-10-30T20:45'),
    'nov': (OUT/'octnov.json.gz','2026-11-02','2026-12-01'),
    'dec': (DEC/'ouro-fechado.json.gz','2026-12-01','2026-12-15T05:40'),
}


def inputs(now, strategy, side, closes):
    x = np.array(closes)
    sign = 1 if side == 'BUY' else -1
    angle = now % 86400 / 86400 * 2 * np.pi
    scale = max(np.std(np.diff(x)),0.01)
    return [sign, np.sin(angle), np.cos(angle), np.log(scale),
            *[sign * (x[-1]-x[-1-k])/scale for k in (1,3,12)],
            *[float(strategy == group) for group in ('TREND_FOLLOW','TREND_PULLBACK','RANGE_BOUNCE')]]


def train():
    # Fixed ridge penalty. Learn profit per unit of initial risk with stressed costs.
    X, y = [], []
    for month in ('aug','sep'):
        rows = json.loads((OUT/f'{month}-neutral-stress.json').read_text())['trades']
        m = read_bundle(WINDOWS[month][0])['markets']['XAUUSD']
        bars = read_bars(m['bars']['M5'])
        for row in rows:
            now = row['entry_at']
            c = bars.close.loc[:now-300].tail(13)
            assert c.index[-1] == now - 300
            X.append(inputs(now,row['strategy'],row['direction'],c))
            risk = abs(row['entry']-row['initial_sl'])*row['volume']*m['specs']['trade_contract_size']
            y.append(row['net']/risk)
    X = np.array(X)
    mean, std = X.mean(axis=0), X.std(axis=0).clip(1e-8)
    z = (X-mean)/std
    w = np.linalg.solve(z.T@z + 100*np.eye(z.shape[1]),z.T@(y-np.mean(y)))
    return lambda x: float(np.mean(y) + ((np.array(x)-mean)/std)@w)


def make_entries(bars, rule):
    c = bars.close
    if rule == 'channel':
        buy = c > bars.high.shift(1).rolling(20).max()
        sell = c < bars.low.shift(1).rolling(20).min()
    elif rule == 'retest':
        ema = c.ewm(span=21,adjust=False).mean()
        buy = (c.shift() <= ema.shift()) & (c > ema) & (c > bars.high.shift())
        sell = (c.shift() >= ema.shift()) & (c < ema) & (c < bars.low.shift())
    else:
        return None
    return {int(t)+300: (rule.upper(),'BUY' if buy.at[t] else 'SELL') for t in c.index[buy|sell]}


def run(month, rule, cost, *, shadow_dir=None):
    from config.config import load_settings
    logging.disable(logging.CRITICAL)
    if month == 'extra' and shadow_dir is not None:
        path, start, end = shadow_dir/'extra.json.gz','2026-09-02T08:00','2026-09-04T20:45'
    elif month == 'continuous' and shadow_dir is not None:
        path, start, end = WINDOWS['oct'][0], WINDOWS['oct'][1], WINDOWS['dec'][2]
    else:
        path, start, end = WINDOWS[month]
    market = read_bundle(path)['markets']['XAUUSD']
    doc = json.loads((ENGINE/'settings-demo.json').read_text(encoding='utf8'))
    current = read_bundle(DEC/'ouro-fechado.json.gz')
    if month == 'continuous':
        cut = utc(WINDOWS['dec'][1])
        for period, series in market['bars'].items():
            later = current['markets']['XAUUSD']['bars'][period]
            assert series['columns'] == later['columns']
            series['rows'] = ([row for row in series['rows'] if row[0] < cut]
                              + [row for row in later['rows'] if row[0] >= cut])
    doc.update(current['vps_sections'])
    market.setdefault('specs',current['markets']['XAUUSD']['specs'])
    with tempfile.TemporaryDirectory() as temp:
        cfg = Path(temp)/'cfg.json'
        cfg.write_text(json.dumps(doc),encoding='utf8')
        settings = load_settings(cfg)
    neural = rule in ('cnn','cnn-xgb')
    assert not neural or month == 'dec'
    model = DEC/'candidate-153b208aff36.keras' if neural else None
    bars = read_bars(market['bars']['M5'])
    prev = bars.close.shift()
    tr = np.maximum(bars.high,prev)-np.minimum(bars.low,prev)
    atr = tr.rolling(14).mean().to_dict()
    entries = make_entries(bars,rule)
    predict = train() if rule == 'ev' else None
    exit_model = None
    if rule in ('xgb','cnn-xgb'):
        from gold_shadow_models import policy
        entry_model, exit_model = policy(bars, read_bars(market['bars']['M1']))
    def review(now, symbol, strategy, side, entry, sl, tp, spread, loss, equity, closes):
        if exit_model is not None:
            return entry_model(now, side, abs(entry-sl), spread)
        if rule == 'ev':
            return predict(inputs(now, strategy, side, closes)) > 0
        if rule == 'hours':
            return 8 <= now % 86400 / 3600 < 16
        if rule == 'cost':
            extra = 0.04 if cost == 'base' else 0.10 + 6/market['specs']['trade_contract_size']
            return spread + extra <= 0.10 * atr[now-300]
        assert rule in ('cnn','neutral','channel','retest')
        return True
    metrics, trades = replay(settings, market, 'XAUUSD', model, utc(start), utc(end),
                             costs=cost, variant=False, review=review, local_engine=True,
                             gold_early_emergency=True, neutral_network=not neural and entries is None,
                             gold_day_cap=True, gold_entries=entries, gold_shadow=shadow_dir is not None,
                             gold_exit_model=exit_model)
    assert abs(sum(t['net'] for t in trades)-metrics['net']) < .006
    key = f'{month}-{rule}-{cost}'
    ((shadow_dir or OUT)/f'{key}.json').write_text(json.dumps(dict(start=start,end=end,rule=rule,cost=cost,
                                     metrics=metrics,trades=trades), allow_nan=False),encoding='utf8')
    return key, metrics['trades'], metrics['net'], metrics['max_drawdown'], metrics['profit_factor']


def batch(pool, rules):
    jobs = [pool.submit(run,month,rule,cost)
            for month,rule,cost in product(WINDOWS,rules,['base','stress'])
            if (rule != 'cnn' or month == 'dec') and (rule != 'ev' or month in ('oct','nov','dec'))
            and not (OUT/f'{month}-{rule}-{cost}.json').exists()]
    for job in as_completed(jobs):
        print(*job.result(),flush=True)


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    rules = sys.argv[1:] or ['neutral','hours','cost','cnn','channel','retest','ev']
    with ProcessPoolExecutor(max_workers=4) as pool:
        if 'ev' in rules:
            batch(pool, ['neutral'])
        batch(pool, rules)
