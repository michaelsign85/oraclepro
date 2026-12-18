"""Owner dashboard. Read-only MT5 candles, no trading interface."""
import datetime as dt
import json
import math
import re
import time
from pathlib import Path
from audit_demo_veto import candles, replay

STATE=Path('/opt/oracle-mt5-wine/state')
DEST=Path('/opt/oracle-model-audit/feed/vetos.json')
LOCAL=dt.timezone(dt.timedelta(hours=-4))
PIPS={'EURUSD':.0001,'GBPUSD':.0001,'USDJPY':.01,'XAUUSD':.1,'BTCUSD':.01}
LOTS={'EURUSD':100000,'GBPUSD':100000,'USDJPY':100000,'XAUUSD':100,'BTCUSD':1}
LEVEL=re.compile(r'\[(EURUSD|USDJPY|GBPUSD)\] Níveis de risco .*?SL=([0-9.]+).*?TP=([0-9.]+).*?Size=([0-9.]+)')


def previous():
    levels={}
    with (STATE/'oracle-engine.log').open(errors='replace') as log:
        for line in log:
            m=LEVEL.search(line)
            if m:
                sym,sl,tp,lot=m.groups()
                at=int(dt.datetime.fromisoformat(line[:19]).replace(tzinfo=LOCAL).timestamp())
                levels[sym,at//300]=(at,float(sl),float(tp),float(lot))
    return levels


def proposals(events,checks,history):
    for e in events:
        t,s,side=e['at'],e['symbol'],e['proposed']
        if s not in PIPS or side not in ('SELL','BUY'):
            continue
        if e['allowed'] and not e.get('outcome','').startswith('Recusada · Risk Wall'):
            continue
        why=e['reason'] if not e['allowed'] else e['outcome']
        if why=='Veto Bull vs Bear':
            match=[c for c in checks if c['symbol']==s and c['proposed']==side and abs(c['at']-t)<=5]
            if len(match)==1:
                why=match[0]['reason']
        sl,tp,lot=e.get('sl'),e.get('tp'),e.get('lot')
        if not tp:
            old=history.get((s,t//300))
            if old and 0<=t-old[0]<=30:
                _,sl,tp,lot=old
        yield dict(at=t,symbol=s,side=side,reason=why,model=e.get('model','—'),
                   sl=sl,tp=tp,lot=lot,values={})


def calculate(r,bars,now):
    s,side,t=r['symbol'],1 if r['side']=='BUY' else -1,(r['at']//60+1)*60
    for minutes in (15,30,60):
        key=str(minutes)
        if key in r['values'] or now < t+60*(minutes+1):
            continue
        if not all(isinstance(x,(float,int)) and math.isfinite(x) and x>0
                   for x in (r['sl'],r['tp'],r['lot'])):
            r['values'][key]=None
            continue
        if bars is None:
            continue
        unit=PIPS[s]
        result=replay(bars,t,side,r['sl'],r['tp'],unit,minutes)
        if result is None:
            if now-t>3*3600 or t-60 in bars and t+60*minutes in bars:
                r['values'][key]=None
            continue
        conversion=bars[t][0] if s=='USDJPY' else 1.
        r['values'][key]=round(result*unit*LOTS[s]*r['lot']/conversion,2)


def main():
    now=int(time.time())
    def read(k):return json.loads((STATE/'dashboard-feed'/(k+'.json')).read_bytes())
    status=read('status')
    if status['status']['server']!='Deriv-Demo' or not 0<=now-status['at']<300:
        raise RuntimeError('Demo indisponível')
    old=json.loads(DEST.read_bytes())['rows'] if DEST.exists() else []
    def uid(r):return r['at'],r['symbol'],r['side']
    data={uid(r):r for r in old if r['at']>=now-30*86400}
    events=read('head-trader')['events']
    legacy=previous() if not old else {}
    for row in proposals(events,read('bull-bear')['checks'],legacy):
        if now-30*86400<=row['at']<=now:
            data.setdefault(uid(row),row)
    rows=sorted(data.values(),key=lambda r:r['at'],reverse=True)
    messages=[]
    for s in PIPS:
        pending=[r for r in rows if r['symbol']==s and len(r['values'])<3 and now-r['at']>=960]
        if not pending:
            continue
        try:
            bars=candles(s)
            for row in pending:
                calculate(row,bars,now)
        except Exception:
            messages.append(s)
    tmp=DEST.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(at=now,rows=rows,errors=messages),allow_nan=False))
    tmp.chmod(0o644)
    tmp.replace(DEST)
    print('Veto audit',len(rows),'unavailable',messages)


if __name__=='__main__':
    main()
