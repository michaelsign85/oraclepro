"""Gen 5.23. Local archives only. Separate complete M15 study and 10s SELL control."""
from itertools import product
from gen522 import ref,gen520,simulate,history,bull_bear,gate,cached_trades,pd,np,json,RISKS
from gen51 import calibrate
from gen513 import scaled

OUT=ref.WORK/'gen523-btc'
DAY=86400
START=ref.VALID
END=ref.END
CAP=10000.
PROFILES=['observe','M15/H1','H1/H4']


def series():
    spec,h,events,ctx=ref.inputs()
    packs=[ref.load(ref.HISTORY/(name+'.json.gz')) for name in
           ('gen518-btcusd-m15-pre2025','gen52-btcusd-m15-2025','gen5-btcusd-20261215')]
    frames=[ref.gen5.read_frame(p,900) for p in [packs[0],packs[1],packs[2]['M15']]]
    m=frames[0]
    for x in frames[1:]:
        shared=m.dropna().index.intersection(x.dropna().index)
        np.testing.assert_allclose(m.loc[shared,['open','close']],x.loc[shared,['open','close']],atol=.001,rtol=0)
        m=m.combine_first(x)
    m=m.asfreq('900s')
    assert int(m.index[-1].timestamp())==END-900
    return spec,h,m,events,ctx


def make_tape(m,spec,stress,seconds=900):
    market=ref.gen5.Market.make(m,spec,seconds,stress)
    valid=np.isfinite(market.quotes).all(axis=1)
    t=market.times[valid]
    raw=market.quotes[valid]
    q=np.column_stack((raw[:,:4],raw[:,:4]+raw[:,4:5]))
    assert q.shape==(len(t),8) and (q[:,4]>q[:,0]).all()
    return market,t,q,q.tolist()


def bars_by_time(frame):
    return {int(ix.timestamp()):(int(ix.timestamp()),*r)
            for ix,r in zip(frame.index,frame[['open','high','low','close']].to_numpy())
            if np.isfinite(r).all()}


def debate(rows,at,sec,spread):
    # Identical evidence weights to the demo, with the slower candle aligned in UTC.
    assert sec in (900,3600)
    bars=[rows.get(i) for i in range(at-24*sec,at,sec)]
    until=at//(4*sec)*(4*sec)
    if any(b is None for b in bars):
        return bull_bear.flat('BTCUSD',at,'gap')
    assert bars[-1][0]+sec==at and until<=at<until+4*sec
    delta=rows[until-sec][4]-rows[until-4*sec][1]
    atr=sum(max(bars[i][2],bars[i-1][4])-min(bars[i][3],bars[i-1][4]) for i in range(-14,0))/14
    if not atr>0:
        return bull_bear.flat('BTCUSD',at,'ATR')
    buy,sell=[bull_bear.evidence(bars,delta,atr,d) for d in (1,-1)]
    choice,reason=bull_bear.judge(buy['score'],sell['score'],spread/atr)
    return dict(symbol='BTCUSD',close=at,at=at,buy=buy,sell=sell,choice=choice,reason=reason)


def m15_trade(m,info,t,q,quotes,at,side,atr,balance,end,mode,delay,qty,*,symmetric=False,release_at=None):
    # SL changes at each bar opening. A conflict inside a bar pays SL first.
    seconds=m.seconds
    assert seconds in (300,900)
    k=900//seconds
    assert not delay
    end=min(end,END)
    i=t.searchsorted(at)
    if i>=len(t) or t[i]!=at:
        return None
    bid,ask=q[i,0],q[i,4]
    spread0=ask-bid
    bracket=m.bracket(bid,side,spread0,atr,balance)
    if not bracket:
        return None
    entry,sl,tp,volume,_=bracket
    assert 0<qty<=volume+1e-8
    dist=abs(entry-sl)
    if dist<1.5*spread0:
        return None
    guard=mode.position(at,side,atr,entry,qty)
    deadline=min(end,at+(24 if side>0 and not symmetric else 12)*3600)
    minimum=max(info.trade_freeze_level,info.trade_stops_level)*info.point
    rate=info.swap_long if side>0 else info.swap_short
    swap=peak=0.
    updates=gap=0
    marks=[]
    for j in range(i,len(t)):
        ts=int(t[j])
        b,bh,bl,bc,a,ah,al,ac=quotes[j]
        spread=a-b
        opening,low,high,close=(b,bl,bh,bc) if side==1 else (a,al,ah,ac)
        if j>i:
            swap+=ref.gen5.rollover(int(t[j-1]),ts,quotes[j-1][3],qty,rate,m.spec)
            gap=max(gap,ts-int(t[j-1]))
        pnl=(side*(opening-entry)-m.fee)*qty+swap
        marks.append(pnl)
        peak=max(peak,pnl)
        exit_at=ts
        if side*(opening-sl)<=0:
            fill,reason=opening,'stop'
            break
        if side*(opening-tp)>=0:
            fill,reason=tp,'target'
            break
        if ts>=deadline:
            fill,reason=opening,'time'
            break
        # Offline Gen 5.28 only. A new, closed-bar signal can release the slot
        # at the current open, after exchange protective orders have priority.
        if release_at is not None and ts==release_at:
            fill,reason=opening,'priority'
            break
        if not symmetric and side==1 and ts%900==0 and ts>=at+2700 and j-i>=3*k and ts-t[j-3*k]==2700:
            closes=q[j-2*k-1:j:k,3]
            assert len(closes)==3
            if ref.btc_demo.exit_reason(ref.NS(type=0,price_open=entry),at,dist,closes,ts):
                fill,reason=opening,'deterioration'
                break
        level=guard.check_stop(ts,opening,minimum,dist,swap,m.slip,m.fee)
        if level is not None and side*(level-sl)>0 and side*(opening-level)>=minimum-1e-8:
            sl=round(level,3)
            updates+=1
        exit_at=ts+seconds-10
        if side*((low if side>0 else high)-sl)<=0:
            fill,reason=sl,'stop'
            break
        if side*((high if side>0 else low)-tp)>=0:
            fill,reason=tp,'target'
            break
        if ts+seconds>=deadline or j+1==len(t) or t[j+1]>=end:
            fill,reason=close,'end' if deadline==end else 'time'
            break
        marks.append((side*(close-entry)-m.fee)*qty+swap)
    else:
        raise ValueError('Missing price')
    slip_out=0. if reason=='target' else m.slip
    fill-=side*slip_out
    net=(side*(fill-entry)-m.fee)*qty+swap
    marks.append(net)
    fee=m.fee*qty
    friction=(spread0+spread)*qty/2
    slip=(m.slip+slip_out)*qty
    return dict(at=at,close=exit_at,side=side,qty=qty,entry=entry,exit=fill,sl=sl,risk=dist*qty,
                net=net,reason=reason,swap=swap,spread=friction,slip=slip,fee=fee,updates=updates,
                peak=peak,marks=marks,cost=friction+slip+fee-swap,max_gap=max(0,gap-seconds),**guard.audit())


def calibration(spec,h,m,model_exit):
    # Out-of-training calibration, only on the prior year's TREND_4H buys.
    # Labels use a fixed reference account and the same entry sizing as historical XGB training.
    signals=ref.gen5.signals(h)
    buys=signals.loc[(signals.side==1)&(signals.rule=='TREND_4H')].copy()
    buys['ts']=buys.index.as_unit('s').asi8
    _,scales=ref.factors(h)
    market,t,q,quotes=make_tape(m,spec,False)
    info=ref.NS(**spec)
    labels={}
    for r in buys.itertuples():
        at=r.ts
        if at<t[0] or at+DAY>=END:
            continue
        i=t.searchsorted(at)
        if i+95>=len(t) or t[i]!=at or t[i+95]!=at+DAY-900:
            continue
        bracket=market.bracket(q[i,0],1,q[i,4]-q[i,0],r.atr,CAP)
        if bracket:
            tr=m15_trade(market,info,t,q,quotes,at,1,r.atr,CAP,END,model_exit,0,bracket[3])
            if tr:
                labels[at]=tr['net']
    folds=json.loads((ref.FIT/'audit.json').read_bytes())['folds'][-8:]
    stats,all_scores=[],[]
    for fold in folds:
        tag=fold['start']
        lo,hi,cal=[ref.gen5.utc(fold[k]) for k in ('start','end','cal_from')]
        assert pd.Timestamp(fold['last_train_plus_24h']).timestamp()<cal
        raw=(ref.FIT/(tag+'.json')).read_bytes()
        model=ref.btc_shadow.Trees(raw,dict(fold,slope=1.,offset=0.))
        select=buys[(buys.ts>=cal)&(buys.ts+DAY<lo)&buys.ts.isin(labels)]
        assert len(select)>100 and select.ts.max()+DAY<lo
        x=np.array([model.score(r) for _,r in select.iterrows()])
        y=np.array([labels[k] for k in select.ts])
        ts=select.ts.to_numpy()
        weights=1./(np.searchsorted(ts,ts+DAY)-np.searchsorted(ts,ts-DAY,'right'))
        fit=calibrate(x,y,weights)
        now=buys[(buys.ts>=lo)&(buys.ts<hi)]
        for _,r in now.iterrows():
            at=int(r.ts)
            pred=model.score(r)
            ev=fit['slope']*pred+fit['offset']
            old=fold['slope']*pred+fold['offset']
            vol=0<scales[at]<1
            all_scores.append(dict(fold=tag,at=at,side=1,atr=r.atr,raw=pred,ev=ev,original=old,
                            vol=vol,scale=scales[at],ok=vol and ev>=.75 and fit['slope']>0,
                            old_ok=vol and old>=.75))
        stats.append(dict(fold=tag,n=len(select),cal_start=int(ts.min()),cal_end=int(ts.max()+DAY),
                          train_end=fold['last_train_plus_24h'],**fit))
    b=pd.DataFrame(all_scores)
    assert b['at'].is_unique
    old=pd.read_csv(ref.WORK/'gen522-btc'/'buy.csv')
    old=old[pd.to_datetime(old['at']).astype('int64')//10**9<END]
    np.testing.assert_allclose(b.original,old.ev,atol=.00001)
    b.to_csv(OUT/'scores.csv',index=False)
    result=pd.DataFrame(stats).merge(b.groupby('fold').agg(signals=('at','size'),previous=('old_ok','sum'),
                      eligible=('ok','sum'),max_ev=('ev','max')),on='fold')
    result.to_csv(OUT/'calibration.csv',index=False)
    print(result[['fold','n','slope','offset','signals','previous','eligible','max_ev']].round(3).to_string(index=False),flush=True)
    return b


def process(spec,h,m,events,ctx,b,stop,check5=False):
    short=[e for e in events if e[1]==-1 and e[0]<END]
    books,summary,decisions=[],[],[]
    frames={'M15/H1':(bars_by_time(m),900),'H1/H4':(bars_by_time(h),3600)}
    if check5:
        m5=ref.gen5.read_frame(ref.load(ref.HISTORY/'gen55-deriv-m1-m5.json.gz')['M5'],300)
        m5rows=list(bars_by_time(m5).values())
        mt=np.array([r[0] for r in m5rows])
        pre={}
        for at in set([e[0] for e in short]+b['at'].tolist()):
            k=mt.searchsorted(at)
            pre[at]=m5rows[max(0,k-24):k]
    else:
        data=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
        assert data.shape==(808276,10) and data[:,1].sum()==37272817
        pre=history(data,short)
    for year,lo,end in [(2025,START,ref.TEST),(2026,ref.TEST,END)]:
        if check5 and year!=2026:
            continue
        sell=[e for e in short if lo<=e[0]<end]
        buys=b[(b['at']>=lo)&(b['at']<end)]
        bundles={'SELL':sell}
        for flag,name in [('old_ok','F'),('ok','Recal')]:
            extra=[(int(r.at),1,float(r.atr)) for r in buys[buys[flag]].itertuples()]
            both=sorted(sell+extra)
            times=[a for a,s,v in both]
            bundles[name]=[e for e in both if times.count(e[0])==1]
        sizes={int(r.at):scaled(float(r.scale),25) for r in buys.itertuples()}
        for step,case in product(['M5'] if check5 else ['M15','10s'],['base','stress']):
            if step=='M5':
                tape,t,q,quotes=make_tape(m5,spec,case=='stress',300)
                policies=bundles
                profiles=PROFILES+['M5/M15']
                trade=m15_trade
            elif step=='M15':
                tape,t,q,quotes=make_tape(m,spec,case=='stress')
                policies=bundles
                profiles=PROFILES
                trade=m15_trade
            else:
                a=data[(data[:,0]>=lo)&(data[:,0]<end)]
                t,q=a[:,0],a[:,2:]/1000
                if case=='stress':
                    q[:,4:]=np.maximum(q[:,4:],q[:,:4]+25.)
                quotes=q.tolist()
                tape=ref.gen5.Market.make(h,spec,3600,case=='stress')
                policies={'SELL':sell}
                profiles=PROFILES+['M5/M15']
                replay=cached_trades()
                def trade(market,info,t,q,quotes,at,side,atr,balance,deadline,mode,delay,qty):
                    return replay(market,info,t,q,quotes,at,side,atr,balance,
                                  min(end,deadline),mode,delay,qty)
            for tf in profiles:
                reads={}
                for at in set(k for items in policies.values() for k,_,_ in items):
                    i=t.searchsorted(at)
                    if i>=len(t) or t[i]-at>=300:
                        continue
                    bid,ask=q[i,0],q[i,4]
                    if tf=='M5/M15':
                        reads[at]=bull_bear.analyze('BTCUSD',pre[at],int(t[i]),bid,ask,int(t[i]))
                    else:
                        rows,sec=frames['M15/H1' if tf=='observe' else tf]
                        reads[at]=debate(rows,at,sec,ask-bid)
                for risk,strategy in product(RISKS,policies):
                    ev=policies[strategy]
                    context=({a:s for a,s,v in ev},sizes)
                    log=[]
                    result,book=simulate(year,case,0,risk,{'35':stop},tape,t,q,quotes,ev,context,reads,True,
                         veto_fn=gate('HK' if tf=='observe' else 'BHK',log),trade_fn=trade)
                    meta=dict(interval=step,profile=tf,strategy=strategy,year=year,scenario=case,mode=risk)
                    result.update(**meta,sell=result['n']-result['buy'],signals=len(ev),
                        buy_net=book.loc[book.side==1,'net'].sum(),sell_net=book.loc[book.side==-1,'net'].sum())
                    summary.append(result)
                    books.append(book.assign(**meta))
                    decisions.append(pd.DataFrame(log).assign(**meta))
            print(year,step,case,len(summary),flush=True)
            del quotes,trade
    assert len(summary)==(48 if check5 else 104)
    for name,df in [('summary',pd.DataFrame(summary)),('trades',pd.concat(books)),('decisions',pd.concat(decisions))]:
        for k in ('at','close'):
            if k in df:
                df[k]=pd.to_datetime(df[k],unit='s',utc=True)
        df.to_csv(OUT/(name+('_m5' if check5 else '')+'.csv'),index=False,float_format='%.8f')


def main():
    OUT.mkdir(exist_ok=True)
    spec,h,m,events,ctx=series()
    stop=gen520.Policy('35',.35,.75,gen520.widths(h))
    b=calibration(spec,h,m,stop)
    process(spec,h,m,events,ctx,b,stop)
    process(spec,h,m,events,ctx,b,stop,True)


if __name__=='__main__':
    main()
