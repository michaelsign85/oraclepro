"""Check the ledger, then perform circular moving-block bootstrap on fractional returns."""
import numpy as np
import pandas as pd
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]/'quantlab-results'
OUT=BASE/'eurusd-14'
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
    old=pd.read_csv(BASE/'eurusd-13'/'operacoes.csv')
    prev=old.query("lado=='SELL' and modelo=='A8'")
    now=t.query("ano>2024 and modelo=='A8'")
    cols=[k for k in prev if k not in ('direcao_d1','vol_relativa')]
    def clean(g):return g[cols].sort_values(['cenario','entrada']).reset_index(drop=True)
    pd.testing.assert_frame_equal(clean(prev),clean(now),check_dtype=False,atol=1e-6,rtol=0)
    assert len(a)==72 and len(q)==288
    assert not a.duplicated(KEY).any() and not q.duplicated(KEY+['trimestre']).any()
    assert (t.risco<=.005*t.antes+1e-6).all() and (t.lado=='SELL').all()
    assert np.allclose(t.antes+t.liquido,t.saldo) and np.allclose(t.bruto-t.custo,t.liquido)
    assert np.allclose(t.execucao+t.swap,t.custo) and (t.custo>0).all()
    assert not t.query("modelo=='B'").swap.any()
    assert (t.swap<=t.reserva_swap+1e-6).all()
    assert (t.loc[t.motivo.isin(['BE','TRAIL']),'protegida']==1).all()
    ai=pd.read_csv(OUT/'treinos.csv')
    assert len(ai)==12 and (ai.ultimo_rotulo<ai.teste).all()
    positive=set(pd.read_csv(OUT/'previsoes.csv').query('previsao_R>0').entrada)
    assert set(t.query("modelo=='E'").entrada)<=positive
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

def main():
    a,q,t=[pd.read_csv(OUT/(k+'.csv')) for k in ['anual','trimestral','operacoes']]
    verify(a,q,t)
    metrics=[]
    for (code,cost),g in t.groupby(['modelo','cenario']):
        for year in (2024,2025,2026,0):
            part=g[g.ano==year] if year else g
            for block in ([5] if year else [1,5,10]):
                metrics.append(dict(modelo=code,cenario=cost,ano=year,**bootstrap(part,block)))
    mc=pd.DataFrame(metrics)
    mc.to_csv(OUT/'monte_carlo.csv',index=False,float_format='%.8f')
    g=t.groupby(KEY)
    a=a.join(g.protegida.sum().rename('protegidas'),on=KEY)
    a=a.join(g.liquido.max().rename('melhor'),on=KEY)
    a['sem_melhor']=a.liquido-a.melhor
    a=a.join(a.query("modelo=='A8'").set_index(['ano','cenario']).liquido.rename('a8'),on=['ano','cenario'])
    a['delta']=a.liquido-a.a8
    a.to_csv(OUT/'comparacao.csv',index=False,float_format='%.8f')
    print('Positivos nos três anos',a.groupby(['modelo','cenario']).liquido.min().loc[lambda z:z>0])
    print(mc.query("ano==0 and bloco==5")[['modelo','cenario','n','p_perda','pnl_p05','dd_p95']].round(2).to_string(index=False))
if __name__=='__main__':main()
