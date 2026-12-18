"""Check the ledger, then perform circular moving-block bootstrap on fractional returns."""
import numpy as np
import pandas as pd
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]/'quantlab-results'
OUT=BASE/'eurusd-19'
KEY=['modelo','cenario','ano']
N=10000
def bootstrap(g,block,n=N):
    # Segment extrema plus ordered internal DD suffice to reconstruct exact path DD.
    r=g.retorno.to_numpy()
    hi=g.max_rel.to_numpy()
    lo=g.min_rel.to_numpy()
    internal=g.dd_interno.to_numpy()
    size=len(r)
    if size==0:return {}
    rng=np.random.default_rng(140014+block)
    ix=rng.integers(0,size,(n,(size+block-1)//block))
    eq=np.ones(n)
    peak=np.ones(n)
    dd=np.zeros(n)
    streak=np.zeros(n,dtype=int)
    losses=streak.copy()
    for i in range(size):
        idx=(ix[:,i//block]+i%block)%size
        dd=np.maximum(dd,np.maximum(internal[idx],1-eq*lo[idx]/peak))
        peak=np.maximum(peak,eq*hi[idx])
        eq*=1+r[idx]
        streak=(streak+1)*(r[idx]<0)
        losses=np.maximum(losses,streak)
    return dict(n=size,bloco=block,simulacoes=n,p_perda=100*(eq<1).mean(),
        p_dd5=100*(dd>=.05).mean(),p_dd10=100*(dd>=.1).mean(),
        pnl_p05=np.quantile((eq-1)*10000,.05),pnl_p50=np.median((eq-1)*10000),
        pnl_p95=np.quantile((eq-1)*10000,.95),dd_p50=np.median(dd)*100,
        dd_p95=np.quantile(dd,.95)*100,dd_p99=np.quantile(dd,.99)*100,sequencia_p95=np.quantile(losses,.95))

def verify(a,q,t):
    old=pd.read_csv(BASE/'eurusd-18'/'operacoes.csv')
    mapping={'BD':'BD'}
    prev=old[old.modelo.isin(mapping)].copy()
    prev.modelo=prev.modelo.map(mapping)
    now=t[t.modelo.isin(mapping.values())]
    cols=[k for k in prev if k not in ('direcao_d1','vol_relativa')]
    def clean(g):return g[cols].sort_values(['modelo','cenario','entrada']).reset_index(drop=True)
    pd.testing.assert_frame_equal(clean(prev),clean(now),check_dtype=False,atol=1e-6,rtol=0)
    assert len(a)==70 and len(q)==280
    assert not a.duplicated(KEY).any() and not q.duplicated(KEY+['trimestre']).any()
    assert (t.risco<=t.risco_pct/100*t.antes+1e-6).all() and (t.lado=='SELL').all()
    assert np.allclose(t.antes+t.liquido,t.saldo) and np.allclose(t.bruto-t.custo,t.liquido)
    assert np.allclose(t.execucao+t.swap,t.custo) and (t.custo>0).all()
    signals=pd.read_csv(OUT/'sinais.csv',index_col='entrada')
    assert len(signals)==403 and signals.index.is_unique
    s=signals
    assert (s.passa_BD==(s.passa_B | s.passa_D)).all()
    origin=np.where(s.passa_B & s.passa_D,'BD',np.where(s.passa_B,'B','D'))
    assert s.passa_BD.loc[t.entrada].all()
    assert (t.origem.values==pd.Series(origin,index=s.index).loc[t.entrada].values).all()
    expected=np.select([(t.modelo=='B')|((t.modelo=='A')&(t.origem!='D')),
                        (t.modelo=='C')&(t.origem!='D')],[.75,1.],default=.5)
    assert (t.gatilho==expected).all()
    higher=((t.modelo=='E')&(t.origem!='B'))|((t.modelo=='F')&(t.origem=='BD'))
    assert (t.risco_pct==np.where(higher,.75,.5)).all()
    assert (t.loc[t.protegida==1,'mfe_R']>=t.loc[t.protegida==1,'gatilho']-1e-8).all()
    assert (t.loc[t.motivo=='TRAIL','mfe_R']>=1-1e-8).all()
    assert set(t.modelo.unique())==set(['BD',*'ABCDEF'])
    for code in ['E','F']:
        cols=['cenario','entrada','saida','motivo','preco','sl_pts','tp_pts']
        pd.testing.assert_frame_equal(t[t.modelo=='BD'][cols].reset_index(drop=True),t[t.modelo==code][cols].reset_index(drop=True))
    fits=pd.read_csv(OUT/'treinos_B.csv')
    assert len(fits)==20
    assert (t.loc[t.motivo=='BE','mfe_R']>=.5-1e-8).all()
    assert (t.swap<=t.reserva_swap+1e-6).all()
    assert (t.loc[t.motivo.isin(['BE','TRAIL']),'protegida']==1).all()
    assert t.minutos.min()>=1 and t.mfe_R.min()>=0
    idx=a.set_index(KEY).sort_index()
    columns=['n','ganhos','liquido','custos','bruto','swap']
    assert np.allclose(q.groupby(KEY)[columns].sum(),idx[columns],atol=1e-6)
    for key,g in t.groupby(KEY):
        row=idx.loc[key]
        assert len(g)==row.n and abs(g.liquido.sum()-row.liquido)<1e-6
        assert abs(g.custo.sum()-row.custos)<1e-6
        assert (g.entrada.values[1:]>=g.saida.values[:-1]).all()
        assert np.allclose(10000+g.liquido.cumsum(),g.saldo,atol=1e-5,rtol=0)
        peak=10000.
        dd=0.
        for trade in g.itertuples():
            dd=max(dd,trade.dd_interno,1-trade.antes*trade.min_rel/peak)
            peak=max(peak,trade.antes*trade.max_rel)
        assert abs(dd*100-row.dd_pct)<1e-6
    print(len(prev),'controles íntegros',len(t),'negócios',t.ambiguo.sum(),'empates',sum(t.motivo=='lacuna'),'lacunas')
    print('Excessos',(t.retorno<(-t.risco_pct/100-1e-9)).sum(),'pior',-100*t.retorno.min())

def aggregate(a,q,t):
    # Annual balances are reset. Also link realized fractional returns for
    # a separate continuous, approximate equity curve over the whole period.
    rows=[]
    for (code,cost),g in t.groupby(['modelo','cenario']):
        h=a[(a.modelo==code)&(a.cenario==cost)]
        peak=eq=10000.
        dd=0.
        for tr in g.itertuples():
            dd=max(dd,tr.dd_interno,1-eq*tr.min_rel/peak)
            peak=max(peak,eq*tr.max_rel)
            eq*=1+tr.retorno
        rows.append(dict(modelo=code,cenario=cost,n=len(g),custos=g.custo.sum(),swap=g.swap.sum(),
             bruto=g.bruto.sum(),liquido=g.liquido.sum(),dd_anual_max=h.dd_pct.max(),
             anos_positivos=int((h.liquido>0).sum()),trimestres_positivos=h.positivos.sum(),
             liquido_encadeado=eq-10000,dd_encadeado=dd*100,
             sem_5=g.liquido.sum()-g.liquido.clip(lower=0).nlargest(5).sum(),sem_10=g.liquido.sum()-g.liquido.clip(lower=0).nlargest(10).sum(),
             novos=h.loc[h.ano<2024,'liquido'].sum(),estudados=h.loc[h.ano>=2024,'liquido'].sum()))
    d=pd.DataFrame(rows)
    d.to_csv(OUT/'consolidado.csv',index=False,float_format='%.8f')
    attribution=[]
    for (yr,cost),group in t.groupby(['ano','cenario']):
        ref=group[group.modelo=='BD'].set_index('entrada')
        for k in a.modelo.unique():
            z=group[group.modelo==k]
            if k=='BD':continue
            other=z.set_index('entrada')
            shared=ref.index.intersection(other.index)
            paths={'comum':shared,'so_bd':ref.index.difference(shared),'so_variante':other.index.difference(shared)}
            for label,times in paths.items():
                x=ref.reindex(times).liquido.sum()
                y=other.reindex(times).liquido.sum()
                attribution.append(dict(ano=yr,cenario=cost,modelo=k,tipo=label,n=len(times),referencia=x,variante=y,delta=y-x))
    pd.DataFrame(attribution).to_csv(OUT/'atribuicao.csv',index=False,float_format='%.8f')
    # Shared trading opportunities for paired comparisons, including skipped trades as zero.
    eligible=pd.read_csv(OUT/'sinais.csv').query('passa_BD').entrada
    effects=[]
    paired=[]
    for cost,g in t.groupby('cenario'):
        net=g.pivot(index='entrada',columns='modelo',values='liquido').reindex(eligible).fillna(0.)
        rng=np.random.default_rng(1905)
        n=len(net)
        ix=rng.integers(0,n,(N,(n+4)//5,1))
        ix=((ix+np.arange(5))%n).reshape(N,-1)[:,:n]
        for code in 'ABCDEF':
            delta=(net[code]-net.BD).to_numpy()[ix].sum(axis=1)
            paired.append(dict(cenario=cost,modelo=code,delta=net[code].sum()-net.BD.sum(),
                melhor_pct=100*(delta>1e-6).mean(),p05=np.quantile(delta,.05),
                mediana=np.median(delta),p95=np.quantile(delta,.95)))
        for yr,sub in g.groupby('ano'):
            ref=sub[sub.modelo=='BD'].set_index('entrada')
            for code in 'ABCDEF':
                other=sub[sub.modelo==code].set_index('entrada')
                share=ref.index.intersection(other.index)
                x=ref.loc[share]
                y=other.loc[share]
                lost=ref.index.difference(share)
                new=other.index.difference(share)
                change=(x.motivo!=y.motivo)|(x.saida!=y.saida)
                diff=y.liquido-x.liquido
                delta=other.liquido.sum()-ref.liquido.sum()
                assert np.isclose(delta,diff.sum()+other.loc[new].liquido.sum()-ref.loc[lost].liquido.sum())
                effects.append(dict(modelo=code,cenario=cost,ano=yr,comuns=len(share),
                    alteradas=change.sum(),novas=len(new),omitidas=len(lost),maior=(other.risco_pct>.5).sum(),
                    delta_comuns=diff.sum(),delta_total=delta))
    pd.DataFrame(effects).to_csv(OUT/'efeitos.csv',index=False,float_format='%.8f')
    pd.DataFrame(paired).to_csv(OUT/'pareado.csv',index=False,float_format='%.8f')
    print(pd.DataFrame(paired).round(2).to_string(index=False))

def main():
    a,q,t=[pd.read_csv(OUT/(k+'.csv')) for k in ['anual','trimestral','operacoes']]
    verify(a,q,t)
    aggregate(a,q,t)
    metrics=[]
    deps=[]
    for (code,cost),g in t.groupby(['modelo','cenario']):
        for year in (2022,2023,2024,2025,2026,0):
            part=g[g.ano==year] if year else g
            if part.empty:continue
            pn=part.liquido
            net=pn.sum()
            wins=pn[pn>0].sort_values(ascending=False)
            byyear=part.groupby('ano').liquido.sum()
            erase=np.flatnonzero(wins.cumsum().to_numpy()>=net-1e-8)
            stats=dict(modelo=code,cenario=cost,ano=year,n=len(part),ganhos=len(wins),liquido=net,
                melhor_ano=byyear.idxmax(),sem_melhor_ano=net-byyear.max(),
                apaga=int(erase[0]+1) if net>0 and len(erase) else 0)
            for k in [1,3,5,10,'5pct']:
                top=wins.head(int(np.ceil(.05*len(part))) if k=='5pct' else k).sum()
                stats['sem_'+str(k)]=net-top
                stats['pct_'+str(k)]=100*top/wins.sum() if len(wins) else 0
            deps.append(stats)
            for block in ([5] if year else [1,5,10]):
                metrics.append(dict(modelo=code,cenario=cost,ano=year,**bootstrap(part,block)))
    pd.DataFrame(deps).to_csv(OUT/'dependencia.csv',index=False,float_format='%.8f')
    mc=pd.DataFrame(metrics)
    joined=mc.query('ano==0 and bloco==5').merge(pd.read_csv(OUT/'consolidado.csv'),on=['modelo','cenario','n'])
    joined=joined.merge(pd.DataFrame(deps).query('ano==0')[['modelo','cenario','sem_5pct','sem_melhor_ano']],on=['modelo','cenario'])
    diffs=[]
    for cost,g in joined.groupby('cenario'):
        group=g.set_index('modelo')
        for code in 'ABCDEF':
            control='BD'
            keys=['n','custos','liquido','dd_anual_max','dd_encadeado','p_perda','dd_p95']
            diff=group.loc[code,keys]-group.loc[control,keys]
            diffs.append(dict(modelo=code,controle=control,cenario=cost,**diff.to_dict()))
    pd.DataFrame(diffs).to_csv(OUT/'diferencas.csv',index=False,float_format='%.8f')
    joined.to_csv(OUT/'resumo.csv',index=False,float_format='%.8f')
    assert len(joined)==14
    prev=pd.read_csv(BASE/'eurusd-18'/'monte_carlo.csv')
    def ctrl(df):return df[df.modelo=='BD'].sort_values(['cenario','ano','bloco']).reset_index(drop=True)
    pd.testing.assert_frame_equal(ctrl(prev),ctrl(mc),atol=1e-6,rtol=0)
    for cost,g in t.query("modelo=='BD'").groupby('cenario'):
        s=pd.read_csv(OUT/'sinais.csv',index_col='entrada').loc[g.entrada]
        groups=np.where(s.passa_B & s.passa_D,'ambas',np.where(s.passa_B,'B','D'))
        print(cost,g.groupby(groups).liquido.agg(['size','sum']).round(2).to_string())
    print(joined[['modelo','cenario','n','custos','liquido','dd_anual_max','dd_encadeado','anos_positivos','p_perda','dd_p95','sem_5','sem_5pct','sem_melhor_ano']].round(2).to_string(index=False),flush=True)
    mc.to_csv(OUT/'monte_carlo.csv',index=False,float_format='%.8f')
    g=t.groupby(KEY)
    a=a.join(g.protegida.sum().rename('protegidas'),on=KEY).fillna({'protegidas':0})
    a=a.join(g.liquido.max().clip(lower=0).rename('melhor'),on=KEY).fillna({'melhor':0})
    a['sem_melhor']=a.liquido-a.melhor
    a=a.join(a.query("modelo=='BD'").set_index(['ano','cenario']).liquido.rename('bd'),on=['ano','cenario'])
    a['delta']=a.liquido-a.bd
    a.to_csv(OUT/'comparacao.csv',index=False,float_format='%.8f')
    print('Positivos nos cinco anos',a.groupby(['modelo','cenario']).liquido.min().loc[lambda z:z>0])
if __name__=='__main__':main()
