"""Gen 1.9 XAUUSD. Offline ablations using exactly the Gen 1.8 walk-forward proposals."""
from gold18 import CAP, DAY, WINDOWS, OUT as PREV, fmt, drawdown, streaks
from pathlib import Path
from functools import lru_cache
import math
import pandas as pd
import numpy as np

OUT=PREV.parent/'gold-19'
P=OUT.parent.parent/'oracle-backtest-data'/'gold11'
SPANS={'2025':WINDOWS[2025],'2026':WINDOWS[2026],'2025-2026':(WINDOWS[2025][0],WINDOWS[2026][1])}
KEY=['scenario','model','period','rule']
RULES={'A':'Gen 1.8','B':'Após 3 perdas','C':'Drawdown de 5%','D':'Retomada gradual',
       'E':'Spread e ATR','F':'ADX H1 ≥ 20'}
MODELS=['1.5 F','1.6 E']
CASES=['Base','Alto','Extremo']
stamp=lru_cache(maxsize=None)(fmt)

def features(minute,times):
    def candles(step):
        return minute.groupby(minute.index//step*step).agg({'h':'max','l':'min','c':'last'})
    def tr(b):
        return np.maximum(b.h,b.c.shift())-np.minimum(b.l,b.c.shift())
    def closed(b,step):
        j=np.searchsorted(b.index.to_numpy()+step,times,side='right')-1
        assert j.min()>0 and np.all(b.index.to_numpy()[j]+step<=times)
        return b.iloc[j].set_axis(times)
    f=candles(300)
    atr=tr(f).rolling(14).mean()/f.c
    cutoff=atr.shift(1).rolling(5760,min_periods=2880).quantile(.95)
    h=candles(3600)
    def w(v):return v.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    up=h.h.diff()
    down=-h.l.diff()
    plus=w(up.where((up>down)&(up>0),0.))
    minus=w(down.where((down>up)&(down>0),0.))
    adx=w(100*(plus-minus).abs()/(plus+minus))
    out=closed(pd.DataFrame(dict(atr=atr,atr95=cutoff)),300)
    out['adx']=closed(adx,3600)
    assert np.isfinite(out.to_numpy()).all()
    return out

def factor(rule,losses,dd,stage):
    if rule=='B' and losses>=3:return .5
    if rule=='C' and dd>=5-1e-9:return .5
    if rule=='D':return (1.,.5,.75)[stage]
    return 1.

def update(losses,stage,net):
    if net<0:
        losses+=1
        if losses>=3 or stage:stage=1
    elif net>0:
        losses=0
        stage=2 if stage==1 else 0
    return losses,stage

def veto(rule,r):
    if rule=='E':
        wide=r['sp']>.1*r['dist']+1e-10
        vol=r['atr']>r['atr95']
        return 'both' if wide and vol else 'spread' if wide else 'atr' if vol else ''
    return 'adx' if rule=='F' and r['adx']<20 else ''

def tests():
    x=(0,0)
    for v in (-1,0,-2,-3):x=update(*x,v)
    assert x==(3,1) and factor('B',3,0,1)==factor('D',3,0,1)==.5
    assert update(*x,1)==(0,2) and update(0,2,0)==(0,2)
    assert update(0,2,-1)==(1,1) and update(0,2,1)==(0,0)
    assert factor('D',0,0,2)==.75 and factor('B',0,0,2)==1
    assert factor('C',0,5,0)==.5 and factor('C',5,4.99,1)==1
    assert factor('A',5,6,1)==factor('E',5,6,1)==factor('F',5,6,1)==1
    r=dict(sp=.2,dist=2,adx=20,atr=1,atr95=1)
    assert not veto('E',r) and not veto('F',r)
    assert veto('E',dict(r,sp=.21,atr=2))=='both' and veto('F',dict(r,adx=19))=='adx'

def replay(pool,model,period,rule,scenario):
    start,end=SPANS[period]
    peak=CAP
    losses=stage=0
    counts=dict(spread=0,atr=0,both=0,adx=0,minimum=0)
    rejected=[]
    eq=CAP
    times=[start]
    path=[CAP]
    last=free=day=0
    blocked=set()
    skipped=0
    deals=[]
    key=dict(model=model,period=period,rule=rule,scenario=scenario)
    for r in pool:
        t=r['t']
        if not start<=t<end or t<free or t-last<900:continue
        if model=='1.6 E' and r['sg']==1 and r['entry1']<.05:continue
        if t//DAY!=day:day=t//DAY;opening=eq
        if eq<=.97*opening:
            blocked.add(day)
            skipped+=1
            continue
        reason=veto(rule,r)
        dd=100*(1-eq/peak)
        risk=.75*factor(rule,losses,dd,stage)
        slip=r['slip']
        u=min(100,math.floor(eq*(risk/100)/(r['dist']+slip)+1e-10))
        if reason or u<1:
            reason=reason or 'minimum'
            counts[reason]+=1
            rejected.append(dict(**key,entry=stamp(t),side='BUY' if r['sg']==1 else 'SELL',filter=reason,
                              risk_pct=risk,spread_ratio=r['sp']/r['dist'],atr=r['atr'],atr95=r['atr95'],adx=r['adx']))
            continue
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
        if len(marks):peak=max(peak,eq+u*max(marks))
        net=round(n*u,2)
        spread=u*.5*(r['sp']+s)
        slide=u*slip*(1 if reason=='TP' else 2)
        amount=u*(r['dist']+slip)
        assert amount<=eq*risk/100+1e-6
        eq=round(eq+net,2)
        path.append(eq)
        times.append(free)
        deals.append(dict(**key,entry=stamp(t),exit_m1=stamp(free),side='BUY' if r['sg']>0 else 'SELL',
             risk_pct=risk,dd_before=dd,losses_before=losses,stage=stage,adx=r['adx'],
             atr=r['atr'],atr95=r['atr95'],spread_ratio=r['sp']/r['dist'],lot=u/100,price=r['price'],ev=r['entry1'],reason=reason,risk_usd=amount,
             spread=spread,slippage=slide,cost=spread+slide,gross=net+spread+slide,net=net,equity=eq))
        peak=max(peak,eq)
        losses,stage=update(losses,stage,net)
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
    stats.update(reduced=(d.risk_pct<.75).sum(),intermediate=(d.risk_pct==.5625).sum(),
                 **{'skip_'+k:v for k,v in counts.items()})
    assert (d.risk_usd<=(d.equity-d.net)*d.risk_pct/100+1e-6).all()
    if rule=='E':assert ((d.atr<=d.atr95)&(d.spread_ratio<=.10000001)).all()
    if rule=='F':assert (d.adx>=20).all()
    if rule=='B':assert ((d.losses_before>=3)==(d.risk_pct==.375)).all()
    if rule=='C':assert ((d.dd_before>=5-1e-9)==(d.risk_pct==.375)).all()
    if rule in 'AEF':assert (d.risk_pct==.75).all()
    return stats,d,rejected

def main():
    tests()
    OUT.mkdir(exist_ok=True)
    tr=pd.read_csv(PREV/'treinos.csv')
    assert len(tr)==32 and (tr.last_label_by<tr.test_start).all()
    pools=pd.read_pickle(PREV/'candidatos.pkl')
    times=np.unique([r['t'] for p in pools.values() for r in p])
    m=pd.concat([pd.read_pickle(OUT.parent/'gold-12'/'warmup.pkl')[0],pd.read_pickle(P/'local_cache.pkl')[0]])
    assert m.index.is_monotonic_increasing and m.index.is_unique
    f=features(m,times)
    cut=WINDOWS[2026][0]
    pd.testing.assert_frame_equal(f.loc[times<cut],features(m[m.index<cut],times[times<cut]))
    data=f.to_dict('index')
    for p in pools.values():
        for r in p:r.update(data[r['t']])
    print('risk, filters and temporal checks OK',flush=True)
    annual=pd.read_csv(PREV/'resumo.csv').query('risk_pct==.75')
    cont=pd.read_csv(PREV/'continuo.csv').query('risk_pct==.75')
    refs=pd.concat([annual,cont]).assign(period=lambda z:z.year.astype(str)).set_index(KEY[:-1])
    history=[]
    for csv in ('operacoes','operacoes_continuo'):
        x=pd.read_csv(PREV/(csv+'.csv')).query('risk_pct==.75').copy()
        x['period']=x.year.astype(str) if csv=='operacoes' else '2025-2026'
        history.append(x)
    expected=dict(tuple((k,z) for k,z in pd.concat(history).groupby(KEY[:-1])))
    rows=[]
    books=[]
    skips=[]
    for sc in CASES:
        for model in MODELS:
            for period in SPANS:
                for rule in RULES:
                    a,d,rejected=replay(pools[sc],model,period,rule,sc)
                    k=sc,model,period
                    ref=refs.loc[k]
                    if rule=='A':
                        for c in ('n','net','cost','dd_pct','dd_usd','dd_days','longest_days','strict','neutral'):
                            assert abs(ref[c]-a[c])<1e-6,(k,c,ref[c],a[c])
                        cols=['entry','side','reason','lot','net','equity']
                        pd.testing.assert_frame_equal(d[cols],expected[k][cols].reset_index(drop=True),check_dtype=False)
                    for c in ('net','cost','dd_pct','dd_days','longest_days'):
                        a['delta_'+c]=a[c]-ref[c] if c!='dd_days' or (ref.recovered and a['recovered']) else np.nan
                    rows.append(a)
                    books.append(d)
                    skips.extend(rejected)
        print(sc,'matched',flush=True)
    s=pd.DataFrame(rows)
    d=pd.concat(books,ignore_index=True)
    assert len(s)==108 and s.n.sum()==len(d)
    monthly=d.assign(month=d.entry.str[:7]).groupby(KEY+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    b=d[d.rule=='A'].copy()
    b['regime']=np.select([b.adx<20,b.adx<30],['ADX <20','ADX 20-30'],default='ADX 30+')
    b['year']=b.entry.str[:4]
    regimes=b.groupby(KEY[:-1]+['year','regime','side']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum'),avg=('net','mean')).reset_index()
    for name,df in [('resumo',s),('operacoes',d),('filtros',pd.DataFrame(skips)),('regimes',regimes),('mensal',monthly),('treinos',tr)]:
        df.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.8f')
    print('OK',len(s),len(d),len(skips))
    print(s[(s.period=='2025-2026')&(s.scenario!='Alto')][['scenario','model','rule','n','cost','net','dd_pct','dd_days','recovered','longest_days']].round(2).to_string(index=False))
if __name__=='__main__':main()
