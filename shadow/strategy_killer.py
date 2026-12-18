"""Read-only, closed-position monitor for the Oracle demo. No order interface."""
from collections import defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
from statistics import NormalDist, mean, stdev
import sys
import time
import urllib.request

ROOT = Path('/state')
DAY = 86400
MAGIC = 202603
FX = ('EURUSD', 'GBPUSD', 'USDJPY')


def read(method, *args):
    if method not in ('account_info', 'history_deals_get', 'positions_get'):
        raise ValueError('read only')
    body = json.dumps(dict(method=method, args=args)).encode()
    with urllib.request.urlopen('http://127.0.0.1:18743/mt5', body, timeout=5) as r:
        result = json.load(r)['result']
    if result is None:
        raise ValueError('MT5 unavailable')
    return result


def query(file, sql):
    db = sqlite3.connect((ROOT/file).as_uri()+'?mode=ro', uri=True, timeout=1)
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()


def inventory(cut):
    # Match executed orders, never infer the model from the date alone.
    tickets, labels, latest, spreads = {}, {}, {}, {}
    pending = {}
    for line in (ROOT/'demo-order-audit.jsonl').read_text().splitlines():
        try:
            x = json.loads(line)
        except ValueError:
            continue
        key = x.get('attempt')
        if not key or x['at'] < cut:
            continue
        if x['event']=='submit' and x.get('action')==1 and not x.get('position'):
            pending[key] = x
        if x['event']=='result' and x.get('code') in (10009, 10010) and key in pending and x.get('order'):
            q = pending[key]
            pid = int(x['order'])
            tickets[pid] = x['at']
            if q.get('ask') and q.get('bid') and q['ask'] >= q['bid']:
                spreads[pid] = q['ask'] - q['bid']
    signals = {}
    for path in sorted(ROOT.glob('oracle-engine.log*'), reverse=True):
        with path.open(errors='ignore') as log:
            for line in log:
                if 'Ordem executada' not in line and 'Candidato Forex' not in line and '|forex] Sinal:' not in line:
                    continue
                try:
                    t = int(datetime.fromisoformat(line[:19]).timestamp())
                except ValueError:
                    continue
                if t < cut - DAY:
                    continue
                m = re.search(r'\[(\w+)(?:\|forex)?\].*?Candidato Forex ([a-f0-9]{12})', line)
                if m and m[1] in FX:
                    latest[m[1]] = 'CNN-GRU '+m[2]
                s = re.search(r'\[(\w+)\|forex\] Sinal: (\w+)', line)
                if s:
                    signals[s[1]] = (t, s[2], latest[s[1]] if m else None)
                order = re.search(r'(?:\[(\w+)\] )?Ordem executada .*?Ticket: (\d+) \| (BUY|SELL)', line)
                if order:
                    symbol, pid, side = order[1], int(order[2]), order[3]
                    tickets.setdefault(pid, t)
                    if symbol in signals:
                        start, direction, model = signals[symbol]
                        if model and side==direction and 0 <= t-start <= 60:
                            labels[pid] = (symbol, model)
    policies = {}
    for version, event, raw in query('gold-xgb.sqlite3',
            "SELECT version,event,detail FROM audit WHERE event IN ('ready','entry','fill') ORDER BY id"):
        d = json.loads(raw)
        policy = d.get('policy', 'single')
        name = {'second-opinion-v1':'Misto', 'candidate-only-v2':'Candidato exclusivo',
                'single':'Individual'}.get(policy, policy)+' '+version
        if event=='ready':
            latest['XAUUSD'] = name
        elif event=='entry':
            policies[version,d['bar']] = name
        elif (version,d['bar']) in policies:
            labels[int(d['ticket'])] = ('XAUUSD', policies[version,d['bar']])
            tickets.setdefault(int(d['ticket']), d['bar'])
    for t, version, pid in query('btc-f-demo.sqlite3','SELECT at,version,ticket FROM signals ORDER BY at'):
        latest['BTCUSD'] = ('Gen 5.29 ' if version.startswith('c0d11baf4ce8') else 'Gen F ')+version[:12]
        if pid and t >= cut:
            labels[int(pid)] = ('BTCUSD', latest['BTCUSD'])
            tickets[int(pid)] = t
    if Path('/pilot/engine/btc-demo/gen529/study.py').is_file():
        latest['BTCUSD'] = 'Gen 5.29 c0d11baf4ce8'
    return tickets, labels, latest, spreads


def closed(deals, pid, spread):
    by_id = {d['ticket']:d for d in deals if d['type'] in (0,1)}
    rows = sorted(by_id.values(), key=lambda d:(d['time'],d['ticket']))
    entries = [d for d in rows if d['entry']==0]
    if not entries or not all(d['magic']==MAGIC for d in entries):
        return None
    first, last = rows[0], rows[-1]
    symbol = first['symbol']
    if (first['entry']!=0 or last['entry'] not in (1,3)
        or any(d['position_id']!=pid or d['symbol']!=symbol or d['entry'] not in (0,1,3)
               or (d['entry']==0)!=(first['type']==d['type']) for d in rows)
        or abs(sum(d['volume']*(1 if d['entry']==0 else -1) for d in rows)) > 1e-7):
        return None
    charges = [float(d[k]) for d in rows for k in ('commission','swap','fee')]
    net = sum(d['profit'] for d in rows) + sum(charges)
    unit = {'EURUSD':100000,'GBPUSD':100000,'XAUUSD':100,'BTCUSD':1}.get(symbol)
    if symbol=='USDJPY':
        unit = 100000 / first['price']
    extra = None
    if spread is not None and unit:
        extra = round(spread*unit*sum(d['volume'] for d in entries) - sum(min(v,0) for v in charges), 4)
    return dict(symbol=symbol, start=first['time'], end=last['time'], seq=last['ticket'],
                net=round(net,2), extra=extra, fees=round(sum(charges),2))


def reconcile(old, now):
    account = read('account_info')
    scope = hashlib.sha256(str(account['login']).encode()).hexdigest()
    if (account['trade_mode']!=0 or account['server']!='Deriv-Demo' or account['currency']!='USD'
            or old.get('scope',scope)!=scope):
        raise ValueError('unexpected demo')
    cut = now-30*DAY
    tickets, labels, latest, spreads = inventory(cut)
    recent = read('history_deals_get', now-DAY, now)
    live = {p.get('identifier') or p['ticket'] for p in read('positions_get')}
    grouped = defaultdict(list)
    for d in recent:
        if d['type'] in (0,1) and d['position_id']:
            grouped[d['position_id']].append(d)
            tickets[d['position_id']] = d['time']
    cache = {int(k):r for k,r in old.get('cache',{}).items() if r['end']>=cut}
    missing = {pid for pid,t in tickets.items() if t>=cut and pid not in live and pid not in cache}
    deadline = time.monotonic()+8
    pending = len(missing)
    for pid in sorted(missing, key=tickets.get, reverse=True)[:60]:
        if time.monotonic() >= deadline:
            break
        rows = grouped[pid]
        if not rows or not any(d['entry']==0 for d in rows) or not closed(rows,pid,spreads.get(pid)):
            rows = read('history_deals_get',pid)
        if rows and any(d['entry']==0 for d in rows) and not any(d['entry']==0 and d['magic']==MAGIC for d in rows):
            pending -= 1
            continue
        r = closed(rows,pid,spreads.get(pid))
        if r:
            cache[pid] = r
            pending -= 1
    for pid, r in cache.items():
        if pid in labels and labels[pid][0]==r['symbol']:
            r['model'] = labels[pid][1]
    return scope, cache, latest, pending


def deflated(series):
    """Exploratory DSR across observed strategies on the same complete days."""
    stats = {}
    for key, xs in series.items():
        if len(xs)<14 or not stdev(xs):
            continue
        avg, sd = mean(xs), stdev(xs)
        z = [(x-avg)/sd for x in xs]
        sr = avg/sd
        var = 1-mean(x**3 for x in z)*sr+(mean(x**4 for x in z)-1)*sr**2/4
        if var>0:
            stats[key] = sr, math.sqrt(var/(len(xs)-1))
    n = len(stats)
    if n<2:
        return {}
    normal = NormalDist()
    threshold = stdev(s for s,_ in stats.values()) * (
        .422784*normal.inv_cdf(1-1/n)+.577216*normal.inv_cdf(1-1/(n*math.e)))
    return {k:normal.cdf((sr-threshold)/se) for k,(sr,se) in stats.items()}


def assess(key, rows, since, dsr, pending):
    symbol, model = key
    xs = [r['net'] for r in rows]
    n = len(xs)
    equity = peak = dd = streak = worst = 0
    for x in xs:
        equity += x
        peak = max(peak,equity)
        dd = max(dd,peak-equity)
        streak = streak+1 if x<0 else 0 if x>0 else streak
        worst = max(worst,streak)
    net = round(equity,2)
    gains, loss = sum(max(x,0) for x in xs), -sum(min(x,0) for x in xs)
    future = [r['net'] for r in rows if r['start']>=since]
    stress = (round(net-sum(r['extra'] for r in rows),2)
              if n and all(r['extra'] is not None for r in rows) else None)
    without = round(net-max(0,max(xs)),2) if n else None
    recent = round(sum(xs[-5:]),2) if n>=5 else None
    prior = round(sum(xs[-10:-5]),2) if n>=10 else None
    weakening = prior is not None and prior>=0 and recent<0
    reasons = []
    if not n:
        reasons.append('Sem fechamentos')
    elif n<20:
        reasons.append('Amostra pequena')
    if net<0:
        reasons.append('Prejuízo')
    if weakening:
        reasons.append('Últimas 5 negativas no conjunto')
    if net>0 and without<=0:
        reasons.append('Depende do maior ganho')
    if net>0 and stress is not None and stress<=0:
        reasons.append('Sensível aos custos')
    if not model:
        reasons.append('Versão incerta')
    status = 'watch'
    if model and n>=20 and not pending:
        if net<=0 or without<=0 or (stress is not None and stress<=0):
            status = 'fail'
        elif len(future)<10:
            reasons.append('Aguardando 10 novas')
        elif round(sum(future),2)<=0:
            status = 'fail'
            reasons.append('Validação futura sem lucro')
        elif stress is None:
            reasons.append('Spread incompleto')
        elif dsr is None or dsr<.95:
            reasons.append('DSR inconclusivo ou abaixo de 95%')
        elif not weakening:
            status = 'pass'
    return dict(symbol=symbol, model=model or 'Versão não identificada', n=n, net=net,
                wins=sum(x>0 for x in xs), losses=sum(x<0 for x in xs),
                pf=round(gains/loss,2) if loss else None, dd=round(dd,2), worst=worst, streak=streak,
                fees=round(sum(r['fees'] for r in rows),2), stress=stress, without=without,
                prior=prior, recent=recent, new_n=len(future), new_net=round(sum(future),2),
                dsr=dsr, status=status, reasons=reasons)


def window(cache, latest, now, since, days, pending):
    cut = now-days*DAY
    groups = defaultdict(list)
    for key in latest.items():
        groups[key] = []
    rows = sorted((r for r in cache.values() if cut<=r['end']<=now),key=lambda r:(r['end'],r['seq']))
    for r in rows:
        groups[r['symbol'],r.get('model','')].append(r)
    series = {}
    # Complete 24h intervals since monitoring began. Skip unknown versions.
    length = max(0,(now-max(since,cut))//DAY)
    for k, rs in groups.items():
        if not k[1] or length<14 or len(rs)<20:
            continue
        daily = [0.0]*length
        for r in rs:
            i = (now-r['end'])//DAY
            if i<length and r['start']>=since:
                daily[i] += r['net']
        series[k] = daily
    scores = deflated(series)
    results = [assess(k,rs,since,scores.get(k),pending) for k,rs in groups.items()]
    return dict(rows=sorted(results,key=lambda r:(not r['n'],r['net'],r['symbol'])),
                first=rows[0]['end'] if rows else None, trials=len(scores), days=length,
                total=round(sum(r['net'] for r in rows),2), count=len(rows))


def run(old, now):
    scope, cache, latest, pending = reconcile(old, now)
    since = old.get('since',now)
    if now-old.get('at',now)>DAY:
        since = now
    return dict(at=now, since=since, scope=scope, cache=cache, pending=pending,
                windows={str(d):window(cache,latest,now,since,d,pending) for d in (1,7,30)})


if __name__=='__main__':
    print(json.dumps(run(json.load(sys.stdin),int(time.time())),allow_nan=False))
