"""QuantLab 5.21. Offline BTC risk replay, no broker access."""
from collections import Counter
from pathlib import Path
import sys
import json

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'deployed/pilot/engine'),str(ROOT/'deployed/pilot'),str(ROOT)]
import numpy as np
import pandas as pd
import btc_stop_compare as ref
import gen520
from modules import bull_bear,head_trader
from shadow import strategy_killer
from replay_btc_protection import replay

OUT=ref.WORK/'gen521-btc'
# rate, maximum lots, stop rule
PLANS={
    'Atual':(.015,.10,'new'),
    'Lote05':(.015,.05,'new'),
    'R075':(.0075,.10,'new'),
    'R050':(.005,.10,'new'),
    'BE10_T75':(.015,.10,'10'),
    'BE35_T75':(.015,.10,'35'),
    'R075_10':(.0075,.10,'10'),
    'R050_10':(.005,.10,'10'),
    'R075_35':(.0075,.10,'35'),
    'R050_35':(.005,.10,'35'),
    'M15':(.015,.10,'old')
}


def history(data,events):
    # The prehistory file contains M5 bars. Fill the replay intervals with
    # recorded bid OHLC. Never use an unfinished bar in a debate.
    pre=ref.read_ticks([ref.WORK/'gen519-pre-M5.txt'])
    bars={int(a[0]):a[2:6]/1000 for a in pre}
    raw=ref.load(ref.HISTORY/'gen55-deriv-m1-m5.json.gz')['M5']['rows']
    bars.update({a[0]:a[1:5] for a in raw})
    times=data[:,0]//300*300
    starts=np.flatnonzero(np.r_[True,np.diff(times)!=0])
    for i,j in zip(starts,np.r_[starts[1:],len(times)]):
        bars[int(times[i])]=[data[i,2]/1000,data[i:j,3].max()/1000,
                             data[i:j,4].min()/1000,data[j-1,5]/1000]
    stamps=np.array(sorted(bars))
    snapshots={}
    for at,_,_ in events:
        k=stamps.searchsorted(at)
        snaps=[[int(t),*bars[t]] for t in stamps[max(0,k-24):k]]
        assert len(snaps)==24 and snaps[-1][0]+300<=at
        snapshots[at]=snaps
    return snapshots


def allow(book,at,side,debate,risk,balance):
    if book and book[-1]['close']>=at:
        return 'position'
    settled=[dict(start=r['at'],net=round(r['net'],2),fees=r['swap']-r['fee'],extra=None)
             for r in book if r['close']>=at-30*86400]
    row=strategy_killer.assess(('BTCUSD','F'),settled,0,None,0)
    view=head_trader.performance(dict(at=at,pending=0,rows=[row]),'BTCUSD','F',at)
    view.update(model='F',symbol='BTCUSD')
    signal=dict(side='BUY' if side==1 else 'SELL',bar=at,model='F')
    reason=head_trader.decide(view,signal,debate,at)
    if reason:
        return reason
    if risk>balance*.015*view['share']+1e-8:
        return 'budget'
    streak=until=0
    for r in book:
        if r['close']<at-86400:
            continue
        if round(r['net'],2)>0:
            streak=until=0
        if round(r['net'],2)<0:
            streak+=1
            if streak>=3:
                until=r['close']+3600
    if until>at:
        return 'cooldown'
    return None


def simulate(year,case,delay,label,modes,tape,t,q,quotes,events,ctx,debates,filters,
             *, veto_fn=allow, trade_fn=ref.trade, risk_fn=None):
    rate,cap,rule=PLANS[label]
    policy=ref.Counter('RECOVER',ctx)
    end=ref.TEST if year==2025 else ref.UNTIL
    info=ref.NS(**tape.spec)
    balance=10000.
    peak=balance
    dd=ddp=0.
    settled=[]
    book=[]
    blocked=Counter()
    for at,side,atr in events:
        if book and book[-1]['close']>=at:
            blocked['position']+=1
            continue
        budget=policy(at,settled)
        settled=[]
        i=t.searchsorted(at+delay)
        if i>=len(t) or t[i]-at>=300:
            blocked['no_quote']+=1
            continue
        bid,ask=q[i,0],q[i,4]
        ceiling=rate if risk_fn is None else risk_fn(at)
        assert 0<ceiling<=rate
        view=ref.replace(tape,risk_rate=min(budget.risk,ceiling),exposure_limit=budget.limit)
        bracket=view.bracket(bid,side,ask-bid,atr,balance)
        if not bracket:
            blocked['size']+=1
            continue
        entry,sl,tp,size,_=bracket
        qty=min(size,cap)
        risk=abs(entry-sl)*qty
        if qty*ask>balance*budget.limit+1e-6:
            blocked['exposure']+=1
            continue
        if filters:
            veto=veto_fn(book,at,side,debates[at],risk,balance)
            if veto:
                blocked[veto]+=1
                continue
        a=trade_fn(view,info,t,q,quotes,at,side,atr,balance,end,modes[rule],delay,qty)
        if not a:
            blocked['spread']+=1
            continue
        assert risk<=balance*ceiling+.00001 and a['risk']==risk and a['qty']<=cap
        assert abs(a['net']-(side*(a['exit']-entry)*qty+a['swap']-a['fee']))<1e-7
        assert abs(a['cost']-(a['spread']+a['fee']+a['slip']-a['swap']))<1e-7
        equity=balance+np.asarray(a.pop('marks'))
        peaks=np.maximum.accumulate(np.maximum(peak,equity))
        peak=peaks[-1]
        dd=max(dd,(peaks-equity).max())
        ddp=max(ddp,((peaks-equity)*100/peaks).max())
        a.update(balance=balance,initial_sl=sl,risk_pct=100*risk/balance)
        balance+=a['net']
        book.append(a)
        settled=[(a['close']+10,at,round(a['net'],2))]
    d=pd.DataFrame(book)
    meta=dict(year=year,scenario=case,delay=delay,mode=label,filters=filters)
    assert len(d)+sum(blocked.values())==len(events)
    assert abs(balance-10000-d.net.sum())<1e-6
    return dict(**meta,n=len(d),buy=int((d.side==1).sum()),wins=int((d.net>=.005).sum()),
                cost=d.cost.sum(),spread=d.spread.sum(),slip=d.slip.sum(),fee=d.fee.sum(),swap=d.swap.sum(),
                net=d.net.sum(),dd=dd,dd_pct=ddp,worst=d.net.min(),bottom5=d.net.nsmallest(5).sum(),
                avg_risk=d.risk.mean(),max_risk=d.risk.max(),qty=d.qty.mean(),
                lost50=int((d.net<=-50).sum()),gave_back=int(((d.peak>=.1*d.risk)&(d.net<=-.005)).sum()),
                without_best=d.net.sum()-d.net.nlargest(5).sum(),gaps=int((d.max_gap>60).sum()),
                blocks=json.dumps(blocked,ensure_ascii=False)),d.assign(**meta)


def main():
    OUT.mkdir(exist_ok=True)
    spec,h,events,ctx=ref.inputs()
    data=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    assert data.shape==(808276,10) and data[:,1].sum()==37272817
    pre=history(data,events)
    widths=gen520.widths(h)
    modes={'new':'new','old':'old',**{b:gen520.Policy(b,int(b)/100,.75,widths) for b in ['10','35']}}
    summaries,books=[],[]
    for year,lo,end in [(2025,ref.VALID,ref.TEST),(2026,ref.TEST,ref.UNTIL)]:
        ev=[e for e in events if lo<=e[0]<end]
        a=data[(data[:,0]>=lo)&(data[:,0]<end)]
        t=a[:,0]
        for case,delay in [('base',0),('stress',0),('base',10)]:
            q=a[:,2:]/1000
            if case=='stress':
                q[:,4:]=np.maximum(q[:,4:],q[:,:4]+25.)
            quotes=q.tolist()
            tape=ref.gen5.Market.make(h,spec,3600,case=='stress')
            debates={}
            for at,side,atr in ev:
                i=t.searchsorted(at+delay)
                if i>=len(t) or t[i]-at>=300:
                    continue
                debates[at]=bull_bear.analyze('BTCUSD',pre[at],int(t[i]),q[i,0],q[i,4],int(t[i]))
            if year==2026 and not delay and case=='base':
                print('16/12',debates[1797440400],flush=True)
            for f in ([True,False] if case=='base' and not delay else [True]):
                for label in PLANS:
                    s,b=simulate(year,case,delay,label,modes,tape,t,q,quotes,ev,ctx,debates,f)
                    summaries.append(s)
                    books.append(b)
            print(year,len(ev),case,delay,flush=True)
            pd.DataFrame(summaries).to_csv(OUT/'summary.csv',index=False,float_format='%.5f')
            del quotes
    trades=pd.concat(books,ignore_index=True)
    for col in ('at','close'):
        trades[col]=pd.to_datetime(trades[col],unit='s',utc=True)
    trades.to_csv(OUT/'trades.csv',index=False,float_format='%.8f')
    assert len(summaries)==88
    with open(ref.WORK/'BTCUSD-4820193981-ticks.txt',encoding='ascii') as source:
        ticks=json.loads(next(line[5:] for line in source if line.startswith('BARS ')))
    assert len(ticks)==99663
    pnl=[replay(ticks,offset)[1] for offset in range(0,10000,1000)]
    print('Replay',min(pnl),max(pnl))


if __name__=='__main__':
    main()
