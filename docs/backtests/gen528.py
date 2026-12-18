"""Oracle Pro BTC 5.28. Offline event replay, one adjustment per arm."""
from collections import Counter
from gen527 import (ref, gen520, series, make_tape, m15_trade, gate, DAY, CAP, START, END,
                    pd, np, json, PLANS, RISKS, FIRST, PERIODS, PRIOR, OUT as G527,
                    drawdown, losses, iso, daily, risks)
from gen521 import head_trader, strategy_killer
from gen526 import signals

OUT=ref.WORK/'gen528-btc'
ARMS=['sell','dual','regime','priority','complement','split','half','adaptive']
CASES=[(r,k) for r in RISKS for k in ARMS if k!='adaptive' or r=='R075_35']


def regimes(h):
    c=h.close.shift()
    fast=c.ewm(span=20,adjust=False,min_periods=20).mean()
    slow=c.ewm(span=50,adjust=False,min_periods=50).mean()
    er=c.diff(24)/c.diff().abs().rolling(24).sum()
    v=ref.gen5.sim.features(h).atr/c
    typical=v.shift().rolling(168,min_periods=144).median()
    return pd.DataFrame(dict(c=c,ema20=fast,ema50=slow,er=er,vol=v,median=typical,
        expansion=(c<fast)&(fast<slow)&(er<=-.20)&(v>=typical)))


def inputs(*,regime_out=OUT):
    spec,h,m,unused,ctx=series()
    raw=pd.read_csv(G527/'signals.csv')
    pools={}
    for name in ['sell','break_sell']:
        d=raw[raw.arm==name]
        pools[name]={int(pd.Timestamp(x.at).timestamp()):x.atr for x in d.itertuples()}
    core,br=pools.values()
    assert (len(core),len(br),len(core.keys()&br.keys()))==(398,524,12)
    f=signals(h)
    current={int(stamp.timestamp()):val for stamp,val in f.loc[f.breakout==-1,'atr'].items()
             if FIRST<=stamp.timestamp()<END}
    assert current.keys()==br.keys()
    np.testing.assert_allclose(list(current.values()),list(br.values()),rtol=1e-12)
    br=current
    # Restore full-precision SELL ATR from the hash-checked original archive.
    archive=json.loads((ref.FIT/'events.json').read_bytes())
    orig={x['at_s']:x['atr'] for x in archive if x['side']==-1}
    assert all(abs(orig[t]-v)<1e-7 for t,v in core.items())
    core={t:orig[t] for t in core}
    stamps=pd.to_datetime(sorted(core.keys()|br.keys()),unit='s',utc=True)
    regime=regimes(h).loc[stamps].copy()
    for stamp in list(stamps[::45])+[stamps[-1]]:
        prefix=h.loc[:stamp].copy()
        prefix.iloc[-1]=np.nan
        pd.testing.assert_series_equal(regimes(prefix).loc[stamp],regime.loc[stamp])
    regime['sell']=regime.index.map(lambda s:int(s.timestamp()) in core)
    regime['break_sell']=regime.index.map(lambda s:int(s.timestamp()) in br)
    if regime_out is not None:
        regime.to_csv(regime_out/'regimes.csv')
    expansion={int(stamp.timestamp()):bool(v) for stamp,v in regime.expansion.items()}
    return spec,h,m,core,br,expansion


def performance(closed,at,*,window=30):
    last=[dict(start=x['at'],net=round(x['net'],2),fees=x['swap']-x['fee'],extra=None)
          for x in closed if at-window*DAY<=x['close']<at]
    row=strategy_killer.assess(('BTCUSD','F'),last,0,None,0)
    return head_trader.performance(dict(at=at,pending=0,rows=[row]),'BTCUSD','F',at)


def route(arm,core,br,expansion,standalone):
    if arm in ('sell','adaptive'):
        return {a:('sell',atr) for a,atr in core.items()}
    out={}
    for at in sorted(core.keys()|br.keys()):
        if arm=='regime':
            pool,name=(br,'break_sell') if expansion[at] else (core,'sell')
            if at in pool:
                out[at]=(name,pool[at])
        elif at in core:
            out[at]=('sell',core[at])
        elif arm!='complement' or performance(standalone,at)['weak']:
            out[at]=('break_sell',br[at])
    return out


def equity_series(book,t,seconds,lo,hi):
    # Add only simultaneous changes in marked P/L. A release settles just before
    # an incoming order at the same timestamp. Include realized and unrealized P/L.
    ticks=[]
    for x in book:
        marks=np.asarray(x.pop('marks'))
        i=t.searchsorted(x['at'])
        assert len(marks)%2==0 and t[i]==x['at']
        u=np.repeat(t[i:i+len(marks)//2],2)
        u[1::2]+=seconds-1
        u[-1]=min(u[-1],x['close']+9)
        order=np.full(len(u),2)
        if x['reason']=='priority':
            u[-1]=x['close']
            order[-2:]=[0,1]
        assert lo<=u[0]<=u[-1]<hi
        ticks.extend(zip(u,order,np.diff(np.r_[0.,marks])))
    changes={}
    for stamp,rank,delta in ticks:
        key=(stamp,rank)
        changes[key]=changes.get(key,0.)+delta
    keys=sorted(changes)
    times=np.array([lo]+[k[0] for k in keys])
    eq=CAP+np.cumsum([0.]+[changes[k] for k in keys])
    assert abs(eq[-1]-CAP-sum(x['net'] for x in book))<1e-6
    return times,eq


def play(arm,risk,ev,tape,t,q,quotes,policy,hi,*,break_scale=None):
    base,cap,_=PLANS[risk]
    info=ref.NS(**tape.spec)
    state=ref.Counter('RECOVER',({a:-1 for a in ev},{}))
    pending,closed,decisions=[],[],[]
    balance=CAP
    log=[]
    check=gate('HK',log)
    for at,(name,atr) in ev.items():
        i=t.searchsorted(at)
        valid=i<len(t) and t[i]==at
        # Only a new original signal at the current opening can cut a breakout.
        # Replay that trade through this quote only. Never use its eventual return.
        if arm=='priority' and name=='sell' and valid and pending:
            x=pending[0]
            if x['source']=='break_sell' and x['close']>at:
                y=m15_trade(x['_view'],info,t,q,quotes,x['at'],-1,x['atr'],x['balance'],
                            hi,policy,0,x['qty'],symmetric=True,release_at=at)
                assert y['reason']=='priority' and y['close']==at
                np.testing.assert_allclose(y['marks'][:-1],x['marks'][:len(y['marks'])-1])
                x.update(y)
        finished=sorted([x for x in pending if x['close']<at or x['reason']=='priority'],
                        key=lambda x:(x['close'],x['at']))
        settled=[]
        for x in finished:
            pending.remove(x)
            x.pop('_view')
            closed.append(x)
            balance+=x['net']
            settled.append((min(at,x['close']+10),x['at'],round(x['net'],2)))
        budget=state(at,settled)
        rec=dict(at=at,source=name,open_before=len(pending),decision='position')
        decisions.append(rec)
        if pending and (arm!='split' or any(x['source']==name for x in pending)):
            continue
        if not valid:
            rec['decision']='no_quote'
            continue
        rate=base
        if name=='break_sell' and break_scale is not None:
            scale=break_scale[at]
            assert 0<scale<=1.
            rate*=scale
        if arm=='adaptive':
            v=performance(closed,at)
            rate=.005 if v['weak'] else .01 if v['n']>=5 and v['net']>0 else .0075
        bid,ask=q[i,0],q[i,4]
        used=sum(x['planned'] for x in pending)
        lots=sum(x['qty'] for x in pending)
        ceiling=min(rate,budget.risk)
        fraction=.5 if arm in ('split','half') else 1.
        available=min(ceiling*fraction,ceiling-used/balance)
        if available<=0:
            rec['decision']='risk'
            continue
        view=ref.replace(tape,risk_rate=available,exposure_limit=budget.limit,reserved=lots*ask)
        bracket=view.bracket(bid,-1,ask-bid,atr,balance)
        if not bracket:
            rec['decision']='size'
            continue
        entry,sl,tp,size,_=bracket
        qty=min(size,round(cap-lots,2))
        if qty<.01 or (lots+qty)*ask>balance*budget.limit+1e-6:
            rec['decision']='exposure'
            continue
        initial=abs(entry-sl)*qty
        planned=initial+(tape.slip+tape.fee)*qty
        total=used+planned
        assert total<=balance*ceiling+1e-5 and lots+qty<=cap+1e-8
        veto=check(closed,at,-1,dict(choice='FLAT',sell=dict(score=0)),total,balance)
        rec.update(weak=log[-1]['weak'],grade=log[-1]['status'],ceiling_pct=100*ceiling)
        if veto:
            rec['decision']=veto
            continue
        a=m15_trade(view,info,t,q,quotes,at,-1,atr,balance,hi,policy,0,qty,symmetric=True)
        if not a:
            rec['decision']='spread'
            continue
        assert abs(a['net']-((entry-a['exit'])*qty+a['swap']-a['fee']))<1e-6
        rec['decision']='enter'
        a.update(source=name,balance=balance,atr=atr,planned=planned,initial_sl=sl,
                 ceiling_pct=100*ceiling,risk_pct=100*initial/balance,total_pct=100*total/balance,
                 simultaneous=1+len(pending),exposure_pct=100*(lots+qty)*ask/balance,_view=view)
        pending.append(a)
    for x in pending:
        x.pop('_view')
    return sorted(closed+pending,key=lambda x:(x['close'],x['at'])),decisions

def replay():
    OUT.mkdir(exist_ok=True)
    spec,h,m,core,br,expansion=inputs()
    check=pd.read_csv(G527/'annual.csv').set_index('tag')
    prior=pd.read_csv(PRIOR/'annual.csv').set_index('tag')
    policy=gen520.Policy('35',.35,.75,gen520.widths(h))
    m5=ref.gen5.read_frame(ref.load(ref.HISTORY/'gen55-deriv-m1-m5.json.gz')['M5'],300)
    stats,books,decisions,months,paths=[],[],[],[],{}
    for year,(lo,hi) in PERIODS.items():
        c={a:v for a,v in core.items() if lo<=a<hi}
        b={a:v for a,v in br.items() if lo<=a<hi}
        for interval in (['M15','M5'] if year==2026 else ['M15']):
            for case in ['base','stress']:
                tape,t,q,quotes=make_tape(m if interval=='M15' else m5,spec,case=='stress',
                                          900 if interval=='M15' else 300)
                for risk,arm in CASES:
                    if arm=='sell':
                        standalone=[]
                    ev=route(arm,c,b,expansion,standalone)
                    assert list(ev)==sorted(ev)
                    book,logs=play(arm,risk,ev,tape,t,q,quotes,policy,hi)
                    if arm=='sell':
                        standalone=book
                    ts,eq=equity_series(book,t,tape.seconds,lo,hi)
                    tr=pd.DataFrame(book)
                    parent=f'{year}_{interval}_{case}_{risk}'
                    tag=parent+'_'+arm
                    meta=dict(tag=tag,arm=arm,mode=risk,year=year,scenario=case,interval=interval)
                    dd=drawdown(ts,eq,hi)
                    r=dict(**meta,**dd,**losses(tr.net.to_numpy()),dd_pct=dd['dd_pct_path'],
                           dd=(np.maximum.accumulate(eq)-eq).max(),n=len(tr),signals=len(ev),
                           net=tr.net.sum(),cost=tr.cost.sum(),swap=tr.swap.sum(),fee=tr.fee.sum(),
                           spread=tr.spread.sum(),slip=tr.slip.sum(),worst=tr.net.min(),
                           gaps=int((tr.max_gap>60).sum()),max_pct=tr.total_pct.max(),
                           overlap=int((tr.simultaneous==2).sum()),releases=int((tr.reason=='priority').sum()),
                           break_n=int((tr.source=='break_sell').sum()),without_best=tr.net.sum()-tr.net.nlargest(5).sum(),
                           blocks=json.dumps(Counter(x['decision'] for x in logs)))
                    if arm in ('sell','dual'):
                        comparisons=[check.loc[tag]]
                        if arm=='sell' and interval=='M15':
                            comparisons.append(prior.loc[parent])
                        for row in comparisons:
                            for k in ('net','cost','n','dd_pct','dd','worst','streak','dd_days'):
                                assert abs(r[k]-row[k])<1e-6,(tag,k,r[k],row[k])
                    if interval=='M15':
                        d=daily(ts,eq,lo,hi)
                        np.testing.assert_allclose(risks(d[None,:,:])[0,:2],[r['net'],r['dd_pct']],atol=1e-6)
                        paths[tag]=d
                    closed=pd.to_datetime(tr.close,unit='s',utc=True).dt.strftime('%Y-%m')
                    month=tr.groupby(closed).agg(net=('net','sum'),cost=('cost','sum'),n=('net','size'))
                    ix=pd.date_range(iso(lo)[:7]+'-01',iso(hi-1)[:10],freq='MS').strftime('%Y-%m')
                    months.append(month.reindex(ix,fill_value=0.).rename_axis('month').reset_index().assign(**meta))
                    stats.append(r)
                    books.append(tr.assign(**meta))
                    decisions.append(pd.DataFrame(logs).assign(**meta))
                print(year,interval,case,len(stats),flush=True)
                del quotes
    assert len(stats)==176 and len(paths)==132
    np.savez_compressed(OUT/'days.npz',**paths)
    pd.DataFrame(stats).to_csv(OUT/'annual.csv',index=False)
    pd.concat(months,ignore_index=True).to_csv(OUT/'monthly.csv',index=False)
    for name,data in [('trades',books),('decisions',decisions)]:
        frame=pd.concat(data,ignore_index=True)
        for key in ['at','close']:
            if key in frame:
                frame[key]=pd.to_datetime(frame[key],unit='s',utc=True)
        frame.to_csv(OUT/(name+'.csv'),index=False,float_format='%.10f')


if __name__=='__main__':
    replay()
