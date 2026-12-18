"""Gen 1.8. Offline risk sizing, profit concentration and path diagnostics."""
import math
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parents[3]/'quantlab-results'/'gold-18'
PREV=OUT.parent/'gold-17'
DAY=86400
CAP=10000.
KEY=['scenario','model','year','risk_pct']
def utc(s):return int(pd.Timestamp(s,tz='UTC').timestamp())
def fmt(t):return pd.Timestamp(int(t),unit='s',tz='UTC').strftime('%Y-%m-%d %H:%M')
WINDOWS={2025:(utc('2025-01-08'),utc('2026-01-01')),2026:(utc('2026-01-01'),utc('2026-12-18 04:00'))}

def streaks(net):
    strict=run=longest=zero_neutral=0
    loss=worst=0.
    for v in net:
        strict=strict+1 if v<0 else 0
        if v<0:
            run+=1
            loss+=v
        elif v>0:
            run=0
            loss=0.
        longest=max(longest,strict)
        zero_neutral=max(zero_neutral,run)
        worst=min(worst,loss)
    return dict(strict=longest,neutral=zero_neutral,worst_run=worst)

def drawdown(t,v,end):
    high=np.maximum.accumulate(v)
    dd=100*(1-v/high)
    low=np.argmax(dd)
    under=dd>1e-9
    starts=np.flatnonzero(np.diff(np.r_[False,under].astype(int))==1)
    ends=np.flatnonzero(np.diff(np.r_[under,False].astype(int))==-1)+1
    assert len(starts)==len(ends)>0
    i=np.searchsorted(starts,low,side='right')-1
    assert starts[i]<=low<ends[i]
    # Calendar time from last peak, including weekends. Flag censored events.
    peaks=t[starts-1]
    finish=np.r_[t,end][ends]
    total=(finish-peaks)/DAY
    k=total.argmax()
    return dict(dd_pct=dd[low],dd_usd=(high-v).max(),peak=fmt(peaks[i]),trough=fmt(t[low]),
        recovery=fmt(finish[i]) if ends[i]<len(v) else '',dd_days=total[i],
        recovered=ends[i]<len(v),trough_days=(finish[i]-t[low])/DAY,
        longest_days=total[k],longest_recovered=ends[k]<len(v),end_dd=dd[-1])

def replay(pool,model,year,risk,scenario):
    start,end=WINDOWS[year]
    eq=CAP
    times=[start]
    path=[CAP]
    last=free=day=0
    blocked=set()
    skipped=0
    deals=[]
    key=dict(model=model,year=year,risk_pct=risk,scenario=scenario)
    for r in pool:
        t=r['t']
        if not start<=t<end or t<free or t-last<900:continue
        if model=='1.6 E' and r['sg']==1 and r['entry1']<.05:continue
        if t//DAY!=day:day=t//DAY;opening=eq
        if eq<=.97*opening:
            blocked.add(day)
            skipped+=1
            continue
        slip=r['slip']
        u=min(100,math.floor(eq*(risk/100)/(r['dist']+slip)+1e-10))
        if u<1:continue
        n,s,reason,a=r['n'],r['s'],r['reason'],r['mins']
        if r['review'] and r['exit_scores'][1]>0:
            a,n,s=r['review']
            reason='XGB'
        last=t
        free=t+60*a
        marks=r['marks'][:a if reason=='XGB' else a-1]
        assert len(marks)==a-(reason!='XGB')
        times.extend(range(t+60,t+60*(len(marks)+1),60))
        path.extend(eq+u*marks)
        net=round(n*u,2)
        spread=u*.5*(r['sp']+s)
        slide=u*slip*(1 if reason=='TP' else 2)
        amount=u*(r['dist']+slip)
        assert amount<=eq*risk/100+1e-6
        eq=round(eq+net,2)
        path.append(eq)
        times.append(free)
        deals.append(dict(**key,entry=fmt(t),exit_m1=fmt(free),side='BUY' if r['sg']>0 else 'SELL',
             lot=u/100,price=r['price'],ev=r['entry1'],reason=reason,risk_usd=amount,
             spread=spread,slippage=slide,cost=spread+slide,gross=net+spread+slide,net=net,equity=eq))
    d=pd.DataFrame(deals)
    t,v=np.array(times),np.array(path)
    assert np.all(np.diff(t)>=0) and t[-1]<=end and (v>0).all()
    assert np.allclose(d.equity,CAP+d.net.cumsum(),atol=.0001,rtol=0)
    assert np.allclose(d.net,d.gross-d.cost)
    best=d.nlargest(10,'net')
    assert best.net.min()>0
    gain=best.net.sum()
    winners=d.net.clip(lower=0).sum()
    d['top10']=d.index.isin(best.index)
    n=eq-CAP
    assert abs(d.loc[~d.top10,'net'].sum()-(n-gain))<1e-5
    stats=dict(**key,n=len(d),buys=(d.side=='BUY').sum(),sells=(d.side=='SELL').sum(),
        cost=d.cost.sum(),spread=d.spread.sum(),slippage=d.slippage.sum(),gross=d.gross.sum(),net=n,
        return_pct=n/100,pf=winners/-d.net.clip(upper=0).sum(),worst=d.net.min(),top10=gain,
        top10_win_pct=100*gain/winners,top10_net_pct=100*gain/n if n>0 else np.nan,ex10=n-gain,
        blocked_days=len(blocked),blocked_signals=skipped,cap_hits=(d.lot==1).sum(),
        **drawdown(t,v,end),**streaks(d.net))
    return stats,d,daily(t,v,start,end)

def daily(t,v,start,end):
    # Compress each day while preserving exact intraday peak-to-trough loss.
    days=np.arange(start,end,DAY)
    bounds=np.r_[t.searchsorted(days),len(v)]
    prev=CAP
    res=[]
    for a,b in zip(bounds,bounds[1:]):
        path=np.r_[prev,v[a:b]]
        res.append([path[-1]/prev,path.max()/prev,path.min()/prev,
                    (1-path/np.maximum.accumulate(path)).max()])
        prev=path[-1]
    return np.array(res)

def paths(z):
    c,h,l,dd=z.transpose(2,0,1)
    equity=c.cumprod(axis=1)
    prior=np.column_stack((np.ones(len(z)),equity[:,:-1]))
    peak=np.maximum.accumulate(prior*h,axis=1)
    high=np.column_stack((np.ones(len(z)),peak[:,:-1]))
    worst=np.maximum(dd,1-prior*l/high).max(axis=1)
    return np.column_stack(((equity[:,-1]-1)*CAP,worst*100))

def mc(frames,year,block):
    n=10000
    days=len(frames[0]) if len(frames)==1 else 365
    seed=180000+year+block
    rng=np.random.default_rng(seed)
    stack=np.concatenate(frames)
    starts=np.concatenate([np.arange(len(a)-block+1)+sum(map(len,frames[:i])) for i,a in enumerate(frames)])
    batches=[]
    for _ in range(n//250):
        pick=rng.choice(starts,size=(250,(days+block-1)//block))
        idx=(pick[:,:,None]+np.arange(block)).reshape(250,-1)[:,:days]
        batches.append(paths(stack[idx]))
    pnl,dd=np.concatenate(batches).T
    result=dict(seed=seed,block=block,days=days,reps=n,prob_loss=100*(pnl<0).mean(),
                prob_dd10=100*(dd>=10).mean(),prob_dd20=100*(dd>=20).mean())
    for name,x in [('net',pnl),('dd',dd)]:
        for q in [5,50,95,99]:result[f'{name}_p{q}']=np.percentile(x,q)
    return result

def main():
    assert streaks([-2,0,-1,1,-1,-3])==dict(strict=2,neutral=2,worst_run=-4.)
    demo=drawdown(np.arange(5)*DAY,np.array([100,85,100,96,99]),6*DAY)
    assert demo['dd_days']==2 and demo['recovered'] and not demo['longest_recovered']
    cases=pd.read_pickle(OUT/'candidatos.pkl')
    old=pd.read_csv(PREV/'carteira_protecao_sell.csv').query("rule=='D'").set_index(['scenario','model','year'])
    old_d=pd.read_csv(PREV/'operacoes_protecao_sell.csv').query("rule=='D'")
    stats=[]
    deals=[]
    samples={}
    for sc,pool in cases.items():
        for model in ('1.5 F','1.6 E'):
            for r in (.5,.75,1.):
                for y in WINDOWS:
                    a,d,frame=replay(pool,model,y,r,sc)
                    if r==.5 and sc!='Extremo':
                        row=old.loc[sc,model,y]
                        for col in ('net','cost','n','dd_pct','dd_usd','buys','sells'):
                            assert abs(a[col]-row[col])<1e-6,(sc,model,y,col,a[col],row[col])
                        ref=old_d[(old_d.scenario==sc)&(old_d.model==model)&(old_d.year==y)]
                        for col in ('entry','side','reason','lot','net','equity'):
                            assert d[col].tolist()==ref[col].tolist(),col
                    np.testing.assert_allclose(paths(frame[None])[0],[a['net'],a['dd_pct']],atol=1e-6,rtol=0)
                    stats.append(a)
                    deals.append(d)
                    samples[sc,model,r,y]=frame
        print('replay',sc,'OK',flush=True)
    s=pd.DataFrame(stats)
    d=pd.concat(deals,ignore_index=True)
    assert len(s)==36 and s.n.sum()==len(d)
    def save(df,name):df.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.8f')
    save(s,'resumo')
    save(d,'operacoes')
    save(d[d.top10].sort_values(KEY+['net'],ascending=[True]*4+[False]),'dez_melhores')
    save(d.assign(month=d.entry.str[:7]).groupby(KEY+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index(),'mensal')
    print('8 controls matched',len(d),flush=True)
    out=[]
    for sc in cases:
        for model in ('1.5 F','1.6 E'):
            for r in (.5,.75,1.):
                for y in [2025,2026,0]:
                    frames=[samples[sc,model,r,i] for i in WINDOWS if not y or i==y]
                    for block in (7,28):
                        out.append(dict(scenario=sc,model=model,risk_pct=r,year=y,**mc(frames,y,block)))
        print('MC',sc,'OK',flush=True)
    df=pd.DataFrame(out)
    assert len(df)==108 and (df.dd_p95>=df.dd_p50).all()
    save(df,'monte_carlo')
if __name__=='__main__':main()
