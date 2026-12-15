"""Gen 5.14 BTCUSD: frozen ledgers, monthly attribution and paired equity bootstrap."""
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen55 import load
from gen56_audit import check
from gen58 import DAY, EPS, YEARS, COSTS, history, money, quantiles, utc
from gen512 import factors, MIN_ER

DOC = Path(__file__).resolve().parent/'docs/backtests'
ORIGIN = {'candidate':('513','E75V25'),'sell':('512','SELL_ONLY'),'prior':('513','E100V0')}
RUNS = [('2025',7),('2026',7),('pool',7),('pool',14),('pool',28)]
COUNT = 10000
SEED = 514015


def cost(t):
    leg = t['legs'][0]
    return leg['spread']+leg['slippage']+leg['commission']-leg['swap']


def draw_indices(lengths,horizon,block,n,seed):
    """Circular blocks wrapping within the selected year, days weighted equally."""
    if not 0<block<=min(lengths):
        raise ValueError('block')
    end = np.cumsum(lengths)
    start = np.random.default_rng(seed).integers(end[-1], size=(n,(horizon+block-1)//block))
    j = np.searchsorted(end,start,side='right')
    offset = np.r_[0,end[:-1]][j]
    values = ((start-offset)[:,:,None]+np.arange(block))%np.asarray(lengths)[j,None]
    return np.ascontiguousarray((offset[:,:,None]+values).reshape(n,-1)[:,:horizon].T,dtype=np.int32)


def simulate(obs,draws):
    """Sample net equity returns. Costs are embedded and reported separately."""
    balance = np.ones(draws.shape[1])
    high = balance.copy()
    fees,dd = np.zeros((2,len(high)))
    for ix in draws:
        ret,hi,lo,depth,c = obs[ix].T
        fees += balance*c
        dd = np.maximum(dd,np.maximum(depth,1-balance*lo/high))
        high = np.maximum(high,balance*hi)
        balance *= ret
    return (balance-1)*sim.CAPITAL, fees*sim.CAPITAL, 100*dd


def share(mask):
    return money(100*np.mean(mask))


def monte(series):
    result = {}
    for i,(src,block) in enumerate(RUNS):
        years = YEARS if src=='pool' else (src,)
        sizes = [len(series[y,'candidate/base']) for y in years]
        horizon = 365 if src=='pool' else sizes[0]
        draws = draw_indices(sizes,horizon,block,COUNT,SEED+i)
        group = dict(seed=SEED+i,days=horizon,block=block,count=COUNT,metrics={},paired={})
        for c in COSTS:
            paths = {}
            for name in ORIGIN:
                key = name+'/'+c
                net,fees,dd = simulate(np.vstack([series[y,key] for y in years]),draws)
                paths[name] = net,dd
                group['metrics'][key] = dict(net=quantiles(net),cost=quantiles(fees),dd=quantiles(dd),
                                             negative=share(net < -EPS),dd10=share(dd>=10),dd15=share(dd>=15))
            net,dd = paths['candidate']
            for name in ('sell','prior'):
                other,risk = paths[name]
                group['paired'][name+'/'+c] = dict(delta=quantiles(net-other),dd_delta=quantiles(dd-risk),
                    more=share(net>other+EPS),lower=share(dd<risk-EPS),
                    both=share((net>other+EPS)&(dd<risk-EPS)))
        result[src+'_'+str(block)] = group
        print(src,block,'completed',flush=True)
    return result


def trend(x):
    if not np.isfinite(x):
        return 'missing'
    return 'up' if x>=MIN_ER else 'down' if x<=-MIN_ER else 'range'


def detail(t,signed,scale,frame):
    at = t['at']
    end = t['close_at']
    leg = t['legs'][0]
    # The M15 exit bar is intentionally excluded to avoid look-ahead at a stop.
    bars = frame.loc[utc(at):utc(end-900),'high']
    excursion = max(0.,float(bars.max())-t['entry'])/(t['entry']-t['initial'])
    e = t['ev']
    return dict(entry=utc(at).isoformat(),exit_bar=utc(end).isoformat(),reason=leg['reason'],
                ev=round(e,6),bucket='<1' if e<1 else '1-1.5' if e<1.5 else '>=1.5',
                trend=trend(signed[at]),vol='high' if scale[at]<1 else 'normal',
                k=round(scale[at],5),second=int(t['second']),gap=int(t['gap']),
                hours=(end+900-at)/3600,qty=t['qty'],gross=t['net']+cost(t),cost=cost(t),
                swap=-leg['swap'],net=t['net'],half_r=int(excursion>=.5),one_r=int(excursion>=1))


def stats(rows):
    loss = [r for r in rows if r['net'] < -EPS]
    return dict(n=len(rows),loss=len(loss),wins=sum(r['net']>EPS for r in rows),
                gross=money(sum(r['gross'] for r in rows)),net=money(sum(r['net'] for r in rows)),
                cost=money(sum(r['cost'] for r in rows)),swap=money(sum(r['swap'] for r in rows)),
                lost=money(-sum(r['net'] for r in loss)),loss_cost=money(sum(r['cost'] for r in loss)),
                flipped=sum(r['gross']>=-EPS for r in loss),half=sum(r['half_r'] for r in loss),
                one=sum(r['one_r'] for r in loss))


def groups(rows):
    result = {'all':stats(rows)}
    for col in ('reason','trend','vol','bucket','second'):
        for v in sorted(set(r[col] for r in rows)):
            result[col+'_'+str(v)] = stats([r for r in rows if r[col]==v])
    return result


def calendar(book,trace,ref,start,end):
    hist,daily = history(book,trace,start,end,ref)
    assert hist['months']==ref['months'] and hist['curve']==ref['curve']
    days = np.column_stack((daily[:,:4],np.zeros(len(daily))))
    opens = sim.CAPITAL*np.r_[1.,np.cumprod(days[:-1,0])]
    trades = defaultdict(list)
    for t in book:
        trades[utc(t['close_at']).month].append(t)
        i = (t['close_at']-start)//DAY
        days[i,4] += cost(t)/opens[i]
    def path(lo,hi):
        return [v.item() for v in simulate(days,np.arange(lo,hi)[:,None])]
    for x,k in zip(path(0,len(days)),('net','cost','dd_pct')):
        assert abs(x-ref[k]) < (.00051 if k=='dd_pct' else .00501)
    for m in hist['months']:
        j = m['month']
        batch = trades[j]
        lo = (utc(start).replace(month=j).timestamp()-start)//DAY
        hi = (utc(start).replace(month=j+1).timestamp()-start)//DAY if j<12 else len(days)
        change,fees,dd = path(int(lo),int(hi))
        ratio = opens[int(lo)]/sim.CAPITAL
        assert abs(change*ratio-m['equity_change'])<.00501 and abs(fees*ratio-m['cost'])<.00501
        m.update(dd_pct=round(dd,4),buy=sum(t['side']==1 for t in batch),
                 buy_net=money(sum(t['net'] for t in batch if t['side']==1)),
                 sell_net=money(sum(t['net'] for t in batch if t['side']==-1)))
    for k in ('buy','buy_net','sell_net','spread','commission','slippage','swap','clean'):
        hist[k]=ref[k]
    return hist,days


def write_csv(p,rows):
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main(root,archive,old,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    refs={}
    for gen,tag in [('512','buy'),('513','ev')]:
        d = json.loads((DOC/f'quantlab-gen{gen}-{tag}.json').read_bytes())
        if d!=json.loads((root/f'gen{gen}-btc/report.json').read_bytes()):
            raise ValueError('Archive mismatch')
        for p in (archive,old):
            assert sha256(p.read_bytes()).hexdigest()==d['inputs'][p.name]
        refs[gen]=d
    assert refs['512']['plan']==refs['513']['plan']
    assert refs['513']['arms']['E75V25']==[.75,25]
    data=load(archive)
    signed,scale=factors(sim.read_frame(data['H1'],3600))
    out.mkdir(parents=True,exist_ok=False)
    rep=dict(version='5.14',origin=ORIGIN,inputs=refs['513']['inputs'],history={},buy={},ledger_sha={})
    series,monthly,buys={},[],[]
    for y,pack in [('2025',load(old)),('2026',data['M15'])]:
        frame=sim.read_frame(pack,900)
        rep['history'][y]={}
        rep['ledger_sha'][y]={}
        books={}
        for gen,d in refs.items():
            raw=(root/f'gen{gen}-btc/{y}-trades.json').read_bytes()
            sha=sha256(raw).hexdigest()
            assert sha==d[y]['ledger_sha']
            rep['ledger_sha'][y][gen]=sha
            books[gen]=json.loads(raw)
        for c in COSTS:
            tape=sim.Market.make(frame,data['specs'],900,c=='stress')
            for name,(gen,a) in ORIGIN.items():
                key=name+'/'+c
                srckey=a+'/'+c
                yr=refs[gen][y]
                m=yr['metrics'][srckey]
                b=books[gen][srckey]
                assert (yr['start'],yr['end'])==(refs['513'][y]['start'],refs['513'][y]['end'])
                assert not m['conflicts'] and m['eligible_sell']==refs['513'][y]['metrics']['E75V25/'+c]['eligible_sell']
                assert name!='sell' or all(t['side']==-1 for t in b)
                trace=[]
                budgets={t['at']:(t['risk_cap'],t['exposure_cap']) for t in b}
                check(b,tape,refs[gen]['plan'],m,trace=trace,budgets=budgets)
                hist,day=calendar(b,trace,m,yr['start'],yr['end'])
                series[y,key]=day
                rep['history'][y][key]=hist
                monthly.extend(dict(year=y,scenario=c,profile=name,**z) for z in hist['months'])
                if name=='candidate':
                    rows=[dict(year=y,scenario=c,**detail(t,signed,scale,frame)) for t in b if t['side']==1]
                    assert stats(rows)['net']==m['buy_net'] and min(r['ev'] for r in rows)>=.75
                    buys.extend(rows)
                    rep['buy'][y+'/'+c]=groups(rows)
        print(y,'reconciled',flush=True)
    for c in COSTS:
        rep['buy']['pool/'+c]=groups([r for r in buys if r['scenario']==c])
    write_csv(out/'months.csv',monthly)
    write_csv(out/'buys.csv',[{k:round(x,8) if isinstance(x,float) else x for k,x in r.items()} for r in buys])
    sim.save(out/'history.json',rep)
    rep['mc']=monte(series)
    sim.save(out/'report.json',rep)


if __name__=='__main__':
    main(*(Path(p) for p in sys.argv[1:]))
