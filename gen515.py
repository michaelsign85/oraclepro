"""Offline Gen 5.15. Single BUY changes and a fixed-entry attribution study."""
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END
from gen52 import BASELINE, daily_net, run_trade
from gen55 import load
from gen56 import replay
from gen58 import EPS, money, COSTS, YEARS, utc
from gen59 import PLAN, audit, paired
from gen510_check import max_test, returns
from gen512 import build_context, factors
from gen513 import policy, scaled, prepare, threshold
from gen514 import write_csv

ARMS = ('BASE','BE50','BE75','BE100','TRAIL','VOL','EARLY')
REF = BASELINE.with_name('quantlab-gen513-ev.json')
CONTROL = 'E75V25'


def override(name):
    return None if name in ('BASE','VOL') else name


def context(name,allowed,scale):
    # Only filter high-volatility BUYs. SELLs and their budgets never use scale.
    selected = {t:s for t,s in allowed.items() if s==-1 or name!='VOL' or scale[t]<1}
    return selected,{t:scaled(float(scale[t]),25) for t,s in selected.items() if s==1}


def fixed_buys(name,book,ctx,market,atr,end):
    """Keep original entries and size, even if other trades would change."""
    for t in book:
        if t['side']!=1:
            continue
        at = t['at']
        net,reason = 0.,'SKIP'
        if at in ctx[0]:
            view = replace(market,reserved=t['reserved'],risk_rate=t['risk_cap'],exposure_limit=t['exposure_cap'])
            alt = run_trade(view,at,1,atr[at],t['balance'],end,'ORIGINAL',buy_exit=override(name))
            assert alt['entry']==t['entry'] and alt['qty']==t['qty']
            net,reason = alt['net'],alt['legs'][0]['reason']
            if name in ('BASE','VOL'):
                assert abs(net-t['net'])<EPS
        yield dict(entry=utc(at).isoformat(),qty=t['qty'],original=t['net'],simulated=net,
                   original_exit=t['legs'][0]['reason'],new_exit=reason,delta=net-t['net'])


def effects(rows):
    loss = [r for r in rows if r['original'] < -EPS]
    win = [r for r in rows if r['original'] > EPS]
    return dict(improved_losses=sum(r['delta']>EPS for r in loss),
                reduced_winners=sum(r['delta'] < -EPS for r in win),
                saved=money(sum(r['delta'] for r in loss)),
                surrendered=money(-sum(r['delta'] for r in win)),
                direct=money(sum(r['delta'] for r in rows)))


def diagnostics(metrics,books,start,end,year):
    for c in COSTS:
        m = {a:metrics[a+'/'+c] for a in ARMS}
        d = {a:daily_net(books[a+'/'+c],start,end) for a in ARMS}
        diffs = np.column_stack([returns(m[a])-returns(m['BASE']) for a in ARMS[1:]])
        for block in (7,28):
            seed = 515000+int(year)+block
            adjusted = max_test(diffs,block,seed)
            for a,p in zip(ARMS[1:],adjusted):
                ci = paired(d[a]-d['BASE'],block,seed)
                m[a]['p_adj_'+str(block)] = round(float(p),5)
                m[a]['lo_'+str(block)] = ci['p05']
                m[a]['hi_'+str(block)] = ci['p95']


def main(archive,model_file,old15,out):
    import xgboost
    if not __debug__:
        raise RuntimeError('Enable assertions')
    ref = json.loads(REF.read_bytes())
    assert ref['plan']==asdict(PLAN) and ref['arms'][CONTROL]==[.75,25]
    for p in (archive,model_file,old15):
        assert sha256(p.read_bytes()).hexdigest()==ref['inputs'][p.name]
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    params = json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB']
    data = load(archive)
    h = sim.read_frame(data['H1'],3600)
    out.mkdir(parents=True,exist_ok=False)
    config = dict(version='5.15',arms=ARMS,control=CONTROL,plan=asdict(PLAN),inputs=ref['inputs'],
                  prior_sha=sha256(REF.read_bytes()).hexdigest(),xgboost=xgboost.__version__)
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    fixed,summary = [],[]
    for y,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = threshold(prepare(hourly,model,params,start,end),.75)
        signed,scale = factors(hourly)
        allowed,_ = build_context('XGB',rows,signed,scale)
        contexts = {name:context(name,allowed,scale) for name in ARMS}
        atr = dict(zip(rows.at_s,rows.atr))
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(excluded):
            events = rows.loc[~rows.at_s.isin(excluded)]
            return {a+'/'+c:replay(events,m,end,PLAN,policy=policy(a,contexts[a]),buy_exit=override(a))
                    for c,m in markets.items() for a in ARMS}

        excluded = set()
        original = clean = simulate(excluded)
        while True:
            bad = {t['at'] for _,book in clean.values() for t in book if t['gap']}
            if not bad:
                break
            assert not bad & excluded
            excluded.update(bad)
            clean = simulate(excluded)
        metrics,books = {},{}
        for key,(s,book) in original.items():
            name,c = key.split('/')
            assert not s['conflicts']
            a = audit(book,name,contexts[name],markets[c],s,start,end,policy_factory=policy,
                      buy_stops=name in ('BE50','BE75','BE100','TRAIL'))
            if name=='BASE':
                prior = ref[y]['metrics'][CONTROL+'/'+c]
                assert all(prior[k]==v for sub in (s,a) for k,v in sub.items())
            accepted = contexts[name][0]
            assert all(accepted[t['at']]==t['side'] for t in book)
            buys = [t for t in book if t['side']==1]
            base,reference = original['BASE/'+c]
            same = list(fixed_buys(name,reference,contexts[name],markets[c],atr,end))
            fixed.extend(dict(year=y,cost_case=c,arm=name,**r) for r in same)
            s.update(a)
            s.update(effects(same))
            s.update(eligible_buy=sum(v==1 for v in accepted.values()),
                     buy_losses=sum(t['net'] < -EPS for t in buys),
                     buy_lost=money(-sum(t['net'] for t in buys if t['net'] < -EPS)),
                     updates=sum(bool(t['updates']) for t in buys),
                     exits=sum(t['legs'][0]['reason'] in ('BE','TRAIL','EARLY') for t in buys),
                     delta=money(s['net']-base['net']),dd_change=round(s['dd_pct']-base['dd_pct'],3),
                     clean_net=clean[key][0]['net'],clean_dd_pct=clean[key][0]['dd_pct'])
            metrics[key],books[key] = s,book
        diagnostics(metrics,books,start,end,y)
        for c in COSTS:
            for name in ARMS:
                s = metrics[name+'/'+c]
                fields = ('n','buy','eligible_buy','buy_losses','buy_lost','buy_net','sell_net','spread',
                          'slippage','commission','swap','cost','net','delta','dd','dd_pct','dd_change',
                          'positive','gaps','clean_net','clean_dd_pct','updates','exits','improved_losses',
                          'reduced_winners','saved','surrendered','direct','lo_7','hi_7','p_adj_7',
                          'lo_28','hi_28','p_adj_28')
                summary.append(dict(year=y,cost_case=c,arm=name,**{k:s.get(k,'') for k in fields}))
        report[y] = dict(metrics=metrics,excluded=sorted(excluded),start=start,end=end,
                         ledger_sha=sim.save(out/(y+'-trades.json'),books))
        print(y,len(books),'portfolios reconciled',flush=True)
    sim.save(out/'report.json',report)
    write_csv(out/'trials.csv',summary)
    write_csv(out/'fixed.csv',fixed)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
