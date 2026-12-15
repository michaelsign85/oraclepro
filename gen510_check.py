"""Diagnostics for every Gen 5.10 run, post-selection only. No network access."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np


def returns(s):
    equity = 10000. + np.r_[0.,s['curve']]
    return np.diff(equity)/equity[:-1]


def max_test(delta, block, seed, count=10000):
    """One-sided centered circular block bootstrap. Common date draws across columns."""
    n, m = delta.shape
    if not 0 < block <= n:
        raise ValueError('Invalid window')
    sums = np.cumsum(np.concatenate([np.zeros((1,m)),delta,delta[:block]]),axis=0)
    rng = np.random.default_rng(seed)
    simulated = np.zeros((count,m))
    for i in range(0,n,block):
        j = rng.integers(n,size=count)
        simulated += sums[j+min(block,n-i)]-sums[j]
    actual = delta.sum(axis=0)
    sd = simulated.std(axis=0,ddof=1)
    valid = sd>1e-12
    result = np.ones(m)
    if valid.any():
        maxima = ((simulated[:,valid]-actual[valid])/sd[valid]).max(axis=1)
        result[valid] = (1+(maxima[:,None]>=actual[valid]/sd[valid]).sum(axis=0))/(count+1)
    return result


def trials(d, *, sell_only=False):
    for year in ('2025','2026'):
        for c in ('base','stress'):
            r = {a:d[year]['metrics'][a+'/'+c] for a in d['arms']}
            diffs = {a:returns(r[a])-returns(r[m+'_0']) for a,(m,h) in d['arms'].items() if h}
            x = np.column_stack(list(diffs.values()))
            p = {b:dict(zip(diffs,max_test(x,b,510000+int(year)+b))) for b in (7,28)}
            for a,(m,h) in d['arms'].items():
                s = r[a]
                v = returns(s)
                t = v.mean()*np.sqrt(len(v))/v.std(ddof=1)
                z = s['drawdowns']['largest_pct']
                if sell_only:
                    side = 'SELL' if h else 'NONE'
                    other = ('HALF3' if m=='RAMP' else 'RAMP')+'_'+str(h)
                    detail = dict(delta_vs_other=round(s['net']-r[other]['net'],2),
                                  buy_n=s['buy'],sell_n=s['n']-s['buy'],buy_net=s['buy_net'],
                                  sell_net=s['sell_net'],eligible_sell=s['eligible_sell'],
                                  eligible_buy=s['eligible_buy'],clean_net=s['clean']['net'])
                else:
                    side = {1:'BUY',-1:'SELL',0:'BOTH'}[d['exploratory'].get(a,0)]
                    detail = dict(delta_vs_fixed=round(s['net']-r['BASE_'+a.split('_')[1]]['net'],2))
                yield dict(year=year,cost_case=c,manager=m,h1_pct=h,filter_side=side,
                           selected_2025=int(a not in d.get('exploratory',{}) and d['selection'][m]==h),
                           trades=s['n'],cost_usd=s['cost'],net_usd=s['net'],dd_usd=s['dd'],dd_pct=s['dd_pct'],
                           recovered=int(z['recovered'] is not None),days_peak=z['underwater'],days_low=z['from_low'],
                           longest_days=s['drawdowns']['longest']['underwater'],
                           delta_vs_no_h1=round(s['net']-r[m+'_0']['net'],2),
                           **detail,
                           daily_t=round(t,4),screen=int(t>3 and s['n']>=100),
                           **{f'p_adj_{b}':round(p[b][a],5) if h else '' for b in p})


def verify(root):
    d = json.loads((root/'report.json').read_bytes())
    assert sha256((root/'selection.json').read_bytes()).hexdigest()==d['selection_sha']
    selected = json.loads((root/'selection.json').read_bytes())
    assert selected['selection']==d['selection'] and selected['training']==d['2025']
    total = 0
    for year in ('2025','2026'):
        f = (root/(year+'-trades.json')).read_bytes()
        assert sha256(f).hexdigest()==d[year]['ledger_sha']
        books = json.loads(f)
        for key,s in d[year]['metrics'].items():
            book = books[key]
            total += len(book)
            assert s['n']==len(book)
            assert abs(sum(t['net'] for t in book)-s['net'])<.00501
            assert abs(sum(l['spread']+l['commission']+l['slippage']-l['swap']
                           for t in book for l in t['legs'])-s['cost'])<.00501
            assert s['curve'][-1]==s['net']
            assert abs(sum(m['net'] for m in s['months'])-s['net'])<.07
    rows = list(trials(d,sell_only=d.get('filter_side')=='SELL'))
    with (root/'trials.csv').open('w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('positions',total,'runs',len(rows),'selected',d['selection'])
    print('max t',max(a['daily_t'] for a in rows),'screen',sum(a['screen'] for a in rows))
    for b in (7,28):
        print('lowest adjusted p',b,min(a[f'p_adj_{b}'] for a in rows if a['h1_pct']))


if __name__=='__main__':
    verify(Path(sys.argv[1]))
