"""Reconcile November results and evaluate out-of-sample scores on common entries."""
import json
import numpy as np

from forex_entry_results import evaluate, summarize
from forex_entry_test import configure
from forex_net import OUT, PERIODS, COSTS, Score


def diagnostics(pair,cost):
    # The same reference proposals are used for both estimators.
    rows=json.loads((OUT/f'combined-mixed-{cost}-{pair}.json').read_text())['rows']
    reg,clf=(Score(pair,arm,cost) for arm in ('net','prob'))
    args=[(r['entry_at'],r['sign'],r['spread']) for r in rows]
    realized=np.array([r['net'] for r in rows])
    values=np.array([reg.predict(*a) for a in args])
    probs=np.array([clf.predict(*a) for a in args])
    base=clf.cfg['pairs'][pair]['win_rate']
    result=dict(n=len(rows),mae=float(abs(values-realized).mean()),
                zero_mae=float(abs(realized).mean()),
                brier=float(((probs-(realized>0))**2).mean()),
                constant_brier=float(((base-(realized>0))**2).mean()))
    for key,gate in [('net',reg),('prob',clf)]:
        result[key+'_accepted']=summarize([r for r,a in zip(rows,args) if gate(*a) is None])
        result[key+'_rejected']=summarize([r for r,a in zip(rows,args) if gate(*a)])
    return result


def main():
    configure('nov')
    data=dict(training=json.loads((OUT/'net-training.json').read_text()),
              barriers=json.loads((OUT/'barriers.json').read_text()),results={},quality={})
    for cost in COSTS:
        quality={p:diagnostics(p,cost) for p in PERIODS}
        names=('mae','zero_mae','brier','constant_brier')
        count=sum(r['n'] for r in quality.values())
        quality['total']={k:sum(r['n']*r[k] for r in quality.values())/count for k in names}
        data['quality'][cost]=quality
        print(cost,quality['total'])
        for arm in ('current','mixed','model','net','prob'):
            result=evaluate(arm,cost,'nov')
            data['results'][arm+'-'+cost]=result
            r=result['total']
            print(arm,r['trades'],r['net'],r['drawdown'],r['estimated_cost'],r['without_best'])
    (OUT/'metrics.json').write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')


if __name__=='__main__':
    main()
