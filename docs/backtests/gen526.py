"""Gen 5.26. Independent hourly BTC entries on the same execution tape. Offline only."""
from gen524 import (ref, gen520, series, make_tape, m15_trade, simulate, gate, DAY, CAP,
                    START, END, pd, np, json, PLANS, RISKS, FIRST, PERIODS, OUT as PRIOR)
from gen524_stats import drawdown, losses, iso

OUT=ref.WORK/'gen526-btc'

ARMS=['sell','buy','mean','breakout']


def signals(h):
    # Index is the decision hour, all features end at the prior close.
    c=h.close.shift()
    o=h.open.shift()
    l=h.low.shift()
    u=h.high.shift()
    tr=pd.concat([u-l,(u-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1)
    atr=tr.rolling(14).mean()
    ema=c.ewm(span=20,adjust=False,min_periods=20).mean()
    r=h.close.resample('4h',label='right',closed='left')
    f=r.last().where(r.count()==4)
    trend=(f>f.ewm(span=20,min_periods=20,adjust=False).mean()) & (
        f.ewm(span=20,min_periods=20,adjust=False).mean()>f.ewm(span=50,min_periods=50,adjust=False).mean())
    buy=trend.reindex(h.index,method='ffill').eq(True)&(l<=ema)&(c>ema)&(c>o)
    center=c.rolling(20).mean()
    dev=c.rolling(20).std(ddof=0)*2
    lower,upper=center-dev,center+dev
    er=c.diff(24).abs()/c.diff().abs().rolling(24).sum()
    inside=(c>lower)&(c<upper)&(er<.30)
    mean=np.select([inside&(c.shift()<lower.shift()),inside&(c.shift()>upper.shift())],[1,-1],0)
    width=(2*dev/center).shift()
    expansion=(width<width.rolling(120,min_periods=100).median())&(tr>1.5*atr.shift())
    br=np.select([expansion&(c>u.shift().rolling(12).max()),
                  expansion&(c<l.shift().rolling(12).min())],[1,-1],0)
    frame=pd.DataFrame(dict(buy=buy.astype(int),mean=mean,breakout=br,atr=atr))
    return frame.loc[(atr>0)&(c.rolling(25).count()==25)]


def candidate_events(h,widths):
    frame=signals(h)
    arms={}
    for key in ARMS[1:]:
        data=frame.loc[frame[key]!=0,[key,'atr']]
        rows=[(int(stamp.timestamp()),int(side),float(atr)) for stamp,(side,atr) in data.iterrows()
              if FIRST<=stamp.timestamp()<END]
        assert all(abs(widths[at//3600]*2-atr)<1e-6 for at,_,atr in rows)
        for at,side,a in rows[::50]+[rows[-1]]:
            stamp=pd.Timestamp(at,unit='s',tz='UTC')
            prefix=h.loc[:stamp].copy()
            prefix.iloc[-1]=np.nan
            sample=signals(prefix).loc[stamp]
            assert sample[key]==side and abs(sample.atr-a)<1e-6
        arms[key]=rows
    return arms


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
    policy=gen520.Policy('35',.35,.75,gen520.widths(h))
    arms=dict(sell=events,**candidate_events(h,policy.widths))
    pd.DataFrame([dict(arm=k,at=iso(a),side=s,atr=v) for k in ARMS for a,s,v in arms[k]]).to_csv(
        OUT/'signals.csv',index=False)
    m5=ref.gen5.read_frame(ref.load(ref.HISTORY/'gen55-deriv-m1-m5.json.gz')['M5'],300)
    print(m5.index[[0,-1]],{k:len(v) for k,v in arms.items()},flush=True)
    assert m5.index[0].timestamp()<=ref.TEST and m5.index[-1].timestamp()>=END-300
    stats,books,monthly=[],[],[]
    for year,(lo,hi) in PERIODS.items():
        for interval in (['M15','M5'] if year==2026 else ['M15']):
            for scenario in ['base','stress']:
                tape,t,q,quotes=make_tape(m if interval=='M15' else m5,spec,scenario=='stress',
                                          900 if interval=='M15' else 300)
                for risk in RISKS:
                    for arm in ARMS:
                        ev=[e for e in arms[arm] if lo<=e[0]<hi]
                        context=({a:s for a,s,v in ev},{a:1. for a,s,v in ev if s==1})
                        advisory={at:dict(choice='FLAT',sell=dict(score=0),buy=dict(score=0)) for at,_,_ in ev}
                        clock=[np.array([lo])]
                        path=[np.array([CAP])]
                        def record(market,info,t,q,quotes,at,side,atr,balance,deadline,mode,delay,qty):
                            assert not delay and abs(balance-path[-1][-1])<1e-6
                            a=m15_trade(market,info,t,q,quotes,at,side,atr,balance,hi,mode,delay,qty,
                                        symmetric=True)
                            if not a:
                                return None
                            marks=np.asarray(a['marks'])
                            assert len(marks)%2==0
                            i=t.searchsorted(at)
                            u=np.repeat(t[i:i+len(marks)//2],2)
                            u[1::2]+=market.seconds-1
                            u[-1]=min(u[-1],a['close']+9)
                            assert u[-1]<hi and u[0]>=clock[-1][-1]
                            clock.append(u)
                            path.append(balance+marks)
                            return a
                        r,b=simulate(year,scenario,0,risk,{'35':policy},tape,t,q,quotes,ev,context,
                                     advisory,True,veto_fn=gate('HK',[]),trade_fn=record)
                        assert (b.risk_pct<=PLANS[risk][0]*100+1e-7).all()
                        times,equity=np.concatenate(clock),np.concatenate(path)
                        assert (np.diff(times)>=0).all()
                        r.update(**drawdown(times,equity,hi),**losses(b.net.to_numpy()))
                        assert abs(r['dd_pct_path']-r['dd_pct'])<1e-6
                        parent=f'{year}_{interval}_{scenario}_{risk}'
                        tag=parent+'_'+arm
                        if arm=='sell':
                            if interval=='M15':
                                check=old[old.tag==parent].iloc[0]
                                for k in ('n','net','cost','dd','dd_pct','worst','dd_days','max_days','streak','recovered'):
                                    assert abs(float(r[k])-float(check[k]))<1e-6,(tag,k,r[k],check[k])
                            ref_net,ref_dd=r['net'],r['dd_pct']
                            s=int(pd.Timestamp(r['start']).timestamp())
                            e=int(pd.Timestamp(r['recovery']).timestamp()) if r['recovered'] else hi
                        window=equity[times.searchsorted(e,side='right')-1]-equity[times.searchsorted(s)-1]
                        mkt=months[(months.year==year)&(months.interval=='M15')&
                                  (months.scenario==scenario)&(months['mode']==risk)]
                        meta=dict(year=year,scenario=scenario,interval=interval,arm=arm,mode=risk,tag=tag)
                        close=pd.to_datetime(b.close,unit='s',utc=True).dt.strftime('%Y-%m')
                        net=b.groupby(close).net.sum().reindex(mkt.month,fill_value=0.)
                        assert abs(net.sum()-r['net'])<1e-6
                        for x in mkt.itertuples():
                            tr=b[close==x.month]
                            monthly.append(dict(**meta,month=x.month,btc=x.btc,partial=x.partial,
                                                n=len(tr),cost=tr.cost.sum(),net=tr.net.sum()))
                        r.update(**meta,signals=len(ev),positive_months=int((net>=.005).sum()),
                                 worst_month=net.min(),buy_net=b.loc[b.side==1,'net'].sum(),
                                 sell_net=b.loc[b.side==-1,'net'].sum(),delta_net=r['net']-ref_net,
                                 delta_dd=r['dd_pct']-ref_dd,sell_window_pnl=window,
                                 sell_start=iso(s),sell_end=iso(e))
                        stats.append(r)
                        books.append(b.assign(**meta))
                print(year,interval,scenario,'completed',len(stats),flush=True)
                del quotes
    assert len(stats)==96
    pd.DataFrame(stats).to_csv(OUT/'annual.csv',index=False)
    pd.DataFrame(monthly).to_csv(OUT/'monthly.csv',index=False)
    trades=pd.concat(books,ignore_index=True)
    for key in ('at','close'):
        trades[key]=pd.to_datetime(trades[key],unit='s',utc=True)
    trades.to_csv(OUT/'trades.csv',index=False,float_format='%.8f')


if __name__=='__main__':
    replay()
