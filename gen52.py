"""QuantLab 5.2. Offline, one BTCUSD position, frozen Gen 5.1 entry rules."""
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import FEATURES, VALID, TEST, END, weights

CONTROL = 'ORIGINAL'
ARMS = (CONTROL, 'BE', 'TRAIL', 'PARTIAL')
BASELINE = Path(__file__).resolve().parent/'docs/backtests/quantlab-gen51-deriv.json'
HOURS = {1:24, -1:12}
PRIOR = {1:'24/TREND_4H/BUY/XGB/', -1:'12/BREAKOUT/SELL/CONTROL/'}


def candidates(hourly, model, params):
    rows = sim.signals(hourly)
    buys = rows[(rows.side==1) & (rows.rule=='TREND_4H')].copy()
    buys['ev'] = params['offset'] + params['slope']*model.predict(buys[FEATURES]).astype(float)
    if not np.isfinite(buys.ev).all():
        raise ValueError('Invalid XGBoost predictions')
    buys = buys[buys.ev >= sim.CUTOFF]
    sells = rows[(rows.side==-1) & (rows.rule=='BREAKOUT')].copy()
    sells['ev'] = 0.
    import pandas as pd
    chosen = pd.concat([buys,sells]).sort_index(kind='stable')
    chosen['at_s'] = chosen.index.as_unit('s').asi8
    return chosen[chosen.at_s>=VALID]


def run_trade(m, at, side, atr, balance, end, arm, *, sell_gate=None, sell_trail=None,
              buy_exit=None, observe=False):
    if arm not in ARMS:
        raise ValueError(arm)
    i = int(np.searchsorted(m.times,at))
    if at>=end or i>=len(m.times) or m.times[i]!=at:
        return None
    opening, _, _, _, spr = m.quotes[i]
    if not math.isfinite(opening+spr):
        return None
    order = m.bracket(opening,side,spr,atr,balance)
    if order is None:
        return None
    entry, initial, target, qty, risk = order
    stop = initial
    distance = abs(entry-initial)
    activation, offset, cadence = 1., .5, m.seconds
    early = False
    if side == 1 and buy_exit is not None:
        if arm != CONTROL or m.seconds != 900:
            raise ValueError('BUY overrides require ORIGINAL M15')
        if buy_exit == 'BE50_EARLY':
            arm, activation, early = 'BE', .5, True
        elif buy_exit in ('BE50','BE75','BE100'):
            arm, activation = 'BE', int(buy_exit[2:])/100
        elif buy_exit == 'TRAIL':
            arm = 'TRAIL'
        elif buy_exit == 'EARLY':
            early = True
        else:
            raise ValueError(buy_exit)
    pending = False
    if side == -1 and arm == 'TRAIL' and sell_trail is not None:
        activation, offset, cadence = sell_trail
        if not (0 < activation < 1.5 and 0 < offset <= 1 and cadence > 0
                and cadence % m.seconds == 0):
            raise ValueError('Invalid SELL trailing parameters')
    trigger = round(entry+side*distance*activation,3)
    minimum = m.spec['point']*max(m.spec['trade_stops_level'],m.spec['trade_freeze_level'])
    rate = m.spec['swap_long' if side==1 else 'swap_short']
    # Gen 5 Market.make enforces a 0.01 step/minimum.
    half = int(round(qty*100))//2/100
    deadline = min(end,at+HOURS[side]*3600)
    marks, legs, updates = [], [], []
    remaining, locked, carry = qty, 0., 0.
    last = None
    gap = touched = False

    def fill(price, volume, reason):
        nonlocal remaining, locked, carry
        slip = 0. if reason in ('1R','TP') else m.slip
        price = price - side*slip
        swap = carry*volume/remaining
        net = side*(price-entry)*volume + swap - m.fee*volume
        legs.append(dict(time=t, reason=reason, price=price, volume=volume, net=net,
                         swap=swap, commission=m.fee*volume, spread=(spr+spread)*volume/2,
                         slippage=(m.slip+slip)*volume))
        locked += net
        carry -= swap
        remaining = round(remaining-volume,2)
        marks.append(mark(price))

    def mark(price):
        return locked + remaining*(side*(price-entry)-m.fee)+carry

    for j in range(i,len(m.times)):
        t = int(m.times[j])
        if t>=deadline:
            break
        opening, high, low, close, spread = m.quotes[j]
        if not math.isfinite(opening):
            gap = True
            continue
        if last is not None:
            carry += sim.rollover(last[0],t,last[1],remaining,rate,m.spec)
        last = t, close, spread
        add = 0. if side==1 else spread
        first = opening + add
        best = (high if side==1 else low)+add
        worst = (low if side==1 else high)+add
        current = close+add
        marks.append(mark(first))
        # The final observation supplies only an opening quote. No synthetic exit,
        # slippage, high/low, or trailing update until this candle is complete.
        if observe and j == len(m.times)-1:
            if legs or arm == 'PARTIAL' or t+m.seconds != end:
                raise ValueError('Observation requires a single full-size position')
            marks.append(mark(first))
            return dict(at=int(at),close_at=t,entry=entry,initial=initial,stop=stop,
                        target=target,trigger=trigger,qty=qty,side=side,risk=risk,
                        net=marks[-1],legs=[],updates=updates,gap=gap,marks=marks,
                        touched=touched,pending=pending,carry=carry)
        if pending:
            # An existing protective order has priority on an opening gap.
            if first >= target:
                fill(target,remaining,'TP')
            else:
                fill(first,remaining,'SL' if first <= stop else 'EARLY')
            break
        # An open beyond a limit is observed before either extreme. Otherwise
        # stop has priority when both levels are touched inside the same bar.
        hit = side*(best-trigger)>=-1e-8
        first_hit = side*(first-trigger)>=-1e-8
        stop_hit = side*(worst-stop)<=1e-8
        if hit and (first_hit or not stop_hit):
            touched = True
            if arm=='PARTIAL' and not legs and half>0:
                fill(trigger,half,'1R')
        if side*(first-target)>=-1e-8:
            fill(target,remaining,'TP')
            break
        if stop_hit:
            px = min(first,stop) if side==1 else max(first,stop)
            fill(px,remaining,arm if updates else 'SL')
            break
        if side*(best-target)>=-1e-8:
            fill(target,remaining,'TP')
            break
        marks.append(mark(current))
        if t+m.seconds>=deadline:
            fill(current,remaining,'END' if deadline<at+HOURS[side]*3600 else 'TIME')
            break
        # Changes start on the NEXT bar. Approved only at a completed close.
        if early and j >= i+2:
            pending = (current <= entry-.5*distance and
                       current < m.quotes[j-1,3] < m.quotes[j-2,3])
        if (t + m.seconds) % cadence:
            continue
        if arm not in ('BE','TRAIL') or (not updates and side*(current-trigger)<-1e-8):
            continue
        # Gate only the initial activation. Never loosen an existing stop.
        if (side == -1 and arm == 'TRAIL' and not updates and sell_gate is not None
                and not sell_gate(t + m.seconds)):
            continue
        if arm=='BE':
            # Entry spread and entry slip are already in the fill price.
            required = m.fee+m.slip-carry/remaining
            proposed = round(entry+side*math.ceil(required*1000-1e-8)/1000,3)
        else:
            proposed = round(current-side*distance*offset,3)
        if side*(proposed-stop)>1e-8 and side*(current-proposed)>=minimum-1e-8:
            stop = proposed
            updates.append([t,stop])
    if remaining:
        # Never backdate an exit at the start of an unknown gap.
        raise ValueError(f'Missing deadline quote at {deadline}')
    assert abs(sum(l['volume'] for l in legs)-qty)<1e-8
    assert abs(locked-marks[-1])<1e-7
    return dict(at=int(at), close_at=t, entry=entry, initial=initial, stop=stop,
                target=target, trigger=trigger, qty=qty, side=side, risk=risk, net=locked,
                legs=legs, updates=updates, gap=gap, marks=marks, touched=touched)


def replay(events, tape, end, arm, *, sell_arm=None, sell_gate=None, sell_trail=None):
    trades = []
    capital = sim.CAPITAL
    free = 0
    equity = [capital]
    tied = events.at_s.duplicated(keep=False)
    counts = dict(conflict=int(tied.sum()), occupied=0, skipped=0)
    for r in events.loc[~tied].itertuples():
        if r.at_s<free:
            counts['occupied'] += 1
            continue
        exit_rule = sell_arm if r.side == -1 and sell_arm is not None else arm
        tr = run_trade(tape,r.at_s,r.side,r.atr,capital,end,exit_rule,
                       sell_gate=sell_gate,sell_trail=sell_trail)
        if not tr:
            counts['skipped'] += 1
            continue
        equity.extend(capital+x for x in tr.pop('marks'))
        free = tr['close_at']+tape.seconds
        capital += tr['net']
        trades.append(tr)
    peak = np.maximum.accumulate(equity)
    dd = peak-np.asarray(equity)
    legs = [l for t in trades for l in t['legs']]
    friction = {k:sum(float(l[k]) for l in legs) for k in ('spread','slippage','commission','swap')}
    cost = friction['commission']+friction['slippage']+friction['spread']-friction['swap']
    changed = [t for t in trades if t['updates'] or len(t['legs'])==2]
    out = dict(**counts,n=len(trades),buy=sum(t['side']==1 for t in trades),
               buy_net=round(sum(t['net'] for t in trades if t['side']==1),2),
               sell_net=round(sum(t['net'] for t in trades if t['side']==-1),2),
               wins=sum(t['net']>1e-7 for t in trades),
               gaps=sum(t['gap'] for t in trades),changed=len(changed),
               stopped=sum(t['legs'][-1]['reason'] in ('BE','TRAIL') for t in trades),
               unsplit=sum(t['qty']==.01 and t['touched'] for t in trades),
               dd=round(float(dd.max()),2),dd_pct=round(float((dd/peak).max()*100),3),
               cost=round(cost,2),net=round(capital-sim.CAPITAL,2),
               **{k:round(v,2) for k,v in friction.items()})
    if trades:
        out['without_best'] = round(capital-sim.CAPITAL-max(t['net'] for t in trades),2)
    return out,trades


def daily_net(trades,start,end):
    net = np.zeros((end-start)//86400)
    for tr in trades:
        for leg in tr['legs']:
            net[(leg['time']-start)//86400] += leg['net']
    return net


def compare(rows, quotes, specs, start, end, step, ref, output, period):
    subset = rows[(rows.at_s>=start)&(rows.at_s<end)]
    draws = weights((end-start)//86400)
    metrics, ledger = {}, {}
    for cost in ('base','stress'):
        market = sim.Market.make(quotes,specs,step,cost=='stress')
        if period in ('test','validation'):
            for side in (1,-1):
                solo,_ = replay(subset[subset.side==side],market,end,CONTROL)
                prior = ref[period][PRIOR[side]+cost]
                for k in ('n','wins','dd','net','cost','swap','gaps'):
                    if solo[k]!=prior[k]:
                        raise ValueError(f'Gen 5.1 mismatch: {period}, {side}, {cost}, {k}, {solo[k]}, {prior[k]}')
        for arm in ARMS:
            key = arm+'/'+cost
            s,trades = replay(subset,market,end,arm)
            daily = daily_net(trades,start,end)
            pnl = draws @ daily
            if arm==CONTROL:
                reference = pnl
                base_entries = {t['at']:t for t in trades}
            shared = [t for t in trades if t['at'] in base_entries]
            s.update(common=len(shared),
                     common_delta=round(sum(t['net']-base_entries[t['at']]['net'] for t in shared),2),
                     p05=round(float(np.quantile(pnl,.05)),2),
                     delta05=round(float(np.quantile(pnl-reference,.05)),2),
                     delta95=round(float(np.quantile(pnl-reference,.95)),2))
            metrics[key] = s
            ledger[key] = trades
            print(period,key,s['n'],s['cost'],s['net'],s['dd'],s['p05'],s['delta05'],flush=True)
    sim.save(output/(period+'-trades.json'),ledger)
    return metrics


def eligible(validation):
    accepted = []
    for arm in ARMS:
        for cost in ('base','stress'):
            m = validation[arm+'/'+cost]
            if (m['n']<30 or m['gaps'] or m['net']<=0 or m['dd']>500 or m['p05']<=0
                    or (arm!=CONTROL and m['delta05']<=0)):
                break
        else:
            accepted.append(arm)
    return max(accepted,key=lambda a:validation[a+'/stress']['net'],default='CASH')


def main(archive, model_path, output):
    import xgboost
    ref = json.loads(BASELINE.read_text(encoding='utf8'))
    params = ref['models']['24-BUY-XGB']
    if (sha256(archive.read_bytes()).hexdigest()!=ref['archive_sha']
            or sha256(model_path.read_bytes()).hexdigest()!=params['sha256']):
        raise ValueError('Expected the Gen 5.1 archive and 24h BUY model')
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_path))
    data = json.loads(gzip.decompress(archive.read_bytes()))
    hourly = sim.read_frame(data['H1'],3600)
    quarter = sim.read_frame(data['M15'],900)
    specs = data['specs']
    output.mkdir(parents=True,exist_ok=False)
    old = hourly[hourly.index.as_unit('s').asi8<TEST]
    val = compare(candidates(old,model,params),old,specs,VALID,TEST,3600,ref,output,'validation')
    gate = dict(version='5.2', model_sha=params['sha256'], archive_sha=ref['archive_sha'],
                validation=val, choice=eligible(val), xgboost=xgboost.__version__)
    gate_hash = sim.save(output/'gate.json',gate)
    print('Frozen',gate['choice'],flush=True)
    rows = candidates(hourly,model,params)
    test = compare(rows,quarter,specs,TEST,END,900,ref,output,'test')
    sensitivity = compare(rows,hourly,specs,TEST,END,3600,ref,output,'hourly')
    sim.save(output/'report.json',dict(**gate,gate_sha=gate_hash,test=test,hourly=sensitivity))


def extra_validation(archive, model_path, m15_path, output):
    """Optional 2025 cadence check. Never changes the original selection."""
    import xgboost
    report = json.loads((output/'report.json').read_text())
    reference = json.loads(BASELINE.read_text(encoding='utf8'))
    if (sha256(archive.read_bytes()).hexdigest()!=report['archive_sha']
            or sha256(model_path.read_bytes()).hexdigest()!=report['model_sha']):
        raise ValueError('Missing original files')
    src = json.loads(gzip.decompress(archive.read_bytes()))
    h = sim.read_frame(src['H1'],3600)
    old = h[h.index.as_unit('s').asi8<TEST]
    m = sim.read_frame(json.loads(gzip.decompress(m15_path.read_bytes())),900)
    before = sim.read_frame(src['M15'],900)
    match = old.open.dropna().index.intersection(m.open.dropna().index)
    overlap = before.dropna().index.intersection(m.dropna().index)
    if len(match)<8700 or len(overlap)<400 or not np.allclose(
            old.open.loc[match],m.open.loc[match],rtol=0,atol=.001):
        raise ValueError('M15/H1 alignment failed')
    if not np.array_equal(before.loc[overlap].values,m.loc[overlap].values):
        raise ValueError('Overlapping M15 bars disagree')
    if int(m.index[0].timestamp())>=VALID or int(m.index[-1].timestamp())+900!=TEST:
        raise ValueError('Incomplete year')
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_path))
    rows = candidates(old,model,reference['models']['24-BUY-XGB'])
    report['extra'] = compare(rows,m,src['specs'],VALID,TEST,900,reference,output,'extra')
    report['m15_2025'] = dict(sha256=sha256(m15_path.read_bytes()).hexdigest(),
                               matches=len(match), overlap=len(overlap), gaps=int(m.close.isna().sum()))
    print(report['m15_2025'])
    sim.save(output/'report.json',report)


if __name__=='__main__':
    if len(sys.argv)==5:
        extra_validation(*(Path(p) for p in sys.argv[1:]))
    else:
        main(*(Path(p) for p in sys.argv[1:]))
