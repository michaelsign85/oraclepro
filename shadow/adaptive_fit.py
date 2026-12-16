"""Isolated XGBoost research. No network or writable production files."""
import copy
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

import btc_shadow as b
import gen51
import numpy as np

DAY = 86400
END = 1797292800
TEST = END-60*DAY
ARCHIVE = '5c5cd1308027979c2b62c3f74f1dca3f6550509e4899f13737c100725e57d8f9'
ARMS = ('F','E')


def training_sets(frame, spec, cutoff):
    # Same 24-hour target and overlap weighting as Gen 5.18. No outcome crosses a boundary.
    frame = frame[frame.index.as_unit('s').asi8 < cutoff]
    rows = b.gen5.signals(frame)
    buys = rows[rows.side == 1].copy()
    buys['at_s'] = buys.index.as_unit('s').asi8
    tape = gen51.Shorter(b.gen5.Market.make(frame, spec, 3600, True), 24)
    split = cutoff - 180*DAY
    train = gen51.labeled(buys, tape, gen51.BEGIN, split)
    cal = gen51.labeled(buys, tape, split, cutoff)
    for block, lo, hi, minimum in [(train, gen51.BEGIN, split, 200), (cal, split, cutoff, 100)]:
        if (len(block)<minimum or block.at_s.min()<lo or block.at_s.max()+DAY>=hi or
                set(block.rule)!=set(b.gen5.FAMILIES) or
                not np.isfinite(block[b.FEATURES+['net','weight']].to_numpy()).all()):
            raise ValueError('Invalid dated sample')
    return train,cal


def fit(frame, spec, cutoff):
    import xgboost as xgb
    train, cal = training_sets(frame, spec, cutoff)
    w = train.weight.to_numpy()
    matrix = xgb.DMatrix(train[b.FEATURES].to_numpy(), feature_names=b.FEATURES,
                         label=train.net.to_numpy(), weight=w/w.mean(), nthread=1)
    booster=xgb.train(dict(objective='reg:squarederror',tree_method='hist',max_depth=2,
                           min_child_weight=45,learning_rate=.04,seed=604,nthread=1),matrix,80)
    raw=bytes(booster.save_raw(raw_format='json'))
    pred=booster.inplace_predict(cal[b.FEATURES].to_numpy()).astype(float)
    recent=2.**((cal.at_s.to_numpy()-cutoff)/(60*DAY))
    params=gen51.calibrate(pred,cal.net.to_numpy(),cal.weight.to_numpy()*recent)
    params.update(sha256=sha256(raw).hexdigest(), training=len(train), calibration=len(cal),
                  split=cutoff-180*DAY, cutoff=cutoff, version=xgb.__version__)
    tree=b.Trees(raw,params)
    sample=cal.iloc[::13]
    actual=[tree.score(r) for _,r in sample.iterrows()]
    np.testing.assert_allclose(actual,params['offset']+params['slope']*pred[::13],rtol=1e-6,atol=1e-6)
    return dict(raw=raw.decode(), params=params)


def paired(history, prices, spec, alternate):
    trial=copy.deepcopy(history)
    for event in trial:
        if event['side']==1:
            value=alternate[event['at_s']]
            if not np.isfinite(value):
                raise ValueError('Invalid score')
            event['ev']={'F':value,'E':value}
    out={}
    for name,stress in [('base',False),('stress',True)]:
        tape=b.gen5.Market.make(prices,spec,b.STEP,stress)
        if not np.isfinite(tape.quotes[1:]).all():
            raise ValueError('Price gap')
        pair={}
        entries={}
        for label,events in [('control',history),('candidate',trial)]:
            summary,books=b.evaluate(copy.deepcopy(events),tape)
            for arm in ARMS:
                batch=books[arm]
                if any(t['gap'] for t in batch):
                    raise ValueError('Trade across gap')
                entries[arm,label]={t['at'] for t in batch if t['side']==1}
                s=summary[arm]
                pair.setdefault(arm,{})[label]=dict(net=s['realized'],cost=s['cost'],dd=s['dd_pct'],
                    buys=sum(t['side']==1 and bool(t['legs']) for t in batch),
                    buy_net=s['buy'],opened=s['opened'])
        for arm in ARMS:
            pair[arm]['changed']=len(entries[arm,'control'] ^ entries[arm,'candidate'])
        out[name]=pair
    return out


def historical(h, m, spec, refs):
    # A separate past fit checks the method. This is never a test of today's artifact.
    model=fit(h,spec,TEST)
    learner=b.Trees(model['raw'].encode(),model['params'])
    signals=b.gen5.signals(h)
    er,scale=b.factors(h)
    raw=signals[((signals.side==1)&(signals.rule=='TREND_4H')) |
                ((signals.side==-1)&(signals.rule=='BREAKOUT'))]
    history,alternate=[],{}
    for stamp,row in raw[~raw.index.duplicated(keep=False)].iterrows():
        t=int(stamp.timestamp())
        if not TEST<=t<END-DAY:
            continue
        ev={}
        if row.side==1:
            ev={k:model.score(row) for k,model in refs.items()}
            alternate[t]=learner.score(row)
        history.append(dict(at_s=t,side=int(row.side),atr=float(row.atr),er=er[t],scale=scale[t],ev=ev))
    # A final mark allows the normal observer to settle all prior positions.
    result=paired(history,m,spec,alternate)
    return dict(start=TEST,end=END,results=result,params=model['params'])


def historical_frames():
    packed=Path('/research/bars.gz').read_bytes()
    if sha256(packed).hexdigest()!=ARCHIVE:
        raise ValueError('Wrong archive')
    return json.loads(gzip.decompress(packed))


def train(state, hourly, refs, pilot):
    data=historical_frames()
    cutoff=state['stamp']//3600*3600
    past=data['H1']
    extension=[r for r in hourly['rows'] if END<=r[0]<cutoff]
    if (hourly['columns']!=past['columns'] or
            [r[0] for r in extension]!=list(range(END,cutoff,3600))):
        raise ValueError('Missing H1 history')
    if pilot:
        h=b.gen5.read_frame(past,3600)
        m=b.gen5.read_frame(data['M15'],900)
        pilot=historical(h,m,state['spec'],refs)
        del h,m
    past['rows'].extend(extension)
    model=fit(b.gen5.read_frame(past,3600),state['spec'],cutoff)
    model['params'].update(identity=state['identity'],source=b.digest(past))
    return dict(model=model,pilot=pilot)


def forward(state, hourly, refs, candidate, first):
    params=candidate['params']
    if params['identity']!=state['identity'] or first<=params['cutoff']:
        raise ValueError('Model context changed')
    tree=b.Trees(candidate['raw'].encode(),params)
    end=first+14*DAY
    positions={r[0]:i for i,r in enumerate(hourly['rows'])}
    events=[e for e in state['history'] if first<=e['at_s']<end]
    stop=min(end,state['stamp']//3600*3600+3600)
    if [e['at_s'] for e in events]!=list(range(first,stop,3600)):
        raise ValueError('Incomplete decision timeline')
    alternate={}
    for e in events:
        if e['side']!=1:
            continue
        at=e['at_s']
        idx=positions[at]
        rows=hourly['rows'][idx-799:idx+1]
        if len(rows)!=800 or b.digest(rows[:-1])!=e['h1_digest']:
            raise ValueError('BUY data changed')
        probe=b.decide(dict(rows=rows,columns=hourly['columns']),dict(refs,new=tree),at)
        if probe['side']!=1 or any(abs(probe['ev'][k]-e['ev'][k])>1e-6 for k in ARMS):
            raise ValueError('Control score mismatch')
        alternate[at]=probe['ev']['new']
    mark=[state['stamp']]+[state['opening']]*4+[0]*(len(state['columns'])-5)
    frame=b.gen5.read_frame(dict(columns=state['columns'],rows=state['bars']+[mark]),b.STEP)
    return dict(results=paired(events,frame,state['spec'],alternate),hours=len(events),
                missed=sum(e['reason']=='janela perdida' for e in events),signals=len(alternate),
                complete=state['stamp']>=end+DAY,stamp=state['stamp'])


def main():
    request=json.load(sys.stdin)
    state=request['state']
    manifest=json.loads((b.ROOT/'manifest.json').read_bytes())
    if b.digest(manifest)!=state['identity']:
        raise ValueError('Unexpected study identity')
    refs={k:b.Trees((b.ROOT/(k+'.json')).read_bytes(),p) for k,p in manifest.items()}
    if request['task']=='train':
        result=train(state,request['hourly'],refs,request['pilot'])
    else:
        result=forward(state,request['hourly'],refs,request['model'],request['first'])
    sys.stdout.buffer.write(b.encode(result))


if __name__=='__main__':
    main()
