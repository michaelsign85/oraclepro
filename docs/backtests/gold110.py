"""Gen 1.10. Offline XAUUSD BUY ablations using archived walk-forward forecasts."""
from gold19 import (CAP,DAY,WINDOWS,PREV,drawdown,streaks,P,SPANS,KEY,MODELS,CASES,stamp)
from pathlib import Path
import math
import pandas as pd
import numpy as np
OUT=PREV.parent/'gold-110'
RULES={'A':'Referência','B':'Bloquear faixa','C':'ADX crescente','D':'Confirmar M15',
       'E':'Meio risco','F':'EV ≥ 0,10R'}

def features(minute,times):
    def candles(step):
        return minute.groupby(minute.index//step*step).agg({'h':'max','l':'min','c':'last'})
    def closed(b,step):
        j=np.searchsorted(b.index.to_numpy()+step,times,side='right')-1
        assert j.min()>0 and np.all(b.index.to_numpy()[j]+step<=times)
        return b.iloc[j].set_axis(times)
    h=candles(3600)
    def w(v):return v.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    up=h.h.diff()
    down=-h.l.diff()
    plus=w(up.where((up>down)&(up>0),0.))
    minus=w(down.where((down>up)&(down>0),0.))
    adx=w(100*(plus-minus).abs()/(plus+minus))
    q=candles(900)
    fast=q.c.ewm(span=21,adjust=False).mean()
    slow=q.c.ewm(span=55,adjust=False).mean()
    out=closed(pd.DataFrame(dict(adx=adx,prior=adx.shift(),h1_end=h.index+3600)),3600)
    out['m15']=closed((q.c>fast)&(fast>slow),900)
    out['m15_end']=closed(q.index.to_series()+900,900)
    assert (out.m15_end<=times).all() and (out.h1_end<=times).all()
    assert np.isfinite(out.to_numpy(dtype=float)).all()
    return out


def treatment(rule,r):
    if r['sg']!=1 or not 20<=r['adx']<30:return '',.75
    if rule=='B':return 'band',.75
    if rule=='C' and r['adx']<=r['prior']:return 'rising',.75
    if rule=='D' and not r['m15']:return 'm15',.75
    if rule=='E':return '',.375
    if rule=='F' and r['entry1']<.10:return 'ev',.75
    return '',.75

def tests():
    r=dict(sg=1,adx=20,prior=20,m15=False,entry1=.099)
    for rule in RULES:
        for adj in [dict(sg=-1),dict(adx=19.999),dict(adx=30)]:
            assert treatment(rule,dict(r,**adj))==('',.75)
    assert [treatment(k,r)[0] for k in RULES]==['','band','rising','m15','','ev']
    assert treatment('E',r)[1]==.375
    for k in 'CDF':assert treatment(k,dict(r,m15=True,adx=20.1,entry1=.10))==('',.75)

def replay(pool,model,period,rule,scenario,locked=None):
    start,end=SPANS[period]
    counts=dict(band=0,rising=0,m15=0,ev=0,minimum=0)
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
        if locked is not None and (t,r['sg']) not in locked:continue
        if t//DAY!=day:day=t//DAY;opening=eq
        if locked is None and eq<=.97*opening:
            blocked.add(day)
            skipped+=1
            continue
        reason,risk=treatment(rule,r)
        slip=r['slip']
        capital=eq if locked is None else locked[t,r['sg']]
        u=min(100,math.floor(capital*(risk/100)/(r['dist']+slip)+1e-10))
        if reason or u<1:
            reason=reason or 'minimum'
            counts[reason]+=1
            rejected.append(dict(**key,entry=stamp(t),side='BUY' if r['sg']==1 else 'SELL',filter=reason,
                              risk_pct=risk,adx=r['adx'],prior=r['prior'],m15=r['m15'],ev=r['entry1']))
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
        net=round(n*u,2)
        spread=u*.5*(r['sp']+s)
        slide=u*slip*(1 if reason=='TP' else 2)
        amount=u*(r['dist']+slip)
        assert amount<=capital*risk/100+1e-6
        eq=round(eq+net,2)
        path.append(eq)
        times.append(free)
        deals.append(dict(**key,entry=stamp(t),exit_m1=stamp(free),side='BUY' if r['sg']>0 else 'SELL',
             risk_pct=risk,adx=r['adx'],prior=r['prior'],m15=r['m15'],h1_end=stamp(r['h1_end']),
             m15_end=stamp(r['m15_end']),targeted=r['sg']==1 and 20<=r['adx']<30,lot=u/100,price=r['price'],ev=r['entry1'],reason=reason,risk_usd=amount,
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
    band=d[d.targeted]
    stats.update(reduced=(d.risk_pct<.75).sum(),band_n=len(band),band_net=band.net.sum(),
                 sell_net=d[d.side=='SELL'].net.sum(),buy_net=d[d.side=='BUY'].net.sum(),
                 **{'skip_'+k:v for k,v in counts.items()})
    if locked is None:assert (d.risk_usd<=(d.equity-d.net)*d.risk_pct/100+1e-6).all()
    assert ((d.risk_pct==.375)==(d.targeted & (rule=='E'))).all()
    assert not ((d.side=='BUY') & (d.reason=='BE')).any()
    if rule=='B':assert band.empty
    if rule=='C':assert (band.adx>band.prior).all()
    if rule=='D':assert band.m15.all()
    if rule=='F':assert (band.ev>=.1).all()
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
    refroot=PREV.parent/'gold-19'
    refs=pd.read_csv(refroot/'resumo.csv').query("rule=='A'").set_index(KEY[:-1])
    history=pd.read_csv(refroot/'operacoes.csv').query("rule=='A'")
    expected={k:z for k,z in history.groupby(KEY[:-1])}
    rows=[]
    books=[]
    skips=[]
    fixed=[]
    for sc in CASES:
        for model in MODELS:
            for period in SPANS:
                k=sc,model,period
                ref=refs.loc[k]
                for rule in RULES:
                    a,d,rejected=replay(pools[sc],model,period,rule,sc)
                    if rule=='A':
                        for col in ('n','net','cost','dd_pct','dd_usd','dd_days','longest_days','strict','neutral'):
                            assert abs(ref[col]-a[col])<1e-6,(k,col,ref[col],a[col])
                        cols=['entry','side','reason','lot','net','equity','adx']
                        pd.testing.assert_frame_equal(d[cols],expected[k][cols].reset_index(drop=True),check_dtype=False,atol=1e-7,rtol=0)
                        original=d.copy()
                        stamps=pd.to_datetime(d.entry).dt.as_unit('s').astype('int64')
                        locked={(int(t),1 if r.side=='BUY' else -1):round(r.equity-r.net,2) for t,r in zip(stamps,d.itertuples())}
                        assert len(locked)==len(d)
                        keys=['entry','side','reason','lot','net','exit_m1','cost']
                        unchanged=original.loc[~original.targeted,keys].reset_index(drop=True)
                        sells=set(d.loc[d.side=='SELL','entry'])
                    hold,hd,_=replay(pools[sc],model,period,rule,sc,locked)
                    pd.testing.assert_frame_equal(unchanged,hd.loc[~hd.targeted,keys].reset_index(drop=True))
                    if rule=='A':pd.testing.assert_frame_equal(hd,d)
                    if rule=='B':assert abs(hold['net']-ref.net+original[original.targeted].net.sum())<.0001
                    live=set(d.loc[d.side=='SELL','entry'])
                    for r in (a,hold):
                        for col in ('net','cost','dd_pct'):
                            r['delta_'+col]=r[col]-ref[col]
                    a.update(fixed_delta=hold['delta_net'],other_delta=a['net']-hold['net'],
                             sell_added=len(live-sells),sell_removed=len(sells-live),
                             sell_delta=a['sell_net']-hold['sell_net'])
                    rows.append(a)
                    books.append(d)
                    fixed.append(hold)
                    skips.extend(rejected)
        print(sc,'matched',flush=True)
    s=pd.DataFrame(rows)
    d=pd.concat(books,ignore_index=True)
    assert len(s)==len(fixed)==108 and s.n.sum()==len(d)
    monthly=d.assign(month=d.entry.str[:7]).groupby(KEY+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for name,df in [('resumo',s),('controle_fixo',pd.DataFrame(fixed)),('operacoes',d),('filtros',pd.DataFrame(skips)),('mensal',monthly),('treinos',tr)]:
        df.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.8f')
    print('OK',len(s),len(d),len(skips))
    print(s[(s.period=='2025-2026')&(s.scenario=='Base')][['model','rule','n','cost','net','dd_pct','delta_net','fixed_delta','sell_added','sell_removed','band_n','dd_days']].round(2).to_string(index=False))
if __name__=='__main__':main()
