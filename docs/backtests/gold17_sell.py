"""Gen 1.7 extra control: only change the SELL stop, leave BUY as originally traded."""
from gold17 import *
def main():
    prior=pd.read_csv(REF/'filtros.csv')
    m=pd.read_pickle(P/'local_cache.pkl')[0]
    idx=dict(zip(m.index.to_numpy(),range(len(m))))
    m1=m[['o','h','l']].to_numpy()
    width=(1.5*(np.maximum(m.h,m.c.shift())-np.minimum(m.l,m.c.shift())).rolling(14).mean().shift()).to_numpy()
    sources=[pd.read_csv(BASE/f'sinais{i}.csv') for i in [0,1]]
    flags=filters(pd.concat([pd.read_pickle(BASE/'warmup.pkl')[0],m]),np.unique(np.concatenate([z.t.values for z in sources])))
    rows=[]
    orders=[]
    stats=pd.read_csv(OUT/'resumo.csv')
    for i,z in enumerate(sources):
        scenario=['Base','Alto'][i]
        sp=m.s.where(m.s>0).ffill().shift().to_numpy()*.01*(1.5 if i else 1)
        sells=[r for r in orig(i,flags,z) if r['sg']==-1]
        ps=[r for r in pd.read_pickle(GEN14/f'breaks{i}.pkl') if 'F' in r['tags']]
        mask=prior[prior.scenario==scenario]
        for year in (2025,2026):
            def within(r):return (r['t']<1767225600)==(year==2025)
            ss=[r for r in sells if within(r)]
            paths=[prepare_path(r,m1,idx,sp,width) for r in ss]
            for code in RULES:
                protected=[change(r,path,code)[0] for r,path in zip(ss,paths)]
                for model,col in MODELS.items():
                    buys=[r for r,ok in zip(ps,mask[col]) if ok and within(r)]
                    both=sorted(protected+buys,key=lambda r:r['t'])
                    info,d=replay(both,1,'Ambos',False,year,bool(i))
                    a=stats[(stats.portfolio=='Ambos')&(stats.year==year)&(stats.scenario==scenario)&(stats.model==model)&(stats.rule=='A')].iloc[0]
                    if code=='A':
                        assert abs(a.net-info['net'])<1e-5 and abs(a.dd_pct-info['dd_pct'])<1e-5
                    info.update(model=model,rule=code,buys=int((d.side=='BUY').sum()),sells=int((d.side=='SELL').sum()),
                                delta=info['net']-a.net,ex_best_month=info['net']-d.groupby('month').net.sum().max())
                    rows.append(info)
                    orders.append(d.drop(columns=['strategy','mode','old','new']).assign(model=model,rule=code))
    s=pd.DataFrame(rows).drop(columns=['strategy','mode'])
    d=pd.concat(orders,ignore_index=True)
    assert len(s)==56 and s.max_risk.max()<=.500001 and not ((d.side=='BUY')&d.reason.isin(['BE','TRAIL'])).any()
    s.to_csv(OUT/'carteira_protecao_sell.csv',index=False,float_format='%.8f',encoding='utf-8-sig')
    d.to_csv(OUT/'operacoes_protecao_sell.csv',index=False,float_format='%.8f',encoding='utf-8-sig')
    print(s[s.rule.isin(list('ABCD'))][['model','year','scenario','rule','cost','net','delta','dd_pct','ex_best_month']].round(2).to_string(index=False))
if __name__=='__main__':main()
