"""Read-only, owner-scoped evaluation. Never combine results across virtual accounts."""
import json
import os
from pathlib import Path
import time
from flask import jsonify, request

FEED=Path('/run/oracle-model-audit')
DEBATE=Path('/run/oracle-mt5/bull-bear.json')
HEAD=Path('/run/oracle-mt5/head-trader.json')
DAY=86400


def load(name):
    with (FEED/name).open('rb') as f:
        raw=f.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:
        raise ValueError('Oversized evaluation')
    return json.loads(raw)


def score_gold(rows):
    executions=[r for r in rows if r['real'] is not None]
    vetoes=[r['trial'] for r in rows if not r['allowed']]
    net=[v['net'] for v in vetoes if v['status']=='closed']
    avoided=round(-sum(x for x in net if x<0),2)
    missed=round(sum(x for x in net if x>0),2)
    exits=[r for r in executions if r.get('hold',{}).get('status')=='closed']
    return dict(evaluated=len(rows),approved=sum(r['allowed'] for r in rows),
                veto=len(vetoes),resolved=len(net),pending=sum(r['status']=='pending' for r in vetoes),
                losses=sum(x<0 for x in net),profits=sum(x>0 for x in net),
                avoided=avoided,missed=missed,effect=round(avoided-missed,2),
                entered=sum(r['filled'] for r in rows),closed=len(executions),
                realized=round(sum(r['real'] for r in executions),2),
                wins=sum(r['real']>0 for r in executions),
                reviews=sum('review' in r for r in rows),requests=sum(bool(r.get('confirmed')) for r in rows),
                measured=len(exits),exit_effect=round(sum(r['real']-r['hold']['net'] for r in exits),2))


def accuracy(rows,idx):
    directional=[r for r in rows if r[idx] in ('BUY','SELL') and r[4] in ('BUY','SELL')]
    correct=sum(r[idx]==r[4] for r in directional)
    return dict(n=len(directional),correct=correct,
                pct=round(100*correct/len(directional),1) if directional else None)


def score_network(rows,cut,now):
    ordered=[r for r in rows if cut<=r[0]<=now]
    common=[r for r in ordered if r[1]!='NEUTRAL' and r[2]!='NEUTRAL']
    return dict(total=len(ordered),first=ordered[0][0] if ordered else None,
                last=ordered[-1][0] if ordered else None,
                neutral=sum(r[1]=='NEUTRAL' for r in ordered),
                flat=sum(r[4]=='FLAT' for r in ordered),
                missing=sum(r[4] is None for r in ordered),
                model=accuracy(ordered,1),combined=accuracy(ordered,3),
                paired=accuracy(common,1),tech=accuracy(common,2),
                recent=accuracy([r for r in ordered if r[0]>=now-DAY],1),
                prior=accuracy([r for r in rows if now-2*DAY<=r[0]<now-DAY],1))


def report(days,now):
    cut=now-days*DAY
    result=dict(now=now,days=days,alerts=[],gold=None,networks=None,btc=None)
    try:
        demo=load('demo.json')
        if not 0<=now-demo['gold_at']<=720:
            result['alerts'].append('Leitura do ouro atrasada')
        if demo.get('gold_at'):
            data=demo['gold']
            rows=sorted([r for r in data['rows'] if cut<=r['at']<=now],key=lambda r:-r['at'])
            models={v:score_gold([r for r in rows if r['version']==v]) for v in sorted({r['version'] for r in rows})}
            result['gold']=dict(at=demo['gold_at'],rows=rows,models=models)
        if not 0<=now-demo['networks_at']<=720:
            result['alerts'].append('Leitura das redes atrasada')
        if demo.get('networks_at'):
            result['networks']=dict(at=demo['networks_at'],
                models={s:score_network(rs,cut,now) for s,rs in demo['networks'].items()})
    except (OSError,ValueError,TypeError,AttributeError,KeyError,IndexError,OverflowError,RecursionError):
        result['alerts'].append('Histórico da demo indisponível')
    try:
        data=load('btc.json')['result']
        if not data['done'] and not 0<=now-data['stamp']<=1800:
            result['alerts'].append('Avaliação BTC atrasada')
        result['btc']=data
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        result['alerts'].append('Comparação BTC indisponível')
    try:
        audit=load('killer.json')
        stale=not 0<=now-audit['at']<=720
        snapshot=audit['windows'][str(days)]
        if stale:
            for row in snapshot['rows']:
                row['status']='stale'
        result['killer']=dict(snapshot,at=audit['at'],since=audit['since'],
                              stale=stale,pending=audit['pending'])
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        result['killer']=None
    for name in ('factory','alpha'):
        try:
            study=load(name+'.json')
            if study['version']!=1:
                raise ValueError('Unsupported research version')
            study['stale']=not 0<=now-study['at']<=26*3600
            if study['stale']:
                for asset in study['assets']:
                    for row in asset['rows']:
                        row['status']='stale'
            result[name]=study
        except (OSError,ValueError,TypeError,KeyError,RecursionError):
            result[name]=None
    try:
        with DEBATE.open('rb') as f:
            debate=json.loads(f.read(256*1024))
        if debate['version']!='bull-bear-v1':
            raise ValueError('Unknown debate version')
        debate['stale']=not 0<=now-debate['at']<=360
        for row in debate['rows']:
            row['expired']=debate['stale'] or row['at']//300!=now//300
        result['debate']=debate
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        result['debate']=None
    try:
        with HEAD.open('rb') as f:
            head=json.loads(f.read(256*1024))
        if head['version']!='head-trader-v1':
            raise ValueError('Unknown Head Trader version')
        head['stale']=not 0<=now-head['at']<=360
        for row in head['rows']:
            row['expired']=head['stale'] or row['at']//300!=now//300 or (
                'history_at' in row and not 0<=now-row['history_at']<=720)
        result['head']=head
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        result['head']=None
    try:
        night=load('night.json')
        if night['version']!=1 or not isinstance(night['report']['models'],list):
            raise ValueError('Invalid Night Shift report')
        night['stale']=not 0<=now-night['at']<=26*3600
        result['night']=night
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        result['night']=None
    try:
        v=load('vetos.json')
        result['vetos']=dict(at=v['at'],stale=not 0<=now-v['at']<=720,errors=v['errors'],
            rows=[r for r in v['rows'] if cut<=r['at']<=now])
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        result['vetos']=None
    return result


def serve(user):
    owner=os.getenv('ORACLE_MT5_DEMO_OWNER_ID')
    days=request.args.get('days','30')
    if not user:
        data,code={'error':'Sessão inválida'},401
    elif not owner or str(user.id)!=owner:
        data,code={'error':'Acesso restrito ao titular'},403
    elif days not in ('1','7','30'):
        data,code={'error':'Período inválido'},400
    else:
        data,code=report(int(days),int(time.time())),200
    return jsonify(data),code,{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}
