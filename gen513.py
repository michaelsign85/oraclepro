"""Gen 5.13. Offline XGBoost thresholds x BUY-only volatility targeting."""
from dataclasses import asdict
from hashlib import sha256
import csv
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END, FEATURES, Shorter
from gen52 import BASELINE, daily_net
from gen55 import load
from gen56 import replay
from gen59 import PLAN, audit, paired
from gen510 import COSTS
from gen510_check import returns, max_test
from gen512 import factors, build_context, Budget, MIN_ER, WINDOW, HISTORY

REF = BASELINE.with_name('quantlab-gen512-buy.json')
CUTS = (0, .5, .75, 1, 1.25, 1.5, 2)
INTENSITIES = (0,25,50,75,100)
MIN_BUYS = 40


def label(cut, pct):
    return f'E{int(round(cut*100))}V{pct}'


ARMS = {label(e,p):(e,p) for e in CUTS for p in INTENSITIES}
CONTROL = label(1,0)
PREVIOUS = {CONTROL:'XGB',label(1,100):'VOL_BUY'}


def scaled(k, pct):
    if not 0<k<=1 or not 0<=pct<=100:
        raise ValueError('Invalid scale')
    return k if pct==100 else 1-(1-k)*(pct/100)


def policy(name,context):
    return Budget('VOL_BUY',context)


def prepare(hourly,model,params,start,end):
    raw = sim.signals(hourly)
    raw['at_s'] = raw.index.as_unit('s').asi8
    data = raw.loc[(raw.at_s>=start)&(raw.at_s<end)&(
        ((raw.side==1)&(raw.rule=='TREND_4H')) | ((raw.side==-1)&(raw.rule=='BREAKOUT')))].copy()
    buy = data.side==1
    data['ev'] = 0.
    data.loc[buy,'ev'] = params['offset']+params['slope']*model.predict(data.loc[buy,FEATURES]).astype(float)
    if not np.isfinite(data.ev).all():
        raise ValueError('Invalid model output')
    return data


def threshold(data,cut):
    return data[(data.side==-1)|(data.ev>=cut)]


def select(metrics):
    """Only 2025 selects, with at least 40 executed buys under both costs."""
    ranking = {}
    for arm,(e,p) in ARMS.items():
        pair = [metrics[arm+'/'+c] for c in COSTS]
        if min(s['buy'] for s in pair)<MIN_BUYS or min(s['dd'] for s in pair)<=0:
            continue
        ranking[arm] = (min(s['net']/s['dd'] for s in pair),min(s['net'] for s in pair),
                        -p,-abs(e-1))
    if not ranking:
        raise ValueError('Insufficient trades')
    return dict(ratio=max(ranking,key=ranking.get),
                profit=max(ranking,key=lambda a:(ranking[a][1],ranking[a][0],*ranking[a][2:])))


def buckets(data,hourly,spec,end):
    """Label isolated, overlapping BUY proposals as in Gen 5.1, not as a portfolio."""
    market = Shorter(sim.Market.make(hourly,spec,3600,True),24)
    out = [[] for _ in range(len(CUTS)+1)]
    for r in data[data.side==1].itertuples():
        if r.at_s+86400>=end:
            continue
        tr = market.trade(r.at_s,1,r.atr,sim.CAPITAL,end)
        if tr and not tr['gap']:
            out[np.searchsorted(CUTS,r.ev,side='right')].append((r.ev,tr['net']))
    return [dict(n=len(v),pred=round(float(np.mean([e for e,x in v])),3) if v else None,
                 actual=round(float(np.mean([x for e,x in v])),3) if v else None,
                 wins=sum(x>0 for _,x in v)) for v in out]


def diagnostics(metrics,ledger,start,end,year):
    daily = {k:daily_net(v,start,end) for k,v in ledger.items()}
    for c in COSTS:
        rows = {a:metrics[a+'/'+c] for a in ARMS}
        deltas = np.column_stack([returns(rows[a])-returns(rows[CONTROL]) for a in [i for i in ARMS if i!=CONTROL]])
        for block in (7,28):
            p = max_test(deltas,block,513000+int(year)+block)
            for name,value in zip([i for i in ARMS if i!=CONTROL],p):
                rows[name]['p_adj_'+str(block)] = round(float(value),5)
        for a,s in rows.items():
            v = returns(s)
            s['t'] = round(float(v.mean()*np.sqrt(len(v))/v.std(ddof=1)),4)
            e,p = ARMS[a]
            controls = {CONTROL,label(e,0),label(1,p)}
            s['paired'] = {control:[paired(daily[a+'/'+c]-daily[control+'/'+c],b,513000+int(year)+b)
                                    for b in (7,28)] for control in sorted(controls)}
            s['delta_vs_xgb'] = round(s['net']-rows[CONTROL]['net'],2)
            s['delta_vs_unscaled'] = round(s['net']-rows[label(e,0)]['net'],2)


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
                        'avg_risk','avg_exposure','scaled','delta_vs_xgb','delta_vs_unscaled',
                        't','p_adj_7','p_adj_28')
                row = dict(year=year,cost_case=c,arm=arm,ev=ARMS[arm][0],intensity=ARMS[arm][1],sell=s['n']-s['buy'],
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
    config = dict(version='5.13',min_buys=MIN_BUYS,cuts=CUTS,intensities=INTENSITIES,er=MIN_ER,window=WINDOW,history=HISTORY,
                  plan=asdict(PLAN),arms=ARMS,prior_sha=sha256(REF.read_bytes()).hexdigest(),
                  inputs=ref['inputs'],xgboost=xgboost.__version__,source_sha=sha256(Path(__file__).read_bytes()).hexdigest())
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    for year,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        data_year = prepare(hourly,model,params,start,end)
        signed,scales = factors(hourly)
        rows = {e:threshold(data_year,e) for e in CUTS}
        buys = data_year[data_year.side==1]
        ev = dict(zip(buys.at_s,buys.ev))
        allowed = {e:build_context('XGB',r,signed,scales)[0] for e,r in rows.items()}
        scaled_maps = {p:{t:scaled(float(scales[t]),p) for t in ev} for p in INTENSITIES}
        contexts = {a:(allowed[e],scaled_maps[p]) for a,(e,p) in ARMS.items()}
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(excluded):
            events = {k:r.loc[~r.at_s.isin(excluded)] for k,r in rows.items()}
            return {a+'/'+c:replay(events[ARMS[a][0]],m,end,PLAN,policy=policy(a,contexts[a]))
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
            a = audit(book,name,contexts[name],markets[c],s,start,end,policy_factory=policy)
            if name in PREVIOUS:
                old = ref[year]['metrics'][PREVIOUS[name]+'/'+c]
                if any(s[k]!=old[k] for k in s) or any(a[k]!=old[k] for k in a):
                    raise ValueError('Control mismatch '+year+key)
            approved,multipliers = contexts[name]
            assert all(approved[t['at']]==t['side'] for t in book)
            for tr in book:
                if tr['side']==1:
                    tr['ev']=ev[tr['at']]
                    assert tr['ev']>=ARMS[name][0]
            s.update(eligible_buy=sum(side==1 for side in approved.values()),
                     eligible_sell=sum(side==-1 for side in approved.values()),
                     scaled=sum(t['side']==1 and multipliers[t['at']]<1. for t in book),
                     positive=a['positive'],months=a['months'],losses=a['losses'],
                     drawdowns=a['drawdowns'],final_underwater=a['final_underwater'],curve=a['curve'],
                     clean={f:clean[key][0][f] for f in ('net','cost','dd','dd_pct','n')})
            metrics[key],ledger[key] = s,book
        diagnostics(metrics,ledger,start,end,year)
        report[year] = dict(start=start,end=end,excluded=sorted(excluded),metrics=metrics,
                            bins=buckets(data_year,hourly,data['specs'],end),
                            ledger_sha=sim.save(out/(year+'-trades.json'),ledger))
        if year=='2025':
            report['selection']=select(metrics)
            report['selection_sha']=sim.save(out/'selection.json',dict(
                results=report[year],config_sha=report['config_sha'],selection=report['selection']))
        print(year,report['selection'],len(metrics),flush=True)
    sim.save(out/'report.json',report)
    write_trials(report,out)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
