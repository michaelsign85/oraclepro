"""Reconcile annual accounts, test BUY fills and run circular block bootstrap."""
from eur110_mc import bootstrap,pd,np
from eur111_data import OUT as REF
import itertools
OUT=REF.parent/'eurusd-116'
KEY=['fonte','modelo','cenario','ano']
def check(t,a):
    assert (t.lado=='BUY').all() and set(t.modelo)=={'B4',*'ABCDEF'}
    assert not a.duplicated(KEY).any() and len(a)==7*6*8
    assert np.allclose(t.bruto-t.custo,t.liquido) and np.allclose(t.execucao+t.swap,t.custo)
    assert np.allclose(a.dd_pct,a.dd_m1_pct,atol=1e-6)
    assert (t.risco_pct==.5).all() and (t.risco<=t.antes*.005+1e-6).all()
    triggers={'B4':.5,'A':1.,'B':1.,'C':.75,'D':1.25,'E':1.,'F':1.}
    assert (t.gatilho==t.modelo.map(triggers)).all()
    assert t[t.motivo=='TRAIL'].modelo.isin(list('ABCDEF')).all()
    assert (t[t.modelo.isin(['A','B'])].amplitude_atr.between(1,3)).all()
    assert not t.duplicated(KEY+['rompimento']).any()
    assert (t[t.protegida==1].mfe_R>=t[t.protegida==1].gatilho-1e-8).all()
    assert (t[t.motivo=='BE'].protegida==1).all() and (t.swap<=t.reserva_swap+1e-6).all()
    tp=t[t.motivo=='TP']
    assert np.allclose(tp.liquido,tp.lote*tp.tp_pts-tp.swap)
    assert (t[t.motivo=='SL'].liquido<0).all()
    delays=(pd.to_datetime(t.entrada)-pd.to_datetime(t.sinal)).dt.total_seconds()
    assert (delays==t.cenario.map({'base':0,'alto':0,'extremo':0,'1min':60,'5min':300,'extremo5':300})).all()
    for feed in ('deriv','tick'):
        s=pd.read_csv(OUT/(feed+'_sinais.csv'))
        assert not s.duplicated(['modelo','sinal']).any()
        for k,z in t[t.fonte==feed].groupby('modelo'):
            sig=s[s.modelo==k].set_index('sinal')
            assert sig.loc[z.sinal,'rompimento'].tolist()==z.rompimento.tolist()
            if k in ('A','C','D','E','F'):assert (sig.espera==1).all()
            if k=='B':assert (sig.espera==1).all()
        previous=pd.read_csv(OUT.parent/'eurusd-115'/(feed+'_sinais.csv'))
        def stamps(df,rule):
            return set(df.loc[df.modelo==rule,'rompimento'])
        for k in ['C','D','E','F']:assert stamps(s,k)==stamps(previous,'A')
        assert stamps(s,'A')==stamps(previous,'C')
        normal=previous[(previous.modelo=='F')&previous.amplitude_atr.between(1,3)]
        assert stamps(s,'B')==stamps(normal,'F')
    old=pd.read_csv(OUT.parent/'eurusd-113'/'operacoes.csv')
    cols=[c for c in old if c in t]
    def ref(g):
        return g[g.modelo=='B4'][cols].sort_values(['fonte','cenario','entrada']).reset_index(drop=True)
    pd.testing.assert_frame_equal(ref(t),ref(old),check_dtype=False,rtol=0,atol=1e-7)
    print('Gen 1.13 B4 reproduzida',len(ref(t)),'operações',len(cols),'campos',flush=True)
    prior=pd.read_csv(OUT.parent/'eurusd-115'/'operacoes.csv')
    keys=['fonte','cenario','entrada']
    def keyed(data,rule):
        return data[data.modelo==rule].set_index(keys).sort_index()
    parent=keyed(prior,'A')
    for k in ['C','D','E']:assert keyed(t,k).index.equals(parent.index)
    comparison=keyed(t,'C')[['spread_pts']].join(parent,how='left')
    allowed=comparison[comparison.spread_pts<=10]
    f=keyed(t,'F')
    assert f.index.equals(allowed.index)
    for new,ref in [('F','A'),('A','A'),('B','F')]:
        test=keyed(t,new)
        base=keyed(prior,ref).loc[test.index]
        for col in ['preco','motivo','saida','sl_pts','tp_pts']:
            pd.testing.assert_series_equal(test[col],base[col])
        np.testing.assert_allclose(test.liquido/test.lote,base.liquido/base.lote,atol=1e-8)
    comparison[comparison.spread_pts>10].reset_index().to_csv(OUT/'bloqueadas_F.csv',index=False)
    print('F bloqueadas',len(comparison)-len(allowed),'de',len(comparison),flush=True)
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
    t,a,chain=[pd.read_csv(OUT/(name+'.csv'),low_memory=False) for name in ['operacoes','anual','recuperacao']]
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
    parents={'B4':'B4','A':'A','B':'F','C':'A','D':'A','E':'A','F':'A'}
    prior=pd.read_csv(OUT.parent/'eurusd-115'/'resumo.csv')
    comp=df.assign(origem=df.modelo.map(parents)).merge(prior.rename(columns={'modelo':'origem'}),
         on=['janela','cenario','origem'],suffixes=('','_115'),validate='many_to_one')
    assert len(comp)==len(df)
    cols=['janela','cenario','modelo','origem']
    for field in ['n','custos','liquido','dd_m1_pct','p_perda','dd_p95']:
        comp['delta_'+field]=comp[field]-comp[field+'_115']
        cols.extend([field,field+'_115','delta_'+field])
    comp[cols].to_csv(OUT/'comparacao_115.csv',index=False)
    print(df[df.cenario=='base'][['janela','modelo','n','custos','liquido','anual','dd_m1_pct','seq','dias_recuperacao','p_perda','dd_p95','sem5','swap']].round(2).to_string(index=False))
    print(df[df.anos>1].pivot(index=['janela','modelo'],columns='cenario',values='liquido').round(2))
    print(a[a.cenario=='base'].pivot(index='modelo',columns=['fonte','ano'],values='liquido').round(2))
    print('MC',len(sim))
if __name__=='__main__':main()
