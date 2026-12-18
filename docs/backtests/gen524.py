"""Gen 5.24. Offline replay of Gen 5.23 SELL with intratrade equity and UTC dates."""
from gen523 import (ref, gen520, series, make_tape, m15_trade, simulate, gate, DAY, CAP,
                    START, END, pd, np, json)
from gen521 import PLANS

OUT=ref.WORK/'gen524-btc'
FIRST=ref.gen5.utc('2024-02-08')
RISKS=['R050_35','R075_35','R100_35']
PLANS['R100_35']=(.01,.10,'35')
PERIODS={2024:(FIRST,START),2025:(START,ref.TEST),2026:(ref.TEST,END)}


def replay():
    OUT.mkdir(exist_ok=True)
    spec,h,m,events,ctx=series()
    old=pd.read_csv(ref.WORK/'gen523-btc'/'all_summary.csv')
    old=old.query("strategy=='SELL' and profile=='observe'")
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
    raw=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    assert raw.shape==(808276,10) and raw[:,1].sum()==37272817
    hourly=h.loc[(h.index>=pd.Timestamp(FIRST-31*DAY,unit='s',tz='UTC')) &
                 (h.index<pd.Timestamp(END,unit='s',tz='UTC')),['open','close']]
    hourly.to_csv(OUT/'btc.csv')
    stats,books,paths=[],[],{}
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
                for risk in RISKS:
                    clock=[np.array([lo])]
                    path=[np.array([CAP])]
                    def record(market,info,t,q,quotes,at,side,atr,balance,deadline,mode,delay,qty):
                        assert side==-1 and not delay and abs(balance-path[-1][-1])<1e-6
                        a=execute(market,info,t,q,quotes,at,side,atr,balance,hi,mode,delay,qty)
                        if a:
                            marks=np.array(a['marks'])
                            assert len(marks)%2==0
                            i=t.searchsorted(at)
                            stamps=t[i:i+len(marks)//2]
                            u=np.repeat(stamps,2)
                            u[1::2]+=9 if interval=='10s' else 899
                            u[-1]=min(u[-1],a['close']+9)
                            assert u[-1]<hi and u[0]>=clock[-1][-1]
                            clock.append(u)
                            path.append(balance+marks)
                        return a
                    log=[]
                    r,b=simulate(year,scenario,0,risk,{'35':policy},tape,t,q,quotes,ev,context,
                                 advisory,True,veto_fn=gate('HK',log),trade_fn=record)
                    assert (b.side==-1).all() and (b.risk_pct<=PLANS[risk][0]*100+1e-7).all()
                    if year!=2024 and risk!='R100_35':
                        check=old.query('year==@year and scenario==@scenario and interval==@interval and mode==@risk').iloc[0]
                        for k in ('n','net','cost','dd','dd_pct','worst'):
                            assert abs(r[k]-check[k])<1e-6,(year,interval,risk,k,r[k],check[k])
                    times,equity=np.concatenate(clock),np.concatenate(path)
                    assert (np.diff(times)>=0).all()
                    peak=np.maximum.accumulate(equity)
                    assert abs(((peak-equity)/peak*100).max()-r['dd_pct'])<1e-8
                    tag=f'{year}_{interval}_{scenario}_{risk}'
                    paths[tag+'_time']=times
                    paths[tag+'_equity']=equity
                    r.update(interval=interval,tag=tag,signals=len(ev),risk_cap=PLANS[risk][0]*100)
                    stats.append(r)
                    books.append(b.assign(interval=interval,tag=tag))
                print(year,interval,scenario,'completed',len(stats),flush=True)
                del quotes
    assert len(stats)==30
    pd.DataFrame(stats).to_csv(OUT/'replay.csv',index=False)
    pd.concat(books,ignore_index=True).to_csv(OUT/'book.csv',index=False)
    np.savez_compressed(OUT/'paths.npz',**paths)


if __name__=='__main__':
    replay()
