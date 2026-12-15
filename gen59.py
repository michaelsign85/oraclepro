"""BTCUSD offline. Gen 5.9 one-factor policies on the Gen 5.8 moderate plan."""
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END
from gen52 import BASELINE, candidates, daily_net
from gen55 import load
from gen56 import Plan, replay
from gen56_audit import check
from gen57 import fingerprint
from gen58 import PRIOR, history, EPS

REF = PRIOR.with_name('quantlab-gen58-monte-carlo.json')
PLAN = Plan(.02, .5, 2)
ARMS = ('BASE','RISK2','HALF2','HALF3','DD','TREND','PAUSE12','PAUSE24','PAUSE48','RAMP')
COSTS = ('base','stress')


def efficiency(hourly):
    """Absolute 24-hour displacement / path length. Only completed H1 bars."""
    p = hourly.close.shift()
    length = p.diff().abs().rolling(24).sum()
    ratio = p.diff(24).abs()/length.where(length>0)
    return dict(zip(hourly.index.as_unit('s').asi8,ratio))


class Policy:
    def __init__(self, name, regime):
        if name not in ARMS:
            raise ValueError(name)
        self.name, self.regime = name, regime
        self.peak = self.cash = sim.CAPITAL
        self.losses = self.until = 0
        self.ramp = 1.

    def __call__(self, at, settled):
        name = self.name
        for when, _, net in settled:
            if when > at:
                raise ValueError('Unfinished bar')
            self.cash += net
            self.peak = max(self.peak,self.cash)
            if net < -EPS:
                self.losses += 1
                if self.losses >= 2 or self.ramp < 1:
                    self.ramp = .5
                if name.startswith('PAUSE') and self.losses == 3:
                    self.until = when + int(name[5:])*3600
                    self.losses = 0
            else:
                self.losses = 0
                if net > EPS:
                    self.ramp = min(1.,self.ramp+.25)
        if at < self.until:
            return None
        if name == 'TREND' and not self.regime.get(at,0.) >= .25:
            return None
        scale = 1.
        if name in ('HALF2','HALF3','RISK2') and self.losses >= int(name[-1]):
            scale = .5
        if name == 'DD':
            dd = 1-self.cash/self.peak
            scale = .5 if dd>=.06-EPS else .75 if dd>=.03-EPS else 1.
        if name == 'RAMP':
            scale = self.ramp
        return replace(PLAN,risk=PLAN.risk*scale,
                       limit=PLAN.limit*(1. if name=='RISK2' else scale))


def audit(book, name, regime, tape, stats, start, end, *, policy_factory=Policy, buy_stops=False):
    # Reconstruct each budget independently of candidate arrival times.
    settled = sorted((t['close_at']+900,t['at'],t['net']) for t in book)
    budgets, trace = {}, []
    k = 0
    policy = policy_factory(name,regime)
    for t in book:
        j = k
        while k<len(settled) and settled[k][0]<=t['at']:
            k += 1
        plan = policy(t['at'],settled[j:k])
        assert plan and (plan.risk,plan.limit)==(t['risk_cap'],t['exposure_cap'])
        budgets[t['at']] = plan.risk,plan.limit
    check(book,tape,asdict(PLAN),stats,trace=trace,budgets=budgets,buy_stops=buy_stops)
    h,_ = history(book,trace,start,end,stats)
    return h


def paired(delta, block, seed, count=10000):
    """Resample paired realized USD differences with the same days for all arms."""
    n = len(delta)
    draws = np.random.default_rng(seed).integers(n, size=(count,(n+block-1)//block))
    sums = np.cumsum(np.r_[0.,delta,delta[:block]])
    sizes = np.minimum(block,n-np.arange(draws.shape[1])*block)
    samples = (sums[draws+sizes]-sums[draws]).sum(axis=1)
    return dict(block=block,seed=seed,count=count,delta=round(float(delta.sum()),2),
                p05=round(float(np.quantile(samples,.05)),2),
                p95=round(float(np.quantile(samples,.95)),2))


def main(archive, model_file, old15, out):
    import xgboost
    if not __debug__:
        raise RuntimeError('Assertions required')
    ref = json.loads(REF.read_bytes())
    prev = json.loads(PRIOR.read_bytes())
    if ref['prior_sha'] != sha256(PRIOR.read_bytes()).hexdigest() or ref['plans']['M'] != asdict(PLAN):
        raise ValueError('Reference mismatch')
    for p in (archive,model_file,old15):
        if sha256(p.read_bytes()).hexdigest()!=prev['inputs'][p.name]:
            raise ValueError(p.name)
    params = json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB']
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    data = load(archive)
    h = sim.read_frame(data['H1'],3600)
    out.mkdir(parents=True,exist_ok=False)
    config = dict(version='5.9',plan=asdict(PLAN),arms=ARMS,prior_sha=sha256(REF.read_bytes()).hexdigest(),
                  inputs=prev['inputs'],xgboost=xgboost.__version__,source_sha=sha256(Path(__file__).read_bytes()).hexdigest())
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    for year,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = candidates(hourly,model,params)
        rows = rows[(rows.at_s>=start)&(rows.at_s<end)]
        regime = efficiency(hourly)
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(events):
            return {arm+'/'+c:replay(events,m,end,PLAN,policy=Policy(arm,regime))
                    for c,m in markets.items() for arm in ARMS}

        original = clean = simulate(rows)
        excluded = set()
        while True:
            bad = {t['at'] for _,book in clean.values() for t in book if t['gap']}
            if not bad:
                break
            if bad & excluded:
                raise ValueError('Gap exclusion did not converge')
            excluded.update(bad)
            clean = simulate(rows[~rows.at_s.isin(excluded)])
        metrics,ledger = {},{}
        for key,(s,book) in original.items():
            name,c = key.split('/')
            a = audit(book,name,regime,markets[c],s,start,end)
            if name=='BASE':
                if (a!=ref['history'][year]['M/'+c] or
                        fingerprint(book)!=prev[year]['paths'][ref['profiles']['M']+'/'+c]):
                    raise ValueError('Baseline mismatch '+year+c)
            s.update(reduced=sum(t['risk_cap']<PLAN.risk for t in book),positive=a['positive'],
                     months=a['months'],losses=a['losses'],drawdowns=a['drawdowns'],
                     final_underwater=a['final_underwater'],curve=a['curve'],
                     clean={f:clean[key][0][f] for f in ('net','cost','dd','dd_pct','n')})
            metrics[key],ledger[key] = s,book
            d = a['drawdowns']['largest_pct']
            print(year,key,s['n'],s['reduced'],s['cost'],s['net'],s['dd_pct'],
                  round(d['underwater'],1),round(d['from_low'],1),bool(d['recovered']),
                  s['clean']['net'],s['positive'],s['losses']['maximum'],flush=True)
        pnl = {key:daily_net(book,start,end) for key,book in ledger.items()}
        for key,s in metrics.items():
            arm,c = key.split('/')
            controls = ['BASE','HALF2'] if arm=='RAMP' else ['BASE']
            s['paired'] = {control:[paired(pnl[key]-pnl[control+'/'+c],block,590000+int(year)+block)
                                    for block in (7,28)] for control in controls}
        report[year] = dict(start=start,end=end,excluded=sorted(excluded),metrics=metrics,
                            ledger_sha=sim.save(out/(year+'-trades.json'),ledger))
    sim.save(out/'report.json',report)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
