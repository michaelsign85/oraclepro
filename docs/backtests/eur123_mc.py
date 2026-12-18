"""Check fills, exits, risk limits, prior control, sizing and drawdown before MC."""
from eur110_mc import bootstrap,pd,np
from eur111_data import OUT as REF
import itertools
OUT=REF.parent/'eurusd-123'
OLD=REF.parent/'eurusd-122'
KEY=['fonte','modelo','cenario','ano']
ID=['fonte','cenario','entrada']
def index(g):
    return g.set_index(ID,verify_integrity=True).sort_index()

def check(t,a):
    assert len(a)==7*6*8 and not a.duplicated(KEY).any()
    assert (t.lado=='BUY').all()
    assert np.array_equal(t.gatilho,t.modelo.map(dict(zip('0ABCDEF',[1.,.35,.5,.75,.5,1.,1.]))))
    assert np.array_equal(t.risco_pct,np.where((t.modelo=='F')&(t.regime=='baixa'),.25,.5))
    assert (t.risco<=t.antes*t.risco_pct/100+1e-6).all()
    assert np.allclose(t.bruto-t.custo,t.liquido) and np.allclose(t.execucao+t.swap,t.custo)
    assert (t.risco<=t.antes*.005+1e-6).all() and (t.minutos>0).all()
    assert (t.amplitude_atr.between(1,3)).all() and np.allclose(a.dd_pct,a.dd_m1_pct,atol=1e-6)
    assert not t.duplicated(KEY+['rompimento']).any()
    old=pd.read_csv(OLD/'operacoes.csv')
    ctrl=index(old[old.modelo=='C'])
    ref=index(t[t.modelo=='0'])
    cols=[c for c in ctrl if c in ref and c!='modelo']
    pd.testing.assert_frame_equal(ctrl[cols],ref[cols],check_dtype=False,atol=1e-7,rtol=0)
    print('C Gen 1.22 reproduzida',len(ctrl),len(cols),'campos',flush=True)
    for k in 'ABCDEF':
        v=index(t[t.modelo==k])
        u=ref[ref.regime=='alta'] if k=='E' else ref
        assert v.index.equals(u.index)
        assert (v.preco==u.preco).all() and (v.saida<=u.saida).all()
        if k in 'EF':
            assert (v.saida==u.saida).all() and (v.motivo==u.motivo).all()
            np.testing.assert_allclose(v.liquido/v.lote,u.liquido/u.lote,atol=1e-7)
        else:
            changed=(v.saida!=u.saida)|(v.motivo!=u.motivo)
            assert v[changed].motivo.isin(['BE','TRAIL']).all()
            assert (v.loc[changed,'mfe_R']>=v.loc[changed,'gatilho']-1e-7).all()
            if k in 'ABC':
                assert (v[changed].motivo=='BE').all()
                assert (v.loc[changed,'liquido']<=.00001).all()
            assert (v.loc[v.motivo=='BE','liquido']<=.00001).all()
    for key,g in t.groupby(KEY):
        assert (g.entrada.values[1:]>=g.saida.values[:-1]).all()
        assert np.allclose(10000+g.liquido.cumsum(),g.saldo,atol=1e-5,rtol=0)
        before=g.antes.to_numpy()
        hi=np.maximum.accumulate(before*g.max_rel.to_numpy())
        dd=np.maximum(g.dd_interno,1-before*g.min_rel.to_numpy()/np.r_[10000,hi[:-1]])
        assert abs(dd.max()*100-a.set_index(KEY).loc[key,'dd_pct'])<1e-5
    print('Total',len(t),'Empates',t.ambiguo.sum(),'Lacunas',(t.motivo=='lacuna').sum(),'Excessos',(t.retorno<-t.risco_pct/100-1e-9).sum(),flush=True)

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
    old=pd.read_csv(OLD/'resumo.csv')
    prev=old[old.modelo=='C'].sort_values(['janela','cenario'])
    base=df[df.modelo=='0'].sort_values(['janela','cenario'])
    metrics=['n','custos','liquido','dd_m1_pct','p_perda','dd_p95']
    np.testing.assert_allclose(prev[metrics],base[metrics],atol=1e-6,rtol=0,equal_nan=True)
    comp=df.merge(prev[['janela','cenario',*metrics]],on=['janela','cenario'],suffixes=('','_122'),validate='many_to_one')
    for field in metrics:comp['delta_'+field]=comp[field]-comp[field+'_122']
    comp.to_csv(OUT/'comparacao_122.csv',index=False)
    print(df[(df.cenario=='base')&(df.anos>1)][['janela','modelo','n','custos','liquido','dd_m1_pct','seq','p_perda','dd_p95','sem5']].round(2).to_string(index=False))
    print('MC',len(sim),flush=True)
if __name__=='__main__':main()
