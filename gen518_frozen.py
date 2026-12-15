"""Gen 5.18 secondary benchmark. Evaluate frozen Gen 5.1 only AFTER calibration."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import xgboost as xgb
import gen5 as sim
from gen52 import BASELINE
from gen55 import load
from gen512 import factors
from gen513 import prepare, threshold
from gen514 import write_csv
from gen518 import COSTS, PERIODS, REF, market, run_period, influential


def run(archive,old15,model_file,out):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    ref=json.loads(REF.read_bytes())
    for file in (archive,old15,model_file):
        assert sha256(file.read_bytes()).hexdigest()==ref['inputs'][file.name]
    params=json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB']
    model=xgb.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    data=load(archive)
    h=sim.read_frame(data['H1'],3600)
    signed,scale=factors(h)
    report=dict(history={},ledger_sha={})
    summary,combined=[],{}
    out.mkdir(parents=True,exist_ok=False)
    for y,pack in [('2025',load(old15)),('2026',data['M15'])]:
        start,end=PERIODS[y]
        rows=threshold(prepare(h[h.index.as_unit('s').asi8<end],model,params,start,end),.75)
        quotes=sim.read_frame(pack,900)
        tapes={c:market(quotes,data['specs'],c) for c in COSTS}
        m,books=run_period(rows,tapes,signed,scale,start,end)
        for key,s in m.items():
            a,c=key.split('/')
            if a!='SELL' and c!='extreme':
                prior=ref[y]['metrics'][key]
                assert all(prior[k]==s[k] for k in ('n','buy','buy_net','sell_net','net','cost','dd','dd_pct','months'))
            summary.append(dict(year=y,arm=a,scenario=c,**{k:v for k,v in s.items() if not isinstance(v,list)}))
            combined.setdefault(key,[]).extend(books[key])
        report['history'][y]=m
        report['ledger_sha'][y]=sim.save(out/(y+'-trades.json'),books)
        print(y,'frozen control matches',flush=True)
    report['combined']={key:influential(book)[1] for key,book in combined.items()}
    sim.save(out/'study.json',report)
    write_csv(out/'annual.csv',summary)


if __name__=='__main__':
    run(*(Path(p) for p in sys.argv[1:]))
