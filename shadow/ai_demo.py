"""Read demo audits and completed bars only. No MT5 account or order functions."""
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
import time
import urllib.request

SYMBOLS=('EURUSD','GBPUSD','USDJPY','BTCUSD')
ROOT=Path('/state')
PATTERN=re.compile(r'\[(EURUSD|GBPUSD|USDJPY|BTCUSD)\|(?:crypto|forex)\] Sinal: (BUY|SELL|NEUTRAL) \| Rede: (BUY|SELL|NEUTRAL) \(escore [\d.]+\) \| Técnica: (BUY|SELL|NEUTRAL)')


def candles(symbol,step,offset=0):
    if (symbol,step) not in [(s,5) for s in SYMBOLS]+[('XAUUSD',1)]:
        raise ValueError('Unexpected series')
    body=json.dumps(dict(method='copy_rates_from_pos',args=[symbol,step,offset,800])).encode()
    with urllib.request.urlopen('http://127.0.0.1:18743/mt5',body,timeout=6) as r:
        data=json.load(r)['result']
    if data['columns'][:5]!=['time','open','high','low','close']:
        raise ValueError('Unexpected bars')
    bars={}
    for t,o,h,l,c,*_ in data['rows']:
        if t%(step*60) or not all(math.isfinite(x) for x in (o,h,l,c)) or not 0<l<=min(o,c)<=max(o,c)<=h:
            raise ValueError('Invalid bar')
        bars[t]=(o,h,l,c)
    return bars


def reference(item,bars,now,*,fill=None,after=None):
    """Isolated 60-minute static SL/TP. First minute and ambiguous hits are censored."""
    start=item['bar']
    direction=1 if item['side']=='BUY' else -1
    spread=item['ask']-item['bid']
    position=fill or item
    entry=fill['price'] if fill else (item['ask']+.02 if direction==1 else item['bid']-.02)
    sl,tp,qty=(position[k] for k in ('sl','tp','volume'))
    if (spread<0 or qty<=0 or min(sl,tp,entry)<=0 or
            min(direction*(entry-sl),direction*(tp-entry))<=0):
        return dict(status='invalid')
    first=(after//60)*60 if after else start
    deadline=start+3600
    if not start<=first<deadline:
        return dict(status='invalid')
    for t in range(first,deadline,60):
        if t+60>now:
            return dict(status='pending')
        if t not in bars:
            return dict(status='gap')
        if (t+60-79200)//86400 != (start-79200)//86400:
            return dict(status='rollover')
        o,h,l,c=bars[t]
        if direction<0:
            o,h,l,c=(x+spread for x in (o,h,l,c))
        stop=l<=sl if direction>0 else h>=sl
        target=h>=tp if direction>0 else l<=tp
        if (t==first and (stop or target)) or (stop and target):
            return dict(status='ambiguous')
        if stop:
            price=(min(sl,o) if direction==1 else max(sl,o))-direction*.02
            reason='SL'
        elif target:
            price,reason=tp,'TP'
        elif t+60==deadline:
            price,reason=c-direction*.02,'60 min'
        else:
            continue
        return dict(status='closed',net=round(direction*(price-entry)*qty*100,2),
                    at=t+60,reason=reason)


def audit_gold(records,bars,now,prior):
    rows=[]
    by_bar={}
    by_ticket={}
    exclusions=Counter()
    for seq,ts,version,event,detail in records:
        d=json.loads(detail)
        if event=='entry':
            if (d['side'] not in ('BUY','SELL') or type(d['allowed']) is not bool or
                    d['allowed']!=(d['score']>0) or not 0<=ts-d['bar']<60):
                exclusions['invalid']+=1
                continue
            row=dict(id=seq,at=d['bar'],version=version,side=d['side'],score=d['score'],
                     allowed=d['allowed'],filled=False,real=None)
            policy=d.get('policy','single')
            if policy=='second-opinion-v1':
                row['version']='Histórico misto · '+version
                row['source']='Referência' if d.get('reference_used') else 'Candidato'
            elif policy=='candidate-only-v2':
                row['version']='Candidato exclusivo · '+version
                row['source']='Candidato'
                row['reference_score']=d['reference_score']
                row['paired']=True
                # One shared static outcome per proposal, including unfilled and vetoed
                # decisions. A demo settlement is never substituted for this control.
                saved=prior.get(seq,{}).get('benchmark',{})
                row['benchmark']=saved if saved.get('status')=='closed' else reference(d,bars,now)
            rows.append(row)
            by_bar[version,d['bar']]=(row,d)
            old=prior.get(seq,{})
            if not d['allowed']:
                saved=old.get('trial',{})
                row['trial']=saved if saved.get('status')=='closed' else (
                    row['benchmark'] if 'benchmark' in row else reference(d,bars,now))
        elif event=='fill' and (version,d['bar']) in by_bar:
            row,proposal=by_bar[version,d['bar']]
            if row['allowed']:
                row['filled']=True
                by_ticket[version,d['ticket']]=(row,proposal,d)
        elif event in ('review','close_request','settled') and (version,d['ticket']) in by_ticket:
            row,proposal,fill=by_ticket[version,d['ticket']]
            if event=='review':
                row['review']=dict(score=d['score'],at=ts)
                if d.get('reference_score') is not None:
                    row['review']['reference_score']=d['reference_score']
            elif event=='close_request':
                row['confirmed']=d['success'] is True
            else:
                row.update(real=round(d['net'],2),end=d['closed'])
                if row.get('confirmed') and row.get('review',{}).get('score',0)>0:
                    saved=prior.get(row['id'],{}).get('hold',{})
                    row['hold']=saved if saved.get('status')=='closed' else reference(
                        proposal,bars,now,fill=fill,after=d['closed'])
        elif event in ('filtered','rejected'):
            exclusions[event]+=1
    return dict(rows=rows,excluded=dict(exclusions))


def gold(now,old):
    db_path=ROOT/'gold-xgb.sqlite3'
    with sqlite3.connect(db_path.as_uri()+'?mode=ro',uri=True,timeout=.3) as db:
        db.execute('PRAGMA query_only=ON')
        events=db.execute("SELECT id,ts,version,event,detail FROM audit WHERE ts>=? ORDER BY id",
                          (now-30*86400,)).fetchall()
    previous={row['id']:row for row in old.get('rows',[])}
    bars={}
    try:
        bars=candles('XAUUSD',1)
        if bars and any(e[3]=='entry' and now-86400<e[1]<min(bars) for e in events):
            bars.update(candles('XAUUSD',1,799))
    except (ValueError,KeyError,TypeError,OSError):
        pass
    return audit_gold(events,bars,now,previous)


def network(lines,now,previous,source=candles):
    # Freeze the first vote per 5-minute bucket. Score on the following complete candle.
    groups={s:{r[0]:r for r in previous.get(s,[]) if r[0]>=now-30*86400} for s in SYMBOLS}
    for line in lines:
        if 'Rede:' not in line:
            continue
        match=PATTERN.search(line)
        if not match:
            continue
        symbol,combined,vote,technical=match.groups()
        try:
            ts=int(datetime.strptime(line[:19],'%Y-%m-%d %H:%M:%S').astimezone().timestamp())
        except ValueError:
            continue
        at=ts//300*300
        if now-30*86400<=at<=now:
            groups[symbol].setdefault(at,[at,vote,technical,combined,None])
    result={}
    for symbol,group in groups.items():
        if any(r[4] is None and r[0]+600<=now for r in group.values()):
            try:
                bars=source(symbol,5)
            except (KeyError,TypeError,ValueError,OSError):
                bars={}
            for r in group.values():
                if r[4] is not None or r[0]+600>now or r[0]+300 not in bars:
                    continue
                o,_,_,c=bars[r[0]+300]
                r[4]='BUY' if c>o else 'SELL' if c<o else 'FLAT'
        result[symbol]=sorted(group.values())
    return result


def log_lines():
    for name in ('oracle-engine.log.1','oracle-engine.log'):
        p=ROOT/name
        if p.is_file():
            with p.open(encoding='utf8',errors='replace') as f:
                yield from f


if __name__=='__main__':
    now=int(time.time())
    if datetime.now().astimezone().utcoffset().total_seconds()!=-14400:
        raise ValueError('Unexpected log timezone')
    prior=json.load(sys.stdin)
    result={'at':now}
    for name,fn in [('gold',lambda:gold(now,prior.get('gold',{}))),
                    ('networks',lambda:network(log_lines(),now,prior.get('networks',{})))]:
        try:
            result[name]=fn()
            result[name+'_at']=now
        except (sqlite3.Error,KeyError,ValueError,TypeError,IndexError,OSError):
            result[name]=prior.get(name,{})
            result[name+'_at']=prior.get(name+'_at',0)
    print(json.dumps(result,allow_nan=False,separators=(',',':')))
