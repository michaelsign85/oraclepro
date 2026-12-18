"""Gen 1.11. Offline XAUUSD BUY ablations using archived walk-forward forecasts."""
from gold19 import (CAP,DAY,WINDOWS,PREV,drawdown,streaks,P,SPANS,KEY,MODELS,CASES,stamp)
from pathlib import Path
import math
import pandas as pd
import numpy as np
OUT=PREV.parent/'gold-111'
from gold110 import features, OUT as PRIOR
from gold18 import daily,paths

BANDS=[(20,25),(25,30),(20,30)]
RULES={'A':(20,30,0)}
for low,high in BANDS:
    for cut in (25,50,75,100):
        RULES[f'{low}_{high}_{cut}']=(low,high,cut)
CHECK={'A':'A','20_30_50':'E','20_30_100':'B'}

def treatment(rule,r):
    low,high,cut=RULES[rule]
    if not (r['sg']==1 and low<=r['adx']<high):return '',.75
    return ('band' if cut==100 else ''),.75*(100-cut)/100

def tests():
    assert len(RULES)==13
    for k,(lo,hi,cut) in RULES.items():
        for side in (-1,1):
            for adx in (19.999,20,24.999,25,29.999,30):
                flag,risk=treatment(k,dict(sg=side,adx=adx))
                selected=side==1 and lo<=adx<hi
                assert bool(flag)==(selected and cut==100)
                assert risk==(.75*(1-cut/100) if selected else .75)
    assert treatment('20_25_75',dict(sg=1,adx=25))==('',.75)
    assert treatment('25_30_75',dict(sg=1,adx=25))==('',.1875)

def replay(pool,model,period,rule,scenario,locked=None):
    start,end=SPANS[period]
    counts=dict(band=0,minimum=0)
    lo,hi,cut=RULES[rule]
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
                              risk_pct=risk,adx=r['adx'],ev=r['entry1']))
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
             risk_pct=risk,adx=r['adx'],h1_end=stamp(r['h1_end']),
             targeted=r['sg']==1 and lo<=r['adx']<hi,lot=u/100,price=r['price'],ev=r['entry1'],reason=reason,risk_usd=amount,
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
    stats.update(low=lo,high=hi,cut=cut,reduced=(d.risk_pct<.75).sum(),band_n=len(band),band_net=band.net.sum(),
                 sell_net=d[d.side=='SELL'].net.sum(),buy_net=d[d.side=='BUY'].net.sum(),
                 **{'skip_'+k:v for k,v in counts.items()})
    if locked is None:assert (d.risk_usd<=(d.equity-d.net)*d.risk_pct/100+1e-6).all()
    assert not ((d.side=='BUY') & (d.reason=='BE')).any()
    assert (d.loc[~d.targeted,'risk_pct']==.75).all()
    assert (band.risk_pct==.75*(1-cut/100)).all()
    if cut==100:assert band.empty
    frame=None
    if period=='2025-2026':
        frame=daily(t,v,start,end)
        np.testing.assert_allclose(paths(frame[None])[0],[n,stats['dd_pct']],rtol=0,atol=1e-6)
    return stats,d,rejected,frame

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
    refs=pd.read_csv(PRIOR/'resumo.csv').set_index(KEY)
    prior_locked=pd.read_csv(PRIOR/'controle_fixo.csv').set_index(KEY)
    history=pd.read_csv(PRIOR/'operacoes.csv')
    expected={k:z for k,z in history.groupby(KEY) if k[-1] in CHECK.values()}
    rows=[]
    books=[]
    skips=[]
    fixed=[]
    frames={}
    for sc in CASES:
        for model in MODELS:
            for period in SPANS:
                k=sc,model,period
                ref=refs.loc[k+('A',)]
                for rule,(lo,hi,cut) in RULES.items():
                    a,d,rejected,frame=replay(pools[sc],model,period,rule,sc)
                    if rule=='A':
                        original=d.copy()
                        starts=pd.to_datetime(d.entry).dt.as_unit('s').astype('int64')
                        locked={(int(t),1 if r.side=='BUY' else -1):round(r.equity-r.net,2) for t,r in zip(starts,d.itertuples())}
                        assert len(locked)==len(d)
                        keys=['entry','side','reason','lot','net','exit_m1','cost']
                        sells=set(d.loc[d.side=='SELL','entry'])
                    hold,hd,_,frozen=replay(pools[sc],model,period,rule,sc,locked)
                    mask=(original.side=='BUY')&(original.adx>=lo)&(original.adx<hi)
                    pd.testing.assert_frame_equal(original.loc[~mask,keys].reset_index(drop=True),hd.loc[~hd.targeted,keys].reset_index(drop=True))
                    if rule=='A':pd.testing.assert_frame_equal(hd,d)
                    if cut==100:assert abs(hold['net']-ref.net+original.loc[mask,'net'].sum())<.0001
                    if rule in CHECK:
                        kk=k+(CHECK[rule],)
                        for now,old in [(a,refs.loc[kk]),(hold,prior_locked.loc[kk])]:
                            for col in ('n','net','cost','dd_pct','dd_usd','dd_days','longest_days','strict','neutral'):
                                assert abs(old[col]-now[col])<1e-6,(kk,col,old[col],now[col])
                        pd.testing.assert_frame_equal(d[keys],expected[kk][keys].reset_index(drop=True),check_dtype=False,atol=1e-7,rtol=0)
                    if frame is not None:
                        for mode,value in [('dinamico',frame),('fixo',frozen)]:
                            frames[(sc,model,rule,mode)]=value
                    live=set(d.loc[d.side=='SELL','entry'])
                    for r in (a,hold):
                        for col in ('net','cost','dd_pct'):r['delta_'+col]=r[col]-ref[col]
                    a.update(fixed_delta=hold['delta_net'],other_delta=a['net']-hold['net'],
                             sell_added=len(live-sells),sell_removed=len(sells-live),
                             sell_delta=a['sell_net']-hold['sell_net'],original_band=int(mask.sum()))
                    rows.append(a)
                    books.append(d)
                    fixed.append(hold)
                    skips.extend(rejected)
        print(sc,'matched',flush=True)
    s=pd.DataFrame(rows)
    d=pd.concat(books,ignore_index=True)
    assert len(s)==len(fixed)==234 and s.n.sum()==len(d) and len(frames)==156
    monthly=d.assign(month=d.entry.str[:7]).groupby(KEY+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for name,df in [('resumo',s),('controle_fixo',pd.DataFrame(fixed)),('operacoes',d),('filtros',pd.DataFrame(skips)),('mensal',monthly),('treinos',tr)]:
        df.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.8f')
    np.savez_compressed(OUT/'diario.npz',**{'|'.join(k):v for k,v in frames.items()})
    print('OK',len(s),len(d),len(skips),len(frames))
if __name__=='__main__':main()
