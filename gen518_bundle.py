"""Build the portable 5.18 aggregate from verified local results."""
import csv
import json
from pathlib import Path
import sys


def bundle_results(fit,wf,frozen,out):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    bundle={}
    all_rows=[]
    for label,root in [('wf',wf),('frozen',frozen)]:
        bundle[label]=json.loads((root/'study.json').read_bytes())
        with (root/'annual.csv').open(encoding='utf8') as f:
            rows=list(csv.DictReader(f))
        for row in rows:
            m=bundle[label]['history'][row['year']][row['arm']+'/'+row['scenario']]
            assert all(float(row[k])==m[k] for k in ('net','dd_pct','cost','minus10','replay_net','replay_dd'))
        all_rows.extend(dict(protocol=label,**r) for r in rows)
    with (fit/'scores.csv').open(encoding='utf8') as f:
        bundle['scores']=list(csv.DictReader(f))
    assert len(bundle['scores'])==12 and len(all_rows)==60
    assert [s['sha256'] for s in bundle['scores']]==[s['sha256'] for s in bundle['wf']['fit']['folds']]
    out.mkdir(parents=True,exist_ok=False)
    with (out/'quantlab-gen518-trials.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(all_rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(all_rows)
    (out/'quantlab-gen518-scores.csv').write_bytes((fit/'scores.csv').read_bytes())
    (out/'quantlab-gen518-quarter.csv').write_bytes((wf/'quarter.csv').read_bytes())
    data=json.dumps(bundle,sort_keys=True,allow_nan=False,separators=(',',':'))
    (out/'quantlab-gen518-btc.json').write_bytes((data+'\n').encode())


if __name__=='__main__':
    bundle_results(*(Path(p) for p in sys.argv[1:]))
