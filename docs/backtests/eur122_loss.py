"""Analyze 2021–23 trades, forecasts and the cost of changes vs B-C."""
from eur122_mc import OUT,pd,np

def focus(x):
    return x[((x.ano==2021)&(x.fonte=='tick'))|((x.ano.between(2022,2023))&(x.fonte=='deriv'))]

def summary(x):
    neg=x.liquido<0
    return dict(n=len(x),wins=(x.liquido>0).sum(),loss=neg.sum(),
        ganhos=x.liquido.clip(lower=0).sum(),perdas=x.liquido.clip(upper=0).sum(),
        bruto=x.bruto.sum(),custos=x.custo.sum(),liquido=x.liquido.sum(),
        fracas=(neg&(x.mfe_R<.25)).sum(),devolvidas=(neg&(x.mfe_R>=.5)).sum(),
        ev=x.previsto_R.mean(),real=x.realizado_R.mean())

def main():
    t=pd.read_csv(OUT/'operacoes.csv').query("cenario=='base'")
    log=pd.read_csv(OUT/'previsoes.csv')
    base_log=log[log.cenario=='base']
    t=t.merge(base_log[['fonte','entrada','previsto_R','ev12','ev24','realizado_R','d1_baixa']],
              on=['fonte','entrada'],validate='many_to_one',how='left')
    assert t.previsto_R.notna().all() and np.allclose(t.liquido/t.risco,t.realizado_R)
    t['faixa']=pd.cut(t.previsto_R,[-np.inf,0,.05,.1,np.inf],right=False,
        labels=['negativa','0 a <0,05R','0,05 a <0,10R','≥ 0,10R'])
    t['movimento']=pd.cut(t.mfe_R,[0,.25,.5,1,np.inf],right=False,
        labels=['< 0,25R','0,25 a <0,5R','0,5 a <1R','≥ 1R'])
    t['janela']=np.where(t.fonte=='tick','Tickmill 2020–21',np.where(t.ano==2021,'Deriv T4 2021','Deriv 2022–26'))
    sub=focus(t).sort_values('entrada')
    base=sub[sub.modelo=='0']
    assert len(base)==45 and np.isclose(base.liquido.sum(),-542.21)
    base.to_csv(OUT/'extrato_BC_2021_2023.csv',index=False)
    parts=[]
    for f in ['ano','motivo','regime','vol','faixa','movimento']:
        for name,x in base.groupby(f,observed=True):
            parts.append(dict(tipo=f,grupo=name,**summary(x)))
    parts.append(dict(tipo='geral',grupo='2021–23',**summary(base)))
    pd.DataFrame(parts).to_csv(OUT/'diagnostico_perdas.csv',index=False)
    impacts=[]
    key=['fonte','entrada']
    for w,g in [('2021–23',sub),*t.groupby('janela')]:
        ref=g[g.modelo=='0'].set_index(key)
        for k in '0ABCDEF':
            s=g[g.modelo==k].set_index(key)
            removed=ref[~ref.index.isin(s.index)]
            added=s[~s.index.isin(ref.index)]
            held=s.index.intersection(ref.index)
            effect=(s.loc[held].liquido-ref.loc[held].liquido).sum()
            delta=s.liquido.sum()-ref.liquido.sum()
            assert np.isclose(delta,effect+added.liquido.sum()-removed.liquido.sum())
            lost=removed[removed.liquido<0]
            impacts.append(dict(janela=w,modelo=k,**summary(s),vetos=len(removed),perdas_evitadas=len(lost),
                vetos_fracas=(lost.mfe_R<.25).sum(),vetos_devolvidas=(lost.mfe_R>=.5).sum(),
                evitado=-lost.liquido.sum(),sacrificado=removed.liquido.clip(lower=0).sum(),
                novas=len(added),novas_liquido=added.liquido.sum(),lotes=effect,delta=delta))
    df=pd.DataFrame(impacts)
    df.to_csv(OUT/'impacto.csv',index=False)
    print(df.iloc[:7][['modelo','n','wins','loss','liquido','custos','vetos_fracas','vetos_devolvidas','evitado','sacrificado','novas','novas_liquido']].round(2).to_string(index=False))
    # Forecast errors on a common daily-eligible universe, before any EV gate.
    scores=[]
    for w,g in log[~log.d1_baixa].groupby(['fonte','cenario']):
        for model in ['previsto_R','ev12','ev24']:
            for label,x in g.groupby(np.where(g.fonte=='tick','Tickmill 2020–21',np.where(g.entrada<'2022','Deriv T4 2021','Deriv 2022–26'))):
                ok=x[model]>0
                scores.append(dict(janela=label,cenario=w[1],modelo=model,n=len(x),
                    aceita=ok.sum(),ev=x[model].mean(),real=x.realizado_R.mean(),
                    mae=(x[model]-x.realizado_R).abs().mean(),com=x.realizado_R[ok].mean(),sem=x.realizado_R[~ok].mean()))
    scores=pd.DataFrame(scores)
    assert len(scores)==54 and (scores.groupby(['janela','cenario']).size()==3).all()
    scores.to_csv(OUT/'previsao_erro.csv',index=False)
if __name__=='__main__':main()
