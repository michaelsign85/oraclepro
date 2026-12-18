"""Authenticated read-only QuantLab monitor. Only the projected feed is mounted."""
import json
import os
from pathlib import Path
import time

from flask import jsonify, request
import strategy_alerts

FEED = Path('/run/quantlab')
SELECTION = Path('/run/selection/selection.json')
ADAPTIVE = Path('/run/adaptive/status.json')
MARKETS = Path('/run/market-models')


def market_status(now):
    result = {}
    for symbol in ('XAUUSD','EURUSD','GBPUSD','USDJPY'):
        result[symbol] = dict(status='waiting')
        try:
            with (MARKETS/(symbol+'.json')).open('rb') as f:
                raw=f.read(262145)
            if len(raw)>262144 or b'"weights"' in raw or b'"rows"' in raw:
                continue
            data=json.loads(raw)
            if (data['symbol']==symbol and data['status']=='ok' and 0<=now-data['at']<=5400
                    and data['items'] and all(item['symbol']==symbol for item in data['items'])):
                result[symbol]=data
        except (OSError,TypeError,ValueError,KeyError,RecursionError):
            continue
    return dict(now=now,markets=result)


def candidates(now):
    try:
        with ADAPTIVE.open('rb') as source:
            raw=source.read(262145)
        if len(raw)<=262144:
            data=json.loads(raw)
            if data.get('done') or 0<=now-data['at']<=5400:
                return data
    except (OSError, TypeError, ValueError, AttributeError, KeyError, RecursionError):
        pass
    return dict(status='stale')


def read(name, limit):
    with (FEED/name).open('rb') as source:
        raw = source.read(limit+1)
    if len(raw)>limit:
        raise ValueError('Oversized snapshot')
    return json.loads(raw)


def snapshot(*, incremental=True):
    pulse = read('pulse.json',1024)
    now = int(time.time())
    revision = pulse['revision']
    phase = pulse['phase']
    if phase not in ('waiting','ok','done','error'):
        raise ValueError('Unexpected status')
    if phase!='done' and (not 0<=now-pulse['published']<=60 or not 0<=now-pulse['collector']<=1500):
        phase='stale'
    tick = pulse['tick']
    if not tick or not 0<=now-tick['time']<=60 or not 0<=now-pulse['published']<=60:
        tick=None
    data=dict(phase=phase, tick=tick, collector=pulse['collector'], now=now, revision=revision)
    if incremental:
        try:
            trial=read('comparison529.json',131072)
            if (trial['version']=='btc529-paper-1' and trial['until']-trial['start']==30*86400
                    and set(trial['views'])=={'524','528','529'}):
                data['comparison529']=trial
        except (OSError, TypeError, KeyError, ValueError, RecursionError, OverflowError):
            pass
        if not tick and phase=='done':
            try:
                quote=read('tick529.json',1024)
                if 0<=now-quote['time']<=60 and 0<quote['bid']<=quote['ask']:
                    data['tick529']=quote
            except (OSError, TypeError, KeyError, ValueError, RecursionError, OverflowError):
                pass
    # The selector follows the M15 publisher independently. Retry a pending
    # revision without reloading the price history or failing the primary view.
    if revision and (not incremental or request.args.get('observer')!=revision):
        data['selector']=None
        try:
            with SELECTION.open('rb') as source:
                raw=source.read(524289)
            if len(raw)<=524288:
                result=json.loads(raw)
                if result['revision']==revision and result['version']==1:
                    data['selector']=result
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            pass
    if revision and (not incremental or request.args.get('since')!=revision):
        payload=read('study.json',4*1024*1024)
        if payload['revision']!=revision:
            raise ValueError('Publication in progress')
        data['study']=payload['study']
    return data


def serve(user, *, alerts=False, markets=False):
    owner = os.environ.get('ORACLE_MT5_DEMO_OWNER_ID')
    if not user:
        response, status = dict(error='Sessão inválida'),401
    elif not owner or str(user.id)!=owner:
        response, status = dict(error='Acesso restrito ao titular'),403
    else:
        try:
            response = market_status(int(time.time())) if markets else snapshot(incremental=not alerts)
            if alerts:
                response = strategy_alerts.report(response)
                response['adaptive'] = candidates(response['now'])
                if response['adaptive']['status']!='ok':
                    response['issues'].append('Treino isolado em espera ou indisponível. Modelos originais preservados.')
            status = 200
        except (OSError, TypeError, KeyError, ValueError, RecursionError, OverflowError):
            response, status = dict(error='Leitura indisponível'),503
    return jsonify(response),status,{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}
