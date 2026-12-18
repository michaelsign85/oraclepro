"""EURUSD Gen 1.11. Check controls, risk, recovery, regimes and moving block bootstrap."""
from eur110_mc import bootstrap,pd,np
from eur111_data import OUT
import itertools
REF=OUT.parent/'eurusd-110'
KEY=['fonte','modelo','cenario','ano']
RULES={'B':.65,'A':.75,'R80':.8,'R85':.85,'R90':.90,'R95':.95,'C':1.}
def check(t,a):
    old=pd.read_csv(REF/'operacoes.csv')
    old=old[old.modelo.isin(['A','B','C'])]
    ctrl=t[(t.fonte=='deriv')&(t.ano>=2022)&t.modelo.isin(['A','B','C'])&t.cenario.isin(['base','alto'])]
    def sort(z):return z[old.columns].sort_values(['cenario','modelo','entrada']).reset_index(drop=True)
    pd.testing.assert_frame_equal(sort(ctrl),sort(old),check_dtype=False,atol=1e-6,rtol=0)
    assert np.allclose(t.bruto-t.custo,t.liquido) and np.allclose(t.execucao+t.swap,t.custo)
    assert np.allclose(a.dd_pct,a.dd_m1_pct,atol=1e-6)
    assert np.allclose(t.risco_pct,np.where(t.origem=='B',.5,t.modelo.map(RULES)))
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
        row=dict(**key,taxa=RULES[k],n=len(g),custos=g.custo.sum(),liquido=g.liquido.sum(),anual=sub.dd_pct.max(),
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
            for block in [1,5,10]:
                if block>=len(g):continue
                v=bootstrap(g,block)
                mc.append(dict(**key,**v))
                if block==5 or (len(g)<=5 and block==1):row.update(v)
            for field in ['regime','vol','origem']:
                for name,z in g.groupby(field):
                    reg.append(dict(**key,tipo=field,grupo=name,n=len(z),lucro=z.liquido.sum(),custos=z.custo.sum(),
                        ganhos=(z.liquido>0).sum(),perdas=(z.liquido<0).sum(),pior=z.liquido.min(),ret100=100*z.liquido.sum()/z.risco.sum()))
        out.append(row)
    df=pd.DataFrame(out).sort_values(['janela','cenario','taxa'])
    sim=pd.DataFrame(mc)
    old=pd.read_csv(REF/'monte_carlo.csv')
    old=old[(old.ano==0)&old.modelo.isin(['A','B','C'])].drop(columns='ano')
    cur=sim[(sim.janela=='Deriv 2022–26')&sim.cenario.isin(['base','alto'])&sim.modelo.isin(['A','B','C'])]
    def clean(z):return z[old.columns].sort_values(['cenario','modelo','bloco']).reset_index(drop=True)
    pd.testing.assert_frame_equal(clean(old),clean(cur),check_dtype=False,rtol=0,atol=1e-6)
    df.to_csv(OUT/'resumo.csv',index=False)
    sim.to_csv(OUT/'monte_carlo.csv',index=False)
    pd.DataFrame(reg).to_csv(OUT/'regimes.csv',index=False)
    focus=t[(t.origem!='B')&(t.fonte=='deriv')&(t.ano>=2022)&(t.cenario=='base')]
    f=focus[focus.modelo=='C'].copy()
    assert len(f)==20
    for k in RULES:
        z=focus[focus.modelo==k].set_index('sinal')
        assert set(z.index)==set(f.sinal)
        f['lucro_'+k]=f.sinal.map(z.liquido)
    f['delta_CA']=f.lucro_C-f.lucro_A
    f['resultado']=np.select([f.liquido>0,f.liquido<0],['ganho','perda'],default='zero')
    f.to_csv(OUT/'vinte_entradas.csv',index=False)
    print(df[df.cenario=='base'][['janela','modelo','n','custos','liquido','anual','dd_m1_pct','seq','dias_recuperacao','bloco','p_perda','dd_p95']].round(2).to_string(index=False))
    print(df[df.modelo=='C'][['janela','cenario','n','liquido','anual','p_perda','dd_p95']].round(2).to_string(index=False))
    print(f.groupby(['resultado','regime']).liquido.agg(['size','sum']))
    print(f.groupby('motivo').liquido.agg(['size','sum']))
    print('Dados prontos',len(mc))
if __name__=='__main__':main()
