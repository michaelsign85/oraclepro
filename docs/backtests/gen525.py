"""Gen 5.25. Independent daily regime tests on the local Gen 5.24 BTCUSD SELL archive."""
from gen524 import (ref, gen520, series, make_tape, m15_trade, simulate, gate, DAY, CAP,
                    START, END, pd, np, json, PLANS, RISKS, FIRST, PERIODS, OUT as PRIOR)
from gen524_stats import drawdown, losses, iso

OUT=ref.WORK/'gen525-btc'
ARMS=['control','daily','reduce30','block30','reverse4','adaptive']


def regimes(h,events):
    """Left-closed UTC bars labeled at the right edge, only available at or after that edge."""
    daily=h.close.resample('1D',label='right',closed='left').last()
    fast=daily.ewm(span=20,adjust=False,min_periods=20).mean()
    slow=daily.ewm(span=50,adjust=False,min_periods=50).mean()
    four=h.resample('4h',label='right',closed='left').agg(
        {'open':'first','low':'min','close':'last','high':'max'})
    full=h.close.resample('4h',label='right',closed='left').count().eq(4)
    complete=full & full.shift(1,fill_value=False)
    reversal=complete & (four.close<four.open) & (four.close<four.low.shift())
    previous=h.close.ffill().shift()
    ret=100*(previous/previous.shift(720)-1)
    records={}
    for at,side,_ in events:
        stamp=pd.Timestamp(at,unit='s',tz='UTC')
        day=stamp.floor('D')
        t4=stamp.floor('4h')
        p,x,y,z=daily[day],fast[day],slow[day],fast[day-pd.Timedelta(days=5)]
        assert side==-1 and np.isfinite([p,x,y,z,ret[stamp]]).all()
        up=p>x>y and x>z
        down=p<x<y and x<z
        records[at]=dict(at=at,day_end=int(day.timestamp()),h4_end=int(t4.timestamp()),
            daily_close=p,ema20=x,ema50=y,ema20_prior=z,regime='up' if up else 'down' if down else 'mixed',
            ret30=ret[stamp],strong=ret[stamp]>=10,reversal=bool(reversal[t4]),h4_complete=bool(complete[t4]))
    return records


def rule(arm,base,f):
    """Return eligible flag and pre-sizing risk ceiling. No stacked filters."""
    up=f['regime']=='up'
    if arm=='daily':
        return not up,base
    if arm=='reduce30':
        return True,.0025 if f['strong'] else base
    if arm=='block30':
        return not f['strong'],base
    if arm=='reverse4':
        return not up or f['reversal'],base
    if arm=='adaptive':
        return True,{'up':.0025,'mixed':.005,'down':.0075}[f['regime']]
    assert arm=='control'
    return True,base


def check_prefix(h,events,features):
    for event in events[::25]+[events[-1]]:
        at=event[0]
        prefix=h.loc[:pd.Timestamp(at,unit='s',tz='UTC')].copy()
        prefix.iloc[-1]=np.nan
        assert regimes(prefix,[event])[at]==features[at]


def replay():
    OUT.mkdir(exist_ok=True)
    spec,h,m,events,ctx=series()
    old=pd.read_csv(PRIOR/'annual.csv')
    months=pd.read_csv(PRIOR/'monthly.csv')
    prior=pd.DataFrame(json.loads((ref.FIT/'events.json').read_bytes()))
    prior=prior[(prior.at_s>=FIRST)&(prior.at_s<START)]
    er,scales=ref.factors(h)
    allowed=ref.build_context('XGB',prior,er,scales)[0]
    ev24=[(int(r.at_s),-1,float(r.atr)) for r in prior.itertuples()
          if r.side==-1 and r.at_s in allowed]
    assert len(ev24)==106
    events=ev24+[e for e in events if e[1]==-1 and e[0]<END]
    assert events==sorted(events)
    features=regimes(h,events)
    check_prefix(h,events,features)
    pd.DataFrame(features.values()).to_csv(OUT/'features.csv',index=False)
    policy=gen520.Policy('35',.35,.75,gen520.widths(h))
    raw=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    assert raw.shape==(808276,10) and raw[:,1].sum()==37272817
    stats,books,monthly=[],[],[]
    for year,(lo,hi) in PERIODS.items():
        ev=[e for e in events if lo<=e[0]<hi]
        context=({a:-1 for a,s,v in ev},{})
        for interval in (['M15'] if year==2024 else ['10s','M15']):
            for scenario in ['base','stress']:
                stress=scenario=='stress'
                if interval=='10s':
                    a=raw[(raw[:,0]>=lo)&(raw[:,0]<hi)]
                    t,q=a[:,0],a[:,2:]/1000.
                    if stress:
                        q[:,4:]=np.maximum(q[:,4:],q[:,:4]+25.)
                    tape=ref.gen5.Market.make(h,spec,3600,stress)
                    quotes=q.tolist()
                    execute=ref.trade
                else:
                    tape,t,q,quotes=make_tape(m,spec,stress)
                    execute=m15_trade
                # The advisory debate cannot veto, but budget, streak and grade can.
                advisory={at:dict(choice='FLAT',sell=dict(score=0)) for at,_,_ in ev}
                # Cached trade path is invariant to account balance after quantity is fixed.
                cache={}
                for arm,risk in [(a,r) for a in ARMS for r in (['R075_35'] if a=='adaptive' else RISKS)]:
                    base=PLANS[risk][0]
                    eligible=[e for e in ev if rule(arm,base,features[e[0]])[0]]
                    def ceiling(at):
                        return rule(arm,base,features[at])[1]
                    clock=[np.array([lo])]
                    path=[np.array([CAP])]
                    def record(market,info,t,q,quotes,at,side,atr,balance,deadline,mode,delay,qty):
                        assert side==-1 and not delay and abs(balance-path[-1][-1])<1e-6
                        key=(at,qty)
                        if key not in cache:
                            cache[key]=execute(market,info,t,q,quotes,at,side,atr,balance,hi,mode,delay,qty)
                        if not cache[key]:
                            return None
                        a=cache[key].copy()
                        marks=np.asarray(a['marks'])
                        assert len(marks)%2==0
                        i=t.searchsorted(at)
                        stamps=t[i:i+len(marks)//2]
                        u=np.repeat(stamps,2)
                        u[1::2]+=9 if interval=='10s' else 899
                        u[-1]=min(u[-1],a['close']+9)
                        assert u[-1]<hi and u[0]>=clock[-1][-1]
                        clock.append(u)
                        path.append(balance+marks)
                        a.update(ceiling=100*ceiling(at),**features[at])
                        return a
                    r,b=simulate(year,scenario,0,risk,{'35':policy},tape,t,q,quotes,eligible,context,
                                 advisory,True,veto_fn=gate('HK',[]),trade_fn=record,risk_fn=ceiling)
                    assert (b.side==-1).all() and (b.risk_pct<=b.ceiling+1e-7).all()
                    assert (b.day_end<=b['at']).all() and (b.h4_end<=b['at']).all()
                    times,equity=np.concatenate(clock),np.concatenate(path)
                    assert (np.diff(times)>=0).all()
                    r.update(**drawdown(times,equity,hi),**losses(b.net.to_numpy()))
                    assert abs(r['dd_pct_path']-r['dd_pct'])<1e-6
                    parent=f'{year}_{interval}_{scenario}_{risk}'
                    tag=parent+'_'+arm
                    check=old[old.tag==parent].iloc[0]
                    if arm=='control':
                        for k in ('n','net','cost','dd','dd_pct','worst','dd_days','max_days','streak','recovered'):
                            assert abs(float(r[k])-float(check[k]))<1e-6,(tag,k,r[k],check[k])
                    mkt=months[(months.year==year)&(months.interval==interval)&
                              (months.scenario==scenario)&(months['mode']==risk)]
                    meta=dict(year=year,scenario=scenario,interval=interval,arm=arm,mode=risk,tag=tag)
                    close=pd.to_datetime(b.close,unit='s',utc=True).dt.strftime('%Y-%m')
                    net=b.groupby(close).net.sum().reindex(mkt.month,fill_value=0.)
                    assert abs(net.sum()-r['net'])<1e-6
                    for x in mkt.itertuples():
                        tr=b[close==x.month]
                        monthly.append(dict(**meta,month=x.month,btc=x.btc,partial=x.partial,
                                            n=len(tr),cost=tr.cost.sum(),net=tr.net.sum()))
                    r.update(**meta,signals=len(ev),excluded=len(ev)-len(eligible),
                             positive_months=int((net>=.005).sum()),worst_month=net.min(),
                             bull_n=int(b.strong.sum()),bull_net=b.loc[b.strong,'net'].sum(),
                             up_n=int((b.regime=='up').sum()),up_net=b.loc[b.regime=='up','net'].sum(),
                             delta_net=r['net']-check.net,delta_dd=r['dd_pct']-check.dd_pct,
                             avg_ceiling=b.ceiling.mean())
                    stats.append(r)
                    books.append(b.assign(**meta))
                print(year,interval,scenario,'completed',len(stats),flush=True)
                del quotes,cache
    assert len(stats)==160
    pd.DataFrame(stats).to_csv(OUT/'annual.csv',index=False)
    pd.DataFrame(monthly).to_csv(OUT/'monthly.csv',index=False)
    trades=pd.concat(books,ignore_index=True)
    for key in ('at','close','day_end','h4_end'):
        trades[key]=pd.to_datetime(trades[key],unit='s',utc=True)
    trades.to_csv(OUT/'trades.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    replay()
