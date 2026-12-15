"""Reconcile portfolio equity, execution costs, strategy and pair. Publish aggregates only."""
import json
from pathlib import Path

from forex_router_results import metrics,measure,month_path
from forex_pairs import FOLDS,ROOT,PERIODS,SINGLE,fx
from forex_pair_choice import freeze,exploratory
from forex_full_session import OCT,OUT
from forex_router import MONTHS

REPORT=Path(__file__).with_name('forex-pares-2026.json')
FIELDS='trades wins cost net dd average_win average_loss profit_factor without_best_day'.split()


def training(fold):
    _,months=FOLDS[fold]
    cutoff=fx.utc(MONTHS[months[0]][1][0])
    meta={}
    for p in PERIODS:
        t=json.loads((ROOT/fold/p/'training.json').read_text())
        assert t['pair']==p and t['last_exit']<cutoff
        meta[p]=t['n']
    shared=OCT if fold=='oct' else OUT
    pooled=json.loads((shared/'training.json').read_text())
    assert pooled['n']==sum(meta.values()) and pooled['last_exit']<cutoff
    return meta


def summary(arm,cost,picks):
    key='full-'+(arm if arm in ('router','reserve') else 'pair-'+{'individual':'all','margin':'reserve'}.get(arm,arm))
    m=metrics(key,cost)
    if arm!='frozen':
        path,rows=month_path('oct',key,cost)
        m['oct']={p:measure([t for t in rows if p=='total' or t['pair']==p],path[p]) for p in path}
    for month,stats in m.items():
        for p in PERIODS:
            selected=picks[p] if arm=='frozen' else arm
            if selected in SINGLE:
                assert set(stats[p]['strategies'])<={selected}
            if selected=='skip':
                assert stats[p]['trades']==0
        if month=='all':
            assert stats['total']['trades']==sum(m[w]['total']['trades'] for w in ('nov','dec'))
    return {w:{p:{k:t[k] for k in FIELDS} for p,t in d.items()} for w,d in m.items()}


def retained_pullbacks():
    # Compare entry timestamps and directions, not just unrelated totals.
    matches=[]
    counts={'quotes':0,'stress':0}
    for month in FOLDS['nov-dec'][1]:
        scenarios={}
        for cost in counts:
            _,rows=month_path(month,'full-pair-pullback',cost)
            counts[cost]+=len(rows)
            scenarios[cost]={(r['pair'],r['entry_at'],r['sign']):r['net'] for r in rows}
            assert len(scenarios[cost])==len(rows)
        shared=scenarios['quotes'].keys() & scenarios['stress'].keys()
        matches.extend((scenarios['quotes'][k],scenarios['stress'][k]) for k in shared)
    return dict(trades=counts,matched=len(matches),
                net_quotes=round(sum(a for a,b in matches),2),
                net_stress=round(sum(b for a,b in matches),2))


def run():
    picks=freeze(exploratory)
    info=dict(training={fold:training(fold) for fold in FOLDS},robust=freeze(),exploratory=picks,paired_pullbacks=retained_pullbacks())
    results={}
    for cost in ('quotes','stress'):
        results[cost]={}
        for arm in ('router','reserve','individual','margin',*SINGLE,'frozen'):
            out=summary(arm,cost,picks)
            results[cost][arm]=out
            print(cost,arm,[(p,s['trades'],s['net'],s['dd'],s['cost']) for p,s in out['all'].items()])
    REPORT.write_text(json.dumps(dict(info=info,results=results),ensure_ascii=False,
                                 allow_nan=False,indent=1)+'\n',encoding='utf8')


if __name__=='__main__':
    run()
