"""Isolated publisher. No changes to the research collector or trading processes."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parent
FEED=ROOT/'feed'
LAB=Path('/opt/oracle-btc-shadow')


def calculate(command,stdin,timeout):
    proc=subprocess.run(command,input=stdin,capture_output=True,timeout=timeout,check=True)
    return json.loads(proc.stdout)


def publish(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
    tmp.chmod(0o644)
    tmp.replace(path)


def demo():
    path=FEED/'demo.json'
    old=path.read_bytes() if path.exists() else b'{}'
    script=(ROOT/'ai_demo.py').read_text(encoding='utf8')
    report=calculate(['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-c',script],old,55)
    publish(path,report)


def killer():
    path=FEED/'killer.json'
    old=path.read_bytes() if path.exists() else b'{}'
    script=(ROOT/'strategy_killer.py').read_text(encoding='utf8')
    report=calculate(['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-c',script],old,20)
    publish(path,report)


def btc():
    path=FEED/'btc.json'
    payload=(LAB/'state/study.json').read_bytes()
    key=hashlib.sha256(payload+(ROOT/'ai_btc.py').read_bytes()).hexdigest()
    if path.exists() and json.loads(path.read_bytes())['key']==key:
        return
    image=(LAB/'image').read_text().strip()
    cmd=['docker','run','--rm','--pull=never','--network=none','--read-only',
         '--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges',
         '--memory=224m','--memory-swap=224m','--cpus=0.4','--pids-limit=24',
         '--name=oracle-model-audit','--workdir=/lab','-e','OPENBLAS_NUM_THREADS=1',
         '-e','OMP_NUM_THREADS=1','-v',str(LAB/'lab')+':/lab:ro',
         '-i','--entrypoint=python3',image,'-B','-c',(ROOT/'ai_btc.py').read_text(encoding='utf8')]
    report=calculate(cmd,payload,90)
    publish(path,dict(key=key,at=int(time.time()),result=report))


if __name__=='__main__':
    failed=[]
    for task in (demo,btc,killer):
        try:
            task()
        except (OSError,subprocess.SubprocessError,ValueError,KeyError):
            failed.append(task.__name__)
    if failed:
        raise RuntimeError('Unavailable assessment: '+','.join(failed))
