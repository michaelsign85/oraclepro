"""Host-side adapter. Only a fixed BTCUSD candle request crosses the bridge."""
from pathlib import Path
import json
import subprocess
import time

ROOT=Path(__file__).resolve().parent
LAB=Path('/opt/oracle-btc-shadow')
IMAGE='sha256:59a0fda42c4f8f070ae74cb2635a0ef4130e498f976fadc57a67fe6426596916'
READ="""import json,urllib.request
parts=[]
for pos in (800,0):
    payload=json.dumps(dict(method='copy_rates_from_pos',args=['BTCUSD',16385,pos,800])).encode()
    with urllib.request.urlopen('http://127.0.0.1:18743/mt5',payload,timeout=7) as r:
        parts.append(json.load(r)['result'])
if parts[0]['columns']!=parts[1]['columns'] or parts[0]['rows'][-1][0]+3600!=parts[1]['rows'][0][0]:
    raise ValueError('Inconsistent H1 pages')
print(json.dumps(dict(columns=parts[0]['columns'],rows=parts[0]['rows']+parts[1]['rows']),allow_nan=False))
"""


def compute(state, task, **options):
    needs_h1=task=='train' or any(r['side']==1 and options['first']<=r['at_s']<options['first']+14*86400 for r in state['history'])
    hourly=json.loads(subprocess.run(['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-'],
        input=READ.encode(),stdout=subprocess.PIPE,timeout=20,check=True).stdout) if needs_h1 else {'rows':[]}
    cmd=['docker','run','--rm','--pull=never','--network=none','--read-only',
         '--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges',
         '--memory=260m','--memory-swap=260m','--cpus=0.35','--pids-limit=24',
         '--name=oracle-btc-adaptive','--workdir=/lab','-e','OPENBLAS_NUM_THREADS=1',
         '-e','OMP_NUM_THREADS=1','-v',str(LAB/'lab')+':/lab:ro',
         '-v',str(ROOT/'bars.gz')+':/research/bars.gz:ro',
         '-i','--entrypoint=python3',IMAGE,'-B','-c',(ROOT/'adaptive_fit.py').read_text(encoding='utf8')]
    payload=json.dumps(dict(state=state,hourly=hourly,task=task,**options),allow_nan=False).encode()
    return json.loads(subprocess.run(cmd,input=payload,stdout=subprocess.PIPE,timeout=240,check=True).stdout)
