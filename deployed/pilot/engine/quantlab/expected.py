"""Gen 4: expected stress net P&L at fixed reference capital, not a win classifier."""
import numpy as np
import pandas as pd

from . import funding, independent as sim, meta

VERSION = 'btc-ev-h1-v1'
BASE = meta.PRICE + meta.VOLUME
FLOW = BASE + ('imbalance_1','imbalance_6','imbalance_24','trade_intensity','size_surprise')
SETS = {'SPOT': BASE, 'FLOW': FLOW, 'FUNDING': FLOW + ('funding','funding_change')}
ARMS = ('CONTROL', *SETS, 'RANK80')
SELECTABLE = ('SPOT','FLOW')
MIN_EV = 1.00


def design(bars, rates):
    # Entry T is chosen during T-1h. The latest fully closed hourly row opens at T-2h.
    frame = meta.design(bars)
    v, buys, trades = bars.volume, bars.taker_buy, bars.trade_count
    if ((buys < 0) | (buys > v) | (trades < 0)).any():
        raise ValueError('Inconsistent executed volume')
    signed = 2*buys - v
    flow = pd.DataFrame(index=bars.index)
    for n in (1,6,24):
        total = v.rolling(n).sum()
        flow[f'imbalance_{n}'] = signed.rolling(n).sum() / total.replace(0, np.nan)
    size = v/trades.replace(0, np.nan)
    flow['trade_intensity'] = np.log1p(trades)-np.log1p(trades.shift().rolling(48).mean())
    flow['size_surprise'] = np.log(size/size.shift().rolling(48).median())
    return frame.join(flow.replace([np.inf,-np.inf],np.nan).shift(2)).join(funding.align(rates,bars.index))


def tree_data(tree):
    t = tree.tree_
    return dict(left=t.children_left.tolist(),right=t.children_right.tolist(),feature=t.feature.tolist(),
                threshold=t.threshold.tolist(),value=t.value[:,0,0].tolist())


def raw_predict(data, model):
    # JSON trees only: no loading untrusted pickle or generated Python.
    x = data[model['columns']].to_numpy(dtype=np.float32)
    valid = np.isfinite(x).all(axis=1)
    predictions = np.full(len(data),model['initial'], dtype=float)
    for tree in model['trees']:
        def visit(i, indices):
            if tree['left'][i] == -1:
                predictions[indices] += model['rate'] * tree['value'][i]
                return
            take = x[indices,tree['feature'][i]].astype(float) <= tree['threshold'][i]
            visit(tree['left'][i],indices[take])
            visit(tree['right'][i],indices[~take])
        visit(0,np.flatnonzero(valid))
    predictions[~valid] = np.nan
    return predictions


def fit_one(training, calibration, features):
    from sklearn.ensemble import GradientBoostingRegressor
    columns = list(features)
    train = training.dropna(subset=columns)
    cal = calibration.dropna(subset=columns)
    if (len(train)<200 or len(cal)<100 or train.index.max()+pd.Timedelta(hours=sim.MAX_AGE)>=cal.index.min()
            or set(train.rule)!=set(sim.RULES) or set(cal.rule)!=set(sim.RULES)):
        raise ValueError('Insufficient coverage or temporal overlap')
    estimator = GradientBoostingRegressor(loss='squared_error', max_depth=2, n_estimators=80,
                 min_samples_leaf=45, learning_rate=.04, random_state=604, subsample=1.)
    estimator.fit(train[columns],train.net,sample_weight=train.weight)
    model = dict(columns=columns,initial=float(estimator.init_.constant_.item()),rate=estimator.learning_rate,
                 trees=[tree_data(item[0]) for item in estimator.estimators_],n_train=len(train),n_cal=len(cal))
    pred = raw_predict(cal,model)
    if not np.allclose(pred,estimator.predict(cal[columns]),rtol=1e-10,atol=1e-10):
        raise ValueError('JSON tree predictions differ from sklearn')
    # Out-of-time calibration: remove mean bias, shrink noisy slopes, never flip signs.
    weights = cal.weight.to_numpy(float)
    xbar = np.average(pred,weights=weights)
    ybar = np.average(cal.net,weights=weights)
    denom = np.dot(weights,(pred-xbar)**2)
    slope = np.dot(weights*(pred-xbar),cal.net-ybar)/denom if denom>1e-12 else 0.
    model['slope'] = float(np.clip(slope,0.,1.))
    model['offset'] = float(ybar-model['slope']*xbar)
    model['q80'] = {rule:float(np.quantile(pred[cal.rule==rule],.8)) for rule in sim.RULES}
    return model


def fit(training,calibration):
    return dict(version=VERSION, min_ev=MIN_EV,
                models={key:fit_one(training,calibration,cols) for key,cols in SETS.items()},
                reference={rule:float(group.net.mean()) for rule,group in calibration.groupby('rule')})


def score(events, fitted):
    if fitted['version']!=VERSION or fitted['min_ev']!=MIN_EV:
        raise ValueError('Incompatible EV protocol')
    rows=events.copy()
    for name,columns in SETS.items():
        model=fitted['models'][name]
        if model['columns']!=list(columns):
            raise ValueError('Unexpected features')
        raw=raw_predict(events,model)
        rows[name]=model['offset']+model['slope']*raw
        if name=='FLOW':
            rows['rank_score']=raw
            rows['RANK80']=raw > rows.rule.map(model['q80']).to_numpy()
    return rows


def accept(rows,arm):
    if arm=='CONTROL':
        return np.ones(len(rows),dtype=bool)
    if arm=='RANK80':
        return rows.RANK80.to_numpy(bool)
    if arm not in SETS:
        raise ValueError('Unknown strategy')
    return rows[arm].to_numpy(float) >= MIN_EV


def replay(bars,frame,rows,rule,arm,costs):
    candidates=rows[rows.rule==rule]
    flags=frame[['atr']].copy()
    flags[rule]=bars.index.isin(candidates.index[accept(candidates,arm)])
    return sim.run(bars,flags,rule,costs)


def diagnose(labeled, reference):
    # Compare on exactly the same observable subset; no filling missing funding with later data.
    common=labeled.dropna(subset=list(SETS))
    if common.empty:
        raise ValueError('No complete EV labels')
    y=common.net.to_numpy(float)
    result={'n':len(common),'available':len(labeled),'mean':float(y.mean()),
            'reference_mse':float(np.mean((y-reference)**2))}
    for key in SETS:
        p=common[key].to_numpy(float)
        result[key]=dict(mse=float(np.mean((p-y)**2)),prediction=float(p.mean()),max_ev=float(p.max()))
    top=common.RANK80.to_numpy(bool)
    result['ranking']=dict(n=int(top.sum()),top_mean=float(y[top].mean()) if top.any() else None,
                           other_mean=float(y[~top].mean()) if (~top).any() else None)
    return result


def eligible(result,arm):
    if arm not in SELECTABLE:
        return ['diagnostic_only']
    quality=result['quality']
    why=[]
    if quality[arm]['mse'] >= quality['reference_mse']:
        why.append('mse')
    if arm=='FLOW' and quality['FLOW']['mse']>=quality['SPOT']['mse']:
        why.append('no_flow_improvement')
    for cost in sim.COSTS:
        group=result['costs'][cost]
        row=group[arm]
        if row['n']<30 or row['gap_trades']:
            why.append(cost+':coverage')
        if row['net']<=max(0.,group['CONTROL']['net']):
            why.append(cost+':net')
        if row['dd']>500 or not row['risk'] or min(row['risk']['p05'],row['risk']['delta05'])<=0:
            why.append(cost+':risk')
    return why
