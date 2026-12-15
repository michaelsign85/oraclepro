"""Independent exit price/timing and shared-budget checks on Gen 5.15 ledgers."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5
from gen55 import load
from gen58 import utc, EPS, money
from gen512 import factors
from gen514 import write_csv
from gen515 import ARMS, COSTS


def verify_exit(t,tape,arm,end,*,early=False):
    start=t['at']
    entry=t['entry']
    buy=t['side']==1
    side=t['side']
    risk=abs(entry-t['initial'])
    stop=t['initial']
    target=t['target']
    changes=[]
    fee=tape.fee
    slip=tape.slip
    minimum=tape.spec['point']*max(tape.spec['trade_stops_level'],tape.spec['trade_freeze_level'])
    swap=0.
    deadline=min(end,start+(24 if buy else 12)*3600)
    trigger={'BE50':.5,'BE75':.75,'BE100':1.,'TRAIL':1.}.get(arm) if buy else .5
    trailing=not buy or arm=='TRAIL'
    level=round(entry+side*risk*trigger,3) if trigger else None
    previous=None
    scheduled=False
    for j in range(*np.searchsorted(tape.times,[start,deadline])):
        now=int(tape.times[j])
        o,h,l,c,sp=tape.quotes[j]
        if not np.isfinite(o):
            continue
        if previous:
            swap+=gen5.rollover(previous[0],now,previous[1],t['qty'],
                                 tape.spec['swap_long' if buy else 'swap_short'],tape.spec)
        previous=now,c
        if not buy:
            o,h,l,c=o+sp,h+sp,l+sp,c+sp
        if side*(o-target)>=-1e-8:
            reason,price='TP',target
            break
        if side*(o-stop)<=1e-8:
            reason,price=('SL' if not changes else 'TRAIL' if trailing else 'BE'),o-side*slip
            break
        if scheduled:
            reason,price='EARLY',o-slip
            break
        if (l<=stop+1e-8 if buy else h>=stop-1e-8):
            reason,price=('SL' if not changes else 'TRAIL' if trailing else 'BE'),stop-side*slip
            break
        if (h>=target-1e-8 if buy else l<=target+1e-8):
            reason,price='TP',target
            break
        if now+900>=deadline:
            reason='END' if deadline<start+(24 if buy else 12)*3600 else 'TIME'
            price=c-side*slip
            break
        if buy and (arm=='EARLY' or early) and now-start>=1800:
            scheduled=c<=entry-risk/2 and all(np.diff(tape.quotes[j-2:j+1,3])<0)
        if trigger is None or (not changes and side*(c-level)<-1e-8):
            continue
        if trailing:
            new=round(c-side*risk*(.5 if buy else .25),3)
        else:
            new=round(entry+np.ceil((fee+slip-swap/t['qty'])*1000-1e-8)/1000,3)
        if side*(new-stop)>1e-8 and side*(c-new)>=minimum-1e-8:
            changes.append([now,new])
            stop=new
    else:
        raise ValueError('Missing exit')
    leg=t['legs'][0]
    assert t['close_at']==now and leg['reason']==reason and abs(price-leg['price'])<1e-7
    assert t['updates']==changes and abs(swap-leg['swap'])<1e-7


def main(root,archive,old):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    d=json.loads((root/'report.json').read_bytes())
    for path in (archive,old):
        assert sha256(path.read_bytes()).hexdigest()==d['inputs'][path.name]
    data=load(archive)
    _,scales=factors(gen5.read_frame(data['H1'],3600))
    comparisons=[]
    count=0
    for y,bars in [('2025',load(old)),('2026',data['M15'])]:
        raw=(root/(y+'-trades.json')).read_bytes()
        assert sha256(raw).hexdigest()==d[y]['ledger_sha']
        books=json.loads(raw)
        quotes=gen5.read_frame(bars,900)
        for c in COSTS:
            tape=gen5.Market.make(quotes,data['specs'],900,c=='stress')
            for arm in ARMS:
                book=books[arm+'/'+c]
                exits=sorted((t['close_at']+900,t['at'],t['net']) for t in book)
                i=run=0
                for t in book:
                    while i<len(exits) and exits[i][0]<=t['at']:
                        run=run+1 if exits[i][2]<-EPS else 0
                        i+=1
                    k=.5 if run>=3 else 1.
                    if t['side']==1:
                        factor=scales[t['at']]
                        assert arm!='VOL' or factor<1
                        k*=.75+.25*factor
                    assert abs(t['risk_cap']-.02*k)<1e-9 and abs(t['exposure_cap']-.5*k)<1e-9
                    verify_exit(t,tape,arm,d[y]['end'])
                    count+=1
            a,b=[{t['at']:t for t in books[key+'/'+c]} for key in ('BASE','BE50')]
            for at in sorted(set(a)|set(b)):
                row=dict(year=y,scenario=c,entry=utc(at).isoformat(),side=(a.get(at) or b[at])['side'])
                for name,t in [('base',a.get(at)),('be50',b.get(at))]:
                    row[name+'_qty']=t['qty'] if t else 0.
                    row[name+'_risk_pct']=round(100*t['risk_cap'],5) if t else ''
                    row[name+'_exit']=t['legs'][0]['reason'] if t else ''
                    row[name+'_net']=money(t['net']) if t else 0.
                comparisons.append(row)
    write_csv(root/'be50.csv',comparisons)
    print(count,'exits and risk limits checked')


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
