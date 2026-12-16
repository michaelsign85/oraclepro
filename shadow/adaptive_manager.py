"""Hourly candidate supervision. No promotion action, only local evidence."""
import json
from hashlib import sha256
from pathlib import Path
import time

if __package__:
    from .adaptive_runtime import ROOT, LAB, compute
else:
    from adaptive_runtime import ROOT, LAB, compute

DAY=86400
ARMS=('F','E')


def read(path):
    return json.loads(path.read_bytes())


def save(path, value, public=False):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False))
    tmp.chmod(0o644 if public else 0o600)
    tmp.replace(path)


def triggers(state):
    import strategy_alerts
    reasons={}
    for arm in ARMS:
        trades=[(t['close_at']+900,t['at'],t['net'],t['risk']) for t in state['books'][arm]
                if t['side']==1 and t['legs'] and t['close_at']+900<=state['stamp']]
        _,events=strategy_alerts.summarize(arm,trades)
        for e in events:
            if not e['resolved']:
                reasons[f"{arm}-{e['rule']}-{e['start']}"]=arm
    return reasons


def due(items, active, now, until):
    if (now//3600+1)*3600+15*DAY > until:
        return None
    if not items:
        return 'initial'
    age=now-items[-1]['created']
    if age<3*DAY:
        return None
    used={key for run in items for key in run['alerts']}
    new=set(active)-used
    if new:
        return 'BUY '+', '.join(sorted({active[k] for k in new}))
    return 'weekly' if age>=7*DAY else None


def verdict(trial, arm):
    if not trial or not trial['complete']:
        return 'collecting'
    if trial['missed'] or trial['hours']!=336:
        return 'gaps'
    for mode in ('base','stress'):
        entry=trial['results'][mode][arm]
        old,new=entry['control'],entry['candidate']
        if new['opened'] or old['opened'] or new['buys']<10 or entry['changed']<3:
            return 'insufficient'
    for mode in ('base','stress'):
        pair=trial['results'][mode][arm]
        old,new=pair['control'],pair['candidate']
        if (new['net']<=max(old['net'],0) or new['buy_net']<=max(old['buy_net'],0)
                or new['dd']>old['dd'] or new['dd']>5):
            return 'rejected'
    return 'review'


def validate(model):
    params=model['params']
    if sha256(model['raw'].encode()).hexdigest()!=params['sha256']:
        raise ValueError('Model mismatch')
    return sha256(json.dumps(model,sort_keys=True,allow_nan=False).encode()).hexdigest()


def budget():
    memory=int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])
    if memory<330*1024:
        raise RuntimeError('Wait for memory')


def register(registry, output, cause, active, now):
    model=output['model']
    digest=validate(model)
    first=(now//3600+1)*3600
    if first<=model['params']['cutoff']:
        raise ValueError('Invalid training horizon')
    filename=ROOT/'models'/(digest+'.json')
    if not filename.exists():
        save(filename,model)
    if validate(read(filename))!=digest:
        raise ValueError('Invalid stored artifact')
    registry['items'].append(dict(id=digest,created=now,first=first,cause=cause,
        alerts=sorted(active),params=model['params'],trial=None))
    if output.get('pilot'):
        registry['pilot']=output['pilot']


def update(state, registry, initial):
    active=triggers(state)
    now=int(time.time())
    items=registry['items']
    cause=due(items,active,now,state['until'])
    if cause:
        if initial and not items:
            output=read(initial)
            if output['model']['params']['identity']!=state['identity'] or now-output['model']['params']['cutoff']>DAY:
                raise ValueError('Wrong initial artifact')
        else:
            budget()
            output=compute(state,'train',pilot=not items)
        register(registry,output,cause,active,int(time.time()))
        save(ROOT/'registry.json',registry)
    for entry in items:
        first=entry['first']
        path=ROOT/'models'/(entry['id']+'.json')
        candidate=read(path)
        if validate(candidate)!=entry['id']:
            raise ValueError('Invalid candidate')
        if state['stamp']<first or (entry['trial'] and
                (entry['trial']['complete'] or entry['trial']['stamp']==state['stamp'])):
            continue
        budget()
        entry['trial']=compute(state,'forward',model=candidate,first=first)
        save(ROOT/'registry.json',registry)
    return dict(pilot=registry.get('pilot'),items=[dict(id=e['id'][:12],first=e['first'],created=e['created'],
        cause=e['cause'],training=e['params']['training'],calibration=e['params']['calibration'],
        cutoff=e['params']['cutoff'],trial=e['trial'],verdicts={a:verdict(e['trial'],a) for a in ARMS})
        for e in items],next_allowed=items[-1]['created']+3*DAY if items else None,
        remaining=state['until']-(now//3600+1)*3600>=15*DAY,done=state['done'])


def main():
    path=ROOT/'registry.json'
    public=ROOT/'feed/status.json'
    now=int(time.time())
    try:
        state=read(LAB/'state/study.json')
        if not state['done'] and not 0<=now-state['stamp']<=1800:
            raise RuntimeError('Stale study')
        if not path.exists() and any((ROOT/'models').iterdir()):
            raise ValueError('Missing registry')
        registry=read(path) if path.exists() else dict(start=state['start'],identity=state['identity'],items=[])
        if registry['start']!=state['start'] or registry['identity']!=state['identity']:
            raise ValueError('Unexpected change')
        if state['done'] and public.exists() and read(public).get('done'):
            return
        initial=ROOT/'initial.json'
        result=update(state, registry, initial if initial.exists() else None)
        save(public,dict(at=int(time.time()),status='ok',**result),True)
    except Exception as error:
        save(public,dict(at=now,status='waiting' if isinstance(error,RuntimeError) else 'error'),True)
        raise


if __name__=='__main__':
    main()
