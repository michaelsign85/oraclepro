"""Independent risk feed. The web container can only read the published snapshot."""
from pathlib import Path
import subprocess
import json
import time

ROOT=Path(__file__).resolve().parent
FEED=ROOT/'feed'


def main():
    try:
        raw=subprocess.run(['docker','exec','-i','oracle-mt5-wine-pilot','python3','-B','-'],
                           input=(ROOT/'capital_read.py').read_bytes(),timeout=21,
                           capture_output=True,check=True).stdout
        data=json.loads(raw)
        if not 0<=time.time()-data['at']<25:
            raise ValueError('Expired')
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        data={'unavailable':True}
    tmp=FEED/'capital.tmp'
    tmp.write_text(json.dumps(data,allow_nan=False),encoding='utf8')
    tmp.chmod(0o644)
    tmp.replace(FEED/'capital.json')
    if data.get('unavailable'):
        raise RuntimeError('Capital snapshot unavailable')


if __name__=='__main__':
    main()
