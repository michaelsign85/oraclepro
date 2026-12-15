"""BTCUSD 5.6. One-factor sizing experiments on frozen Gen 5.5 signals and exits."""
from dataclasses import dataclass, replace, asdict
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END, weights
from gen52 import BASELINE, candidates, run_trade, daily_net
from gen53 import COSTS, pair_stats
from gen55 import load

PRIOR = BASELINE.with_name('quantlab-gen55-trailing.json')
TRAIL = (.50, .25, 900)


@dataclass(frozen=True)
class Plan:
    risk: float = .003
    limit: float = .25
    slots: int = 1
    same_side: bool = False

    def __post_init__(self):
        if not (0 < self.risk <= 1 and 0 < self.limit <= 1 and self.slots in (1, 2)):
            raise ValueError('Invalid plan')


PLANS = {
    'BASE': Plan(),
    **{f'R{n}': Plan(risk=n/10000) for n in (50, 100, 150, 200)},
    **{f'E{n}': Plan(limit=n/100) for n in (10, 50, 75, 100)},
    'TWO': Plan(slots=2),
    'SAME': Plan(slots=2, same_side=True),
}


def portfolio_dd(trades, tape):
    """Accumulate changes, never individual drawdowns. No partial exits here.

    Phases per bar: open, close or SL/TP execution, time exit after slippage.
    A trade contributes its realized P&L permanently after its last mark.
    """
    events = {}
    for t in trades:
        values = iter(t.pop('marks'))
        prev = 0.
        first, last = np.searchsorted(tape.times, [t['at'], t['close_at']])
        for i in range(first, last+1):
            if not np.isfinite(tape.quotes[i, 0]):
                continue
            count = 3 if i == last and t['legs'] and t['legs'][0]['reason'] in ('TIME','END') else 2
            for phase in range(count):
                value = next(values)
                key = 3*int(i) + phase
                events[key] = events.get(key, 0.) + (value-prev)
                prev = value
        if next(values, None) is not None or abs(prev-t['net']) > 1e-7:
            raise ValueError('Unreconciled equity path')
    equity = sim.CAPITAL + np.cumsum([0.] + [events[k] for k in sorted(events)])
    if abs(equity[-1]-sim.CAPITAL-sum(t['net'] for t in trades)) > 1e-6:
        raise ValueError('Balance mismatch')
    peak = np.maximum.accumulate(equity)
    return round(float(max(peak-equity)), 2), round(float(max(100*(peak-equity)/peak)), 3)


def replay(rows, tape, end, plan, *, policy=None, buy_exit=None, observations=None):
    if observations is not None and (not len(tape.times) or tape.times[-1]+tape.seconds!=end
                                    or not np.isfinite(tape.quotes[-1]).all()):
        raise ValueError('Missing current mark')
    tape = replace(tape, risk_rate=plan.risk, exposure_limit=plan.limit)
    active, trades = [], []
    balance = sim.CAPITAL
    tied = rows.at_s.duplicated(keep=False)
    blocked = dict(conflicts=int(tied.sum()), busy=0, direction=0, rejected=0, no_room=0)
    for r in rows.loc[~tied].itertuples():
        if observations is not None:
            observations[r.at_s]='filtro'
        # Only earlier completed bars may release a slot or fund a new entry.
        closed = [t for t in active if t['close_at'] < r.at_s]
        balance += sum(t['net'] for t in closed)
        active = [t for t in active if t['close_at'] >= r.at_s]
        budget = plan
        if policy is not None:
            # Pass only completed results. A policy cannot inspect future active exits.
            settled = sorted((t['close_at']+tape.seconds,t['at'],t['net']) for t in closed)
            budget = policy(r.at_s, settled)
            if budget is None:
                blocked['filtered'] = blocked.get('filtered',0)+1
                continue
            if budget.risk > plan.risk or budget.limit > plan.limit:
                raise ValueError('Policy exceeds original limits')
        if len(active) >= plan.slots:
            if observations is not None:
                observations[r.at_s]='sem vaga'
            blocked['busy'] += 1
            continue
        if plan.same_side and any(t['side'] != r.side for t in active):
            blocked['direction'] += 1
            continue
        index = int(np.searchsorted(tape.times, r.at_s))
        if index >= len(tape.times) or tape.times[index] != r.at_s:
            blocked['rejected'] += 1
            continue
        price, _, _, _, spread = tape.quotes[index]
        if not np.isfinite(price+spread):
            blocked['rejected'] += 1
            continue
        # Revalue both sides gross at the current quote. Do not net opposite tickets.
        used = sum(t['qty'] * (price if t['side'] == 1 else price+spread) for t in active)
        view = replace(tape, reserved=used, risk_rate=budget.risk, exposure_limit=budget.limit)
        trade = run_trade(view, r.at_s, r.side, r.atr, balance, end,
                          'ORIGINAL' if r.side == 1 else 'TRAIL', sell_trail=TRAIL,
                          buy_exit=buy_exit, observe=observations is not None)
        if trade is None:
            if observations is not None:
                observations[r.at_s]='limite de exposição, lote ou stop'
            if active and replace(view,reserved=0.).bracket(price,r.side,spread,r.atr,balance) is not None:
                blocked['no_room'] += 1
            else:
                blocked['rejected'] += 1
            continue
        gross = used + trade['qty']*trade['entry']
        unit = trade['risk']/trade['qty']
        limited = (balance*budget.limit-used)/trade['entry'] < balance*budget.risk/unit
        if trade['risk'] > balance*budget.risk+1e-7 or gross > balance*budget.limit+1e-7:
            raise ValueError('Entry budget exceeded')
        if policy is not None:
            trade.update(risk_cap=budget.risk, exposure_cap=budget.limit)
        trade.update(balance=balance, reserved=used, gross=gross, limited=bool(limited),
                     second=bool(active), opposite=any(t['side'] != r.side for t in active))
        trades.append(trade)
        if observations is not None:
            observations[r.at_s]='entrada virtual'
        active.append(trade)
    dd, dd_pct = portfolio_dd(trades, tape)
    if observations is not None:
        return dict(dd=dd,dd_pct=dd_pct),trades
    n = len(trades)
    legs = [t['legs'][0] for t in trades]
    frictions = {k:sum(l[k] for l in legs) for k in ('spread','commission','slippage','swap')}
    cost = frictions['spread'] + frictions['commission'] + frictions['slippage'] - frictions['swap']
    risk = [100*t['risk']/t['balance'] for t in trades]
    exposure = [100*t['gross']/t['balance'] for t in trades]
    net = sum(t['net'] for t in trades)
    overlaps = sum(t['second'] for t in trades)
    return dict(**blocked, n=n, dd=dd, dd_pct=dd_pct, net=round(net,2), cost=round(cost,2),
                buy=sum(t['side']==1 for t in trades), wins=sum(t['net']>1e-7 for t in trades),
                buy_net=round(sum(t['net'] for t in trades if t['side']==1),2),
                sell_net=round(sum(t['net'] for t in trades if t['side']==-1),2),
                avg_risk=round(sum(risk)/max(1,n),4), max_risk=round(max(risk,default=0),4),
                avg_exposure=round(sum(exposure)/max(1,n),3), max_exposure=round(max(exposure,default=0),3),
                avg_lot=round(sum(t['qty'] for t in trades)/max(1,n),5),
                avg_risk_usd=round(sum(t['risk'] for t in trades)/max(1,n),2),
                limited=sum(t['limited'] for t in trades), overlaps=overlaps,
                opposite=sum(t['opposite'] for t in trades),
                second_net=round(sum(t['net'] for t in trades if t['second']),2),
                gaps=sum(t['gap'] for t in trades), **{k:round(v,2) for k,v in frictions.items()}), trades


def compare(events, quotes, specs, start, end, prior, out, year, *, plans=PLANS):
    rows = events[(events.at_s >= start) & (events.at_s < end)]
    draws = weights((end-start)//86400)
    markets = {c: sim.Market.make(quotes, specs, 900, c=='stress') for c in COSTS}

    def simulate(subset):
        return {k+'/'+c:replay(subset, market, end, plan)
                for c,market in markets.items() for k,plan in plans.items()}

    original = clean = simulate(rows)
    excluded = set()
    while True:
        bad = {t['at'] for _, trades in clean.values() for t in trades if t['gap']}
        if not bad:
            break
        if excluded & bad:
            raise ValueError('Gap exclusion did not converge')
        excluded.update(bad)
        clean = simulate(rows[~rows.at_s.isin(excluded)])
    metrics, ledger, reference = {}, {}, {}
    for key, (s,trades) in original.items():
        k,c = key.split('/')
        pnl = draws @ daily_net(trades, start, end)
        if k == 'BASE':
            old = prior['A50D25/'+c]
            for field in ('net','cost','dd','dd_pct','n','buy','wins','gaps','buy_net','sell_net','swap'):
                if old[field] != s[field]:
                    raise ValueError((year,key,field,old[field],s[field]))
            reference[c] = pnl
        s['clean'] = {f:clean[key][0][f] for f in ('net','cost','dd','dd_pct','n')}
        s['p05'] = round(float(np.quantile(pnl,.05)),2)
        s['vs_base'] = pair_stats(pnl-reference[c])
        metrics[key], ledger[key] = s, trades
        print(year, key, *(s[f] for f in ('n','avg_risk','cost','net','dd','dd_pct','overlaps','limited')),
              s['clean']['net'], flush=True)
    return dict(metrics=metrics, excluded=sorted(excluded), start=start, end=end,
                ledger_sha=sim.save(out/(year+'-trades.json'),ledger))


def main(archive, model_file, old15, out, *, plans=PLANS, version='5.6', after_year=None):
    import xgboost
    prev = json.loads(PRIOR.read_text(encoding='utf8'))
    if tuple(prev['params']['A50D25']) != TRAIL[:2]:
        raise ValueError('Unexpected reference')
    for path in (archive, model_file, old15):
        if sha256(path.read_bytes()).hexdigest() != prev['sha256'][path.name]:
            raise ValueError(f'Wrong input: {path.name}')
    params = json.loads(BASELINE.read_text(encoding='utf8'))['models']['24-BUY-XGB']
    if params['sha256'] != prev['sha256'][model_file.name]:
        raise ValueError('Wrong calibration')
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    data = load(archive)
    h = sim.read_frame(data['H1'],3600)
    out.mkdir(parents=True,exist_ok=False)
    setup = dict(version=version, plans={k:asdict(p) for k,p in plans.items()}, trailing=TRAIL,
                 prior_sha=sha256(PRIOR.read_bytes()).hexdigest(), xgboost=xgboost.__version__,
                 inputs={p.name:prev['sha256'][p.name] for p in (archive,model_file,old15)})
    report = dict(**setup, config_sha=sim.save(out/'config.json',setup))
    for year, start, end, bars, old in (('2025', VALID, TEST, load(old15), 'extra'),
                                        ('2026', TEST, END, data['M15'], 'test')):
        hourly = h[h.index.as_unit('s').asi8 < end]
        report[year] = compare(candidates(hourly,model,params),sim.read_frame(bars,900),
                               data['specs'],start,end,prev[old],out,year,plans=plans)
        if after_year is not None:
            after_year(report, year, out)
    sim.save(out/'report.json',report)


if __name__ == '__main__':
    main(*(Path(p) for p in sys.argv[1:]))
