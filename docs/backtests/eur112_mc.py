"""EURUSD Gen 1.12. Check controls, risk, recovery, regimes and moving block bootstrap."""
from eur110_mc import bootstrap,pd,np
from eur111_data import OUT as REF
OUT=REF.parent/'eurusd-112'
import itertools
KEY=['fonte','modelo','cenario','ano']
RULES=['Base','T1','T2','T3','T4','T5','T6']
def check(t,a):
    old=pd.read_csv(REF/'operacoes.csv')
    cols=['fonte','cenario','entrada','saida','motivo','preco','sl_pts','tp_pts','origem','gatilho','protegida']
    def sort(z):return z[cols].sort_values(['fonte','cenario','entrada']).reset_index(drop=True)
    ctrl=t[t.modelo=='Base']
    for z in (ctrl,t[t.modelo=='T5']):
        pd.testing.assert_frame_equal(sort(z),sort(old[old.modelo=='A']),check_dtype=False,atol=1e-6,rtol=0)
    assert np.allclose(t.bruto-t.custo,t.liquido) and np.allclose(t.execucao+t.swap,t.custo)
    assert np.allclose(a.dd_pct,a.dd_m1_pct,atol=1e-6)
    assert np.allclose(t.risco_pct,np.where((t.modelo=='T5')&(t.ema20>t.ema50),.25,.5))
    assert (t.loc[t.modelo=='T1','origem']!='D').all()
    assert (t.loc[(t.modelo=='T2')&(t.origem=='D'),'ret20']<0).all()
    assert (t.loc[(t.modelo=='T3')&(t.origem=='D'),'ret20']<=-1).all()
    assert (t.loc[t.modelo=='T6','prob']>=.5).all()
    assert (t.ema20[t.modelo=='T4']<t.ema50[t.modelo=='T4']).all()
    prior=pd.read_csv(REF/'entradas_20.csv').query("modelo=='A'").sort_values(['fonte','cenario','entrada'])
    assert np.allclose(prior.ret20,ctrl.sort_values(['fonte','cenario','entrada']).ret20)
    assert (t.risco<=t.antes*t.risco_pct*.01+1e-6).all()
    assert (t.lado=='SELL').all() and not a.duplicated(KEY).any()
    assert np.allclose(t.gatilho,np.where(t.origem=='D',.5,.75))
    delays=(pd.to_datetime(t.entrada)-pd.to_datetime(t.sinal)).dt.total_seconds()
    assert (delays==t.cenario.map({'base':0,'alto':0,'extremo':0,'1min':60,'5min':300,'extremo5':300})).all()
    assert len(a)==7*6*8
    for feed in ('deriv','tick'):
        fits=pd.read_csv(OUT/(feed+'_treinos.csv'))
        assert (fits.rotulo_final<fits.teste).all() and fits.treino.min()>=30
    for key,g in t.groupby(KEY):
        assert (g.entrada.values[1:]>=g.saida.values[:-1]).all()
        assert np.allclose(10000+g.liquido.cumsum(),g.saldo,atol=1e-5,rtol=0)
    print('Reprodução',len(ctrl),'operações. Total',len(t),'Ambíguas',t.ambiguo.sum(),'Lacunas',(t.motivo=='lacuna').sum(),flush=True)

def streak(g):
    return max([len(list(v)) for k,v in itertools.groupby(g.liquido<0) if k] or [0])

def main():
    t,a,chain=[pd.read_csv(OUT/(name+'.csv')) for name in ['operacoes','anual','recuperacao']]
    check(t,a)
    for z in (t,a):
        z['janela']=np.where(z.fonte=='tick','Tickmill 2020–21',np.where(z.ano==2021,'Deriv T4 2021','Deriv 2022–26'))
    out,mc,reg=[],[],[]
    for (w,sc,k),sub in a.groupby(['janela','cenario','modelo']):
        g=t[(t.janela==w)&(t.modelo==k)&(t.cenario==sc)]
        assert len(g)==sub.n.sum() and np.isclose(g.liquido.sum(),sub.liquido.sum())
        key=dict(janela=w,cenario=sc,modelo=k)
        row=dict(**key,cortes=int(g.reduzido.sum()),n=len(g),custos=g.custo.sum(),liquido=g.liquido.sum(),anual=sub.dd_pct.max(),
            bruto=g.bruto.sum(),positivos=(sub.liquido>0).sum(),anos=len(sub),pior=g.liquido.min(),so_D=(g.origem!='B').sum(),
            seq=streak(g),sem5=g.liquido.sum()-g.liquido.clip(lower=0).nlargest(5).sum(),
            sem10=g.liquido.sum()-g.liquido.clip(lower=0).nlargest(10).sum(),
            sem_ano=g.liquido.sum()-sub.liquido.max(),ret100=100*g.liquido.sum()/g.risco.sum() if len(g) else np.nan)
        worst=sub.loc[sub.dd_pct.idxmax()]
        row['pior_ano']=worst.ano
        path=worst if len(sub)==1 else chain[(chain.modelo==k)&(chain.cenario==sc)&(chain.fonte==sub.fonte.iloc[0])].iloc[0]
        for field in ['dd_m1_pct','pico','fundo','recuperacao','dias_recuperacao','dias_do_fundo','dias_observados']:
            row[field]=path[field]
        if len(g):
            for block in ([1,5,10] if len(g)>5 else []):
                if block>=len(g):continue
                v=bootstrap(g,block)
                mc.append(dict(**key,**v))
                if block==5 or (len(g)<=5 and block==1):row.update(v)
            g=g.copy()
            g['diario']=np.where(g.ema20<g.ema50,'baixa','alta')
            g['20 sessões']=np.select([g.ret20< -1,g.ret20>1],['baixa','alta'],default='lateral')
            for field in ['regime','vol','origem','diario','20 sessões']:
                for name,z in g.groupby(field):
                    reg.append(dict(**key,tipo=field,grupo=name,n=len(z),lucro=z.liquido.sum(),custos=z.custo.sum(),
                        ganhos=(z.liquido>0).sum(),perdas=(z.liquido<0).sum(),pior=z.liquido.min(),ret100=100*z.liquido.sum()/z.risco.sum()))
        out.append(row)
    df=pd.DataFrame(out).sort_values(['janela','cenario','modelo'])
    sim=pd.DataFrame(mc)
    df.to_csv(OUT/'resumo.csv',index=False)
    sim.to_csv(OUT/'monte_carlo.csv',index=False)
    pd.DataFrame(reg).to_csv(OUT/'regimes.csv',index=False)
    impact=[]
    paired=[]
    for (w,sc),g in t.groupby(['janela','cenario']):
        ref=g[g.modelo=='Base'].set_index('sinal')
        net=g.pivot(index='sinal',columns='modelo',values='liquido').reindex(columns=RULES).fillna(0.)
        n=len(net)
        rng=np.random.default_rng(112001)
        ix=rng.integers(0,n,(10000,(n+4)//5,1))
        ix=((ix+np.arange(5))%n).reshape(10000,-1)[:,:n]
        for k in RULES[1:]:
            alt=g[g.modelo==k].set_index('sinal')
            lost=ref.loc[~ref.index.isin(alt.index)]
            new=alt.loc[~alt.index.isin(ref.index)]
            common=ref.index.intersection(alt.index)
            size=alt.loc[common].liquido.sum()-ref.loc[common].liquido.sum()
            delta=alt.liquido.sum()-ref.liquido.sum()
            assert np.isclose(delta,new.liquido.sum()-lost.liquido.sum()+size)
            impact.append(dict(janela=w,cenario=sc,modelo=k,omitidas=len(lost),novas=len(new),
                perdas_evitadas=-lost.liquido.clip(upper=0).sum(),ganhos_descartados=lost.liquido.clip(lower=0).sum(),
                novas_usd=new.liquido.sum(),comuns_usd=size,delta=delta))
            if n>5:
                diff=(net[k]-net.Base).to_numpy()[ix].sum(axis=1)
                paired.append(dict(janela=w,cenario=sc,modelo=k,delta=delta,supera=100*(diff>1e-6).mean(),
                    p05=np.quantile(diff,.05),mediana=np.median(diff),p95=np.quantile(diff,.95)))
    pd.DataFrame(impact).to_csv(OUT/'efeito.csv',index=False)
    pd.DataFrame(paired).to_csv(OUT/'pareado.csv',index=False)
    print(df[df.cenario=='base'][['janela','modelo','n','custos','liquido','anual','dd_m1_pct','seq','dias_recuperacao','p_perda','dd_p95','sem5','cortes']].round(2).to_string(index=False))
    print(df[df.anos>1].pivot(index=['janela','modelo'],columns='cenario',values='liquido').round(2))
    print(pd.DataFrame(paired).query("cenario=='base'").round(2))
    print('MC',len(sim))
if __name__=='__main__':main()
