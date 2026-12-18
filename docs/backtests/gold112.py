"""Gen 1.12. Historical validation of a predeclared 20 <= ADX < 25 BUY exclusion."""
from gold111 import (CAP, DAY, WINDOWS, PREV, drawdown, streaks, P, SPANS as OLD, KEY,
    MODELS,CASES,stamp, features,OUT as PRIOR,paths,daily,np,pd,math)
from gold18 import utc
OUT=PRIOR.parent/'gold-112'
SPANS={
    'Tickmill abr-jun':(utc('2024-04-01'),utc('2024-07-01')),
    'Tickmill jul-set':(utc('2024-07-01'),utc('2024-09-24')),
    'Tickmill 2024':(utc('2024-04-01'),utc('2024-09-24')),
    'Deriv 2024':(utc('2024-11-01'),utc('2025-01-01')),
    **OLD}
CENTER='20_25_100'
BANDS=[(lo,hi) for lo in (19,20,21) for hi in (24,25,26)]+[(18,23),(22,27)]
RULES={'A':(20,25,0),**{f'{a}_{b}_100':(a,b,100) for a,b in BANDS}}
def treatment(rule,r):
    lo,hi,cut=RULES[rule]
    if cut and r['sg']==1 and lo<=r['adx']<hi:return 'band',0.
    return '',.75
def tests():
    for k,(lo,hi,cut) in RULES.items():
        for sg in (1,-1):
            for adx in (lo-.01,lo,hi-.01,hi):
                reject,risk=treatment(k,dict(sg=sg,adx=adx))
                assert bool(reject)==bool(cut and sg==1 and lo<=adx<hi)
    assert streaks([-2,0,-1,1,-1,-3])==dict(strict=2,neutral=2,worst_run=-4.)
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
    best=d[d.net>0].nlargest(10,'net')
    gain=best.net.sum()
    winners=d.net.clip(lower=0).sum()
    d['top10']=d.index.isin(best.index)
    n=eq-CAP
    assert abs(d.loc[~d.top10,'net'].sum()-(n-gain))<1e-5
    stats=dict(**key,n=len(d),buys=(d.side=='BUY').sum(),sells=(d.side=='SELL').sum(),
        cost=d.cost.sum(),spread=d.spread.sum(),slippage=d.slippage.sum(),gross=d.gross.sum(),net=n,
        return_pct=n/100,pf=winners/(-d.net.clip(upper=0).sum() or np.nan),worst=d.net.min(),top10=gain,
        top10_n=len(best),top10_win_pct=100*gain/winners if winners else np.nan,top10_net_pct=100*gain/n if n>0 else np.nan,ex10=n-gain,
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
    source={name:pd.read_pickle(OUT/(name+'.pkl')) for name in ['Tickmill','Deriv']}
    log=pd.read_csv(OUT/'treinos_2024.csv')
    assert len(log)==12 and (log.last_label_by<log.test_start).all()
    for col in ['family','task','n','train_from','last_label_by','test_start','end_exclusive','hash']:
        assert col in log and col in tr
    pd.concat([log,tr.assign(source='Deriv 2025-26')]).to_csv(OUT/'treinos.csv',index=False)
    rows=[]
    books=[]
    for sc in CASES:
        for model in MODELS:
            for period in SPANS:
                data=pools[sc] if period in OLD else source[period.split()[0]][sc]
                for rule,(lo,hi,cut) in RULES.items():
                    a,d,rejected,_=replay(data,model,period,rule,sc)
                    if rule=='A':
                        ref=a.copy()
                        original=d.copy()
                        sales=set(d.loc[d.side=='SELL','entry'])
                    mask=(original.side=='BUY')&(original.adx>=lo)&(original.adx<hi)
                    direct=-original.loc[mask,'net'].sum() if cut else 0.
                    live=set(d.loc[d.side=='SELL','entry'])
                    if rule in ('A',CENTER) and period in OLD:
                        old=refs.loc[sc,model,period,rule]
                        for c in ['net','n','cost','dd_pct','dd_usd','dd_days','longest_days','strict','neutral','top10','ex10','fixed_delta']:
                            v=direct if c=='fixed_delta' else a[c]
                            assert abs(v-old[c])<.0001,(model,sc,period,rule,c,v,old[c])
                    a.update(delta_net=a['net']-ref['net'],delta_cost=a['cost']-ref['cost'],
                             delta_dd=a['dd_pct']-ref['dd_pct'],fixed_delta=direct,
                             excluded=int(mask.sum()) if cut else 0,
                             sell_added=len(live-sales),sell_removed=len(sales-live))
                    rows.append(a)
                    if rule in ('A',CENTER):books.append(d)
        print(sc,'OK',flush=True)
    s=pd.DataFrame(rows)
    d=pd.concat(books,ignore_index=True)
    assert len(s)==len(SPANS)*len(RULES)*6 and s.set_index(KEY).index.is_unique
    assert len(d)==s[s.rule.isin(['A',CENTER])].n.sum()
    monthly=d.assign(month=d.entry.str[:7]).groupby(KEY+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for name,df in [('resumo',s),('operacoes',d),('dez_melhores',d[d.top10]),('mensal',monthly)]:
        df.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.8f')
    print('Matched 36 controls',len(s),len(d))
    print(s[(s.scenario=='Base')&(s.rule==CENTER)][['model','period','n','buys','excluded','net','delta_net','dd_pct','ex10','strict','dd_days','recovered']].round(2).to_string(index=False))
if __name__=='__main__':main()
