"""Supplement the H4 diagnostics with a broader market regime fixed at entry."""
from eur111_data import OUT,pd,np
from eur111 import tickdata,CACHE
def main():
    deriv=pd.read_pickle(CACHE/'data.pkl')[0]
    t=pd.read_csv(OUT/'operacoes.csv')
    for feed in ['deriv','tick']:
        m=deriv if feed=='deriv' else tickdata(deriv)
        daily=m.groupby(m.index//86400).c.agg(['last','size'])
        full=daily[daily['size']>=1000]['last']
        ret=full.pct_change(20)*100
        idx=t.fonte==feed
        signal=(pd.to_datetime(t.loc[idx,'sinal'])-pd.Timestamp('1970-01-01')).dt.days
        past=ret.reindex(signal-1,method='ffill')
        assert past.notna().all()
        t.loc[idx,'ret20']=past.values
    t['janela']=np.where(t.fonte=='tick','Tickmill 2020–21',np.where(t.ano==2021,'Deriv T4 2021','Deriv 2022–26'))
    t['grupo']=np.select([t.ret20< -1,t.ret20>1],['baixa','alta'],default='lateral')
    reg=[]
    for (w,sc,k,name),z in t.groupby(['janela','cenario','modelo','grupo']):
        reg.append(dict(janela=w,cenario=sc,modelo=k,tipo='20 sessões',grupo=name,n=len(z),lucro=z.liquido.sum(),custos=z.custo.sum(),
            ganhos=(z.liquido>0).sum(),perdas=(z.liquido<0).sum(),pior=z.liquido.min(),ret100=100*z.liquido.sum()/z.risco.sum()))
    pd.DataFrame(reg).to_csv(OUT/'regimes_20.csv',index=False)
    t.to_csv(OUT/'entradas_20.csv',index=False)
    c=t.query("modelo=='C' and cenario=='base'")
    print(c.groupby(['janela','grupo']).liquido.agg(['size','sum']).round(2))
    print(c[c.origem!='B'].groupby(['janela','grupo']).liquido.agg(['size','sum']).round(2))
    df=pd.read_csv(OUT/'resumo.csv')
    print(df.query("modelo in ['A','B','C'] and cenario in ['extremo5','alto','extremo','5min'] and janela!='Deriv T4 2021'")[['janela','cenario','modelo','custos','liquido','anual','p_perda','dd_p95']].round(2).to_string(index=False))
    print(df.query("modelo=='C' and cenario=='base'")[['janela','pico','fundo','recuperacao','dias_do_fundo','dias_observados']].to_string(index=False))
if __name__=='__main__':main()
