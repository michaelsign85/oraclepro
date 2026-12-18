"""Reconcile P/L for matched entries. Paired MC uses both controls."""
from eur124_mc import pd,np,OUT
def match(ref,arm):
    kept=arm.reindex(ref.index)
    missing=kept.lote.isna()
    assert len(arm)==(~missing).sum()
    pnl=kept.liquido.fillna(0.)
    unit=(kept.liquido/kept.lote).fillna(0.)
    constant=unit*ref.lote
    delta=(constant-ref.liquido).round(8)
    sizes=pnl-constant
    total=pnl-ref.liquido
    assert np.isclose(delta.sum()+sizes.sum(),total.sum())
    return pd.DataFrame(dict(original=ref.liquido,novo=pnl,lote_base=ref.lote,lote_novo=kept.lote.fillna(0),
        foi_veto=missing,original_motivo=ref.motivo,novo_motivo=kept.motivo.fillna('VETO'),
        delta_mesmo_lote=delta,delta_lote=sizes,delta_total=total,regime=ref.regime,original_mfe=ref.mfe_R,
        retorno=kept.retorno.fillna(0.),retorno_base=ref.retorno),index=ref.index)

def paired(z,block):
    size=len(z)
    rng=np.random.default_rng(1230+block)
    start=rng.integers(size,size=(10000,(size+block-1)//block))
    sums=np.zeros((10000,2))
    r=np.log1p(z[['retorno','retorno_base']].to_numpy())
    for j in range(size):sums+=r[(start[:,j//block]+j%block)%size]
    d=(np.exp(sums[:,0])-np.exp(sums[:,1]))*10000
    return dict(bloco=block,n=size,simulacoes=10000,supera=100*(d>1e-7).mean(),
        empate=100*(abs(d)<=1e-7).mean(),p05=np.quantile(d,.05),p50=np.median(d),p95=np.quantile(d,.95))
def main():
    t=pd.read_csv(OUT/'operacoes.csv')
    t['janela']=np.where(t.fonte=='tick','Tickmill 2020–21',np.where(t.ano==2021,'Deriv T4 2021','Deriv 2022–26'))
    focus=t[((t.fonte=='tick')&(t.ano==2021))|t.ano.isin([2022,2023])].copy()
    focus.janela='2021–23'
    rows,decisions,mc=[],[],[]
    for (w,c),g in pd.concat([t,focus]).groupby(['janela','cenario']):
        def pick(k):
            return g[g.modelo==k].set_index('entrada',verify_integrity=True).sort_index()
        for control in ('23B','23D'):
          ref=pick(control)
          for k in ['23B','23D',*'ABCDEF']:
            key=dict(janela=w,cenario=c,modelo=k,base=control)
            arm=pick(k)
            assert ref.index.equals(arm.index)
            x=match(ref,arm)
            if w!='2021–23':decisions.append(x.reset_index().assign(**key))
            d=x.delta_mesmo_lote
            rows.append(dict(**key,n=len(arm),ganhos=(arm.liquido>0).sum(),perdas=(arm.liquido<0).sum(),
                zeros=(arm.liquido==0).sum(),custos=arm.custo.sum(),liquido=arm.liquido.sum(),
                vetos=x.foi_veto.sum(),menor=(arm.risco_pct<.5).sum(),
                perdas_evitadas=((x.original<0)&(x.novo>=0)).sum(),
                ganhos_cortados=((x.original>0)&(d<0)).sum(),
                ganhos_zerados=((x.original>0)&(x.novo<=0)).sum(),
                melhores=(d>0).sum(),piores=(d<0).sum(),beneficio=d.clip(lower=0).sum(),
                sacrificio=-d.clip(upper=0).sum(),lotes=x.delta_lote.sum(),delta=x.delta_total.sum()))
            if w in ('Deriv 2022–26','Tickmill 2020–21') and k in 'ABCDEF' and c=='base':
                for block in (5,10):mc.append(dict(**key,**paired(x,block)))
    df=pd.DataFrame(rows)
    df.to_csv(OUT/'impacto.csv',index=False)
    pd.concat(decisions).to_csv(OUT/'eventos.csv',index=False)
    m=pd.DataFrame(mc)
    m.to_csv(OUT/'monte_carlo_pareado.csv',index=False)
    print(df[(df.cenario=='base')&(df.base=='23B')&(df.janela!='Deriv T4 2021')][['janela','modelo','ganhos','perdas','zeros','melhores','piores','beneficio','sacrificio','liquido']].round(2).to_string(index=False))
    print(m[m.bloco==5].pivot(index=['janela','modelo'],columns='base',values='supera').round(2))
if __name__=='__main__':main()
