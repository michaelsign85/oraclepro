"""Offline BTCUSD Gen 5.10. Cross H1 efficiency thresholds with frozen management rules."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import gen5 as sim
from gen51 import VALID, TEST, END
from gen52 import BASELINE, candidates, daily_net
from gen55 import load
from gen56 import replay
from gen59 import PLAN, Policy, efficiency, audit, paired

REF = BASELINE.with_name('quantlab-gen59-moderada.json')
LEVELS = (0, 10, 15, 20, 25, 30, 35, 40)
MANAGERS = ('BASE','RAMP','HALF3')
ARMS = {f'{manager}_{level}':(manager,level) for manager in MANAGERS for level in LEVELS}
# Additional diagnostics after seeing the main grid. Never used for selection.
SIDES = {f'{m}_20{label}':side for m in MANAGERS for label,side in [('B',1),('S',-1)]}
ARMS.update({key:(key.split('_')[0],20) for key in SIDES})
CONTROLS = {'BASE_0':'BASE','HALF3_0':'HALF3','RAMP_0':'RAMP','BASE_25':'TREND'}
COSTS = ('base','stress')


class Filter:
    def __init__(self, name, regime):
        manager, self.level = ARMS[name]
        self.manager = Policy(manager,regime)
        self.regime = regime

    def __call__(self, at, settled):
        # Even filtered signals must consume the earlier completed trades.
        plan = self.manager(at,settled)
        if self.level and not self.regime.get(at,0.) >= self.level/100:
            return None
        return plan


def choose(metrics, manager, *, levels=LEVELS):
    """2025 only. Maximize worst net / dollar DD across costs, with trade floor."""
    def score(level):
        rows = [metrics[f'{manager}_{level}/{c}'] for c in COSTS]
        if min(s['n'] for s in rows)<80 or min(s['dd'] for s in rows)<=0:
            return (-float('inf'),-level)
        return (min(s['net']/s['dd'] for s in rows),-level)
    best = max(levels,key=score)
    if score(best)[0] == -float('inf'):
        raise ValueError('No eligible configuration')
    return best


def directional(regime, rows):
    # Conflicting same-hour proposals will be excluded by replay before filtering.
    return {side:{t:(regime.get(t,0.) if s==side else 1.) for t,s in zip(rows.at_s,rows.side)}
            for side in (1,-1)}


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
    config = dict(version='5.10',exploratory=SIDES,min_trades=80,criterion='min_net_over_dd_usd',plan=asdict(PLAN),arms=ARMS,prior_sha=sha256(REF.read_bytes()).hexdigest(),
                  inputs=ref['inputs'],xgboost=xgboost.__version__,source_sha=sha256(Path(__file__).read_bytes()).hexdigest())
    report = dict(**config,config_sha=sim.save(out/'config.json',config))
    for year,start,end,bars in [('2025',VALID,TEST,load(old15)),('2026',TEST,END,data['M15'])]:
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = candidates(hourly,model,params)
        rows = rows[(rows.at_s>=start)&(rows.at_s<end)]
        regime = efficiency(hourly)
        split = directional(regime,rows)
        filters = {k:split[SIDES[k]] if k in SIDES else regime for k in ARMS}
        frame = sim.read_frame(bars,900)
        markets = {c:sim.Market.make(frame,data['specs'],900,c=='stress') for c in COSTS}

        def simulate(events):
            return {arm+'/'+c:replay(events,m,end,PLAN,policy=Filter(arm,filters[arm]))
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
            a = audit(book,name,filters[name],markets[c],s,start,end,policy_factory=Filter)
            if name in CONTROLS:
                old = ref[year]['metrics'][CONTROLS[name]+'/'+c]
                if any(s[k]!=old[k] for k in s) or any(a[k]!=old[k] for k in a):
                    raise ValueError('Control mismatch '+year+key)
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
            manager,level = ARMS[arm]
            controls = sorted({'BASE_0',manager+'_0','BASE_'+str(level)})
            if arm in SIDES:
                controls.append(manager+'_20')
            s['paired'] = {control:[paired(pnl[key]-pnl[control+'/'+c],block,590000+int(year)+block)
                                    for block in (7,28)] for control in controls}
        report[year] = dict(start=start,end=end,excluded=sorted(excluded),metrics=metrics,
                            ledger_sha=sim.save(out/(year+'-trades.json'),ledger))
        if year=='2025':
            report['selection'] = {m:choose(metrics,m) for m in MANAGERS}
            report['selection_sha'] = sim.save(out/'selection.json',dict(
                selection=report['selection'],config_sha=report['config_sha'],training=report['2025']))
    sim.save(out/'report.json',report)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
