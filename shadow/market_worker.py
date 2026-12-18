"""Isolated observation of XAUUSD and Forex. One symbol per invocation."""
import json
import re
import sqlite3
import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PILOT=Path('/opt/oracle-mt5-wine')
STATE=PILOT/'state'
SYMBOLS=('XAUUSD','EURUSD','GBPUSD','USDJPY')
IMAGE='sha256:b3b28b40e204e71ec9219c30c74cf497afcae3c01bd0eaabf35ae34f2d52415e'
FX='1150c507256b876475834b0c73a0eea7666996e9f509c11124634be6ce32d88a'
GOLD={'entry':'42d7322ea496c2b46a05a98c97a6d6a7ace5a97f72c6907a1d47246c65134a1d',
      'exit':'36a55a39749bd98322f642689490ca400026be8b2c55df62b6e5051e375f34e9'}
TRIAL_ID='d2b24e3d265c5036bad50717ac5ac86322d52a94726acf9c46a1743ae41e1773'
TRIAL={'entry':'5d039be7e869b89f2c92d6afe445dd09045193b25706d01f899d9d96abf1f6eb',
       'exit':'faa61b7e29a86cfa8f4b544d1c3b4d85dc4782870d41d6c2dd02d0b0b566b6ff'}
AUDIT_VERSIONS=tuple('-'.join(h[:8] for h in pair.values()) for pair in (GOLD,TRIAL))
READ="""import json,urllib.request,time,sys
symbol,period,pages=json.load(sys.stdin)
assert symbol in ('XAUUSD','EURUSD','GBPUSD','USDJPY') and period in (1,5) and 1<=pages<=10
out={}
for page in range(pages):
    body=json.dumps(dict(method='copy_rates_from_pos',args=[symbol,period,1+page*790,800])).encode()
    with urllib.request.urlopen('http://127.0.0.1:18743/mt5',body,timeout=9) as response:
        pack=json.load(response)['result']
    if len(pack['rows'])!=800:
        raise ValueError('Short market history')
    for row in pack['rows']:
        if row[0] in out and out[row[0]]!=row:
            raise ValueError('Revised candle')
        out[row[0]]=row
    time.sleep(.15)
print(json.dumps(dict(columns=pack['columns'],rows=sorted(out.values())),allow_nan=False))
"""


def read(path):
    return json.loads(path.read_bytes())


def save(path,data,public=False):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False))
    tmp.chmod(0o644 if public else 0o600)
    tmp.replace(path)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(symbol):
    if symbol=='XAUUSD':
        deployed=PILOT/'pilot/engine/xgb-demo'
        marker=deployed/'demo-trial'
        if marker.exists():
            if marker.read_text(encoding='ascii').strip()!=TRIAL_ID or any(
                    digest(deployed/TRIAL_ID/(task+'.json'))!=key for task,key in TRIAL.items()):
                raise ValueError('Unexpected demo trial')
        for task,key in GOLD.items():
            file=task+'.json'
            if digest(ROOT/file)!=key or digest(deployed/file)!=key:
                raise ValueError('Gold reference changed')
    else:
        job=read(STATE/'forex-model.json')['job']
        if not re.fullmatch('[a-f0-9]{12}',job) or digest(STATE/'training'/('candidate-'+job+'.keras'))!=FX:
            raise ValueError('Forex reference changed')
        if digest(PILOT/'pilot/engine/modules/data_collector.py')!=digest(ROOT/'data_collector.py'):
            raise ValueError('Indicators changed')


def history_pages(gold, last, now):
    """Recover closed bars since the last good publication, including warm-up."""
    if not last:
        return 5 if gold else 9
    seconds = 60 if gold else 300
    warmup = 60 if gold else 500
    # Requests overlap by 10 bars. Budget one extra bar for clock alignment.
    required = (max(0, now - last) + seconds - 1) // seconds + warmup + 1
    return min(10, max(1 if gold else 2, (required + 789) // 790))


def payload(symbol,state,now):
    gold=symbol=='XAUUSD'
    period=1 if gold else 5
    pages=history_pages(gold,state.get('at'),now)
    request=json.dumps([symbol,period,pages]).encode()
    cmd=['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-c',READ]
    pack=json.loads(subprocess.run(cmd,input=request,stdout=subprocess.PIPE,check=True,timeout=110).stdout)
    if pack['columns'][:5]!=['time','open','high','low','close']:
        raise ValueError('Unknown schema')
    pack['rows']=[r for r in pack['rows'] if r[0]+period*60<=now]
    if not pack['rows']:
        raise ValueError('No candles')
    audit=[]
    if gold:
        with sqlite3.connect((STATE/'gold-xgb.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=.2) as db:
            db.execute('PRAGMA query_only=ON')
            # Keep the original control fixed, including across a manual demo switch.
            rows=db.execute("SELECT ts,event,detail FROM audit WHERE version IN (?,?) AND ts BETWEEN ? AND ? AND event IN ('entry','review','fill') ORDER BY id",
                            (*AUDIT_VERSIONS,pack['rows'][0][0]-3600,now))
            audit=[(ts,k,json.loads(detail)) for ts,k,detail in rows]
    return dict(symbol=symbol,state=state,now=now,audit=audit,pack=pack)


def compute(data):
    inputs=['market_models.py','market_nn.py','encoder.npz','gold.json','entry.json',
            'exit.json','ai_demo.py','data_collector.py']
    command=['docker','run','--rm','--pull=never','--network=none','--read-only',
             '--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges',
             '--memory=238m','--memory-swap=238m','--cpus=0.35','--pids-limit=24',
             '--name=oracle-market-fit','--workdir=/work','-e','OPENBLAS_NUM_THREADS=1',
             '-e','OMP_NUM_THREADS=1']
    for name in inputs:
        command.extend(['-v',str(ROOT/name)+':/work/'+name+':ro'])
    command+=['-i','--entrypoint=python3',IMAGE,'-B','/work/market_models.py']
    return json.loads(subprocess.run(command,input=json.dumps(data,allow_nan=False).encode(),
                        stdout=subprocess.PIPE,timeout=300,check=True).stdout)


def publish(symbol,state,now):
    history=[]
    for model in state['models']:
        if 'first' not in model:
            model['first']=(now//300+1)*300
            parts={k:model[k] for k in ('symbol','created','weights','first')}
            model['id']=sha256(json.dumps(parts,sort_keys=True,allow_nan=False).encode()).hexdigest()
            save(ROOT/'private'/(model['id']+'.json'),model)
        history.append({k:v for k,v in model.items() if k!='weights'})
    state['at']=now
    state['models']=state['models'][-8:]
    save(ROOT/'private'/(symbol+'.json'),state)
    result=dict(symbol=symbol,status='ok',at=now,items=history[-8:],pilot=state.get('pilot'),
                latest=state['rows'][-1][0] if state['rows'] else None)
    save(ROOT/'feed'/(symbol+'.json'),result,True)
    print(symbol,history[-1]['id'][:12],history[-1]['counts'],len(state['rows']),flush=True)


def run(symbol):
    if symbol not in SYMBOLS:
        raise ValueError('Unsupported asset')
    try:
        verify(symbol)
        if int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])<305*1024:
            raise RuntimeError('Memory reserve')
        private=ROOT/'private'/(symbol+'.json')
        state=read(private) if private.exists() else dict(symbol=symbol,models=[],rows=[])
        data=payload(symbol,state,int(time.time()))
        updated=compute(data)
        verify(symbol)
        publish(symbol,updated,int(time.time()))
    except Exception:
        save(ROOT/'feed'/(symbol+'.json'),dict(symbol=symbol,at=int(time.time()),status='waiting'),True)
        raise


if __name__=='__main__':
    import fcntl
    with (ROOT/'job.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run(sys.argv[1])
