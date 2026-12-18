"""Validate the simulated ledger and export independent EURUSD 1.2 comparisons."""
from eur12 import OUT, PREV, LABELS, CONTROLS, pd, np, Path, sha256, P
from zipfile import ZipFile,ZIP_DEFLATED
KEY=['modelo','lado','ano','cenario']

def check():
    a,q,t,u=[pd.read_csv(OUT/(k+'.csv')) for k in ['anual','trimestral','operacoes','treinos']]
    assert len(a)==len(LABELS)*8 and len(q)==len(a)*4 and len(u)==16
    assert not a.duplicated(KEY).any() and not q.duplicated(KEY+['trimestre']).any()
    assert (u.ultimo_rotulo<u.teste_inicio).all()
    assert ((t.risco/(t.saldo-t.liquido))<=.005000001).all()
    assert (t.lote.between(.01,50)).all() and (t.custo>0).all()
    assert np.allclose(t.bruto-t.custo,t.liquido,atol=1e-7)
    assert (pd.to_datetime(t.saida)-pd.to_datetime(t.entrada)).between(pd.Timedelta(minutes=1),pd.Timedelta(hours=1)).all()
    old=pd.read_csv(PREV/'operacoes.csv')
    old=old[old.modelo.isin(['B','C'])].copy()
    old.modelo=old.modelo.map({'B':'T','C':'X'})
    def canon(df):
        return df.sort_values(KEY+['entrada']).reset_index(drop=True)
    pd.testing.assert_frame_equal(canon(old),canon(t[t.modelo.isin(['T','X'])]),check_dtype=False,rtol=0,atol=1e-6)
    print('Controle 1.1 reproduzido',len(old),'negócios')
    a=a.set_index(KEY).sort_index()
    cols=['n','ganhos','bruto','custos','liquido']
    assert np.allclose(q.groupby(KEY)[cols].sum(),a[cols],atol=1e-6)
    assert np.allclose(a.bruto-a.custos,a.liquido)
    assert (a.dd_pct>=0).all() and (a.dd_usd>=0).all()
    for k,g in t.groupby(KEY):
        assert g.entrada.is_monotonic_increasing and (g.entrada.values[1:]>=g.saida.values[:-1]).all()
        assert np.allclose(g.saldo,10000+g.liquido.cumsum())
        assert len(g)==a.loc[k,'n']
        assert abs(g.liquido.sum()-a.loc[k,'liquido'])<1e-5
        assert abs(g.custo.sum()-a.loc[k,'custos'])<1e-5
        if k[0].startswith('F'):
            target=int(k[0][2:])/10
            assert ((g.tp_pts-target*g.risco/g.lote).abs()<=.50001).all()
    a['positivos']=q.assign(p=q.liquido>0).groupby(KEY).p.sum()
    a['ativos']=q.assign(p=q.n>0).groupby(KEY).p.sum()
    a['sem_3']=a.liquido-t.groupby(KEY).liquido.apply(lambda z:z.nlargest(3).sum()).reindex(a.index,fill_value=0)
    a['prazo']=t.assign(p=t.motivo=='60min').groupby(KEY).p.sum().reindex(a.index,fill_value=0)
    a['net_R_medio']=t.assign(p=t.liquido/t.risco).groupby(KEY).p.mean()
    a['excessos']=t.assign(p=t.liquido< -t.risco-.000001).groupby(KEY).p.sum().reindex(a.index,fill_value=0)
    a['controle']=[CONTROLS.get(k[0],k[0]) for k in a.index]
    a['variacao_usd']=[r.liquido-a.loc[(r.controle,*k[1:]),'liquido'] for k,r in a.iterrows()]
    a['regra']=[LABELS[k[0]] for k in a.index]
    a.reset_index().to_csv(OUT/'comparacao.csv',index=False,float_format='%.6f')
    print('Contas positivas por cenário',a.assign(p=a.liquido>0).groupby('cenario').p.sum().to_dict())
    print('Simulações',len(t),'acima do risco financeiro de 0,5%',(t.liquido<-.005*(t.saldo-t.liquido)-.000001).sum(),'empates',t.ambiguo.sum())
    print(a.reset_index().query("cenario=='base'").pivot(index='modelo',columns=['lado','ano'],values='liquido').round(1).to_string())
    return a,q,t

if __name__=='__main__':check()
