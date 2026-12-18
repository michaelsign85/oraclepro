"""Thirty days of BTCUSD simulated SELLs. No broker connection, no order interface."""
from pathlib import Path
import json
import sys
import hashlib
import math
import numpy as np
import pandas as pd
import frozen as f

STEP=900
HOUR=3600
LENGTH=720
ARMS=('524','528','529')
VERSION='btc529-paper-1'


def identity():
    h=hashlib.sha256(VERSION.encode())
    for path in sorted(Path(__file__).parent.rglob('*.py')):
        h.update(path.read_bytes())
    return h.hexdigest()


def point(h):
    hour=int(h.index[-1].timestamp())
    if len(h)<750 or not h.close.iloc[-146:-1].notna().all():
        return dict(at=hour,miss='gap')
    z=h.copy()
    z.iloc[-1]=np.nan
    signals=f.gen5.signals(z)
    event=signals.loc[(signals.index==z.index[-1]) & (((signals.side==-1)&(signals.rule=='BREAKOUT')) |
                                                     ((signals.side==1)&(signals.rule=='TREND_4H')))]
    er=f.factors(z)[0][hour]
    core=0.
    if len(event)==1 and event.iloc[0].side==-1 and abs(er)>=.20:
        core=float(event.iloc[0].atr)
    other=f.signals(z)
    br=0.
    if z.index[-1] in other.index and other.iloc[-1].breakout==-1:
        br=float(other.iloc[-1].atr)
    return dict(at=hour,core=core,br=br,er=float(er) if math.isfinite(er) else None)


def evaluate(state):
    snap=state['bars']
    mark=[state['stamp']]+[state['opening']]*4+[0]*(len(state['columns'])-5)
    frame=f.gen5.read_frame(dict(columns=state['columns'],rows=snap+[mark]),STEP)
    tape,t,q,quotes=f.make_tape(frame,state['spec'],False)
    if len(t)<1 or t[-1]!=state['stamp'] or (np.diff(t)!=STEP).any():
        raise ValueError('Incomplete M15 series')
    policy=f.Policy('35',.35,.75,{int(k):v for k,v in state['widths'].items()})
    ref=[]
    views={}
    for code in ARMS:
        events={}
        trace=[]
        for row in state['hours']:
            at=row['at']
            if 'miss' in row:
                trace.append(dict(at=at,decision=row['miss']))
                continue
            signal=f.features(ref,at)
            enabled=(code=='528' and signal['complement']) or (code=='529' and signal['loss2'])
            src='sell' if row['core'] else 'break_sell' if row['br'] and enabled else None
            if src:
                events[at]=(src,row['core'] or row['br'])
            trace.append(dict(at=at,core=bool(row['core']),br=bool(row['br']),enabled=bool(enabled),
                              run=signal['run'],weak=signal['complement'],source=src,
                              decision='filtered' if row['br'] else 'neutral'))
        book,logs=f.play('sell','R075_35',events,tape,t,q,quotes,policy,state['until'])
        if code=='524':
            ref=book
        choices={x['at']:x['decision'] for x in logs}
        for rec in trace:
            rec['decision']=choices.get(rec['at'],rec['decision'])
        state['decisions'][code]=trace
        ts,eq=f.equity_series(book,t,STEP,state['start'],state['until']+STEP)
        peaks=np.maximum.accumulate(eq)
        closed=[x for x in book if x['reason']!='open']
        live=[x for x in book if x['reason']=='open']
        if len(live)>1 or (live and state['done']):
            raise ValueError('Invalid book')
        if any(x['total_pct']>.7500001 or x['side']!=-1 for x in book):
            raise ValueError('Risk limit exceeded')
        if closed[:len(state['closed'].get(code,[]))]!=state['closed'].get(code,[]):
            raise ValueError('Confirmed ledger changed')
        state['closed'][code]=closed
        realized=sum(x['net'] for x in closed)
        floating=sum(x['net'] for x in live)
        if abs(eq[-1]-10000-realized-floating)>1e-6:
            raise ValueError('Balance mismatch')
        views[code]=dict(net=realized,floating=floating,cost=sum(x['cost'] for x in closed),
            n=len(closed),wins=sum(round(x['net'],2)>0 for x in closed),
            dd=float(100*(1-eq/peaks).max()),active=live[0] if live else None,
            last=closed[-1] if closed else None,decisions=trace[-12:],
            extra=sum(x['source']=='break_sell' for x in book))
    return views


def advance(state,snap,version):
    now=snap['now']
    stamp=now//STEP*STEP
    hour=now//HOUR*HOUR
    tick=snap['tick']
    pack=snap['m']
    if (not 0<=now-tick['time']<=90 or tick['time']<stamp or not 0<tick['bid']<=tick['ask']
        or pack['rows'][-1][0]!=stamp or pack['columns'][:5]!=['time','open','high','low','close']):
        raise ValueError('No current BTCUSD quote')
    f.gen5.read_frame(pack,STEP)
    if state is None:
        start=hour if now-hour<=300 else hour+HOUR
        state=dict(version=version,spec=snap['spec'],created=now,start=start,until=start+LENGTH*HOUR,
                   hours=[],bars=[],stamp=stamp-STEP,columns=pack['columns'],widths={},closed={},decisions={})
    if (state['version']!=version or state['spec']!=snap['spec'] or state['columns']!=pack['columns']
        or stamp<state['stamp']):
        raise ValueError('Study version, contract or clock changed')
    if state.get('done') or state['stamp']==stamp:
        return state
    stamp=min(stamp,state['until'])
    prev=state['stamp']
    rows=[r for r in pack['rows'] if prev<=r[0]<=stamp]
    if [r[0] for r in rows]!=list(range(prev,stamp+STEP,STEP)):
        raise ValueError('M15 gap')
    if 'opening' in state and state['opening']!=rows[0][1]:
        raise ValueError('M15 open changed')
    state['bars'].extend(rows[:-1])
    state.update(stamp=stamp,opening=rows[-1][1],seen=now,done=stamp>=state['until'])
    h=f.gen5.read_frame(snap['h'],HOUR)
    if h.index[-1].timestamp()!=hour or len(h)<750:
        raise ValueError('H1 feed unavailable')
    h.iloc[-1]=np.nan
    widths=f.widths(h)
    for k in range(prev//HOUR,stamp//HOUR+1):
        if not math.isfinite(widths[k]) or widths[k]<=0:
            raise ValueError('Missing volatility')
        state['widths'].setdefault(str(k),float(widths[k]))
    at=state['start']+len(state['hours'])*HOUR
    while at<=stamp and at<state['until']:
        item=point(h) if 0<=now-at<=300 else dict(at=at,miss='late')
        item.update(bid=tick['bid'],ask=tick['ask'],seen=now)
        state['hours'].append(item)
        at+=HOUR
    # The first observation may fall between two hourly decisions.
    state['views']=evaluate(state) if state['hours'] else {
        code:dict(net=0,floating=0,cost=0,n=0,wins=0,dd=0,active=None,last=None,decisions=[],extra=0)
        for code in ARMS}
    return state


def write(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,allow_nan=False,separators=(',',':'),default=lambda x:x.item()))
    tmp.replace(path)


def main(root):
    path=root/'study.json'
    state=json.loads(path.read_bytes()) if path.exists() else None
    state=advance(state,json.load(sys.stdin),identity())
    write(path,state)
    write(root/'public.json',dict(version=VERSION,start=state['start'],until=state['until'],
          seen=state['seen'],stamp=state['stamp'],done=state['done'],views=state['views'],
          hours=len(state['hours']),missed=sum('miss' in x for x in state['hours'])))


if __name__=='__main__':
    main(Path(sys.argv[1]))
