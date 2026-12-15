"""Publish a limited BTCUSD read model. Never open the control socket or write study data."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time

ROOT = Path('/opt/oracle-btc-shadow')
DEST = Path('/opt/oracle-quantlab-panel/feed')
ARMS = ('F', 'SELL', 'E')
# The bridge is loopback-only in the existing MT5 namespace. No dynamic methods or arguments.
TICK = """import json,urllib.request
body=b'{"method":"symbol_info_tick","args":["BTCUSD"]}'
with urllib.request.urlopen('http://127.0.0.1:18743/mt5',body,timeout=3) as r:
    tick=json.load(r)['result']
    print(json.dumps({k:tick[k] for k in ('time','bid','ask')}))
"""


def numbers(record, keys):
    out = {}
    for key in keys.split():
        val = record[key]
        if type(val) not in (int,float) or not math.isfinite(val) or abs(val)>1e11:
            raise ValueError('Invalid numeric field')
        out[key] = val
    return out


def label(value):
    if not isinstance(value,str) or len(value)>80:
        raise ValueError('Unexpected label')
    return value


def trade(row):
    item = numbers(row,'at side entry initial stop target qty net risk')
    if item['side'] not in (1,-1) or item['qty']<=0 or len(row['legs'])>1:
        raise ValueError('Invalid position')
    item['updates'] = [numbers(dict(at=t,stop=p),'at stop') for t,p in row['updates']]
    if row['legs']:
        leg = row['legs'][0]
        item.update(numbers(leg,'price spread commission swap slippage'),
                    reason=label(leg['reason']), **numbers(row,'close_at'))
    else:
        item.update(numbers(row,'carry'),pending=bool(row['pending']))
    return item


def decision(row):
    item = numbers(row,'at_s side scale atr')
    item.update(reason=label(row['reason']), decision={a:label(row['decision'][a]) for a in ARMS})
    item['er'] = numbers(row,'er')['er'] if row['er'] is not None else None
    item['ev'] = numbers(row['ev'],'F E') if row['side']==1 else {}
    if 'seen' in row:
        item.update(numbers(row,'seen bid ask model_spread'))
    return item


def project(state):
    if len(state['history'])>720 or state['until']-state['start']!=30*86400:
        raise ValueError('Unexpected study')
    info = numbers(state,'start until seen stamp missed')
    info.update(history=[decision(r) for r in state['history']], done=bool(state['done']), arms={})
    for arm in ARMS:
        summary = numbers(state['summaries'][arm],
                          'opened closed wins realized floating buy sell cost dd dd_pct')
        trades = [trade(r) for r in state['books'][arm]]
        if (len(trades)!=summary['opened']+summary['closed'] or
                sum('close_at' in t for t in trades)!=summary['closed']):
            raise ValueError('Inconsistent book')
        info['arms'][arm] = dict(**summary, trades=trades)
    return info


def quote():
    try:
        result = subprocess.run(['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-'],
                                input=TICK.encode(),capture_output=True,timeout=6,check=True)
        tick = numbers(json.loads(result.stdout),'time bid ask')
        if 0<tick['bid']<=tick['ask'] and tick['time']<=time.time()+2:
            return tick
    except (subprocess.SubprocessError, OSError, ValueError, TypeError, KeyError):
        pass
    return None


def publish(name, data):
    tmp = DEST/(name+'.tmp')
    tmp.write_text(json.dumps(data,allow_nan=False,separators=(',',':')),encoding='utf8')
    tmp.chmod(0o644)
    tmp.replace(DEST/(name+'.json'))


def main():
    health = json.loads((ROOT/'health.json').read_bytes())
    phase = health['phase']
    if phase not in ('ok','waiting','error','done'):
        raise ValueError('Unknown collection status')
    path = ROOT/'state/study.json'
    rev = None
    if path.exists():
        raw = path.read_bytes()
        rev = hashlib.sha256(raw).hexdigest()[:24]
        dest = DEST/'study.json'
        if not dest.exists() or json.loads(dest.read_bytes())['revision']!=rev:
            publish('study',dict(revision=rev,study=project(json.loads(raw))))
    tick = None if phase=='done' else quote()
    publish('pulse',dict(revision=rev, phase=phase, collector=numbers(health,'now')['now'],
                         tick=tick, published=int(time.time())))


if __name__=='__main__':
    main()
