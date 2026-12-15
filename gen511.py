"""Offline BTCUSD Gen 5.11. Test SELL efficiency with two frozen sizing rules."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END
from gen52 import BASELINE, candidates, daily_net
from gen55 import load
from gen56 import replay
from gen59 import PLAN, efficiency, audit, paired

from gen510 import COSTS, Filter, choose, directional

REF = BASELINE.with_name('quantlab-gen510-h1.json')
LEVELS = (0, 15, 20, 25, 30)
MANAGERS = ('RAMP','HALF3')
ARMS = {f'{m}_{h}':(m,h) for m in MANAGERS for h in LEVELS}
CONTROLS = {f'{m}_{h}':f'{m}_{h}'+('S' if h else '') for m in MANAGERS for h in (0,20)}


def verify_filter(hourly, rows, sell):
    """Independently reconstruct allowed sides from 25 fully closed hourly prices."""
    times = hourly.index.as_unit('s').asi8
    prices = hourly.close.to_numpy()
    unique = rows.loc[~rows.at_s.duplicated(keep=False)]
    expected = {h:set() for h in LEVELS}
    for r in unique.itertuples():
        i = np.searchsorted(times,r.at_s)
        path = prices[max(0,i-25):i]
        ratio = 0.
        if len(path)==25 and np.isfinite(path).all():
            length = sum(abs(b-a) for a,b in zip(path,path[1:]))
            if length:
                ratio = abs(path[-1]-path[0])/length
        for h in LEVELS:
            allowed = r.side == 1 or not h or ratio >= h/100
            assert allowed == (not h or sell[r.at_s]>=h/100)
            if allowed:
                expected[h].add((int(r.at_s),int(r.side)))
    return expected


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
    config = dict(version='5.11',filter_side='SELL',min_trades=80,criterion='min_net_over_dd_usd',plan=asdict(PLAN),arms=ARMS,prior_sha=sha256(REF.read_bytes()).hexdigest(),
                  inputs=ref['inputs'],xgboost=xgboost.__version__,source_sha=sha256(Path(__file__).read_bytes()).hexdigest())
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    for year,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = candidates(hourly,model,params)
        rows = rows[(rows.at_s>=start)&(rows.at_s<end)]
        regime = efficiency(hourly)
        sell = directional(regime,rows)[-1]
        expected = verify_filter(hourly,rows,sell)
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(events):
            return {arm+'/'+c:replay(events,m,end,PLAN,policy=Filter(arm,sell))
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
            a = audit(book,name,sell,markets[c],s,start,end,policy_factory=Filter)
            if name in CONTROLS:
                old = ref[year]['metrics'][CONTROLS[name]+'/'+c]
                if any(s[k]!=old[k] for k in s) or any(a[k]!=old[k] for k in a):
                    raise ValueError('Control mismatch '+year+key)
            allowed = expected[ARMS[name][1]]
            assert all((t['at'],t['side']) in allowed for t in book)
            s.update(eligible_buy=sum(side==1 for _,side in allowed),
                     eligible_sell=sum(side==-1 for _,side in allowed),
                     reduced=sum(t['risk_cap']<PLAN.risk for t in book),positive=a['positive'],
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
            manager,level = ARMS[arm]
            other = 'HALF3' if manager=='RAMP' else 'RAMP'
            controls = sorted({manager+'_0', manager+'_20', other+'_'+str(level)})
            s['paired'] = {control:[paired(pnl[key]-pnl[control+'/'+c],block,590000+int(year)+block)
                                    for block in (7,28)] for control in controls}
        report[year] = dict(start=start,end=end,excluded=sorted(excluded),metrics=metrics,
                            ledger_sha=sim.save(out/(year+'-trades.json'),ledger))
        if year=='2025':
            report['selection'] = {m:choose(metrics,m,levels=LEVELS) for m in MANAGERS}
            report['selection_sha'] = sim.save(out/'selection.json',dict(
                selection=report['selection'],config_sha=report['config_sha'],training=report['2025']))
    sim.save(out/'report.json',report)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
