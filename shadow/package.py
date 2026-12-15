"""Build a restricted tarball from allowlisted sources and two verified research models."""
from pathlib import Path
from hashlib import sha256
import io
import json
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'deployed/pilot/engine/quantlab'


def package(output, results):
    fold = json.loads((results/'gen518-fit/audit.json').read_bytes())['folds'][-1]
    original = json.loads((ROOT/'docs/backtests/quantlab-gen51-deriv.json').read_bytes())['models']['24-BUY-XGB']
    expected = {'F':'a88a5cfd6b699614173085c50907b395d06112ce9f060a470e5eba1914cf93ae',
                'E':'8b626b316546982729ed8be87397f9e4a597ca69a8d916e0a8d3c5422dc11a50'}
    files = {}
    for name in 'btc_shadow gen5 gen51 gen52 gen53 gen55 gen56 gen56_audit gen57 gen58 gen59 gen510 gen510_check gen512 gen513 gen514 gen515 gen516'.split():
        files['lab/'+name+'.py'] = (ROOT/(name+'.py')).read_bytes()
    for name in '__init__ public_data funding review regimes robustness independent meta expected'.split():
        path = LAB/(name+'.py')
        files['lab/'+path.relative_to(ROOT).as_posix()] = path.read_bytes()
    files['btc_shadow_feed.py'] = (ROOT/'btc_shadow_feed.py').read_bytes()
    for file in ('worker.py','oracle-btc-shadow.service','oracle-btc-shadow.timer'):
        files[file] = (ROOT/'shadow'/file).read_bytes().replace(b'\r\n',b'\n')
    params = {}
    for key,config,path in [('F',fold,'gen518-fit/2026-10-01.json'),('E',original,'gen51-btc/24-BUY-XGB.json')]:
        raw = (results/path).read_bytes()
        if sha256(raw).hexdigest()!=config['sha256'] or config['sha256']!=expected[key]:
            raise ValueError('Unverified model')
        params[key]={k:config[k] for k in ('sha256','slope','offset')}
        files['lab/'+key+'.json']=raw
    files['lab/manifest.json']=json.dumps(params,sort_keys=True).encode()
    with tarfile.open(output,'w:gz') as tar:
        for name, data in files.items():
            entry=tarfile.TarInfo(name)
            entry.size=len(data)
            entry.mode=0o644
            tar.addfile(entry,io.BytesIO(data))
    print(output,sha256(output.read_bytes()).hexdigest())


if __name__=='__main__':
    package(Path(sys.argv[1]),Path(sys.argv[2]))
