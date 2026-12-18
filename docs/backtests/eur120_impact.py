"""Attribution to rejected trades at original size plus the effect of resizing."""
from eur120_mc import OUT,pd,np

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
    for (w,sc),g in t.groupby(['janela','cenario']):
        for p in ['B','BD6']:
            ref=g[g.modelo==p+'-0'].set_index('entrada')
            for k in range(7):
                model=p+'-'+str(k)
                sub=g[g.modelo==model].set_index('entrada')
                lost=ref[~ref.index.isin(sub.index)].liquido
                sizing=(sub.liquido-ref.loc[sub.index].liquido).sum()
                delta=sub.liquido.sum()-ref.liquido.sum()
                assert np.isclose(delta,sizing-lost.sum())
                impacts.append(dict(janela=w,cenario=sc,modelo=model,n=len(sub),vetos=len(lost),
                   perdedoras=(lost<0).sum(),vencedoras=(lost>0).sum(),evitado=-lost.clip(upper=0).sum(),
                   sacrificado=lost.clip(lower=0).sum(),lotes=sizing,delta=delta,liquido=sub.liquido.sum()))
    pd.DataFrame(impacts).to_csv(OUT/'impacto_entradas.csv',index=False)
    print('Atribuição reconciliada',len(impacts),'cenários',len(train),'modelos',len(log),'decisões')
if __name__=='__main__':main()
