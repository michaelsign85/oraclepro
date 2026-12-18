"""Gen 5.24 metrics and paired calendar-block bootstrap, BTCUSD SELL only."""
from gen524 import OUT, PERIODS, DAY, CAP, RISKS, pd, np, json
from itertools import product

SEED=5242026
REPS=10000


def iso(t):
    return pd.Timestamp(int(t),unit='s',tz='UTC').isoformat()


def losses(xs):
    # A flat close does not heal a loss streak for Risk Wall. Also compute strict streaks.
    run=strict=worst=unbroken=0
    loss=worst_loss=0.
    for x in np.round(xs,2):
        if x<0:
            run+=1
            strict+=1
            loss+=x
        else:
            strict=0
            if x>0:
                run=0
                loss=0.
        worst=max(worst,run)
        unbroken=max(unbroken,strict)
        worst_loss=min(worst_loss,loss)
    return dict(streak=worst,strict=unbroken,streak_net=worst_loss)


def drawdown(ts,eq,end):
    high=np.maximum.accumulate(eq)
    dd=100*(1-eq/high)
    peak=dd.argmax()
    if not dd[peak]>1e-9:
        return dict(dd_pct_path=0.,dd_days=0.,recovered=True,max_days=0.,longest_open=False,
                    trough_days=0.,start=None,trough=None,recovery=None)
    down=dd>1e-9
    i=np.flatnonzero(np.diff(np.r_[False,down].astype(int))==1)
    j=np.flatnonzero(np.diff(np.r_[down,False].astype(int))==-1)+1
    assert len(i)==len(j)
    recoveries=np.r_[ts,end][j]
    # Start at the first observation below the high, not an idle day at the high.
    duration=(recoveries-ts[i])/DAY
    k=np.searchsorted(i,peak,side='right')-1
    assert i[k]<=peak<j[k]
    longest=duration.argmax()
    return dict(dd_pct_path=dd[peak],dd_days=duration[k],recovered=j[k]<len(eq),
                max_days=duration[longest],longest_open=j[longest]==len(eq),
                trough_days=(recoveries[k]-ts[peak])/DAY,
                start=iso(ts[i[k]]),trough=iso(ts[peak]),
                recovery=iso(recoveries[k]) if j[k]<len(eq) else None)


def daily(ts,eq,lo,hi):
    # Each day retains its high, low, intraday drawdown and close relative to the prior close.
    result=[]
    bounds=ts.searchsorted(np.arange(lo,hi+1,DAY))
    before=CAP
    for i,j in zip(bounds,bounds[1:]):
        day=np.r_[before,eq[i:j]]/before
        result.append((day[-1],day.max(),day.min(),(1-day/np.maximum.accumulate(day)).max()))
        if i<j:
            before=eq[j-1]
    d=np.array(result)
    assert abs(d[:,0].prod()-eq[-1]/CAP)<1e-8
    return d


def risks(paths):
    # Sequence of daily OHLC-like summaries. Intraday DD is measured, not inferred from high/low order.
    close,high,low,internal=paths.transpose(2,0,1)
    equity=np.cumprod(close,axis=1)
    prior=np.column_stack((np.ones(len(paths)),equity[:,:-1]))
    peaks=np.maximum.accumulate(prior*high,axis=1)
    prev_high=np.column_stack((np.ones(len(paths)),peaks[:,:-1]))
    dd=np.maximum(internal,1-prior*low/prev_high).max(axis=1)
    # Reset on any intraday recovery of yesterday's peak. A close just below
    # a new intraday record must not extend a prior drawdown across that record.
    underwater=prior*high<prev_high-1e-10
    clocks=np.arange(1,equity.shape[1]+1,dtype=np.int32)
    last=np.maximum.accumulate(np.where(underwater,0,clocks),axis=1)
    longest=(clocks-last).max(axis=1)
    return np.column_stack(((equity[:,-1]-1)*CAP,100*dd,longest))


def monte(source,years=(2025,2026)):
    rows=[]
    for case,block in product(['base','stress'],[7,28]):
        rng=np.random.default_rng(SEED+block)
        # Same draws at all risk levels and both price assumptions. No block crosses a year boundary.
        avail=[np.concatenate([np.arange(len(source[y,case,r])-block+1)+sum(
            len(source[z,case,r]) for z in years if z<y) for y in years]) for r in RISKS]
        assert all(np.array_equal(avail[0],a) for a in avail)
        frames={r:np.concatenate([source[y,case,r] for y in years]) for r in RISKS}
        draws={r:[] for r in RISKS}
        for _ in range(REPS//250):
            first=rng.choice(avail[0],size=(250,(365+block-1)//block))
            ix=(first[:,:,None]+np.arange(block)).reshape(250,-1)[:,:365]
            for r in RISKS:
                draws[r].append(risks(frames[r][ix]))
        totals={r:np.concatenate(draws[r]) for r in RISKS}
        for risk in RISKS:
            pnl,dd,days=totals[risk].T
            row=dict(scenario=case,mode=risk,block=block,n=len(pnl),seed=SEED+block,
                     negative_pct=(pnl<0).mean()*100,dd5_pct=(dd>=5).mean()*100,
                     dd10_pct=(dd>=10).mean()*100,beat075_pct=(pnl>totals['R075_35'][:,0]).mean()*100)
            for name,values in [('net',pnl),('dd',dd),('longest',days)]:
                for q in (5,50,95,99):
                    row[f'{name}_p{q}']=np.percentile(values,q)
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    s=pd.read_csv(OUT/'replay.csv')
    b=pd.read_csv(OUT/'book.csv')
    btc=pd.read_csv(OUT/'btc.csv',index_col=0,parse_dates=True)
    # Regime at entry is based on the last closed H1, excluding the entry hour.
    previous=btc.close.ffill().shift(1)
    ret=(previous/previous.shift(720)-1)*100
    b['prior30']=ret.reindex(pd.to_datetime(b['at'],unit='s',utc=True)).to_numpy()
    assert b.prior30.notna().all()
    b['bull']=b.prior30>=10
    assert (b.side==-1).all() and not b.duplicated(['tag','at']).any()
    np.testing.assert_allclose(b.net,b.side*(b.exit-b.entry)*b.qty+b.swap-b.fee,atol=1e-6)
    np.testing.assert_allclose(b.cost,b.spread+b.slip+b.fee-b.swap,atol=1e-6)
    archives=np.load(OUT/'paths.npz')
    series={}
    control={}
    annual,monthly,regimes=[],[],[]
    for r in s.itertuples(index=False):
        meta=dict(year=r.year,interval=r.interval,scenario=r.scenario,mode=r.mode,risk=r.risk_cap)
        lo,hi=PERIODS[r.year]
        ts=archives[r.tag+'_time']
        eq=archives[r.tag+'_equity']
        trades=b[b.tag==r.tag]
        assert len(trades)==r.n and abs(trades.net.sum()-r.net)<1e-5 and abs(trades.cost.sum()-r.cost)<1e-5
        assert (trades['at'].to_numpy()[1:]>trades.close.to_numpy()[:-1]).all()
        dd=drawdown(ts,eq,hi)
        assert abs(dd['dd_pct_path']-r.dd_pct)<1e-6
        days=daily(ts,eq,lo,hi)
        check=risks(days[None,:,:])[0]
        np.testing.assert_allclose(check[:2],[r.net,r.dd_pct],atol=1e-6)
        if r.interval=='10s':
            series[r.year,r.scenario,r.mode]=days
        else:
            control[r.year,r.scenario,r.mode]=days
        for bull in [True,False]:
            tr=trades[trades.bull==bull]
            regimes.append(dict(**meta,bull=bull,n=len(tr),net=tr.net.sum(),cost=tr.cost.sum(),
                           worst=tr.net.min(),wins=(tr.net>=.005).sum(),losses=(tr.net<=-.005).sum()))
        start,end=[pd.Timestamp(k,unit='s',tz='UTC') for k in (lo,hi)]
        edges=[lo]+[int(k.timestamp()) for k in pd.date_range(start,end,freq='MS') if start<k<end]+[hi]
        group=[]
        for a,z in zip(edges,edges[1:]):
            i,j=ts.searchsorted([a,z])
            first=eq[i-1] if i else CAP
            curve=np.r_[first,eq[i:j]]
            month=iso(a)[:7]
            px=btc.loc[iso(a):iso(z-3600)].dropna()
            spot=100*(px.close.iloc[-1]/px.open.iloc[0]-1)
            tr=trades[(trades.close>=a)&(trades.close<z)]
            item=dict(**meta,month=month,days=(z-a)//DAY,
                      partial=iso(a)[8:10]!='01' or iso(z)[8:10]!='01',btc=spot,strong=spot>=10,
                      n=len(tr),net=tr.net.sum(),cost=tr.cost.sum(),marked=curve[-1]-first,
                      dd_pct=100*(1-curve/np.maximum.accumulate(curve)).max(),
                      wins=(tr.net>=.005).sum(),losses=(tr.net<=-.005).sum())
            group.append(item)
        monthly.extend(group)
        g=pd.DataFrame(group)
        assert abs(g.net.sum()-r.net)<1e-6 and abs(g.marked.sum()-r.net)<1e-6
        assert abs(g.cost.sum()-r.cost)<1e-6
        annual.append(dict(**r._asdict(),**dd,**losses(trades.net.to_numpy()),
                    losses=(trades.net<=-.005).sum(),flat=(trades.net.abs()<.005).sum(),
                    positive_months=(g.net>=.005).sum(),negative_months=(g.net<=-.005).sum(),
                    worst_month=g.net.min(),best_month=g.net.max(),btc=100*(btc.loc[start:end-pd.Timedelta(hours=1)].dropna().close.iloc[-1]/
                    btc.loc[start:end-pd.Timedelta(hours=1)].dropna().open.iloc[0]-1)))
    for name,data in [('annual',annual),('monthly',monthly),('regimes',regimes)]:
        pd.DataFrame(data).to_csv(OUT/(name+'.csv'),index=False,float_format='%.8f')
    for col in ('at','close'):
        b[col]=pd.to_datetime(b[col],unit='s',utc=True)
    b.to_csv(OUT/'trades.csv',index=False,float_format='%.8f')
    print('Reconciled',len(b),'trades,',len(annual),'runs and',len(monthly),'months',flush=True)
    mc=monte(series)
    mc.to_csv(OUT/'monte.csv',index=False,float_format='%.8f')
    print('Paths',mc.n.sum(),flush=True)
    mc15=monte(control,(2024,2025,2026))
    mc15.to_csv(OUT/'monte_m15.csv',index=False,float_format='%.8f')
    print('M15 paths',mc15.n.sum(),flush=True)


if __name__=='__main__':
    main()
