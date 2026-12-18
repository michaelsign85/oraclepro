"""Read only closed M5 candles through the existing demo bridge."""
import json
import math
import subprocess
import time

SYMBOLS = ('EURUSD','GBPUSD','USDJPY','XAUUSD','BTCUSD')
# Expected point, contract units per lot, assumed slippage points per fill.
SPECS = {'EURUSD':(.00001,100000,3), 'GBPUSD':(.00001,100000,3),
         'USDJPY':(.001,100000,3), 'XAUUSD':(.01,100,2), 'BTCUSD':(.001,1,1000)}
SIZE = 18000
READ = """
import json,sys,time,urllib.request
s,cut,after,limit=json.load(sys.stdin)
if s not in ('EURUSD','GBPUSD','USDJPY','XAUUSD','BTCUSD'):
    raise ValueError('asset')
def get(method,*args):
    b=json.dumps(dict(method=method,args=args)).encode()
    with urllib.request.urlopen('http://127.0.0.1:18743/mt5',b,timeout=8) as f:
        return json.load(f)['result']
a=get('account_info')
if a['server']!='Deriv-Demo' or a['trade_mode']!=0 or a['currency']!='USD':
    raise ValueError('demo')
info=get('symbol_info',s)
print(json.dumps([info[k] for k in ('point','trade_contract_size','volume_min','volume_step')]))
for page in range(28):
    p=get('copy_rates_from_pos',s,5,1+page*790,800)
    if p['columns'][:7]!=['time','open','high','low','close','tick_volume','spread']:
        raise ValueError('schema')
    rows=[r[:5]+[r[6]] for r in p['rows'] if r[0]+300<=cut]
    print(json.dumps(rows,allow_nan=False))
    limit-=max(0,len(rows)-10)
    if rows and (rows[0][0]<=after or limit<=0):
        break
    time.sleep(.23)
"""


def merge(pages, existing, cut):
    bars = {r[0]:r for r in existing}
    matched = not existing
    for page in pages:
        for row in page:
            t,o,h,l,c,spread = row
            if (t%300 or t+300>cut or not all(math.isfinite(x) for x in row)
                    or not 0<l<=min(o,c)<=max(o,c)<=h or spread<0):
                raise ValueError('invalid candle')
            if t in bars and bars[t]!=row:
                raise ValueError('candle revision')
            if existing and t==existing[-1][0]:
                matched = True
            bars[t] = row
    if not matched or len(bars)<SIZE or cut-max(bars)>3*86400:
        raise ValueError('incomplete feed')
    return sorted(bars.values())[-SIZE:]


def fetch(symbol, cut, existing):
    if symbol not in SYMBOLS or cut>time.time():
        raise ValueError('scope')
    req = [symbol,cut,existing[-1][0] if existing else 0,SIZE]
    cmd = ['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-c',READ]
    out = subprocess.run(cmd,input=json.dumps(req).encode(),capture_output=True,check=True,timeout=85)
    lines = out.stdout.splitlines()
    point,unit,minimum,step = json.loads(lines[0])
    if (point,unit)!=SPECS[symbol][:2] or minimum!=.01 or step!=.01:
        raise ValueError('contract changed')
    return merge(map(json.loads,lines[1:]),existing,cut)
