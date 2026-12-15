"""BTCUSD 5.12. Offline BUY ablation and independent volatility sizing."""
from dataclasses import asdict, replace
from hashlib import sha256
import csv
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END
from gen52 import BASELINE, candidates, daily_net
from gen55 import load
from gen56 import replay
from gen59 import PLAN, Policy, audit, paired
from gen510 import COSTS
from gen510_check import returns, max_test

REF = BASELINE.with_name('quantlab-gen511-sell.json')
ARMS = ('XGB','TECH','TECH_UP','XGB_UP','SELL_ONLY','VOL','VOL_BUY','VOL_SELL')
VOL_SIDES = {'VOL':(1,-1),'VOL_BUY':(1,),'VOL_SELL':(-1,)}
MIN_ER = .20
WINDOW = 24
HISTORY = 30*24


def factors(hourly):
    """At t only closes through t-1. No overlap of current and reference windows."""
    close = hourly.close.shift()
    change = close.diff(WINDOW)
    length = close.diff().abs().rolling(WINDOW).sum()
    signed = change / length.where(length>0)
    vol = np.log(close).diff().rolling(WINDOW).std(ddof=1)
    target = vol.shift(WINDOW).rolling(HISTORY,min_periods=HISTORY*9//10).median()
    # An unavailable history, a zero target or zero realized vol never increases exposure.
    scale = (target/vol.where(vol>0)).where(target>0).clip(upper=1.).fillna(1.)
    ts = hourly.index.as_unit('s').asi8
    return dict(zip(ts,signed)),dict(zip(ts,scale))


def sets(hourly,model,params,start,end):
    xgb = candidates(hourly,model,params)
    xgb = xgb[(xgb.at_s>=start)&(xgb.at_s<end)]
    raw = sim.signals(hourly)
    tech = raw[((raw.side==1)&(raw.rule=='TREND_4H')) |
               ((raw.side==-1)&(raw.rule=='BREAKOUT'))].copy()
    tech['at_s'] = tech.index.as_unit('s').asi8
    tech = tech[(tech.at_s>=start)&(tech.at_s<end)]
    sell = xgb[xgb.side==-1]
    assert list(sell.at_s)==list(tech[tech.side==-1].at_s)
    assert set(xgb[xgb.side==1].at_s)<=set(tech[tech.side==1].at_s)
    return dict(XGB=xgb,TECH=tech,TECH_UP=tech,XGB_UP=xgb,SELL_ONLY=sell,VOL=xgb,VOL_BUY=xgb,VOL_SELL=xgb)


def eligible(name,side,er):
    if side==-1:
        return abs(er)>=MIN_ER
    if name=='SELL_ONLY':
        return False
    return name not in ('TECH_UP','XGB_UP') or er>=MIN_ER


def build_context(name,rows,signed,scales):
    # Same-hour conflicts are discarded by the common simulator.
    valid = rows.loc[~rows.at_s.duplicated(keep=False)]
    allowed = {r.at_s:r.side for r in valid.itertuples()
               if eligible(name,r.side,signed.get(r.at_s,np.nan))}
    return allowed, scales


class Budget:
    def __init__(self,name,context):
        self.name = name
        self.allowed,self.scales = context
        self.manager = Policy('HALF3',{})

    def __call__(self,at,settled):
        budget = self.manager(at,settled)
        if at not in self.allowed:
            return None
        if self.allowed[at] not in VOL_SIDES.get(self.name,()):
            return budget
        k = float(self.scales[at])
        if not 0 < k <= 1:
            raise ValueError('Invalid volatility scale')
        return replace(budget,risk=budget.risk*k,limit=budget.limit*k)


def diagnostics(metrics,ledger,start,end,year):
    daily = {k:daily_net(v,start,end) for k,v in ledger.items()}
    for c in COSTS:
        rows = {a:metrics[a+'/'+c] for a in ARMS}
        deltas = np.column_stack([returns(rows[a])-returns(rows['XGB']) for a in ARMS[1:]])
        for block in (7,28):
            p = max_test(deltas,block,512000+int(year)+block)
            for name,value in zip(ARMS[1:],p):
                rows[name]['p_adj_'+str(block)] = round(float(value),5)
        for a,s in rows.items():
            v = returns(s)
            s['t'] = round(float(v.mean()*np.sqrt(len(v))/v.std(ddof=1)),4)
            controls = {'XGB','SELL_ONLY'}
            if a=='TECH_UP':
                controls.add('TECH')
            s['paired'] = {control:[paired(daily[a+'/'+c]-daily[control+'/'+c],b,512000+int(year)+b)
                                    for b in (7,28)] for control in sorted(controls)}
            s['delta_vs_xgb'] = round(s['net']-rows['XGB']['net'],2)
            s['delta_vs_sell_only'] = round(s['net']-rows['SELL_ONLY']['net'],2)


def write_trials(report,out):
    trials = []
    for year in ('2025','2026'):
        for c in COSTS:
            for arm in ARMS:
                s = report[year]['metrics'][arm+'/'+c]
                z = s['drawdowns']['largest_pct']
                w = s['drawdowns']['longest']
                cols = ('eligible_buy','eligible_sell','conflicts','n','buy','buy_net','sell_net',
                        'cost','spread','slippage','commission','swap','net','dd','dd_pct',
                        'avg_risk','avg_exposure','scaled','delta_vs_xgb','delta_vs_sell_only',
                        't','p_adj_7','p_adj_28')
                row = dict(year=year,cost_case=c,arm=arm,sell=s['n']-s['buy'],
                           **{k:s.get(k,'') for k in cols},days_peak=z['underwater'],
                           recovered=int(z['recovered'] is not None),days_low=z['from_low'],
                           longest=w['underwater'],longest_open=int(w['recovered'] is None),
                           clean_net=s['clean']['net'])
                trials.append(row)
    with (out/'trials.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=trials[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(trials)


def main(archive, model_file, old15, out):
    import xgboost
    if not __debug__:
        raise RuntimeError('Assertions required')
    ref = json.loads(REF.read_bytes())
    if ref['plan']!=asdict(PLAN):
        raise ValueError('Reference mismatch')
    for p in (archive,model_file,old15):
        if sha256(p.read_bytes()).hexdigest()!=ref['inputs'][p.name]:
            raise ValueError(p.name)
    params = json.loads(BASELINE.read_bytes())['models']['24-BUY-XGB']
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    data = load(archive)
    h = sim.read_frame(data['H1'],3600)
    out.mkdir(parents=True,exist_ok=False)
    config = dict(version='5.12',exploratory=['VOL_BUY','VOL_SELL'],er=MIN_ER,window=WINDOW,history=HISTORY,
                  plan=asdict(PLAN),arms=ARMS,prior_sha=sha256(REF.read_bytes()).hexdigest(),
                  inputs=ref['inputs'],xgboost=xgboost.__version__,source_sha=sha256(Path(__file__).read_bytes()).hexdigest())
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    for year,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = sets(hourly,model,params,start,end)
        signed,scales = factors(hourly)
        contexts = {a:build_context(a,rows[a],signed,scales) for a in ARMS}
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(excluded):
            events = {k:r.loc[~r.at_s.isin(excluded)] for k,r in rows.items()}
            return {a+'/'+c:replay(events[a],m,end,PLAN,policy=Budget(a,contexts[a]))
                    for c,m in markets.items() for a in ARMS}

        excluded = set()
        original = clean = simulate(excluded)
        while True:
            bad = {t['at'] for _,book in clean.values() for t in book if t['gap']}
            if not bad:
                break
            if bad & excluded:
                raise ValueError('Gap exclusion did not converge')
            excluded.update(bad)
            clean = simulate(excluded)
        metrics,ledger = {},{}
        for key,(s,book) in original.items():
            name,c = key.split('/')
            a = audit(book,name,contexts[name],markets[c],s,start,end,policy_factory=Budget)
            if name=='XGB':
                old = ref[year]['metrics']['HALF3_20/'+c]
                if any(s[k]!=old[k] for k in s) or any(a[k]!=old[k] for k in a):
                    raise ValueError('Control mismatch '+year+key)
            allowed = contexts[name][0]
            assert all(allowed[t['at']]==t['side'] for t in book)
            s.update(eligible_buy=sum(side==1 for side in allowed.values()),
                     eligible_sell=sum(side==-1 for side in allowed.values()),
                     scaled=sum(t['side'] in VOL_SIDES.get(name,()) and scales[t['at']]<1. for t in book),
                     positive=a['positive'],months=a['months'],losses=a['losses'],
                     drawdowns=a['drawdowns'],final_underwater=a['final_underwater'],curve=a['curve'],
                     clean={f:clean[key][0][f] for f in ('net','cost','dd','dd_pct','n')})
            metrics[key],ledger[key] = s,book
            print(year,key,s['n'],s['buy'],s['cost'],s['net'],s['dd_pct'],flush=True)
        diagnostics(metrics,ledger,start,end,year)
        report[year] = dict(start=start,end=end,excluded=sorted(excluded),metrics=metrics,
                            ledger_sha=sim.save(out/(year+'-trades.json'),ledger))
    sim.save(out/'report.json',report)
    write_trials(report,out)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
