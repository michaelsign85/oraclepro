"""Independent, offline audit of closed outcomes, risk state and stop fills."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import gen5
from gen55 import load
from gen58 import utc, EPS, money
from gen512 import factors
from gen514 import write_csv
from gen515_audit import verify_exit
from gen516 import ARMS, COSTS


def prior_run(closed,arm,side):
    outcomes = [t['net'] for t in closed if arm!='SPLIT' or t['side']==side]
    if arm=='NEUTRAL':
        outcomes = [x for x in outcomes if abs(x)>=.005]
    if arm=='RECOVER':
        last_win = max((i for i,x in enumerate(outcomes) if x>=.005),default=-1)
        tail = outcomes[last_win+1:]
        # Once any triple has occurred since the last actual win, the cut stays on.
        if any(all(x < -EPS for x in tail[i:i+3]) for i in range(len(tail)-2)):
            return 3
    return next((i for i,x in enumerate(reversed(outcomes)) if x>=-EPS),len(outcomes))


def main(root,archive,old):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    d=json.loads((root/'report.json').read_bytes())
    for path in (archive,old):
        assert sha256(path.read_bytes()).hexdigest()==d['inputs'][path.name]
    data=load(archive)
    _,scales=factors(gen5.read_frame(data['H1'],3600))
    risk=[]
    for y,bars in [('2025',load(old)),('2026',data['M15'])]:
        raw=(root/(y+'-trades.json')).read_bytes()
        assert sha256(raw).hexdigest()==d[y]['ledger_sha']
        books=json.loads(raw)
        quotes=gen5.read_frame(bars,900)
        for c in COSTS:
            tape=gen5.Market.make(quotes,data['specs'],900,c=='stress')
            for arm in ARMS:
                book=books[arm+'/'+c]
                ordered=sorted(book,key=lambda t:(t['close_at'],t['at']))
                for t in book:
                    closed=[q for q in ordered if q['close_at']<t['at']]
                    run=prior_run(closed,arm,t['side'])
                    k=.5 if run>=3 else 1.
                    if t['side']==1:
                        factor=scales[t['at']]
                        assert arm!='VOL' or factor<1
                        k*=.75+.25*factor
                    assert abs(t['risk_cap']-.02*k)<1e-9 and abs(t['exposure_cap']-.5*k)<1e-9
                    verify_exit(t,tape,'BASE' if arm=='BASE' else 'BE50',d[y]['end'],early=arm=='EARLY')
                    risk.append(dict(year=y,scenario=c,arm=arm,entry=utc(t['at']).isoformat(),
                                     side=t['side'],loss_state=min(3,run),qty=t['qty'],
                                     risk_pct=round(100*t['risk_cap'],6),exit=t['legs'][0]['reason'],
                                     net=money(t['net'])))
    write_csv(root/'risk.csv',risk)
    print(len(risk),'exits and risk limits checked')


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
