"""BTCUSD Deriv, QuantLab 5.1. Offline directional training and time exits."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import gen5 as base

HOURS = (4, 12, 24, 48)
MODELS = ('GB', 'XGB')
ARMS = ('CONTROL', *MODELS, 'GB_R80', 'XGB_R80')
FEATURES = list(base.COLS[:-1])  # direction is constant within each fit
BEGIN, CAL, VALID, TEST, END = map(base.utc, (
    '2022-01-01', '2024-01-01', '2025-01-01', '2026-01-01', '2026-12-15'))
REFERENCE = Path(__file__).resolve().parent/'docs/backtests/quantlab-gen5-deriv.json'


class Shorter:
    """Bound the trade only; do not change the enclosing accounting period."""
    def __init__(self, market, hours):
        if hours not in HOURS:
            raise ValueError('Unknown horizon')
        self.market = market
        self.seconds = market.seconds
        self.hours = hours

    def trade(self, at, side, atr, balance, end):
        deadline = at + self.hours*3600
        trade = self.market.trade(at, side, atr, balance, min(deadline, end))
        if trade and deadline <= end and trade['reason'] == 'END':
            trade['reason'] = 'TIME'
        return trade


def labeled(rows, market, start, end):
    width = market.hours * 3600
    lab = rows[(rows.at_s >= start) & (rows.at_s+width < end)].copy()
    net = []
    for r in lab.itertuples():
        t = market.trade(r.at_s, r.side, r.atr, base.CAPITAL, end)
        net.append(t['net'] if t and not t['gap'] else np.nan)
    lab['net'] = net
    lab = lab.dropna(subset=['net'])
    ts = lab.at_s.to_numpy()
    count = np.searchsorted(ts, ts+width) - np.searchsorted(ts, ts-width, 'right')
    lab['weight'] = 1./count
    return lab


def calibrate(pred, target, weights):
    x = np.average(pred, weights=weights)
    y = np.average(target, weights=weights)
    den = np.dot(weights*(pred-x), pred-x)
    raw = np.dot(weights*(pred-x), target-y)/den if den>1e-12 else 0.
    slope = float(np.clip(raw, 0., 1.))
    return dict(raw_slope=float(raw), slope=slope, offset=float(y-slope*x))


def fit(train, cal, kind, dest):
    if (len(train)<200 or len(cal)<100 or train.side.nunique()!=1 or
            set(cal.side)!=set(train.side) or train.at_s.max() >= cal.at_s.min() or
            set(train.rule)!=set(base.FAMILIES) or set(cal.rule)!=set(base.FAMILIES)):
        raise ValueError('Invalid fit population')
    common = dict(n_estimators=80, max_depth=2, learning_rate=.04, random_state=604)
    if kind == 'GB':
        from sklearn.ensemble import GradientBoostingRegressor
        model = GradientBoostingRegressor(min_samples_leaf=45, **common)
    elif kind == 'XGB':
        import xgboost as xgb
        model = xgb.XGBRegressor(objective='reg:squarederror', tree_method='hist',
                                 min_child_weight=45, n_jobs=1, **common)
    else:
        raise ValueError(kind)
    w = train.weight.to_numpy()
    model.fit(train[FEATURES], train.net, sample_weight=w/w.mean())
    pred = model.predict(cal[FEATURES]).astype(float)
    params = calibrate(pred, cal.net.to_numpy(), cal.weight.to_numpy())
    params.update(training=len(train), calibration=len(cal),
                  q80={r:float(np.quantile(pred[cal.rule==r], .8)) for r in base.FAMILIES})
    if kind == 'GB':
        spec = dict(columns=FEATURES, initial=float(model.init_.constant_.item()),
                    rate=model.learning_rate, trees=[base.expected.tree_data(t[0]) for t in model.estimators_])
        base.save(dest, spec)
        def predict(frame):
            return base.expected.raw_predict(frame, spec)
    else:
        model.save_model(str(dest))
        frozen = xgb.XGBRegressor(n_jobs=1)
        frozen.load_model(str(dest))
        def predict(frame):
            return frozen.predict(frame[FEATURES]).astype(float)
    np.testing.assert_allclose(pred,predict(cal),atol=1e-8,rtol=1e-8)
    params['sha256'] = sha256(dest.read_bytes()).hexdigest()
    return predict, params


def score(rows, fitted):
    parts = []
    for side in [1,-1]:
        part = rows[rows.side==side].copy()
        for kind in MODELS:
            predict, p = fitted[side,kind]
            raw = predict(part)
            if not np.isfinite(raw).all():
                raise ValueError('Non-finite scores')
            part[kind] = p['offset'] + raw*p['slope']
            part[kind+'_R80'] = raw - part.rule.map(p['q80']).to_numpy()
        parts.append(part)
    return pd.concat(parts).sort_index(kind='stable')


def weights(days):
    # Dot product with sampled day counts = circular 2-day bootstrap sums.
    draws = base.robustness.blocks(days)
    return np.stack([np.bincount(row,minlength=days) for row in draws]).astype(float)


def eligible(results):
    candidates = []
    for k, a in results.items():
        hours, rule, side, arm, cost = k.split('/')
        if cost!='base' or arm not in MODELS:
            continue
        key = k.rsplit('/',1)[0]
        for cost in ('base','stress'):
            t = results[key+'/'+cost]
            ref = results['/'.join([hours,rule,side,'CONTROL',cost])]
            if (t['n']<30 or t['gaps'] or t['dd']>500 or t['net']<=max(0,ref['net'])
                    or t['p05']<=0 or t['delta05']<=0):
                break
        else:
            candidates.append(key)
    return sorted(candidates, key=lambda k:-results[k+'/stress']['net'])


def evaluate(frame, specs, step, start, end, models, reference, out, stage):
    rows = base.signals(frame)
    rows['at_s'] = rows.index.as_unit('s').asi8
    rows = rows[(rows.at_s>=start) & (rows.at_s<end)]
    sample = weights((end-start)//86400)
    markets = {k:base.Market.make(specs[0],specs[1],step,k=='stress') for k in ('base','stress')}
    results, ledgers = {}, {}
    for h in HOURS:
        table = score(rows, models[h])
        groups = {'CONTROL':table.assign(ev=0.)}
        for arm in ARMS[1:]:
            mask = table[arm]>=base.CUTOFF if arm in MODELS else table[arm]>0
            groups[arm] = table.loc[mask].assign(ev=table.loc[mask,arm])
        for cost,tape in markets.items():
            bounded = Shorter(tape,h)
            for rule in base.FAMILIES:
                for side in base.DIRECTIONS:
                    for arm in ARMS:
                        key = '/'.join([str(h),rule,side,arm,cost])
                        t, daily, fills = base.replay(groups[arm],bounded,start,end,rule,side,'CONTROL')
                        if h==48 and arm=='CONTROL':
                            prior = reference[stage][key.split('/',1)[1]]
                            for name in ('net','dd','cost','swap','n','wins'):
                                if prior[name]!=t[name]:
                                    raise ValueError(f'Control mismatch: {key} {name}')
                        pnl = sample @ daily
                        if arm=='CONTROL':
                            baseline = pnl
                        if t['n']:
                            t.update(p05=round(float(np.quantile(pnl,.05)),2),
                                     delta05=round(float(np.quantile(pnl-baseline,.05)),2),
                                     avg_hours=round(float(np.mean([(f['close_at']-f['at']+step)/3600
                                                                     for f in fills])),2),
                                     overnight=sum(f['swap']!=0 for f in fills),
                                     timeouts=sum(f['reason']=='TIME' for f in fills),
                                     no_best=round(float(daily.sum()-max(f['net'] for f in fills)),2))
                        results[key] = t
                        ledgers[key] = fills
        print(stage,h,'complete',flush=True)
    base.save(out/(stage+'-trades.json'),ledgers)
    return results


def main(archive, out):
    import sklearn
    import xgboost as xgb
    previous = json.loads(REFERENCE.read_text(encoding='utf8'))
    digest = sha256(archive.read_bytes()).hexdigest()
    if previous['archive_sha']!=digest:
        raise ValueError('Use the same Deriv export as Gen 5')
    raw = json.loads(gzip.decompress(archive.read_bytes()))
    hourly = base.read_frame(raw['H1'],3600)
    specs = raw['specs']
    out.mkdir(parents=True,exist_ok=False)
    history = hourly[hourly.index < pd.Timestamp(TEST,unit='s',tz='UTC')]
    earlier = history[history.index < pd.Timestamp(VALID,unit='s',tz='UTC')]
    all_rows = base.signals(earlier)
    all_rows['at_s'] = all_rows.index.as_unit('s').asi8
    stressed = base.Market.make(earlier,specs,3600,True)
    models, params = {}, {}
    for h in HOURS:
        models[h] = {}
        tape = Shorter(stressed,h)
        for side,direction in [(1,'BUY'),(-1,'SELL')]:
            rows = all_rows[all_rows.side==side]
            train = labeled(rows,tape,BEGIN,CAL)
            cal = labeled(rows,tape,CAL,VALID)
            for kind in MODELS:
                label = f'{h}-{direction}-{kind}'
                fitted = fit(train,cal,kind,out/(label+'.json'))
                models[h][side,kind] = fitted
                params[label] = fitted[1]
                print(label,len(train),len(cal),'slope',round(fitted[1]['slope'],4),flush=True)
    v = evaluate(history,(history,specs),3600,VALID,TEST,models,previous,out,'validation')
    qualified = eligible(v)
    gate = dict(version='5.1', archive_sha=digest, models=params, validation=v,
                approved=qualified, choice=qualified[0] if qualified else 'CASH',
                versions=dict(xgb=xgb.__version__,sklearn=sklearn.__version__,pandas=pd.__version__,
                              numpy=np.__version__))
    hash_gate = base.save(out/'gate.json',gate)
    print('Frozen:',gate['choice'],flush=True)
    quarter = base.read_frame(raw['M15'],900)
    t = evaluate(hourly,(quarter,specs),900,TEST,END,models,previous,out,'test')
    base.save(out/'report.json',dict(**gate,gate_sha=hash_gate,test=t))
    for arm in ARMS:
        x = [(s['net'],k,s['n']) for k,s in t.items() if k.endswith('/'+arm+'/stress') and s['n']]
        print(arm,len(x),sorted(x,reverse=True)[:3])


if __name__ == '__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
