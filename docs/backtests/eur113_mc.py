"""Reconcile annual accounts, test BUY fills and run circular block bootstrap."""
from eur110_mc import bootstrap,pd,np
from eur111_data import OUT as REF
import itertools
OUT=REF.parent/'eurusd-113'
KEY=['fonte','modelo','cenario','ano']
def check(t,a):
    assert (t.lado=='BUY').all() and set(t.modelo)=={'B1','B2','B3','B4','B5','B6'}
    assert not a.duplicated(KEY).any() and len(a)==6*6*8
    assert np.allclose(t.bruto-t.custo,t.liquido) and np.allclose(t.execucao+t.swap,t.custo)
    assert np.allclose(a.dd_pct,a.dd_m1_pct,atol=1e-6)
    assert (t.risco_pct==.5).all() and (t.risco<=t.antes*.005+1e-6).all()
    assert (t[t.modelo=='B6'].ev>.1-1e-10).all() and t[t.modelo!='B6'].ev.isna().all()
    assert (t[t.protegida==1].mfe_R>=.5-1e-8).all()
    assert (t[t.motivo=='BE'].protegida==1).all() and (t.swap<=t.reserva_swap+1e-6).all()
    tp=t[t.motivo=='TP']
    assert np.allclose(tp.liquido,tp.lote*tp.tp_pts-tp.swap)
    assert (t[t.motivo=='SL'].liquido<0).all()
    delays=(pd.to_datetime(t.entrada)-pd.to_datetime(t.sinal)).dt.total_seconds()
    assert (delays==t.cenario.map({'base':0,'alto':0,'extremo':0,'1min':60,'5min':300,'extremo5':300})).all()
    scores=[]
    for feed in ('deriv','tick'):
        fits=pd.read_csv(OUT/(feed+'_treinos.csv'))
        assert (fits.ultimo<fits.teste).all() and fits.treino.min()>=300
        s=pd.read_csv(OUT/(feed+'_sinais.csv'),index_col='sinal')
        assert s.index.is_unique
        for k,z in t[t.fonte==feed].groupby('modelo'):
            assert s.loc[z.sinal,k].all()
        forecasts=pd.read_csv(OUT/(feed+'_previsoes.csv'))
        for y,z in forecasts.groupby(forecasts.sinal.str[:4]):
            yes=z[z.ev>.1]
            scores.append(dict(fonte=feed,ano=y,total=len(z),aceitos=len(yes),realizado_geral=z.r.mean(),
                previsto_selecao=yes.ev.mean(),realizado_selecao=yes.r.mean(),com_rotulo=yes.r.count()))
    pd.DataFrame(scores).to_csv(OUT/'avaliacao_xgb.csv',index=False)
    for key,g in t.groupby(KEY):
        assert (g.entrada.values[1:]>=g.saida.values[:-1]).all()
        assert np.allclose(10000+g.liquido.cumsum(),g.saldo,atol=1e-5,rtol=0)
        before=g.antes.to_numpy()
        hi=np.maximum.accumulate(before*g.max_rel.to_numpy())
        dd=np.maximum(g.dd_interno,1-before*g.min_rel.to_numpy()/np.r_[10000,hi[:-1]])
        assert abs(dd.max()*100-a.set_index(KEY).loc[key,'dd_pct'])<1e-5
    print('Total',len(t),'Empates',t.ambiguo.sum(),'Lacunas',(t.motivo=='lacuna').sum(),'Excessos',(t.retorno<-.005000001).sum(),flush=True)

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
        row=dict(**key,regra=sub.regra.iloc[0],n=len(g),custos=g.custo.sum(),liquido=g.liquido.sum(),anual=sub.dd_pct.max(),
            bruto=g.bruto.sum(),positivos=(sub.liquido>0).sum(),anos=len(sub),pior=g.liquido.min(),swap=g.swap.sum(),ganhos=(g.liquido>0).sum(),perdas=(g.liquido<0).sum(),be=(g.motivo=='BE').sum(),
            seq=streak(g),sem5=g.liquido.sum()-g.liquido.clip(lower=0).nlargest(5).sum(),
            sem10=g.liquido.sum()-g.liquido.clip(lower=0).nlargest(10).sum(),
            sem_ano=g.liquido.sum()-sub.liquido.max(),ret100=100*g.liquido.sum()/g.risco.sum() if len(g) else np.nan)
        worst=sub.loc[sub.dd_pct.idxmax()]
        row['pior_ano']=worst.ano
        path=worst if len(sub)==1 else chain[(chain.modelo==k)&(chain.cenario==sc)&(chain.fonte==sub.fonte.iloc[0])].iloc[0]
        for field in ['dd_m1_pct','pico','fundo','recuperacao','dias_recuperacao','dias_do_fundo','dias_observados']:
            row[field]=path[field]
        if len(g):
            for block in ([5,10] if sc=='base' else [5]):
                if block>=len(g):continue
                v=bootstrap(g,block)
                mc.append(dict(**key,**v))
                if block==5 or (len(g)<=5 and block==1):row.update(v)
            for field in ['regime','vol','motivo']:
                for name,z in g.groupby(field):
                    reg.append(dict(**key,tipo=field,grupo=name,n=len(z),lucro=z.liquido.sum(),custos=z.custo.sum(),
                        ganhos=(z.liquido>0).sum(),perdas=(z.liquido<0).sum(),pior=z.liquido.min(),ret100=100*z.liquido.sum()/z.risco.sum()))
        out.append(row)
    df=pd.DataFrame(out).sort_values(['janela','cenario','modelo'])
    sim=pd.DataFrame(mc)
    df.to_csv(OUT/'resumo.csv',index=False)
    sim.to_csv(OUT/'monte_carlo.csv',index=False)
    pd.DataFrame(reg).to_csv(OUT/'regimes.csv',index=False)
    print(df[df.cenario=='base'][['janela','modelo','n','custos','liquido','anual','dd_m1_pct','seq','dias_recuperacao','p_perda','dd_p95','sem5','swap']].round(2).to_string(index=False))
    print(df[df.anos>1].pivot(index=['janela','modelo'],columns='cenario',values='liquido').round(2))
    print(a[a.cenario=='base'].pivot(index='modelo',columns=['fonte','ano'],values='liquido').round(2))
    print('MC',len(sim))
if __name__=='__main__':main()
