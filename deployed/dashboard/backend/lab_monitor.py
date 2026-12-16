"""Authenticated read-only QuantLab monitor. Only the projected feed is mounted."""
import json
import os
from pathlib import Path
import time

from flask import jsonify, request
import strategy_alerts

FEED = Path('/run/quantlab')
SELECTION = Path('/run/selection/selection.json')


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


def serve(user, *, alerts=False):
    owner = os.environ.get('ORACLE_MT5_DEMO_OWNER_ID')
    if not user:
        response, status = dict(error='Sessão inválida'),401
    elif not owner or str(user.id)!=owner:
        response, status = dict(error='Acesso restrito ao titular'),403
    else:
        try:
            response = snapshot(incremental=not alerts)
            if alerts:
                response = strategy_alerts.report(response)
            status = 200
        except (OSError, TypeError, KeyError, ValueError, RecursionError, OverflowError):
            response, status = dict(error='Leitura indisponível'),503
    return jsonify(response),status,{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}
