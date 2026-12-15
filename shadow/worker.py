"""Host timer entry point. Only the restricted collector sees the bridge."""
from pathlib import Path
import fcntl
import json
import subprocess
import time

ROOT = Path(__file__).resolve().parent
STATE = ROOT/'state'
PILOT = 'oracle-mt5-wine-pilot'


def heartbeat(phase, tick=None):
    tmp = ROOT/'health.tmp'
    tmp.write_text(json.dumps(dict(phase=phase, now=int(time.time()), tick=tick)))
    tmp.replace(ROOT/'health.json')


def run():
    if (STATE/'study.json').exists():
        prior = json.loads((STATE/'study.json').read_bytes())
        if prior['done'] or prior['stamp'] >= int(time.time())//900*900:
            return
    elif (STATE/'started').exists():
        raise RuntimeError('Missing study, restore from backup')
    image = (ROOT/'image').read_text().strip()
    snap = subprocess.run(['docker','exec','-i',PILOT,'python3','-B','-'],
                          input=(ROOT/'btc_shadow_feed.py').read_bytes(),
                          check=True, capture_output=True, timeout=35).stdout
    data = json.loads(snap)
    if abs(data['now']-time.time())>20:
        raise ValueError('Time mismatch')
    tick = data['tick']['time']
    if tick < data['now']//900*900 or data['now']-tick > 300:
        heartbeat('waiting', tick)
        print('Waiting for a fresh BTCUSD quote', tick)
        return
    command = ['docker','run','--rm','--pull=never','--network=none','--read-only',
               '--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges',
               '--memory=224m','--memory-swap=224m','--cpus=0.40','--pids-limit=24',
               '--name=oracle-btc-shadow-calc','--workdir=/lab',
               '-e','OPENBLAS_NUM_THREADS=1','-e','OMP_NUM_THREADS=1',
               '-v',str(ROOT/'lab')+':/lab:ro','-v',str(STATE)+':/study:rw',
               '-i','--entrypoint=python3',image,'-B','/lab/btc_shadow.py','/study']
    subprocess.run(command, input=snap, check=True, timeout=75)
    (STATE/'started').touch(exist_ok=True)
    heartbeat('done' if json.loads((STATE/'study.json').read_bytes())['done'] else 'ok',tick)


if __name__ == '__main__':
    with (ROOT/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            run()
        except Exception:
            heartbeat('error')
            raise
