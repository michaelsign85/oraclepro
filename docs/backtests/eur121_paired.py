"""Matched resampling of opportunities. A veto has zero return on that signal."""
from eur121_mc import OUT, np, pd

def paired(ref,f,limit,block=5,n=10000):
    # Log portfolio ratios are additive even when overall returns are compounded.
    assert ref.index.is_unique and ref.index.equals(f.index) and limit.index.isin(f.index).all()
    assert f.index.is_monotonic_increasing
    reduced=f.risco_pct==.25
    assert f[~reduced].index.equals(limit.index)
    full=np.log1p(ref.retorno.to_numpy())
    half=np.log1p(f.retorno.to_numpy())
    veto=np.log1p(limit.retorno.reindex(f.index,fill_value=0.).to_numpy())
    size=len(full)
    rng=np.random.default_rng(12100+block)
    ix=rng.integers(size,size=(n,(size+block-1)//block))
    totals=np.zeros((n,3))
    returns=np.stack([full,half,veto],axis=1)
    for i in range(size):
        idx=(ix[:,i//block]+i%block)%size
        totals+=returns[idx]
    base,part,skip=(np.expm1(totals)*10000).T
    return dict(bloco=block,amostras=n,oportunidades=size,
        supera_veto=100*(part>skip).mean(),supera_original=100*(part>base).mean(),
        delta_veto_p05=np.quantile(part-skip,.05),delta_veto_p50=np.median(part-skip),
        delta_veto_p95=np.quantile(part-skip,.95))

def main():
    result=[]
    new=pd.read_csv(OUT/'operacoes.csv')
    prior=pd.read_csv(OUT.parent/'eurusd-120'/'operacoes.csv')
    def pick(data,key,w,c):
        dates=(data.fonte=='tick') if w.startswith('Tick') else ((data.fonte=='deriv')&(data.ano>=2022))
        return data[dates&(data.modelo==key)&(data.cenario==c)].set_index('entrada').sort_index()
    for w in ['Deriv 2022–26','Tickmill 2020–21']:
        for c in ['base','alto','extremo']:
            for p in ['B','BD6']:
                for block in (5,10):
                    result.append(dict(janela=w,cenario=c,origem=p,**paired(pick(new,p+'-0',w,c),
                        pick(new,p+'-F',w,c),pick(prior,p+'-6',w,c),block)))
    table=pd.DataFrame(result)
    table.to_csv(OUT/'monte_carlo_pareado.csv',index=False)
    print(table[table.bloco==5].round(2).to_string(index=False))
if __name__=='__main__':main()
