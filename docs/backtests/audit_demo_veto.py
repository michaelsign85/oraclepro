"""Read-only review of matched Head Trader refusals using the existing MT5 bridge.
Run on the VPS with python3 -B. Writes CSV to stdout only. No order path.
"""
import csv, datetime as dt, json, re, subprocess, sys
from pathlib import Path

ROOT = Path('/opt/oracle-mt5-wine/state')
READ = """
import json, urllib.request, sys
symbol = sys.argv[1]
assert symbol in ('GBPUSD','EURUSD','USDJPY','XAUUSD','BTCUSD')
rows={}
for offset in [1,791]:
    request=dict(method='copy_rates_from_pos',args=[symbol,1,offset,800])
    with urllib.request.urlopen('http://127.0.0.1:18743/mt5',json.dumps(request).encode(),timeout=10) as f:
        pack=json.load(f)['result']
    i=pack['columns'].index('spread')
    assert pack['columns'][:5]==['time','open','high','low','close']
    for r in pack['rows']:
        rows[r[0]]=r[1:5]+[r[i]]
print(json.dumps(rows))
"""


def candles(symbol):
    cmd=['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-c',READ,symbol]
    data=json.loads(subprocess.check_output(cmd,timeout=35))
    return {int(k):v for k,v in data.items()}


def replay(bars,start,side,sl,tp,pip,minutes):
    # Skip the decision minute. Approximate ask using previous M1 spread.
    end=start+60*minutes
    if not all(t in bars and bars[t][-1]>0 for t in range(start-60,end+1,60)):
        return None
    def ask(t):
        return bars[t-60][-1]*pip/10
    entry=bars[start][0]+(ask(start) if side==1 else 0)+side*.1*pip
    if min((entry-sl)*side,(tp-entry)*side)<=0:
        return None
    for t in range(start,end+1,60):
        o,h,l=bars[t][:3]
        adjust=ask(t) if side==-1 else 0
        o,h,l=o+adjust,h+adjust,l+adjust
        stop,profit=(l,h) if side==1 else (h,l)
        if side*(o-sl)<=0:
            price=o-side*.1*pip
        elif side*(o-tp)>=0:
            price=tp
        elif t==end:
            price=o-side*.1*pip
        elif side*(stop-sl)<=0:
            price=sl-side*.1*pip
        elif side*(profit-tp)>=0:
            price=tp
        else:
            continue
        return round(side*(price-entry)/pip,2)


def main():
    def feed(name):
        return json.loads((ROOT/'dashboard-feed'/(name+'.json')).read_bytes())
    events=feed('head-trader')['events']
    checks=feed('bull-bear')['checks']
    levels={}
    rx=re.compile(r'\[(EURUSD|USDJPY|GBPUSD)\] Níveis de risco .*?SL=([0-9.]+).*?TP=([0-9.]+)')
    local=dt.timezone(dt.timedelta(hours=-4))
    for line in (ROOT/'oracle-engine.log').read_text(errors='replace').splitlines():
        match=rx.search(line)
        if match:
            symbol,sl,tp=match.groups()
            timestamp=int(dt.datetime.fromisoformat(line[:19]).replace(tzinfo=local).timestamp())
            levels[(symbol,timestamp//300)]=(timestamp,float(sl),float(tp))
    data={}
    out=csv.writer(sys.stdout)
    out.writerow(['manaus','symbol','proposed','reason','score','opposite','spread_atr','pips15','pips30','pips60'])
    for event in reversed(events):
        ts=event['at']
        symbol=event['symbol']
        if event['allowed'] or symbol not in ('EURUSD','USDJPY','GBPUSD'):
            continue
        proposed=event['proposed']
        match=[c for c in checks if c['symbol']==symbol and c['proposed']==proposed and abs(c['at']-ts)<=5]
        if len(match)!=1:
            continue
        c=match[0]
        reason=c['reason'] if not c['allowed'] else event['reason']
        if symbol not in data:
            data[symbol]=candles(symbol)
        args=levels.get((symbol,ts//300))
        result=[None]*3
        if args and 0<=ts-args[0]<=30:
            _,sl,tp=args
            result=[replay(data[symbol],(ts//60+1)*60,1 if proposed=='BUY' else -1,sl,tp,
                           .01 if symbol=='USDJPY' else .0001,m) for m in (15,30,60)]
        out.writerow([dt.datetime.fromtimestamp(ts,local).isoformat(),symbol,proposed,reason,
                      c[proposed.lower()]['score'],c['sell' if proposed=='BUY' else 'buy']['score'],c['ratio'],*result])


if __name__=='__main__':
    main()
