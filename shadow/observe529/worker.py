"""Read BTCUSD only, compute in an isolated research container, publish an owner-only summary."""
import fcntl
import json
import subprocess
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
STATE=ROOT/'state'
FEED=Path('/opt/oracle-quantlab-panel/feed')
OUT=FEED/'comparison529.json'
PILOT='oracle-mt5-wine-pilot'


def publish(report):
    tmp=OUT.with_suffix('.tmp')
    tmp.write_text(json.dumps(report,allow_nan=False,separators=(',',':')))
    tmp.chmod(0o644)
    tmp.replace(OUT)


def run():
    latest=STATE/'public.json'
    now=int(time.time())
    if (ROOT/'started').exists() and not (STATE/'study.json').exists():
        raise RuntimeError('Missing state')
    if latest.exists():
        prev=json.loads(latest.read_bytes())
        if prev['done'] or prev['stamp']>=now//900*900:
            publish(prev)
            return
    snapshot=subprocess.run(['docker','exec','-i',PILOT,'python3','-B','-'],
                             input=(ROOT/'btc_shadow_feed.py').read_bytes(),timeout=32,
                             capture_output=True,check=True).stdout
    if abs(json.loads(snapshot)['now']-time.time())>20:
        raise ValueError('Stale feed')
    image=(ROOT/'image').read_text().strip()
    subprocess.run(['docker','run','--rm','--pull=never','--name=oracle-529-observer',
                    '--network=none','--read-only','--user=65534:65534','--cap-drop=ALL',
                    '--security-opt=no-new-privileges','--memory=224m','--memory-swap=224m',
                    '--cpus=0.40','--pids-limit=24','--workdir=/lab','-e','OPENBLAS_NUM_THREADS=1',
                    '-e','OMP_NUM_THREADS=1','-v',str(ROOT/'lab')+':/lab:ro',
                    '-v',str(STATE)+':/study:rw','-i','--entrypoint=python3',
                    image,'-B','/lab/study.py','/study'],input=snapshot,timeout=75,check=True)
    (ROOT/'started').touch()
    publish(json.loads(latest.read_bytes()))


if __name__=='__main__':
    with (ROOT/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            run()
        except Exception:
            if OUT.exists():
                data=json.loads(OUT.read_bytes())
                data['failed']=int(time.time())
                publish(data)
            raise
