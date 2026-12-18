"""Publish only model-level aggregates for the dedicated demo worker."""
from hashlib import sha256
import json
from pathlib import Path

SOURCE = Path('/opt/oracle-model-audit/feed/killer.json')
DEST = Path('/opt/oracle-mt5-wine/state/head-feed/models.json')


def summary(d):
    if d['scope'] != sha256(b'41356269').hexdigest():
        raise ValueError('unexpected account')
    fields = ('symbol','model','n','net','status','recent','prior')
    rows = [{k:r[k] for k in fields} for r in d['windows']['30']['rows']
            if r['model']!='Versão não identificada']
    return dict(at=d['at'],pending=d['pending'],rows=rows)


def publish(source=SOURCE,dest=DEST):
    data = json.dumps(summary(json.loads(source.read_bytes())),allow_nan=False).encode()
    if dest.exists() and dest.read_bytes()==data:
        return
    tmp = dest.with_suffix('.tmp')
    tmp.write_bytes(data)
    tmp.chmod(0o644)
    tmp.replace(dest)


if __name__=='__main__':
    publish()
