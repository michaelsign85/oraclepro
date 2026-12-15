"""Authenticated read-only QuantLab monitor. Only the projected feed is mounted."""
import json
import os
from pathlib import Path
import time

from flask import jsonify, request

FEED = Path('/run/quantlab')


def read(name, limit):
    with (FEED/name).open('rb') as source:
        raw = source.read(limit+1)
    if len(raw)>limit:
        raise ValueError('Oversized snapshot')
    return json.loads(raw)


def snapshot():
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
    if revision and request.args.get('since')!=revision:
        payload=read('study.json',4*1024*1024)
        if payload['revision']!=revision:
            raise ValueError('Publication in progress')
        data['study']=payload['study']
    return data


def serve(user):
    owner = os.environ.get('ORACLE_MT5_DEMO_OWNER_ID')
    if not user:
        response, status = dict(error='Sessão inválida'),401
    elif not owner or str(user.id)!=owner:
        response, status = dict(error='Acesso restrito ao titular'),403
    else:
        try:
            response, status = snapshot(),200
        except (OSError, TypeError, KeyError, ValueError, RecursionError, OverflowError):
            response, status = dict(error='Leitura indisponível'),503
    return jsonify(response),status,{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}
