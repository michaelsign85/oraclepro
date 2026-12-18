"""Reconcile annual accounts, test BUY fills and run circular block bootstrap."""
from eur110_mc import bootstrap,pd,np
from eur111_data import OUT as REF
import itertools
OUT=REF.parent/'eurusd-121'
KEY=['fonte','modelo','cenario','ano']
def check(t,a):
    assert (t.lado=='BUY').all() and set(t.modelo)=={b+'-'+str(i) for b in ['B','BD6'] for i in '0ABCDEF'}
    assert not a.duplicated(KEY).any() and len(a)==14*6*8
    assert np.allclose(t.bruto-t.custo,t.liquido) and np.allclose(t.execucao+t.swap,t.custo)
    assert np.allclose(a.dd_pct,a.dd_m1_pct,atol=1e-6)
    reduced=t.modelo.str.endswith('-F')&~t.ev_positivo
    assert np.array_equal(t.risco_pct,np.where(reduced,.25,.5)) and reduced.any()
    assert (t.risco<=t.antes*t.risco_pct/100+1e-6).all()
    assert (t.gatilho==np.where(t.modelo.str.startswith('BD6-'),1.25,1.)).all()
    assert t[t.modelo.str[0]=='B'].amplitude_atr.between(1,3).all()
    assert (t.minutos>0).all()
    assert not t.duplicated(KEY+['rompimento']).any()
    active=t[(t.protegida==1)]
    assert (active.mfe_R>=active.gatilho-1e-8).all()
    assert (t[t.motivo=='BE'].protegida==1).all() and (t.swap<=t.reserva_swap+1e-6).all()
    tp=t[(t.motivo=='TP')]
    assert np.allclose(tp.liquido,tp.lote*tp.tp_pts-tp.swap)
    assert (t[t.motivo=='SL'].liquido<0).all()
    delays=(pd.to_datetime(t.entrada)-pd.to_datetime(t.sinal)).dt.total_seconds()
    assert (delays==t.cenario.map({'base':0,'alto':0,'extremo':0,'1min':60,'5min':300,'extremo5':300})).all()
    for feed in ('deriv','tick'):
        s=pd.read_csv(OUT/(feed+'_sinais.csv'))
        assert s.sinal.is_unique
        assert t[t.fonte==feed].sinal.isin(s.sinal).all()
    old=pd.read_csv(OUT.parent/'eurusd-120'/'operacoes.csv',low_memory=False)
    def indexed(data):
        return data.set_index(['fonte','cenario','entrada']).sort_index()
    log=pd.read_csv(OUT/"previsoes.csv")
    prior=pd.read_csv(OUT.parent/'eurusd-120'/'previsoes.csv')
    pd.testing.assert_frame_equal(prior,log,rtol=0,atol=1e-8)
    for parent in ['B','BD6']:
        expected=indexed(old[old.modelo==parent+'-0'])
        ref=indexed(t[t.modelo==parent+'-0']).copy()

        cols=[c for c in expected if c in ref and c not in ['modelo','saida_padrao','motivo_padrao','liquido_mesmo_lote','delta_saida']]
        pd.testing.assert_frame_equal(ref[cols],expected[cols],check_dtype=False,rtol=0,atol=1e-7)
        print('Referência 1.20',parent,len(ref),'operações reproduzidas',len(cols),'campos',flush=True)
        h=indexed(log[log.origem==parent])
        assert ref.index.equals(h.index)
        assert np.array_equal(h.previsto_R>0,h.f6)
        for k,mask in dict(A=h.f1*h.f5,B=h.f5*h.f6,C=h.f1*h.f6,D=h.f3*h.f6,
                           E=h.f1+h.f6,F=h.f0).items():
            v=indexed(t[t.modelo==parent+'-'+k])
            approved=h[mask>0]
            assert np.array_equal(v.ev_positivo,approved.f6)
            assert v.index.equals(ref.index.intersection(approved.index).sort_values())
            assert (v.saida==ref.loc[v.index].saida).all()
            assert (v.motivo==ref.loc[v.index].motivo).all()
            np.testing.assert_allclose(v.liquido/v.lote,ref.loc[v.index].liquido/ref.loc[v.index].lote,atol=1e-7)
    assert indexed(t[t.modelo=='B-0']).index.equals(indexed(t[t.modelo=='BD6-0']).index)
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
    parts=[]
    for base in ['B','BD6']:
        z=df[df.modelo.str.startswith(base+'-')].copy()
        z['origem']=base
        prior=df[df.modelo==base+'-0'].drop(columns='modelo')
        parts.append(z.merge(prior,on=['janela','cenario'],suffixes=('','_120'),validate='many_to_one'))
    comp=pd.concat(parts)
    assert len(comp)==14*6*3
    cols=['janela','cenario','modelo','origem']
    for field in ['n','custos','liquido','dd_m1_pct','p_perda','dd_p95']:
        comp['delta_'+field]=comp[field]-comp[field+'_120']
        cols.extend([field,field+'_120','delta_'+field])
    comp[cols].to_csv(OUT/'comparacao_120.csv',index=False)
    old=pd.read_csv(OUT.parent/'eurusd-120'/'resumo.csv')
    for p in ('B','BD6'):
        base=df[df.modelo==p+'-0'].sort_values(['janela','cenario'])
        original=old[old.modelo==p+'-0'].sort_values(['janela','cenario'])
        for col in ['n','custos','liquido','dd_m1_pct','p_perda','dd_p95']:
            np.testing.assert_allclose(base[col],original[col],atol=1e-6,rtol=0,equal_nan=True)
    candidates=old[old.modelo.isin(['B-5','B-6','BD6-1','BD6-6'])].copy()
    pd.concat([df.assign(gen='1.21'),candidates.assign(gen='1.20')]).to_csv(OUT/'historico.csv',index=False)
    print(df[(df.cenario=='base')&(df.anos>1)][['janela','modelo','n','custos','liquido','dd_m1_pct','seq','p_perda','dd_p95','sem5']].round(2).to_string(index=False))
    print('MC',len(sim),flush=True)
if __name__=='__main__':main()
