"""Check fills, labels, rolling windows, prior control, sizing and drawdown before MC."""
from eur110_mc import bootstrap,pd,np
from eur111_data import OUT as REF
import itertools
OUT=REF.parent/'eurusd-122'
OLD=REF.parent/'eurusd-121'
KEY=['fonte','modelo','cenario','ano']
ID=['fonte','cenario','entrada']
def index(g):
    return g.set_index(ID,verify_integrity=True).sort_index()

def check(t,a):
    assert len(a)==7*6*8 and not a.duplicated(KEY).any()
    assert (t.lado=='BUY').all() and (t.gatilho==1).all() and (t.risco_pct==.50).all()
    assert np.allclose(t.bruto-t.custo,t.liquido) and np.allclose(t.execucao+t.swap,t.custo)
    assert (t.risco<=t.antes*.005+1e-6).all() and (t.minutos>0).all()
    assert (t.amplitude_atr.between(1,3)).all() and np.allclose(a.dd_pct,a.dd_m1_pct,atol=1e-6)
    assert not t.duplicated(KEY+['rompimento']).any()
    tr=pd.read_csv(OUT/'treinos.csv')
    assert len(tr)==87 and (tr.ultimo<tr.inicio).all() and (tr.amostras>=20).all()
    for v in tr.itertuples():
        data=pd.read_csv(OUT/(v.fonte+'_B_amostras.csv'))
        start=pd.Timestamp(v.inicio,tz='UTC')
        ok=(data.end<start.timestamp()) & (data.start+28800<start.timestamp())
        if v.origem!='B':
            ok &= data.start>=(start-pd.DateOffset(months=int(v.origem[:-1]))).timestamp()
        assert ok.sum()==v.amostras
    log=index(pd.read_csv(OUT/'previsoes.csv'))
    prev=index(pd.read_csv(OLD/'previsoes.csv').query("origem=='B'"))
    cols=['sinal','previsto_R','realizado_R']
    pd.testing.assert_frame_equal(prev[cols],log[cols],atol=1e-8,rtol=0)
    old=pd.read_csv(OLD/'operacoes.csv')
    universe=index(old[old.modelo=='B-0'])
    ctrl=index(old[old.modelo=='B-C'])
    ref=index(t[t.modelo=='0'])
    cols=[c for c in ctrl if c in ref and c!='modelo']
    pd.testing.assert_frame_equal(ctrl[cols],ref[cols],check_dtype=False,atol=1e-7,rtol=0)
    print('B-C Gen 1.21 reproduzida',len(ctrl),len(cols),'campos',flush=True)
    d=~log.d1_baixa
    x=log.previsto_R
    masks=[d&(x>0),d&(x>=.05),d&(x>=.10),(d|(log.dist_d1>-.0025))&(x>0),
           d&(x>0)&(log.h4=='alta'),d&(log.ev12>0),d&(log.ev24>0)]
    for j,k in enumerate('0ABCDEF'):
        v=index(t[t.modelo==k])
        assert np.array_equal(log['f'+str(j)],masks[j])
        assert v.index.equals(log[masks[j]].index)
        u=universe.loc[v.index]
        assert (v.saida==u.saida).all() and (v.motivo==u.motivo).all()
        np.testing.assert_allclose(v.liquido/v.lote,u.liquido/u.lote,atol=1e-7)
        np.testing.assert_allclose(v.custo/v.lote,u.custo/u.lote,atol=1e-7)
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
    old=pd.read_csv(OLD/'resumo.csv')
    prev=old[old.modelo=='B-C'].sort_values(['janela','cenario'])
    base=df[df.modelo=='0'].sort_values(['janela','cenario'])
    metrics=['n','custos','liquido','dd_m1_pct','p_perda','dd_p95']
    np.testing.assert_allclose(prev[metrics],base[metrics],atol=1e-6,rtol=0,equal_nan=True)
    comp=df.merge(prev[['janela','cenario',*metrics]],on=['janela','cenario'],suffixes=('','_121'),validate='many_to_one')
    for field in metrics:comp['delta_'+field]=comp[field]-comp[field+'_121']
    comp.to_csv(OUT/'comparacao_121.csv',index=False)
    print(df[(df.cenario=='base')&(df.anos>1)][['janela','modelo','n','custos','liquido','dd_m1_pct','seq','p_perda','dd_p95','sem5']].round(2).to_string(index=False))
    print('MC',len(sim),flush=True)
if __name__=='__main__':main()
