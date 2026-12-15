"""BTC spot meta-labels. Predictions for hour t only use candles ending by t-1h."""
from hashlib import sha256
import math

import numpy as np
import pandas as pd

from . import independent as sim
from .review import encode

VERSION = 'btc-meta-h1-1'
PRICE = ('r3','r12','r48','atr_rel','vol_ratio','efficiency','range_pos','wick','is_break','is_revert')
VOLUME = ('vol_surprise','vol_trend','volume_pressure')
INPUTS = {'price': PRICE, 'volume': PRICE + VOLUME}
MARGIN = .05
COST = sim.COSTS['stress']


def digest(obj):
    return sha256(encode(obj).encode()).hexdigest()


def design(bars):
    """Features are keyed by prospective entry, one hour after signal availability."""
    signals = sim.features(bars)
    c, high, low, v = bars.close, bars.high, bars.low, bars.volume
    r = np.log(c).diff()
    width = high - low
    span = high.rolling(24).max() - low.rolling(24).min()
    vbase = v.shift().rolling(48).mean()
    vol = r.rolling(48).std(ddof=0)
    f = pd.DataFrame(index=bars.index)
    for n in (3,12,48):
        f[f'r{n}'] = r.rolling(n).sum() / (vol * math.sqrt(n) + 1e-10)
    f['vol_ratio'] = r.rolling(12).std(ddof=0) / (vol + 1e-10)
    f['efficiency'] = r.rolling(24).sum().abs() / (r.abs().rolling(24).sum() + 1e-10)
    f['range_pos'] = (c-low.rolling(24).min()) / (span + 1e-10)
    f['wick'] = (high-c) / (width+1e-10)
    f['vol_surprise'] = np.log1p(v) - np.log1p(vbase)
    f['vol_trend'] = v.rolling(6).mean() / (vbase+1e-10)
    f['volume_pressure'] = (v*np.sign(r)).rolling(12).sum() / (v.rolling(12).sum()+1e-10)
    f['reference'] = c
    f = f.shift(2)
    f['atr'] = signals.atr.shift(1)
    f['atr_rel'] = f.atr/f.reference
    for rule in sim.RULES:
        f[rule] = signals[rule].shift(1,fill_value=False)
    return f


def threshold(reference, atr):
    # Price proxy known at observation, never the future execution price.
    p = sim.bracket(reference, atr, sim.INITIAL, COST)
    if not p:
        return 1.
    win = p['units'] * (p['target']*(1-COST.slippage)*(1-COST.fee)-p['entry']*(1+COST.fee))
    if win <= 0:
        return 1.
    return min(1., max(.50, p['risk']/(p['risk']+win) + MARGIN))


def events(f):
    parts = []
    for rule in sim.RULES:
        selected = f.loc[f[rule]].copy()
        selected['rule'] = rule
        selected['is_break'] = int(rule == 'BREAKOUT')
        selected['is_revert'] = int(rule == 'REVERSION')
        parts.append(selected)
    rows = pd.concat(parts).sort_index(kind='stable')
    rows['threshold'] = [threshold(x.reference,x.atr) for x in rows.itertuples()]
    if not np.isfinite(rows[list(INPUTS['volume'])].to_numpy()).all():
        raise ValueError('Nonfinite event features')
    return rows


def outcome(prices, start, atr):
    """One independent event. No assumptions about overlapping positions or censoring."""
    if start < 0 or start >= len(prices) or not math.isfinite(prices[start,0]):
        return None
    p = sim.bracket(prices[start,0],atr,sim.INITIAL,COST)
    if not p:
        return None
    p['opened'] = 0
    for i in range(start, min(start + sim.MAX_AGE + 1, len(prices))):
        opening, high, low = prices[i]
        if not all(math.isfinite(x) for x in (opening, high, low)):
            return None
        hit = sim.trigger(p, (i-start)*sim.HOUR, opening, high, low)
        if hit:
            px, reason = hit
            net = p['units']*(px*(1-COST.slippage)*(1-COST.fee)-p['entry']*(1+COST.fee))
            return dict(win=int(net>0), end=i, net=float(net), reason=reason)
    return None


def labeled(bars, proposals, *, with_net=False):
    # Purge the entire 48-hour forward horizon at the boundary, including early exits.
    prices = bars[['open','high','low']].to_numpy(dtype=float)
    indices = bars.index.get_indexer(proposals.index)
    keep, labels, spans = [], [], []
    for j, (i, atr) in enumerate(zip(indices, proposals.atr)):
        if i < 0 or i+sim.MAX_AGE >= len(bars):
            continue
        result = outcome(prices,i,atr)
        if result is not None:
            keep.append(j)
            labels.append(result if with_net else result['win'])
            spans.append((i, result['end']+1))
    rows = proposals.iloc[keep].copy()
    if with_net:
        rows['net'] = [r['net'] for r in labels]
        rows['win'] = [r['win'] for r in labels]
    else:
        rows['win'] = labels
    # Mean inverse concurrent label count reduces repeated weight of the same price path.
    active = np.zeros(len(bars))
    for i, end in spans:
        active[i:end] += 1
    rows['weight'] = [float(np.mean(1/active[i:end])) for i,end in spans]
    return rows


def linear(table, model):
    x = table[model['columns']].to_numpy(float)
    z = np.clip((x - model['mean'])/model['scale'],-5,5)
    return z @ np.asarray(model['coef']) + model['intercept']


def predict(table, model):
    logit = model['slope']*linear(table,model) + model['offset']
    return 1/(1+np.exp(-np.clip(logit,-40,40)))


def fit(train, calibration, features):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    if (train.empty or calibration.empty or train.index.max()+pd.Timedelta(hours=sim.MAX_AGE) >= calibration.index.min()
            or any(t.win.nunique()!=2 for t in [train,calibration])):
        raise ValueError('Invalid or overlapping training/calibration windows')
    cols = list(features)
    x = train[cols].to_numpy(float)
    scaler = StandardScaler().fit(x,sample_weight=train.weight)
    classifier = LogisticRegression(C=.25, max_iter=1000, solver='lbfgs')
    classifier.fit(np.clip(scaler.transform(x),-5,5),train.win,sample_weight=train.weight)
    model = dict(columns=cols, mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),
                 coef=classifier.coef_[0].tolist(),intercept=float(classifier.intercept_[0]))
    scores = linear(calibration,model).reshape(-1,1)
    mapping = LogisticRegression(C=1.,max_iter=1000).fit(scores,calibration.win,sample_weight=calibration.weight)
    slope, offset = float(mapping.coef_[0,0]), float(mapping.intercept_[0])
    if slope <= 0:
        # A reversed ranking is not rescued by flipping signs after the fact.
        prior = np.average(calibration.win,weights=calibration.weight)
        slope, offset = 0., math.log(prior/(1-prior))
    return dict(model,slope=slope,offset=offset)


def train_models(train,calibration):
    rates = {rule:float(rows.win.mean()) for rule, rows in calibration.groupby('rule')}
    if set(rates) != set(sim.RULES):
        raise ValueError('Missing a rule in calibration')
    return dict(version=VERSION, priors=rates, train_n=len(train), calibration_n=len(calibration),
                models={key:fit(train,calibration,cols) for key,cols in INPUTS.items()})


def scored(rows, frozen):
    if frozen['version'] != VERSION:
        raise ValueError('Incompatible meta model')
    result = rows.copy()
    result['prior'] = rows.rule.map(frozen['priors'])
    for name in INPUTS:
        result[name] = predict(rows,frozen['models'][name])
    return result


def quality(scored_labels):
    if scored_labels.empty:
        raise ValueError('No complete labels')
    result = {}
    for name in ('prior', *INPUTS):
        p = scored_labels[name].to_numpy(float)
        y = scored_labels.win.to_numpy(float)
        bins = []
        for left, right in [(0,.35),(.35,.4),(.4,.45),(.45,.5),(.5,1.01)]:
            take = (p>=left)&(p<right)
            if take.any():
                bins.append(dict(n=int(take.sum()), lower=left, predicted=float(p[take].mean()), actual=float(y[take].mean())))
        result[name] = dict(n=len(y), brier=float(np.mean((p-y)**2)), bins=bins)
    return result


def replay(bars, design_frame, scored_events, rule, arm, spec):
    candidates = scored_events[scored_events.rule==rule]
    if arm in INPUTS:
        candidates = candidates[candidates[arm]>=candidates.threshold]
    elif arm!='control':
        raise ValueError('Unknown arm')
    sig = design_frame[['atr']].copy()
    sig[rule] = sig.index.isin(candidates.index)
    return sim.run(bars,sig,rule,spec)
