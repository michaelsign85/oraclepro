"""Compact EURUSD fixed-risk ledgers without publishing historical fills."""
import json
from pathlib import Path
from eur_fixed_risk import OUT,MONTH_LIST,COSTS,FILTERS
from eur_filters import REPORT as CONTROL
from eur_filter_results import GROUPS,combine

REPORT=Path(__file__).with_name('eurusd-risco-fixo-2026.json')


def totals(records):
    rows=[]
    for s in records:
        part=s['trades']
        rows.extend(part)
        s.update(n=len(part),wins=sum(t['net']>1e-7 for t in part),
                 costs=sum(t['cost'] for t in part),
                 up=sum(max(0,t['net']) for t in part),
                 down=sum(min(0,t['net']) for t in part))
    result=combine(records)
    if not rows:
        return result
    hits=[p for p in rows if p['first']]
    def mean(key,items=rows):
        return round(sum(p[key] for p in items)/len(items),4) if items else None
    result.update(risk=mean('planned'),risk_min=round(min(t['planned'] for t in rows),3),
                  risk_max=round(max(t['planned'] for t in rows),3),volume=mean('volume'),
                  partial=len(hits),fraction=mean('first',hits),
                  delta=round(sum(t['delta'] for t in hits),2),
                  givebacks=sum(p['reason']=='SL' for p in hits),
                  without_best=round(sum(t['net'] for t in rows)-max(t['net'] for t in rows),2),
                  worst=round(min(t['net'] for t in rows),2),
                  flat=sum(abs(t['net'])<=1e-7 for t in rows))
    for field in ('spread','commission','slip','swap'):
        result[field]=round(sum(t[field] for t in rows),2)
    if 'joint_n' in records[0]:
        result.update(joint_n=sum(s['joint_n'] for s in records),
                      joint_net=round(sum(s['joint_net'] for s in records),2))
    return result


def build():
    old=json.loads(CONTROL.read_text(encoding='utf8'))['results']
    output={}
    for cost in COSTS:
        windows={m:json.loads((OUT/f'{m}-{cost}.json').read_text()) for m in MONTH_LIST}
        output[cost]={}
        for group,months in GROUPS.items():
            out={k:totals([windows[m][k] for m in months]) for k in windows['nov']}
            output[cost][group]=out
            for arm,key in [('adx25','adx'),('none','base')]:
                a,b=out[f'lot-{arm}-whole-all'],old[cost][group][key+'-2.5']
                assert all(a[k]==b[k] for k in ('n','net','cost','dd')),(arm,group,a,b)
            for name,t in out.items():
                if name.startswith('fixed') and t['n']:
                    assert t['risk_max']<=10.
                if '-all' in name:
                    sides=[out[name.replace('-all','-'+x)] for x in ('buy','sell')]
                    assert sum(s.get('joint_n',0) for s in sides)==t['n']
                    assert abs(sum(s.get('joint_net',0) for s in sides)-t['net'])<.0101
        for policy in ('lot','fixed','exact'):
            for f in FILTERS:
                for mode in ('whole','partial'):
                    key=f'{policy}-{f}-{mode}-all'
                    a=output[cost]['full'][key]
                    print(cost,key,a['n'],a['cost'],a['net'],a['dd'],
                          output[cost]['without_nov'][key]['net'])
    REPORT.write_text(json.dumps(output,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')


if __name__=='__main__':
    build()
