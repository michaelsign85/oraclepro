"""BTCUSD Deriv. Offline, paired protection replay on archived F signals and real 10s bid/ask bars."""
import base64
from dataclasses import replace
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import zlib

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import gen5
from gen51 import VALID, TEST, END
from gen55 import load
from gen56 import replay
from gen59 import PLAN
from gen512 import build_context, factors
from gen515 import context
from gen516 import Counter
import btc_shadow
from modules import btc_demo

HISTORY = ROOT.parent/'oracle-backtest-data'
WORK = ROOT.parent/'quantlab-results'
FIT = WORK/'gen518-fit'
OUT = WORK/'btc-stop-20261216'
UNTIL = 1797462000  # 16 Dec 2026 23:00 UTC exclusive


def inputs():
    audit = json.loads((FIT/'audit.json').read_bytes())
    raw = (FIT/'events.json').read_bytes()
    assert sha256(raw).hexdigest() == audit['events_sha']
    for name in ['gen5-btcusd-20261215.json.gz', 'gen52-btcusd-m15-2025.json.gz']:
        assert sha256((HISTORY/name).read_bytes()).hexdigest() == audit['inputs'][name]
    data = load(HISTORY/'gen5-btcusd-20261215.json.gz')
    h = gen5.read_frame(data['H1'],3600)
    recent = gen5.read_frame(json.loads((WORK/'gen519-h1.json').read_bytes()),3600)
    common = h.index.intersection(recent.index)
    assert len(common)>740 and (h.open.loc[common]==recent.open.loc[common]).all()
    h = h.combine_first(recent).loc[:pd.Timestamp(UNTIL,unit='s',tz='UTC')]
    h.iloc[-1] = np.nan
    er, scales = factors(h)
    original = pd.DataFrame(json.loads(raw))
    original = original.loc[(original.at_s>=VALID)&(original.at_s<END)]
    assert original.at_s.is_unique
    # Independent positive control. Reproduce published 5.18 with its own M15 risk budget.
    published = pd.read_csv(ROOT/'docs/backtests/quantlab-gen518-trials.csv')
    for y,start,end in [(2025,VALID,TEST),(2026,TEST,END)]:
        r = original[(original.at_s>=start)&(original.at_s<end)]
        ctx = context('VOL',build_context('XGB',r,er,scales)[0],scales)
        m = gen5.read_frame(load(HISTORY/'gen52-btcusd-m15-2025.json.gz') if y==2025 else data['M15'],900)
        for scenario in ('base','stress'):
            tape = gen5.Market.make(m,data['specs'],900,scenario=='stress')
            stats,_ = replay(r,tape,end,PLAN,policy=Counter('RECOVER',ctx),buy_exit='BE50_EARLY')
            check = published.query("protocol=='wf' and arm=='F' and year==@y and scenario==@scenario").iloc[0]
            assert all(stats[k]==check[k] for k in ('n','net','cost','dd_pct')), (y,stats)
    # Extend the archived out-of-training quarterly signals with closed H1 only.
    fold = audit['folds'][-1]
    model = btc_shadow.Trees((FIT/'2026-10-01.json').read_bytes(),fold)
    signals = gen5.signals(h)
    extra = []
    for ix,r in signals.loc[(signals.index.as_unit('s').asi8>=END)&
            (signals.index.as_unit('s').asi8<UNTIL)].iterrows():
        if (r.side,r.rule) not in ((1,'TREND_4H'),(-1,'BREAKOUT')):
            continue
        ev = model.score(r) if r.side==1 else 0.
        if r.side==1 and ev<.75:
            continue
        extra.append(dict(at_s=int(ix.timestamp()),atr=r.atr,side=int(r.side),ev=ev,fold=fold['start']))
    all_rows = pd.concat([original,pd.DataFrame(extra)],ignore_index=True)
    ctx = context('VOL',build_context('XGB',all_rows,er,scales)[0],scales)
    events = [(int(r.at_s),int(r.side),float(r.atr)) for r in all_rows.itertuples() if r.at_s in ctx[0]]
    assert len(events)==318 and events==sorted(events)
    return data['specs'],h,events,ctx


def read_ticks(files):
    blocks = {}
    for path in files:
        for line in path.read_text(encoding='ascii').splitlines():
            if not line.startswith('B '):
                continue
            _,start,stop,n,enc=line.split()
            buf = zlib.decompress(base64.b64decode(enc))
            a = np.frombuffer(buf,dtype='<i4').reshape(10,-1).cumsum(axis=1).T
            assert a[:,1].sum()==int(n) and a[0,0]>=int(start) and a[-1,0]<int(stop)
            blocks[int(start)] = a
    q = np.concatenate([blocks[k] for k in sorted(blocks)])
    assert np.all(np.diff(q[:,0])>0) and (q[:,0]%10==0).all()
    assert (q[:,6]>q[:,2]).all() and (q[:,9]>q[:,5]).all()
    return q


def previous(p, distance, last, spread):
    # Same as btc_demo.manage before the change, on completed M15s.
    if p.type==0:
        if last-p.price_open >= .5*distance:
            return p.price_open+math.ceil((.002-p.swap/p.volume)*1000-1e-8)/1000
    else:
        ask = last+spread
        if p.price_open-ask >= .5*distance or p.sl<p.price_open:
            return ask+.25*distance
    return None


def trade(m, spec, t, q, quotes, start, side, atr, capital, end, mode, delay, fixed_qty=None):
    at = start+delay
    i = int(np.searchsorted(t,at))
    if i==len(t) or t[i]-start>=300:
        return None
    bid,ask = q[i,0],q[i,4]
    spread0 = ask-bid
    bracket = m.bracket(bid,side,spread0,atr,capital)
    if not bracket:
        return
    entry,sl,tp,qty,_ = bracket
    qty = min(.10,qty) if fixed_qty is None else fixed_qty
    distance = abs(sl-entry)
    if distance<1.5*spread0:
        return
    p = NS(type=int(side<0),price_open=entry,sl=sl,volume=qty,swap=0.)
    deadline = min(end,start+(24 if side==1 else 12)*3600)
    rate = m.spec['swap_long' if side==1 else 'swap_short']
    minimum = max(spec.trade_freeze_level,spec.trade_stops_level)*spec.point
    updates,closes = 0,[]
    last = t[i]
    next_m15 = start+900
    marks = []
    x = NS(bid=0.,ask=0.)
    peak = 0.
    manager = None if isinstance(mode,str) else mode.position(at,side,atr,entry,qty)
    stop_only = getattr(manager,'check_stop',None)
    for j in range(i,len(t)):
        ts = int(t[j])
        if ts>=deadline:
            raise ValueError(('missing deadline',ts,deadline))
        if ts>last:
            p.swap += gen5.rollover(int(last),ts,q[j-1,3],qty,rate,m.spec)
        last = ts
        x.bid,bh,bl,bc,x.ask,ah,al,ac = quotes[j]
        spread = x.ask-x.bid
        opening,high,low,close = (x.bid,bh,bl,bc) if side==1 else (x.ask,ah,al,ac)
        best,worst = (high,low) if side==1 else (low,high)
        at_open = (side*(opening-entry)-m.fee)*qty+p.swap
        marks.append(at_open)
        peak=max(peak,at_open)
        if side*(opening-tp)>=0:
            fill,why = tp,'target'
            break
        if side*(opening-p.sl)<=0:
            fill,why = opening,'stop'
            break
        on_bar = ts>=next_m15
        if on_bar and (manager is None or stop_only is not None):
            next_m15=(ts//900+1)*900
            closes = (closes+[float(q[j-1,3])])[-3:]
            if btc_demo.exit_reason(p,start,distance,closes,ts):
                fill,why=opening,'deterioration'
                break
        proposal = None
        if mode=='old' and on_bar:
            proposal=previous(p,distance,closes[-1],spread)
        elif mode=='new' and side*(opening-entry)>=.1*distance:
            update=btc_demo.protective_stop(p,distance,x,spec)
            if update:
                proposal=update[1]
        elif stop_only is not None:
            proposal=stop_only(ts,opening,minimum,distance,p.swap,m.slip,m.fee)
        elif manager is not None:
            proposal,reason=manager.check(j,ts,opening,minimum)
            if reason:
                fill,why=opening,reason
                break
        if proposal is not None:
            proposal=round(proposal,3)
            if side*(proposal-p.sl)>0 and side*(opening-proposal)>=minimum:
                p.sl=proposal
                updates+=1
        # The quote comes before the extremes. If both levels are hit, assume stop first.
        if side*(worst-p.sl)<=0:
            fill,why=p.sl,'stop'
            break
        if side*(best-tp)>=0:
            fill,why=tp,'target'
            break
        if ts+10>=deadline or j+1==len(t) or t[j+1]>=deadline:
            if ts+60<deadline:
                raise ValueError(('gap at deadline',start,ts,deadline))
            fill,why=close,'time' if deadline!=end else 'end'
            spread=ac-bc
            break
        marks.append((side*(close-entry)-m.fee)*qty+p.swap)
    exit_slip = 0. if why=='target' else m.slip
    fill -= side*exit_slip
    net = (side*(fill-entry)-m.fee)*qty+p.swap
    marks.append(net)
    fee=qty*m.fee
    friction=(spread0+spread)*qty/2
    slip=(exit_slip+m.slip)*qty
    assert len(marks)==2*(j-i+1)
    audit=manager.audit() if stop_only is not None else {}
    return dict(**audit,at=start,close=ts,side=side,entry=entry,exit=fill,sl=p.sl,risk=distance*qty,
                qty=qty,reason=why,updates=updates,net=net,swap=p.swap,fee=fee,
                spread=friction,slip=slip,cost=fee+friction+slip-p.swap,
                peak=peak,marks=marks,index=i,max_gap=max(np.diff(t[i:j+1]),default=0))


def run(y,mode,case,t,q,events,ctx,base,delay=0):
    lo,end = (VALID,TEST) if y==2025 else (TEST,UNTIL)
    spec = NS(**base.spec)
    policy = Counter('RECOVER',ctx)
    pnl = np.zeros(len(t)*2)
    book,active=[],[]
    quotes=q.tolist()
    balance=10000.
    for start,side,atr in events:
        if not lo<=start<end:
            continue
        closed = [a for a in active if a['close']<start]
        balance += sum(a['net'] for a in closed)
        active = [a for a in active if a['close']>=start]
        budget = policy(start, sorted((a['close']+10,a['at'],a['net']) for a in closed))
        if len(active)>=2 or not budget:
            continue
        k = np.searchsorted(t,start+delay)
        if k>=len(t) or t[k]-start>=300:
            continue
        bid,ask=q[k,0],q[k,4]
        if any(a['side']!=side or side*((bid if side==1 else ask)-a['entry'])<0 for a in active):
            continue
        view=replace(base,reserved=sum(a['qty']*ask for a in active),
                     risk_rate=min(budget.risk,.015),exposure_limit=budget.limit)
        tr=trade(view,spec,t,q,quotes,start,side,atr,balance,end,mode,delay)
        if tr is None:
            continue
        assert tr['risk'] <= balance*view.risk_rate+1e-6
        assert tr['qty'] <= .10 and tr['qty']*tr['entry']+view.reserved <= balance*budget.limit+1e-6
        tr.update(balance=balance,reserved=view.reserved,risk_rate=view.risk_rate,limit=view.exposure_limit)
        marks=tr.pop('marks')
        offset=2*tr.pop('index')
        pnl[offset:offset+len(marks)] += np.diff(marks,prepend=0.)
        book.append(tr)
        active.append(tr)
    equity=10000.+np.cumsum(np.r_[0.,pnl])
    peaks=np.maximum.accumulate(equity)
    df=pd.DataFrame(book)
    assert abs(equity[-1]-10000-df.net.sum())<1e-6
    dd=peaks-equity
    if not isinstance(mode,str):
        mode=mode.name
    result=dict(year=y,mode=mode,case=case,delay=delay,n=len(df),buy=int((df.side==1).sum()),
                wins=int((df.net>=.005).sum()),win_pct=round(100*(df.net>=.005).mean(),2),
                **{k:round(float(df[k].sum()),2) for k in ['net','cost','spread','swap','slip','fee']},
                dd=round(float(dd.max()),2),dd_pct=round(float((100*dd/peaks).max()),3),
                buy_net=round(float(df.loc[df.side==1,'net'].sum()),2),
                sell_net=round(float(df.loc[df.side==-1,'net'].sum()),2),
                pf=round(float(df.loc[df.net>0,'net'].sum()/-df.loc[df.net<0,'net'].sum()),3),
                longest_gap=int(df.max_gap.max()))
    return result,df.assign(year=y,mode=mode,case=case,delay=delay)


def matched(y,old,t,q,events,tape):
    """Attribute differences to exits alone. Fix the previous book's exact entries and size."""
    by_time={s:(side,atr) for s,side,atr in events}
    quotes=q.tolist()
    spec=NS(**tape.spec)
    result=[]
    for r in old.itertuples():
        side,atr=by_time[r.at]
        legs=[]
        view=replace(tape,reserved=r.reserved,risk_rate=r.risk_rate,exposure_limit=r.limit)
        for mode in ('old','new'):
            a=trade(view,spec,t,q,quotes,r.at,side,atr,r.balance,TEST if y==2025 else UNTIL,mode,0,r.qty)
            assert abs(a['entry']-r.entry)<1e-7
            legs.append(a)
        x,z=legs
        assert abs(x['net']-r.net)<1e-7 and x['close']==r.close
        result.append(dict(at=pd.Timestamp(r.at,unit='s',tz='UTC'),year=y,side=side,qty=r.qty,
                           old=x['net'],new=z['net'],delta=z['net']-x['net'],
                           gap=max(x['max_gap'],z['max_gap'])))
    return pd.DataFrame(result)


def main():
    OUT.mkdir(exist_ok=True)
    spec,h,events,ctx=inputs()
    files=sorted(WORK.glob('gen519-deriv10s*.txt'))
    data=read_ticks(files)
    t=data[:,0]
    raw=data[:,2:]/1000
    align=pd.Series(raw[:,0],index=pd.to_datetime(t,unit='s',utc=True))
    common=h.open.dropna().index.intersection(align.index)
    diff=(align.loc[common]-h.open.loc[common]).abs()
    print('ticks, bars, H1 openings, mismatches',data[:,1].sum(),len(t),len(common),(diff>.001).sum(),flush=True)
    available=set(t)
    print('signal coverage',len(events),sum(s in available for s,_,_ in events),flush=True)
    assert (diff>.001).mean()<.01
    summary,books,pairs=[],[],[]
    for y in [2025,2026]:
        idx=t<TEST if y==2025 else t>=TEST
        for case,delay in [('base',0),('stress',0),('base',10)]:
            q=raw[idx].copy()
            if case=='stress':
                q[:,4:]=np.maximum(q[:,4:],q[:,:4]+25.)
            tape=gen5.Market.make(h,spec,3600,case=='stress')
            for mode in ('old','new'):
                s,b=run(y,mode,case,t[idx],q,events,ctx,tape,delay)
                print(s,flush=True)
                summary.append(s)
                books.append(b)
                if not delay and case=='base' and mode=='old':
                    pairs.append(matched(y,b,t[idx],q,events,tape))
    trades=pd.concat(books,ignore_index=True)
    for col in ('at','close'):
        trades[col]=pd.to_datetime(trades[col],unit='s',utc=True)
    trades.to_csv(OUT/'trades.csv',index=False,float_format='%.8f')
    pd.DataFrame(summary).to_csv(OUT/'summary.csv',index=False)
    pd.concat(pairs,ignore_index=True).to_csv(OUT/'matched.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    main()
