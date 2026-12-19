"""Verify ledgers and compute drawdown on the linked M1 equity path."""
import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from v100_gen12 import CASES, EXTRA, DATA, BEGIN, history, sessions, weekend

DEST=Path(__file__).parent
def date(t):
    return datetime.fromtimestamp(t-14400,timezone.utc).date().isoformat()

def audit(data, runs, stress, forward=False):
    expected=[(s,e) for s,e in sessions(data) if not forward or s>=BEGIN+32*86400]
    assert [(w['start'],w['finish']) for w in runs]==expected
    m={r[0]:r for r in data['bars']['M1']['rows']}
    by_week=defaultdict(list)
    ledger=[]
    peak=dd=balance=0.
    for window in runs:
        start,end=window['start'],window['finish']
        saturday=date(start-(datetime.fromtimestamp(start-14400,timezone.utc).weekday()-5)*86400)
        ops=window['ledger']
        assert abs(sum(o['net'] for o in ops)-window['metrics']['net'])<=.00501
        assert not window['metrics']['missing_m1']
        prev=start
        for trade in ops:
            t,u=trade['opened'],trade['closed']
            assert prev<=t<u<=end and weekend(t) and trade['volume']==1.0
            prev=u
            sign=1 if trade['side']=='BUY' else -1
            step=.015 if stress else .01
            slip=.08 if stress else .02
            assert abs(trade['entry']-(m[t][1]+(m[t-60][6]*step if sign==1 else 0)+sign*slip))<1e-6
            assert abs(trade['gross']-sign*(trade['exit_price']-trade['entry']))<1e-6
            assert abs(trade['net']-trade['gross']-trade['swap'])<1e-6
            swap=0.
            for j in range(t,u,60):
                if j>t and j%86400==22*3600:
                    swap+=data['specs']['swap_long' if sign==1 else 'swap_short']/36000*m[j][1]
                if j+60==u:
                    value=balance+trade['net']
                else:
                    price=m[j][4]+(m[j][6]*step if sign==-1 else 0)
                    value=balance+sign*(price-trade['entry'])+swap
                peak=max(value,peak)
                dd=max(dd,peak-value)
            assert abs(swap-trade['swap'])<1e-6
            balance+=trade['net']
        by_week[saturday].extend(ops)
        ledger.extend(ops)
    assert len(by_week)==(4 if forward else 8)
    assert sum(w['metrics']['bars_m1'] for w in runs)==(11517 if forward else 23033)
    def total(key,rows=ledger):
        return round(sum(t[key] for t in rows),2)
    def filtered(field,match):
        return [t for t in ledger if t[field]==match]
    weekly={k:total('net',v) for k,v in by_week.items()}
    row=dict(trades=len(ledger),wins=sum(t['net']>0 for t in ledger),spread=total('spread'),
             slip=total('slippage'),swap=total('swap'),cost=total('costs'),
             before_cost=round(sum(t['net']+t['costs'] for t in ledger),2),
             net=total('net'),drawdown=round(dd,2),buy=total('net',filtered('side','BUY')),
             sell=total('net',filtered('side','SELL')),counter_n=len(filtered('contra',True)),
             counter_net=total('net',filtered('contra',True)),positive=sum(x>0 for x in weekly.values()),
             without_top3=round(sum(sorted(t['net'] for t in ledger)[:-3]),2),
             first4=None if forward else total('net',[t for k in list(by_week)[:4] for t in by_week[k]]),
             last4=total('net',[t for k in list(by_week)[-4:] for t in by_week[k]]),**weekly)
    return row

def main():
    data=history()
    stats=[]
    for stress in (0,1):
        for case in CASES+EXTRA+['H1_last4','xgb']:
            runs=json.loads((DATA/(case.split('_')[0]+str(stress)+'.json')).read_bytes())
            if case=='H1_last4':
                runs=[r for r in runs if r['start']>=BEGIN+32*86400]
            row=audit(data,runs,stress,case in ('xgb','H1_last4'))
            print(case,stress,*[row[k] for k in ('trades','wins','cost','net','drawdown','buy','sell','counter_n','counter_net','positive','first4','last4')])
            stats.append(dict(case=case,stress=stress,**row))
    with (DEST/'2026-12-19-v100-gen12.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(stats[0]))
        writer.writeheader()
        writer.writerows(stats)

if __name__=='__main__':
    main()
