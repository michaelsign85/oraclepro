"""Additional sizing stress. Resample closed trades and recompute every lot and streak."""
from eur110_mc import OUT, N, np, pd

def simulate(g,code,draw):
    risk=(g.risco/g.lote).to_numpy()
    pnl=(g.liquido/g.lote).to_numpy()
    ceiling=g.risco_pct.to_numpy()
    if code=='E':
        ceiling=np.where(g.origem=='B',.50,.75)
    eq=np.full(len(draw),10000.)
    hi=eq.copy()
    dd=np.zeros_like(eq)
    losses=np.zeros_like(eq)
    cuts=np.zeros_like(eq,dtype=bool)
    for i in draw.T:
        pct=ceiling[i]
        if code=='E':pct=pct*np.where(cuts,.5,1.)
        lot=np.minimum(50.,np.floor(eq*pct/risk[i]+1e-10)/100)
        assert (lot>=.01).all()
        change=lot*pnl[i]
        eq=np.round(eq+change,8)
        losses=(losses+1)*(change<0)
        cuts=(cuts|(losses>=2))&(change<=0)
        hi=np.maximum(hi,eq)
        dd=np.maximum(dd,1-eq/hi)
    return eq-10000,dd*100

def main():
    t=pd.read_csv(OUT/'operacoes.csv')
    rows=[]
    for (cost,code),g in t.groupby(['cenario','modelo']):
        for _,yr in g.groupby('ano'):
            profit,_=simulate(yr,code,np.arange(len(yr))[None,:])
            assert abs(profit[0]-yr.liquido.sum())<1e-5
        n=len(g)
        rng=np.random.default_rng(140019)
        seeds=rng.integers(0,n,(N,(n+4)//5,1))
        draw=((seeds+np.arange(5))%n).reshape(N,-1)[:,:n]
        profits,dds=simulate(g,code,draw)
        rows.append(dict(modelo=code,cenario=cost,negativo=100*(profits<0).mean(),mediana=np.median(profits),
                dd_fechado_p95=np.quantile(dds,.95),cortes=g.reduzido.sum(),
                acima_05=(g.risco_pct>.5).sum(),pior=g.liquido.min(),ret_por_100=100*g.liquido.sum()/g.risco.sum()))
    d=pd.DataFrame(rows)
    d.to_csv(OUT/'mc_lotes.csv',index=False,float_format='%.8f')
    print(d.round(2).to_string(index=False))
    for c in ['base','alto']:
        z=t[t.cenario==c].pivot(index='entrada',columns='modelo',values='liquido').fillna(0.)
        print(c,'C vs A', (z.C-z.A).nlargest(5).to_dict())
        print(t[(t.cenario==c)&(t.modelo=='C')].groupby('origem').liquido.agg(['size','sum']))
if __name__=='__main__':main()
