"""Prospective BTCUSD Gen 5.18. Consume snapshots only. No credentials or orders."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd

import gen5
from gen51 import FEATURES
from gen56 import replay
from gen59 import PLAN
from gen512 import factors, build_context
from gen513 import threshold
from gen514 import cost
from gen515 import context
from gen516 import Counter

ARMS = ('F', 'SELL', 'E')
HOUR, STEP, DURATION = 3600, 900, 30*86400
ROOT = Path(__file__).resolve().parent


def encode(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(',', ':'),
                      default=lambda x: x.item()).encode()


def digest(obj):
    return sha256(encode(obj)).hexdigest()


class Trees:
    """CPU inference for the two pinned single-output XGBoost JSON models."""
    def __init__(self, raw, settings):
        if sha256(raw).hexdigest() != settings['sha256']:
            raise ValueError('Wrong model digest')
        data = json.loads(raw)['learner']
        if (data['objective']['name'] != 'reg:squarederror' or data['feature_names'] != FEATURES
                or data['gradient_booster']['name'] != 'gbtree'):
            raise ValueError('Unexpected model')
        self.base = np.float32(json.loads(data['learner_model_param']['base_score'])[0])
        self.trees = data['gradient_booster']['model']['trees']
        self.settings = settings

    def score(self, row):
        x = np.array([row[k] for k in FEATURES], dtype=np.float32)
        if not np.isfinite(x).all():
            raise ValueError('Missing features')
        total = self.base
        for tree in self.trees:
            i = 0
            while tree['left_children'][i] >= 0:
                left = x[tree['split_indices'][i]] < np.float32(tree['split_conditions'][i])
                i = tree['left_children' if left else 'right_children'][i]
            total += np.float32(tree['split_conditions'][i])
        return self.settings['offset'] + self.settings['slope']*float(total)


def decide(data, models, hour):
    # Drop the whole current hour before calculating signals and features.
    hourly = gen5.read_frame(data, HOUR)
    if hourly.index[-1].timestamp() != hour or len(hourly) < 750:
        raise ValueError('Incomplete H1 snapshot')
    hourly.iloc[-1] = np.nan
    signals = gen5.signals(hourly)
    current = signals.loc[(signals.index == hourly.index[-1]) & (
        ((signals.side == 1) & (signals.rule == 'TREND_4H')) |
        ((signals.side == -1) & (signals.rule == 'BREAKOUT')))]
    er, scale = factors(hourly)
    result = dict(at_s=hour, er=float(er[hour]) if math.isfinite(er[hour]) else None,
                  scale=float(scale[hour]), side=0, ev={}, atr=0., reason='sem sinal')
    if not hourly.close.iloc[-146:-1].notna().all():
        result['reason'] = 'lacuna no H1'
    elif len(current) > 1:
        result['reason'] = 'sinais conflitantes'
    elif len(current):
        row = current.iloc[0]
        result.update(side=int(row.side), atr=float(row.atr), reason=row.rule)
        if row.side == 1:
            result['ev'] = {key: model.score(row) for key, model in models.items()}
    return result


def evaluate(history, tape):
    summaries, books = {}, {}
    for r in history:
        r['decision'] = {}
    for arm in ARMS:
        events = []
        for r in history:
            side = r['side']
            ev = r['ev'].get(arm, 0.)
            if not side:
                why = r['reason']
            elif side == 1 and arm == 'SELL':
                why = 'somente vendas'
            elif side == 1 and ev < .75:
                why = 'EV abaixo de 0,75'
            elif side == 1 and arm == 'F' and r['scale'] >= 1:
                why = 'volatilidade insuficiente'
            else:
                why = 'eficiência H1 abaixo de 20%'
            r['decision'][arm] = why
            if side and (arm != 'SELL' or side == -1):
                events.append((r['at_s'], side, ev, r['atr']))
        raw = pd.DataFrame(events, columns=['at_s','side','ev','atr'])
        rows = threshold(raw, .75)
        signed = {r['at_s']: r['er'] if r['er'] is not None else np.nan for r in history}
        scale = {r['at_s']: r['scale'] for r in history}
        permitted, _ = build_context('XGB', rows, signed, scale)
        ctx = context('VOL' if arm == 'F' else 'BE50', permitted, scale)
        actions = {}
        dd, book = replay(rows, tape, int(tape.times[-1])+STEP, PLAN,
                          policy=Counter('RECOVER', ctx), buy_exit='BE50_EARLY', observations=actions)
        for r in history:
            outcome = actions.get(r['at_s'])
            if outcome and outcome != 'filtro':
                r['decision'][arm] = outcome
        closed = [t for t in book if t['legs']]
        for t in book:
            if not t['legs']:
                t['mark_at'] = t.pop('close_at')
        books[arm] = book
        summaries[arm] = dict(**dd, entries=len(book), closed=len(closed), opened=len(book)-len(closed),
            cost=round(sum(cost(t) for t in closed),2),
            realized=round(sum(t['net'] for t in closed),2),
            floating=round(sum(t['net'] for t in book if not t['legs']),2),
            buy=round(sum(t['net'] for t in closed if t['side']==1),2),
            sell=round(sum(t['net'] for t in closed if t['side']==-1),2),
            wins=sum(t['net']>1e-7 for t in closed))
    return summaries, books


def advance(state, snap, models, identity):
    """One immutable M15 observation. Catch up exits, never invent missed entries."""
    now = snap['now']
    stamp = now//STEP*STEP
    hour = now//HOUR*HOUR
    pack = snap['m']
    tick = snap['tick']
    if state and (state['identity'] != identity or state['spec'] != snap['spec']):
        raise ValueError('Study or contract changed')
    if state and (state['done'] or state['stamp']==stamp):
        return state
    if state and stamp < state['stamp']:
        raise ValueError('Clock went backwards')
    if (not 0 <= now-tick['time'] <= 300 or not 0 < tick['bid'] <= tick['ask']
            or tick['time'] < stamp or pack['rows'][-1][0] != stamp):
        raise ValueError('Stale BTCUSD feed')
    gen5.read_frame(pack, STEP)
    if pack['columns'][:5] != ['time','open','high','low','close']:
        raise ValueError('Unexpected columns')
    initial = state is None
    if initial:
        start = hour if now-hour <= 300 else hour+HOUR
        state = dict(identity=identity, spec=snap['spec'], start=start, until=start+DURATION,
                     history=[], bars=[], stamp=stamp-STEP, done=False, columns=pack['columns'])
    prev = state['stamp']
    history = state['history']
    if pack['columns'] != state['columns']:
        raise ValueError('Column change')
    fresh = [row for row in pack['rows'][:-1] if row[0] >= prev]
    if [r[0] for r in fresh] != list(range(prev,stamp,STEP)):
        raise ValueError('M15 gap, recover original candles before proceeding')
    if not initial and fresh[0][1] != state['opening']:
        raise ValueError('M15 open revised')
    bars = state['bars'] + fresh
    opening = pack['rows'][-1][1]
    mark = [stamp, opening, opening, opening, opening] + [0]*(len(pack['columns'])-5)
    tape = gen5.Market.make(gen5.read_frame(dict(columns=pack['columns'],rows=bars+[mark]),STEP),
                            snap['spec'], STEP, False)
    if not np.isfinite(tape.quotes).all():
        # Only the first warm-up candle is allowed to lack a prior spread.
        if not np.isfinite(tape.quotes[1:]).all():
            raise ValueError('Missing spread')
    next_hour = history[-1]['at_s']+HOUR if history else state['start']
    for at in range(next_hour,min(hour+HOUR,state['until']),HOUR):
        if now-at > 300:
            obs = dict(at_s=at, side=0, atr=0., er=None, scale=1., ev={}, reason='janela perdida')
        else:
            if snap['h']['rows'][-1][1] != opening:
                raise ValueError('Divergent M15 and H1 open')
            obs = decide(snap['h'],models,at)
            obs.update(seen=now, bid=tick['bid'], ask=tick['ask'], opening=opening,
                       model_spread=float(tape.quotes[-1,4]), h1_digest=digest(snap['h']['rows'][:-1]))
        history.append(obs)
    summaries, books = evaluate(history,tape)
    for arm, old in state.get('books',{}).items():
        for i, trade in enumerate(old):
            new = books[arm][i]
            if (trade['legs'] and new != trade) or any(trade[k]!=new[k] for k in ('entry','at','qty','side')):
                raise ValueError('Historical trade changed')
    state.update(stamp=stamp, seen=now, opening=opening, bars=bars, summaries=summaries, books=books,
                 missed=sum(r['reason']=='janela perdida' for r in history),
                 done=stamp>=state['until'] and not any(s['opened'] for s in summaries.values()))
    return state


def main(directory):
    path = directory/'study.json'
    state = json.loads(path.read_bytes()) if path.exists() else None
    config = json.loads((ROOT/'manifest.json').read_bytes())
    models = {key: Trees((ROOT/(key+'.json')).read_bytes(), params) for key,params in config.items()}
    snap = json.load(sys.stdin)
    result = advance(state,snap,models,digest(config))
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(encode(result))
    tmp.replace(path)
    print(result['stamp'],len(result['history']),result['summaries'],flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
