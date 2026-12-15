"""QuantLab 5.16. Isolated changes to the 0.5R BUY breakeven strategy."""
from dataclasses import asdict, replace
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

CONTROL = 'BE50'
VARIANTS = ('NEUTRAL','RECOVER','SPLIT','VOL','EARLY')
ARMS = ('BASE',CONTROL,*VARIANTS)
REF = BASELINE.with_name('quantlab-gen515-btc.json')
HALF_CENT = .005


def override(name):
    if name=='BASE':
        return None
    return 'BE50_EARLY' if name=='EARLY' else CONTROL


def update(name,run,pnl):
    # Neutral preserves a partial sequence too. RECOVER changes only an active cut.
    if name=='NEUTRAL' or (name=='RECOVER' and run>=3):
        if abs(pnl)<HALF_CENT:
            return run
    return run+1 if pnl < -EPS else 0


class Counter:
    def __init__(self,name,ctx):
        self.name = name
        self.allowed,self.scales = ctx
        self.losses = {0:0,1:0,-1:0}

    def key(self,t):
        return self.allowed[t] if self.name=='SPLIT' else 0

    def __call__(self,at,settled):
        for when,entry,pnl in settled:
            assert when<=at
            key = self.key(entry)
            self.losses[key] = update(self.name,self.losses[key],pnl)
        if at not in self.allowed:
            return None
        k = .5 if self.losses[self.key(at)]>=3 else 1.
        scale = self.scales[at] if self.allowed[at]==1 else 1.
        return replace(PLAN,risk=PLAN.risk*k*scale,limit=PLAN.limit*k*scale)


def diagnostics(metrics,books,start,end,year):
    for c in COSTS:
        m = {a:metrics[a+'/'+c] for a in ARMS}
        d = {a:daily_net(books[a+'/'+c],start,end) for a in ARMS}
        diffs = np.column_stack([returns(m[a])-returns(m[CONTROL]) for a in VARIANTS])
        for block in (7,28):
            seed = 516000+int(year)+block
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
    config = dict(version='5.16',neutral_band=HALF_CENT,arms=ARMS,control=CONTROL,plan=asdict(PLAN),inputs=ref['inputs'],
                  prior_sha=sha256(REF.read_bytes()).hexdigest(),xgboost=xgboost.__version__)
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    summary = []
    for y,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = threshold(prepare(hourly,model,params,start,end),.75)
        signed,scale = factors(hourly)
        allowed,_ = build_context('XGB',rows,signed,scale)
        contexts = {name:context(name,allowed,scale) for name in ARMS}
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(excluded):
            events = rows.loc[~rows.at_s.isin(excluded)]
            return {a+'/'+c:replay(events,m,end,PLAN,policy=Counter(a,contexts[a]),buy_exit=override(a))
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
            a = audit(book,name,contexts[name],markets[c],s,start,end,policy_factory=Counter,
                      buy_stops=name!='BASE')
            if name in ('BASE',CONTROL):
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
                     delta_original=money(s['net']-original['BASE/'+c][0]['net']),
                     clean_net=clean[key][0]['net'],clean_dd_pct=clean[key][0]['dd_pct'])
            metrics[key],books[key] = s,book
        diagnostics(metrics,books,start,end,y)
        for c in COSTS:
            for name in ARMS:
                s = metrics[name+'/'+c]
                fields = ('n','buy','eligible_buy','buy_losses','be','flat_be','early','half_buy','half_sell',
                          'buy_net','sell_net','spread','slippage','commission','swap','cost','net','delta',
                          'delta_original','dd','dd_pct','dd_change','positive','gaps','clean_net','clean_dd_pct',
                          'lo_7','hi_7','p_adj_7','lo_28','hi_28','p_adj_28')
                summary.append(dict(year=y,cost_case=c,arm=name,**{k:s.get(k,'') for k in fields}))
        report[y] = dict(metrics=metrics,excluded=sorted(excluded),start=start,end=end,
                         ledger_sha=sim.save(out/(y+'-trades.json'),books))
        print(y,len(books),'portfolios reconciled',flush=True)
    sim.save(out/'report.json',report)
    write_csv(out/'trials.csv',summary)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
