"""Check the ledger, then perform circular moving-block bootstrap on fractional returns."""
import numpy as np
import pandas as pd
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]/'quantlab-results'
OUT=BASE/'eurusd-18'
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
    old=pd.read_csv(BASE/'eurusd-17'/'operacoes.csv')
    mapping={'C50':'C50','B':'B','D':'D'}
    prev=old[old.modelo.isin(mapping)].copy()
    prev.modelo=prev.modelo.map(mapping)
    now=t[t.modelo.isin(mapping.values())]
    cols=[k for k in prev if k not in ('direcao_d1','vol_relativa')]
    def clean(g):return g[cols].sort_values(['modelo','cenario','entrada']).reset_index(drop=True)
    pd.testing.assert_frame_equal(clean(prev),clean(now),check_dtype=False,atol=1e-6,rtol=0)
    assert len(a)==90 and len(q)==360
    assert not a.duplicated(KEY).any() and not q.duplicated(KEY+['trimestre']).any()
    assert (t.risco<=.005*t.antes+1e-6).all() and (t.lado=='SELL').all()
    assert np.allclose(t.antes+t.liquido,t.saldo) and np.allclose(t.bruto-t.custo,t.liquido)
    assert np.allclose(t.execucao+t.swap,t.custo) and (t.custo>0).all()
    signals=pd.read_csv(OUT/'sinais.csv',index_col='entrada')
    assert len(signals)==403 and signals.index.is_unique
    s=signals
    assert (s.passa_BD==(s.passa_B | s.passa_D)).all()
    assert s.passa_B.equals(s.passa_B75)
    assert (s.passa_BN==((s.adx3>0)&(s.ev>0))).all()
    assert (s.passa_DV==(s.m15&s.vol_rel.between(.65,1.35))).all()
    for label,n in [('D5',5),('D30',30),('D',15)]:
        assert (s['passa_'+label]==(s['m'+str(n)]&s.vol_rel.between(.75,1.25))).all()
    assert (t.loc[(t.modelo=='B75')&(t.motivo=='BE'),'mfe_R']>=.75-1e-8).all()
    for code,g in t.groupby('modelo'):
        assert signals.loc[g.entrada,'passa_'+code].all()
    fits=pd.read_csv(OUT/'treinos.csv')
    assert len(fits)==20 and (fits.rotulo_final<fits.teste).all()
    assert t.modelo.nunique()==9
    assert (t.loc[t.motivo=='BE','mfe_R']>=.5-1e-8).all()
    assert (t.swap<=t.reserva_swap+1e-6).all()
    assert (t.loc[t.motivo.isin(['BE','LOCK']),'protegida']==1).all()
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
    print('Excessos',(t.retorno<-.005000001).sum(),'pior',-100*t.retorno.min())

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
        ref=group[group.modelo=='C50'].set_index('entrada')
        for k in a.modelo.unique():
            z=group[group.modelo==k]
            if k=='C50':continue
            other=z.set_index('entrada')
            shared=ref.index.intersection(other.index)
            paths={'comum':shared,'so_c50':ref.index.difference(shared),'so_variante':other.index.difference(shared)}
            for label,times in paths.items():
                x=ref.reindex(times).liquido.sum()
                y=other.reindex(times).liquido.sum()
                attribution.append(dict(ano=yr,cenario=cost,modelo=k,tipo=label,n=len(times),referencia=x,variante=y,delta=y-x))
    pd.DataFrame(attribution).to_csv(OUT/'atribuicao.csv',index=False,float_format='%.8f')
    # Attribute the filters to rejected C50 decisions at fixed fills, and
    # distinguish those from newly available orders after an earlier veto.
    losses=[]
    sig=pd.read_csv(OUT/'sinais.csv',index_col='entrada')
    for (yr,cost),group in t.groupby(['ano','cenario']):
        ref=group[group.modelo=='C50'].set_index('entrada')
        for code in a.modelo.unique():
            if code=='C50':continue
            cutoff=~sig.loc[ref.index,'passa_'+code]
            banned=ref.loc[cutoff]
            executed=group[group.modelo==code].set_index('entrada')
            main=ref.index.intersection(executed.index)
            fresh=executed.index.difference(ref.index)
            indirect=ref.index.difference(executed.index).difference(banned.index)
            reject_loss=-banned.liquido.clip(upper=0).sum()
            reject_gain=banned.liquido.clip(lower=0).sum()
            assert len(banned.index.intersection(executed.index))==0
            sizing=executed.loc[main].liquido.sum()-ref.loc[main].liquido.sum()
            delta=executed.liquido.sum()-ref.liquido.sum()
            assert abs(delta-(reject_loss-reject_gain+executed.loc[fresh].liquido.sum()-ref.loc[indirect].liquido.sum()+sizing))<1e-5
            losses.append(dict(ano=yr,cenario=cost,modelo=code,vetos=len(banned),
                perdas_vetadas=(banned.liquido<0).sum(),ganhos_vetados=(banned.liquido>0).sum(),
                perdas_evitadas=reject_loss,ganhos_descartados=reject_gain,efeito_direto=reject_loss-reject_gain,
                qtd_novas=len(fresh),pnl_novas=executed.loc[fresh].liquido.sum(),pnl_deslocadas=ref.loc[indirect].liquido.sum(),
                delta_comuns=sizing,delta_total=delta))
    l=pd.DataFrame(losses)
    l.to_csv(OUT/'vetos.csv',index=False,float_format='%.8f')
    p=pd.read_csv(OUT/'previsoes.csv')
    v=p.previsto_R
    y=p.realizado_R
    assert len(p)==sig.ev.count() and np.allclose(v,sig.loc[p.entrada,'ev'])
    assert p.entrada.is_unique
    scores=[]
    for yr in [0,2022,2023,2024,2025,2026]:
        choose=(p.entrada.str[:4].astype(int)==yr) if yr else v.notna()
        b=p.media_treino
        yes=choose&(v>0)
        no=choose&(v<=0)
        scores.append(dict(ano=yr,n=choose.sum(),aprovados=yes.sum(),
          media_R_aprovados=y[yes].mean(),media_R_rejeitados=y[no].mean(),
          rmse_xgb=np.sqrt(((v[choose]-y[choose])**2).mean()),rmse_media=np.sqrt(((b[choose]-y[choose])**2).mean())))
    pd.DataFrame(scores).to_csv(OUT/'avaliacao_ia.csv',index=False)
    print(pd.DataFrame(scores).head(1).round(4).to_string(index=False))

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
        for code,control in [('BD','B'),('BD','D'),('D5','D'),('D30','D'),('DV','D'),('BN','B'),('B75','B')]:
            keys=['n','custos','liquido','dd_anual_max','dd_encadeado','p_perda','dd_p95']
            diff=group.loc[code,keys]-group.loc[control,keys]
            diffs.append(dict(modelo=code,controle=control,cenario=cost,**diff.to_dict()))
    pd.DataFrame(diffs).to_csv(OUT/'diferencas.csv',index=False,float_format='%.8f')
    joined.to_csv(OUT/'resumo.csv',index=False,float_format='%.8f')
    assert len(joined)==18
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
    a=a.join(a.query("modelo=='C50'").set_index(['ano','cenario']).liquido.rename('c50'),on=['ano','cenario'])
    a['delta']=a.liquido-a.c50
    a.to_csv(OUT/'comparacao.csv',index=False,float_format='%.8f')
    print('Positivos nos cinco anos',a.groupby(['modelo','cenario']).liquido.min().loc[lambda z:z>0])
if __name__=='__main__':main()
