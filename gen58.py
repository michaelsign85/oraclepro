"""BTCUSD 5.8: historical equity, losses and paired moving-block bootstrap. Offline."""
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from itertools import groupby, permutations, product
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen55 import load
from gen56_audit import check

PRIOR = Path(__file__).resolve().parent / 'docs/backtests/quantlab-gen57-combinacoes.json'
PROFILES = {'C':'R150E25P2', 'M':'R200E50P2', 'A':'R200E75P2'}
YEARS = ('2025','2026')
COSTS = ('base','stress')
DAY = 86400
EPS = 1e-7
PATHS = 10000
SEED = 580015
# Column indices in each daily observation.
RET, HIGH, LOW, DD, PREFIX, SUFFIX, STREAK, ALL_LOSS = range(8)


def utc(t):
    return datetime.fromtimestamp(int(t),timezone.utc)


def money(value):
    return round(float(value),2)


def days(seconds):
    return round(float(seconds)/DAY,3)


def loss_runs(ordered):
    runs, current = [], []
    for t in ordered:
        if t['net'] < -EPS:
            current.append(t)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    return runs


def describe_run(run):
    if not run:
        return dict(n=0,loss=0.,start=None,end=None)
    return dict(n=len(run),loss=money(-sum(t['net'] for t in run)),start=run[0]['close_at'],
                end=run[-1]['close_at'],buy=sum(t['side']==1 for t in run))


def streaks(ordered):
    runs = loss_runs(ordered)
    longest = max(runs,key=lambda r:(len(r),-sum(t['net'] for t in r)),default=[])
    worst = min(runs,key=lambda r:sum(t['net'] for t in r),default=[])
    # No tick order within a bar. Bound the longest run over all tied exit orders.
    groups = [list(g) for _,g in groupby(ordered,key=lambda t:t['close_at'])]
    bounds = []
    for groups_order in product(*(permutations(g) for g in groups)):
        possible = [t for g in groups_order for t in g]
        bounds.append(max(map(len,loss_runs(possible)),default=0))
    return dict(longest=describe_run(longest),worst=describe_run(worst),
                ambiguous=sum(len(g)>1 for g in groups),minimum=min(bounds),maximum=max(bounds),
                three_plus=sum(len(x)>=3 for x in runs), five_plus=sum(len(x)>=5 for x in runs))


def drawdowns(points, end):
    """Use the last high before a decline and first recovery of that high."""
    top_at, top = points[0]
    active = None
    episodes = []

    def finish(when):
        elapsed = when if when is not None else end
        bottom = active['trough']
        episodes.append(dict(peak=top_at,trough=bottom,recovered=when,
                             peak_value=money(top),trough_value=money(active['low']),
                             depth=money(top-active['low']),pct=round(100*(1-active['low']/top),4),
                             underwater=days(elapsed-top_at),from_low=days(elapsed-bottom),
                             _depth=top-active['low'],_pct=1-active['low']/top))

    for at,value in points[1:]:
        if value >= top-EPS:
            if active is not None:
                finish(at)
                active = None
            top_at,top = at,max(value,top)
        elif active is None or value < active['low']-EPS:
            active = dict(trough=at,low=value)
    if active is not None:
        finish(None)
    if not episodes:
        return dict(deepest=None,largest_pct=None,longest=None,ongoing=None)
    result = dict(deepest=max(episodes,key=lambda e:e['_depth']),
                  largest_pct=max(episodes,key=lambda e:e['_pct']),
                  longest=max(episodes,key=lambda e:e['underwater']),
                  ongoing=episodes[-1] if active is not None else None)
    for e in episodes:
        del e['_depth'],e['_pct']
    return result


def observation(values, trades):
    """Gross factors relative to last close, preserving all intraday DD information."""
    a = np.asarray(values,dtype=float)
    if a.min() <= 0:
        raise ValueError('Nonpositive historical equity')
    losses = [t['net'] < -EPS for t in trades]
    prefix = next((i for i,v in enumerate(losses) if not v),len(losses))
    suffix = next((i for i,v in enumerate(reversed(losses)) if not v),len(losses))
    return [a[-1]/a[0],a.max()/a[0],a.min()/a[0],max(1-a/np.maximum.accumulate(a)),
            prefix,suffix,max(map(len,loss_runs(trades)),default=0),int(all(losses))]


def history(book, trace, start, end, ref):
    ordered = sorted(book,key=lambda t:(t['close_at'],t['at']))
    exits, bars = defaultdict(list),defaultdict(list)
    for t in ordered:
        exits[(t['close_at']-start)//DAY].append(t)
    for row in trace:
        bars[(row[0]-start)//DAY].append(row)
    if any(not 0 <= i < (end-start)//DAY for i in set(bars)|set(exits)):
        raise ValueError('Invalid dates')
    points = [(start,sim.CAPITAL)]
    realized = 0.
    daily, curve, months = [], [], []
    for i,at in enumerate(range(start,end,DAY)):
        equity = points[-1][1]
        path = [equity]
        if not months or utc(at).day == 1:
            months.append(dict(month=utc(at).month,n=0,net=0.,cost=0.,wins=0,opening=equity,
                               values=[equity],trades=[]))
        m = months[-1]
        for t,opening,close,settled in bars[i]:
            if points[-1][0] < t:
                points.append((t,points[-1][1]))
            points.extend(((t,opening),(t+900,close),(t+900,settled)))
            path.extend((opening,close,settled))
        daily.append(observation(path,exits[i]))
        m['values'].extend(path[1:])
        m['trades'].extend(exits[i])
        for tr in exits[i]:
            leg = tr['legs'][0]
            m['n'] += 1
            m['wins'] += int(tr['net']>EPS)
            m['net'] += tr['net']
            m['cost'] += leg['spread']+leg['commission']+leg['slippage']-leg['swap']
            realized += tr['net']
        curve.append(money(path[-1]-sim.CAPITAL))
    dd = drawdowns(points,end)
    depth = dd['deepest']['depth'] if dd['deepest'] else 0.
    pct = dd['largest_pct']['pct'] if dd['largest_pct'] else 0.
    if (abs(realized-ref['net'])>.00501 or abs(sum(m['cost'] for m in months)-ref['cost'])>.00501
            or sum(m['n'] for m in months)!=ref['n'] or abs(points[-1][1]-sim.CAPITAL-realized)>EPS
            or depth!=ref['dd'] or abs(pct-ref['dd_pct'])>.0006):
        raise ValueError('Gen 5.7 reconciliation failed')
    for m in months:
        v = np.asarray(m.pop('values'))
        m['max_losses'] = max(map(len,loss_runs(m.pop('trades'))),default=0)
        m['dd'] = money(max(np.maximum.accumulate(v)-v))
        m['equity_change'] = money(v[-1]-m.pop('opening'))
        m['net'],m['cost'] = money(m['net']),money(m['cost'])
    return dict(n=ref['n'],net=ref['net'],cost=ref['cost'],dd=ref['dd'],dd_pct=ref['dd_pct'],
                gaps=ref['gaps'],positive=sum(m['net']>0 for m in months),months=months,curve=curve,
                losses=streaks(ordered),drawdowns=dd,final_underwater=money(max(v for _,v in points)-points[-1][1])),np.asarray(daily)


def indices(lengths, horizon, block, count, seed):
    """Sample contiguous day blocks within a source year. Match draws across profiles."""
    if block < 1 or block > min(lengths):
        raise ValueError('Invalid bootstrap block')
    starts = np.concatenate([np.arange(n-block+1)+offset
                             for n,offset in zip(lengths,np.cumsum([0]+lengths[:-1]))])
    rng = np.random.default_rng(seed)
    chosen = rng.choice(starts, size=(count,(horizon+block-1)//block))
    offsets = chosen[:,:,None]+np.arange(block)
    return np.ascontiguousarray(offsets.reshape(count,-1)[:,:horizon].T,dtype=np.int32)


def paths(daily, draws):
    """Sample daily relative equity paths. Preserve both within-day and prior-peak DD."""
    n = draws.shape[1]
    capital, peak = np.ones(n),np.ones(n)
    dd, run, longest, waiting, longest_wait = np.zeros((5,n))
    for ids in draws:
        ret,hi,lo,intra,pre,post,best,all_loss = daily[ids].T
        dd = np.maximum(dd,np.maximum(intra,1-capital*lo/peak))
        peak = np.maximum(peak,capital*hi)
        capital *= ret
        longest = np.maximum(longest,np.maximum(run+pre,best))
        run = np.where(all_loss,run+pre,post)
        waiting = np.where(capital < peak-1e-10,waiting+1,0)
        longest_wait = np.maximum(waiting,longest_wait)
    return (capital-1)*sim.CAPITAL,100*dd,longest,longest_wait


def quantiles(values):
    return [money(v) for v in np.quantile(values,[.05,.50,.95])]


def mc(series, horizon, block, seed, count=PATHS):
    lengths = [len(x) for x in series]
    draws = indices(lengths,horizon,block,count,seed)
    net,dd,streak,wait = paths(np.vstack(series),draws)
    return dict(days=horizon,block=block,count=count,seed=seed,net=quantiles(net),dd=quantiles(dd),
                streak=quantiles(streak),wait=quantiles(wait),
                negative=money(100*np.mean(net < -EPS)),dd10=money(100*np.mean(dd>=10)),
                dd20=money(100*np.mean(dd>=20)),dd30=money(100*np.mean(dd>=30)))


def main(root, archive, old, out):
    if not __debug__:
        raise RuntimeError('Run with audit assertions enabled')
    raw = PRIOR.read_bytes()
    if json.loads(raw) != json.loads((root/'report.json').read_bytes()):
        raise ValueError('Gen 5.7 aggregates do not match')
    ref = json.loads(raw)
    for file in (archive,old):
        if sha256(file.read_bytes()).hexdigest()!=ref['inputs'][file.name]:
            raise ValueError('Archive mismatch')
    data = load(archive)
    out.mkdir(parents=True,exist_ok=False)
    report = dict(version='5.8', profiles=PROFILES,prior_sha=sha256(raw).hexdigest(),
                  plans={k:ref['plans'][name] for k,name in PROFILES.items()}, history={},mc={})
    observations = {}
    total = 0
    for year,bars in [('2025',load(old)),('2026',data['M15'])]:
        yr = ref[year]
        raw = (root/(year+'-trades.json')).read_bytes()
        if sha256(raw).hexdigest()!=yr['ledger_sha']:
            raise ValueError('Unexpected ledger')
        ledger = json.loads(raw)
        frame = sim.read_frame(bars,900)
        report['history'][year] = {}
        for cost in COSTS:
            tape = sim.Market.make(frame,data['specs'],900,cost=='stress')
            for profile,name in PROFILES.items():
                key = profile+'/'+cost
                src = name+'/'+cost
                book, metrics = ledger[src],yr['metrics'][src]
                trace = []
                check(book,tape,ref['plans'][name],metrics,trace=trace)
                stats,day = history(book,trace,yr['start'],yr['end'],metrics)
                if abs((np.prod(day[:,RET])-1)*sim.CAPITAL - stats['net'])>.00501:
                    raise ValueError('Calendar return mismatch')
                actual = paths(day,np.arange(len(day)).reshape(-1,1))
                if abs(actual[1][0]-stats['dd_pct'])>.00051 or actual[2][0]!=stats['losses']['longest']['n']:
                    raise ValueError('Calendar risk mismatch')
                observations[year,key] = day
                report['history'][year][key] = stats
                total += len(book)
                print(year,key,stats['positive'],stats['losses']['longest'],stats['drawdowns']['deepest'],flush=True)
    sim.save(out/'history.json', report['history'])
    print('Reconciled',total,'positions',flush=True)
    for idx,(source,block) in enumerate([('2025',7),('2026',7),('pool',7),('pool',14),('pool',28)]):
        result = {}
        for profile in PROFILES:
            for cost in COSTS:
                key=profile+'/'+cost
                series=[observations[y,key] for y in (YEARS if source=='pool' else [source])]
                horizon=365 if source=='pool' else len(series[0])
                result[key]=mc(series,horizon,block,SEED+idx)
        report['mc'][source+'_'+str(block)] = result
        print('Completed',source,block,flush=True)
    sim.save(out/'report.json',report)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
