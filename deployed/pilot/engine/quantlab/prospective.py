"""One public BTC observation before next hour; no backfill, order API or credentials."""
from datetime import datetime, timezone
import json
import math
import sqlite3
import time

import pandas as pd
import requests

from . import independent as sim, meta
from .review import encode

PUBLIC = 'https://data-api.binance.vision/api/v3/'
WINDOW = 240


def utc(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat()


def get_json(session, resource, params=None):
    if resource not in ('time','klines'):
        raise ValueError('Public source only')
    with session.get(PUBLIC+resource,params=params,timeout=(5,12),allow_redirects=False,stream=True) as r:
        if r.status_code != 200:
            raise ValueError(f'Public data HTTP {r.status_code}')
        buf=bytearray()
        for block in r.iter_content(32768):
            buf.extend(block)
            if len(buf)>524288:
                raise ValueError('Oversized public data response')
        return json.loads(buf)


def candles(rows,hour):
    if hour % sim.HOUR or len(rows)!=WINDOW:
        raise ValueError('Incomplete hourly window')
    start=hour-WINDOW*sim.HOUR
    result=[]
    for i,row in enumerate(rows):
        ts=(start+i*sim.HOUR)*1000
        if len(row)!=12 or row[0]!=ts or row[6]!=ts+sim.HOUR*1000-1:
            raise ValueError('Missing, unclosed or late candle')
        o,h,l,c,v=map(float,row[1:6])
        if not all(math.isfinite(n) for n in (o,h,l,c,v)) or not 0<l<=min(o,c)<=max(o,c)<=h or v<0:
            raise ValueError('Invalid public candle')
        result.append([o,h,l,c,v])
    return pd.DataFrame(result,index=pd.date_range(utc(start),periods=WINDOW,freq='h',tz='UTC'),
                        columns=['open','high','low','close','volume'])


def forecast(bars,hour,model,gate):
    if gate['model_sha256']!=meta.digest(model) or gate['choice'] not in (*sim.RULES,sim.CASH):
        raise ValueError('Mismatched policy and model')
    if len(bars)!=WINDOW or int(bars.index[-1].timestamp())!=hour-sim.HOUR or bars.isna().any().any():
        raise ValueError('Missing historical context')
    # Discard the open candle entirely. Placeholders do not participate in prediction.
    idx=pd.date_range(bars.index[0], periods=WINDOW+2, freq='h')
    f=meta.design(bars.reindex(idx)).tail(1)
    frame=meta.scored(meta.events(f),model)
    candidates=[]
    for _, row in frame.iterrows():
        candidates.append(dict(rule=row.rule, threshold=row.threshold, price=row.price, volume=row.volume,
                               passes=bool(row.volume>=row.threshold)))
    state = 'NO_SIGNAL' if not candidates else 'ABSTAIN'
    if any(c['passes'] and c['rule']==gate['choice'] for c in candidates):
        state='PAPER_ONLY'
    return dict(version=meta.VERSION, symbol='BTCUSDT', asof=hour, entry=hour+sim.HOUR,
                model=meta.digest(model), policy=meta.digest(gate), rule=gate['choice'], atr=float(f.atr.iloc[0]),
                inputs=meta.digest(bars.to_numpy().tolist()), candidates=candidates, state=state)


def verify(db):
    prev='origin'
    for entry,body,signature in db.execute('SELECT entry,body,signature FROM forecasts ORDER BY entry'):
        obj=json.loads(body)
        if (obj['entry']!=entry or obj['asof']!=entry-sim.HOUR or not obj['asof']<=obj['recorded']<entry-60
                or obj['previous']!=prev or meta.digest(obj)!=signature):
            raise ValueError('Forecast chain mismatch')
        prev=signature
    return prev


def record(db, proposal, bars, now):
    db.execute('CREATE TABLE IF NOT EXISTS forecasts(entry INTEGER PRIMARY KEY,body TEXT NOT NULL,signature TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS outcomes(entry INTEGER PRIMARY KEY,body TEXT NOT NULL)')
    with db:
        db.execute('BEGIN IMMEDIATE')
        prev=verify(db)
        entry=proposal['entry']
        if proposal['asof']!=entry-sim.HOUR or not proposal['asof']<=now<entry-60:
            raise ValueError('Forecast window expired; never backfill')
        latest=db.execute('SELECT entry,body,signature FROM forecasts ORDER BY entry DESC LIMIT 1').fetchone()
        if latest:
            original=json.loads(latest[1])
            if any(original[k] != proposal[k] for k in ('version','symbol','model','policy')):
                raise ValueError('Changing model or policy requires a separate ledger')
        if latest and latest[0]>=entry:
            if latest[0]!=entry or any(original.get(k)!=v for k,v in proposal.items()):
                raise ValueError('Existing hour differs; do not overwrite')
            return original,False,0
        obj=dict(proposal,recorded=now,previous=prev)
        db.execute('INSERT INTO forecasts VALUES(?,?,?)',(entry,encode(obj),meta.digest(obj)))
        settled=0
        # Outcomes refer to independent hypothetical entries, never simultaneous holdings.
        cutoff=proposal['asof']-(sim.MAX_AGE+1)*sim.HOUR
        rows=db.execute('SELECT entry,body FROM forecasts WHERE entry<=? AND entry NOT IN (SELECT entry FROM outcomes)',(cutoff,)).fetchall()
        for t,body in rows:
            prior=json.loads(body)
            if not prior['candidates']:
                result={'status':'NO_SIGNAL'}
            else:
                start=bars.index.get_indexer([pd.Timestamp(t,unit='s',tz='UTC')])[0]
                label=meta.outcome(bars[['open','high','low']].to_numpy(),start,prior['atr'])
                result={'status':'LABELED','label':label} if label is not None else {'status':'UNAVAILABLE'}
                settled+=int(label is not None)
            db.execute('INSERT INTO outcomes VALUES(?,?)',(t,encode(dict(result,checked=now))))
    return obj,True,settled


def observe(folder,ledger):
    model=json.loads((folder/'model.json').read_bytes())
    gate=json.loads((folder/'gate.json').read_bytes())
    with requests.Session() as session:
        session.trust_env=False
        server=int(get_json(session,'time')['serverTime'])//1000
        if abs(server-time.time())>90:
            raise ValueError('Public clock differs by more than 90 seconds')
        hour=server//sim.HOUR*sim.HOUR
        rows=get_json(session,'klines',dict(symbol='BTCUSDT',interval='1h',endTime=hour*1000-1,limit=WINDOW))
    bars=candles(rows,hour)
    proposal=forecast(bars,hour,model,gate)
    ledger.parent.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(ledger,timeout=5)
    try:
        obj,added,settled=record(db,proposal,bars,max(server,int(time.time())))
        return dict(added=added,settled=settled,observed=utc(obj['recorded']),target=utc(obj['entry']),
                    policy=obj['rule'],state=obj['state'],candidates=obj['candidates'],signature=verify(db))
    finally:
        db.close()
