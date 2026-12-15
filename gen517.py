"""QuantLab 5.17. Two risk counters crossed with three BUY policies."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END
from gen52 import BASELINE, daily_net
from gen55 import load
from gen56 import replay
from gen58 import EPS, money, COSTS
from gen59 import PLAN, audit, paired
from gen510_check import max_test, returns
from gen512 import build_context, factors
from gen513 import prepare, threshold
from gen514 import write_csv
from gen515 import context

from gen516 import Counter, HALF_CENT, CONTROL

# name -> (counter, volatility gate, early exit)
CASES = {
    'BE50': ('BE50',False,False),
    'VOL': ('BE50',True,False),
    'EARLY': ('BE50',False,True),
    'A': ('NEUTRAL',True,False),
    'B': ('NEUTRAL',False,True),
    'C': ('NEUTRAL',True,True),
    'D': ('RECOVER',True,False),
    'E': ('RECOVER',False,True),
    'F': ('RECOVER',True,True),
}
VARIANTS = tuple('ABCDEF')
ARMS = tuple(CASES)
REF = BASELINE.with_name('quantlab-gen516-btc.json')


def policy(name,ctx):
    return Counter(CASES[name][0],ctx)


def choose(metrics):
    """Lock maximin annual profit and minimax drawdown selections in 2025."""
    scores = {}
    for a in VARIANTS:
        pair = [metrics[a+'/'+c] for c in COSTS]
        scores[a] = (min(s['net'] for s in pair),-max(s['dd_pct'] for s in pair))
    return dict(profit=max(VARIANTS,key=lambda a:scores[a]),
                drawdown=max(VARIANTS,key=lambda a:scores[a][::-1]))


def diagnostics(metrics,books,start,end,year):
    for c in COSTS:
        m = {a:metrics[a+'/'+c] for a in ARMS}
        d = {a:daily_net(books[a+'/'+c],start,end) for a in ARMS}
        diffs = np.column_stack([returns(m[a])-returns(m[CONTROL]) for a in VARIANTS])
        for block in (7,28):
            seed = 517000+int(year)+block
            adjusted = max_test(diffs,block,seed)
            for a,p in zip(VARIANTS,adjusted):
                ci = paired(d[a]-d[CONTROL],block,seed)
                m[a]['p_adj_'+str(block)] = round(float(p),5)
                m[a]['lo_'+str(block)] = ci['p05']
                m[a]['hi_'+str(block)] = ci['p95']


def main(archive,model_file,old15,out):
    import xgboost
    if not __debug__:
        raise RuntimeError('Enable assertions')
    ref = json.loads(REF.read_bytes())
    assert ref['plan']==asdict(PLAN) and CONTROL in ref['arms']
    for p in (archive,model_file,old15):
        assert sha256(p.read_bytes()).hexdigest()==ref['inputs'][p.name]
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    params = json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB']
    data = load(archive)
    h = sim.read_frame(data['H1'],3600)
    out.mkdir(parents=True,exist_ok=False)
    config = dict(version='5.17',cases=CASES,neutral_band=HALF_CENT,arms=ARMS,control=CONTROL,plan=asdict(PLAN),inputs=ref['inputs'],
                  prior_sha=sha256(REF.read_bytes()).hexdigest(),xgboost=xgboost.__version__)
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    summary = []
    for y,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = threshold(prepare(hourly,model,params,start,end),.75)
        signed,scale = factors(hourly)
        allowed,_ = build_context('XGB',rows,signed,scale)
        contexts = {name:context('VOL' if CASES[name][1] else CONTROL,allowed,scale) for name in ARMS}
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(excluded):
            events = rows.loc[~rows.at_s.isin(excluded)]
            return {a+'/'+c:replay(events,m,end,PLAN,policy=policy(a,contexts[a]),
                                      buy_exit='BE50_EARLY' if CASES[a][2] else CONTROL)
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
            a = audit(book,name,contexts[name],markets[c],s,start,end,policy_factory=policy,buy_stops=True)
            if name not in VARIANTS:
                prior = ref[y]['metrics'][key]
                assert all(prior[k]==v for sub in (s,a) for k,v in sub.items())
            accepted = contexts[name][0]
            assert all(accepted[t['at']]==t['side'] for t in book)
            buys = [t for t in book if t['side']==1]
            base = original[CONTROL+'/'+c][0]
            be = [t for t in buys if t['legs'][0]['reason']=='BE']
            s.update(a)
            s.update(eligible_buy=sum(v==1 for v in accepted.values()),
                     buy_losses=sum(t['net']<=-HALF_CENT for t in buys),
                     be=len(be),flat_be=sum(abs(t['net'])<HALF_CENT for t in be),
                     early=sum(t['legs'][0]['reason']=='EARLY' for t in buys),
                     half_buy=sum(t['risk_cap']<=.01000001 for t in buys),
                     half_sell=sum(t['risk_cap']<=.01000001 for t in book if t['side']==-1),
                     delta=money(s['net']-base['net']),dd_change=round(s['dd_pct']-base['dd_pct'],3),
                     delta_vol=money(s['net']-original['VOL/'+c][0]['net']),
                     delta_early=money(s['net']-original['EARLY/'+c][0]['net']),
                     clean_net=clean[key][0]['net'],clean_dd_pct=clean[key][0]['dd_pct'])
            metrics[key],books[key] = s,book
        diagnostics(metrics,books,start,end,y)
        for c in COSTS:
            for name in ARMS:
                s = metrics[name+'/'+c]
                fields = ('n','buy','eligible_buy','buy_losses','be','flat_be','early','half_buy','half_sell',
                          'buy_net','sell_net','spread','slippage','commission','swap','cost','net','delta',
                          'delta_vol','delta_early','dd','dd_pct','dd_change','positive','gaps','clean_net','clean_dd_pct',
                          'lo_7','hi_7','p_adj_7','lo_28','hi_28','p_adj_28')
                summary.append(dict(year=y,cost_case=c,arm=name,**{k:s.get(k,'') for k in fields}))
        report[y] = dict(metrics=metrics,excluded=sorted(excluded),start=start,end=end,
                         ledger_sha=sim.save(out/(y+'-trades.json'),books))
        if y=='2025':
            report['selection']=choose(metrics)
            report['selection_sha']=sim.save(out/'selection.json',dict(selection=report['selection'],
                config_sha=report['config_sha'],results=report[y]))
        print(y,report['selection'],len(books),'portfolios reconciled',flush=True)
    sim.save(out/'report.json',report)
    write_csv(out/'trials.csv',summary)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
