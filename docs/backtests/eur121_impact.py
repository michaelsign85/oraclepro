"""Attribution to rejected trades at original size plus the effect of resizing."""
from eur121_mc import OUT,pd,np

def main():
    t=pd.read_csv(OUT/'operacoes.csv')
    log=pd.read_csv(OUT/'previsoes.csv')
    train=pd.read_csv(OUT/'treinos.csv')
    assert len(train)==58 and (train.ultimo<train.inicio).all()
    assert (train.amostras>=20).all()
    for g in [t,log]:
        g['janela']=np.where(g.fonte=='tick','Tickmill 2020–21',np.where(g.entrada<'2022','Deriv T4 2021','Deriv 2022–26'))
    scores=[]
    for (w,sc,p),g in log.groupby(['janela','cenario','origem']):
        ok=g.previsto_R>0
        scores.append(dict(janela=w,cenario=sc,origem=p,n=len(g),permitidas=ok.sum(),
            estimado=g.previsto_R.mean(),observado=g.realizado_R.mean(),
            aceitas=g.realizado_R[ok].mean(),bloqueadas=g.realizado_R[~ok].mean(),
            ev_mae=(g.previsto_R-g.realizado_R).abs().mean(),ref_mae=(g.media_R-g.realizado_R).abs().mean()))
    pd.DataFrame(scores).to_csv(OUT/'avaliacao_xgb.csv',index=False)
    impacts=[]
    sizes=[]
    old=pd.read_csv(OUT.parent/'eurusd-120'/'operacoes.csv')
    for (w,sc),g in t.groupby(['janela','cenario']):
        for p in ['B','BD6']:
            ref=g[g.modelo==p+'-0'].set_index('entrada')
            for k in '0ABCDEF':
                model=p+'-'+str(k)
                sub=g[g.modelo==model].set_index('entrada')
                if k=='F':
                    fixed=old[(old.modelo==p+'-6')&(old.cenario==sc)&(old.fonte==ref.fonte.iloc[0])].set_index('entrada')
                    fixed=fixed[fixed.ano.isin(ref.ano.unique())]
                    assert fixed.index.is_unique
                    full=sub[sub.risco_pct==.50]
                    half=sub[sub.risco_pct==.25]
                    assert full.index.equals(fixed.index) and len(sub)==len(ref)
                    size_effect=full.liquido.sum()-fixed.loc[full.index].liquido.sum()
                    assert np.isclose(size_effect+half.liquido.sum(),sub.liquido.sum()-fixed.liquido.sum())
                    sizes.append(dict(janela=w,cenario=sc,origem=p,inteiras=len(full),reduzidas=len(half),
                        resultado_050=full.liquido.sum(),resultado_025=half.liquido.sum(),
                        resultado_antes=ref.loc[half.index].liquido.sum(),custos_025=half.custo.sum(),
                        efeito_saldo=size_effect,delta_vs_veto=half.liquido.sum()+size_effect,
                        liquido=sub.liquido.sum()))
                lost=ref[~ref.index.isin(sub.index)].liquido
                sizing=(sub.liquido-ref.loc[sub.index].liquido).sum()
                delta=sub.liquido.sum()-ref.liquido.sum()
                assert np.isclose(delta,sizing-lost.sum())
                impacts.append(dict(janela=w,cenario=sc,modelo=model,n=len(sub),vetos=len(lost),
                   perdedoras=(lost<0).sum(),vencedoras=(lost>0).sum(),evitado=-lost.clip(upper=0).sum(),
                   sacrificado=lost.clip(lower=0).sum(),lotes=sizing,delta=delta,liquido=sub.liquido.sum()))
    pd.DataFrame(impacts).to_csv(OUT/'impacto_entradas.csv',index=False)
    pd.DataFrame(sizes).to_csv(OUT/'risco_F.csv',index=False)
    print('Atribuição reconciliada',len(impacts),'cenários',len(train),'modelos',len(log),'decisões')
if __name__=='__main__':main()
