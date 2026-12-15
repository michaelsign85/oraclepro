"""Write only aggregate performance and paired changes. Exclude raw trades."""
import json
from pathlib import Path

from forex_router_results import metrics,month_path,measure
from forex_router import TEST

ARMS=('current','current-full','router','full-router','full-exit-fixed-half',
      'full-exit-fixed-two','full-exit-fixed-giveback','full-exit-free-two','full-reserve')
FIELDS='trades wins cost net dd average_win average_loss profit_factor'.split()


def compact(m):
    return {pair:{k:row[k] for k in FIELDS} for pair,row in m.items()}


def paired(arm,cost):
    def trades(label):
        return {(t['pair'],t['entry_at']):t for month in TEST for t in month_path(month,label,cost)[1]}
    base=trades('full-router')
    alt=trades(arm)
    assert base.keys()==alt.keys()
    diff=[]
    for key,p in base.items():
        q=alt[key]
        assert all(p[k]==q[k] for k in ('sign','entry','volume','initial_sl','tp','strategy'))
        if p['exit_at']!=q['exit_at'] or p['reason']!=q['reason']:
            diff.append((p['net'],q['net']))
    return dict(changed=len(diff),improved=sum(y>x for x,y in diff),
                worse=sum(y<x for x,y in diff),lost_winners=sum(x>0>=y for x,y in diff),
                delta=round(sum(y-x for x,y in diff),2))


def run():
    data={}
    for cost in ('quotes','stress'):
        results={}
        for arm in ARMS:
            m=metrics(arm,cost)
            detail=compact(m['all'])
            for period in TEST:
                detail[period]=compact(m[period])['total']
            if arm.startswith('full-exit-fixed'):
                detail['paired']=paired(arm,cost)
                print(cost,arm,detail['paired'])
            if arm in ('full-router','full-reserve'):
                path,rows=month_path('oct',arm,cost)
                detail['oct']=compact({p:measure([t for t in rows if p=='total' or t['pair']==p],
                                                 path[p]) for p in path})
                print(cost,arm,detail['oct'])
            results[arm]=detail
        data[cost]=results
    out=Path(__file__).with_name('forex-sessao-2026.json')
    out.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf8')


if __name__=='__main__':
    run()
