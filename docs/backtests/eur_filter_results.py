"""Combine sequential EURUSD windows by carrying the equity peak across months."""
import json
import numpy as np
from eur_filters import MAIN,WORK,FILTERS,RATIOS,REPORT,MONTH_LIST,COSTS,allow

GROUPS={'recent':('nov','dec'),'full':MAIN,'without_nov':('sep','oct','dec'),
        'aug_dec':MONTH_LIST,**{m:(m,) for m in MONTH_LIST}}


def combine(stats):
    equity=peak=worst=0.
    for s in stats:
        worst=max(worst,s['dd'],peak-(equity+s['bottom']))
        peak=max(peak,equity+s['peak'])
        equity+=s['exact']
    up=sum(s['up'] for s in stats)
    down=sum(s['down'] for s in stats)
    assert abs(up+down-equity)<1e-6
    return dict(n=sum(s['n'] for s in stats),wins=sum(s['wins'] for s in stats),
                net=round(equity,2),dd=round(worst,2),cost=round(sum(s['costs'] for s in stats),2),
                pf=round(-up/down,3) if down else None)


def describe(trades):
    n=len(trades)
    def net(rows):
        return round(sum(r['net'] for r in rows),2)
    def avg(rows,key):
        return round(float(np.mean([t[key] for t in rows])),2) if rows else None
    winners=[t for t in trades if t['net']>0]
    losers=[t for t in trades if t['net']<0]
    shorts=[t for t in trades if t['side']==-1]
    longs=[t for t in trades if t['side']==1]
    cross=[t for t in trades if t['swaps']]
    by_filter={}
    for arm in FILTERS[1:]:
        passed=[r for r in trades if allow(arm,r)]
        by_filter[arm]=dict(n=len(passed),wins=sum(r['net']>0 for r in passed),net=net(passed))
    return dict(n=n,wins=len(winners),net=net(trades),mean_win=avg(winners,'net'),
                mean_loss=avg(losers,'net'),mean_win_risk=avg(winners,'risk'),
                mean_loss_risk=avg(losers,'risk'),mean_risk=avg(trades,'risk'),
                median_adx=round(float(np.median([t['adx'] for t in trades])),2),
                median_atr=round(float(np.median([t['atr'] for t in trades])),2),
                median_hold=round(float(np.median([(t['exit_ms']-t['entry_ms'])/60000 for t in trades])),2),
                normalized_R=round(sum(t['net']/t['risk'] for t in trades),3),
                rollovers=len(cross),overnight=net(cross),
                long_n=len(longs),long_net=net(longs),short_n=len(shorts),short_net=net(shorts),
                filters=by_filter)


def run():
    windows={m:json.loads((WORK/f'{m}.json').read_text()) for m in MONTH_LIST}
    output={}
    analysis={}
    for cost in COSTS:
        output[cost]={}
        analysis[cost]={}
        for group,months in GROUPS.items():
            output[cost][group]={arm:combine([windows[m][cost][arm] for m in months])
                                 for arm in windows['nov'][cost]}
            for k,stats in output[cost][group].items():
                if k.endswith('-cap'):
                    continue
                ledger=[t for month in months for t in
                        json.loads((WORK/f'{month}-{cost}-{k}.json').read_text())]
                assert len(ledger)==stats['n']
                assert abs(sum(t['net'] for t in ledger)-stats['net'])<.00501
                stats.update(net_R=round(sum(t['net']/t['risk'] for t in ledger),3),
                             without_best=round(sum(t['net'] for t in ledger)-
                                 max((t['net'] for t in ledger),default=0),2),
                             rollover_net=round(sum(t['net'] for t in ledger if t['swaps']),2))
            rows=[r for m in months for r in json.loads((WORK/f'{m}-{cost}-base-2.json').read_text())]
            analysis[cost][group]=describe(rows)
        for rr in RATIOS:
            for f in FILTERS:
                k=f'{f}-{rr:g}'
                def row(g):
                    return output[cost][g][k]
                a=row('full')
                print(cost,k,a['n'],a['wins'],a['cost'],a['net'],a['dd'],
                      *[row(g)['net'] for g in ('recent','without_nov','aug','sep','oct','nov','dec')],
                      output[cost]['full'][k+'-cap']['net'])
    old=json.loads(REPORT.with_name('eurusd-reteste-2026.json').read_text())['results']
    for c in COSTS:
        for group,oldgroup in [('full','extended'),('recent','all')]:
            for suffix,arm in [('', 'technical'),('-cap','cap')]:
                a=output[c][group]['base-2'+suffix]
                b=old[c][arm][oldgroup]
                for k in ('n','wins','net','cost','dd'):
                    assert a[k]==b[k],(c,group,k,a[k],b[k])
    REPORT.write_text(json.dumps(dict(results=output,analysis=analysis),allow_nan=False,indent=1)+'\n',encoding='utf8')
    for g in ('nov','without_nov'):
        print(g,analysis['quotes'][g])


if __name__=='__main__':
    run()
