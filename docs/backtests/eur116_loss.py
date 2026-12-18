"""Post-trade attribution. These labels do not feed the simulator."""
from pathlib import Path
import pandas as pd
import numpy as np
OUT=Path(__file__).resolve().parents[3]/'quantlab-results'/'eurusd-116'
def main():
    d=pd.read_csv(OUT/'operacoes.csv',low_memory=False)
    d=d[d.cenario=='base']
    prior=pd.read_csv(OUT.parent/'eurusd-115'/'operacoes.csv')
    prior=prior[(prior.cenario=='base')&(prior.modelo=='A')].copy()
    prior['modelo']='15A'
    prior=prior.merge(d[d.modelo=='C'][['fonte','entrada','retorno_faixa_15m','spread_pts']],on=['fonte','entrada'],validate='1:1')
    assert len(prior)==len(d[d.modelo=='C'])
    d=pd.concat([d,prior],ignore_index=True)
    assert np.allclose(d.bruto-d.custo,d.liquido)
    z=d[d.ano.between(2021,2023)].copy()
    z['janela']=np.where(z.fonte=='tick','2021 Tickmill',np.where(z.ano==2021,'2021 T4 Deriv',z.ano.astype(str)+' Deriv'))
    z['hora']=pd.to_datetime(z.entrada,utc=True).dt.tz_convert('Europe/London').dt.hour
    z['amplitude']=np.select([z.amplitude_atr<1,z.amplitude_atr>3],['<1','>3'],'1–3')
    z['mfe']=np.select([z.mfe_R<.25,z.mfe_R<.5,z.mfe_R<.75,z.mfe_R<1],['<0,25','0,25–0,50','0,50–0,75','0,75–1'],'>=1')
    z['faixa']=z.retorno_faixa_15m.map({True:'voltou',False:'não voltou'}).fillna('sem 15 M1')
    z['aberta_15m']=z.faixa.where(z.minutos>15,'já encerrada')
    z['total']='todas'
    z[z.liquido<0].sort_values(['janela','modelo','liquido']).to_csv(OUT/'perdedoras.csv',index=False)
    stats=[]
    for field in ['total','motivo','regime','vol','mfe','hora','amplitude','faixa','aberta_15m']:
        for (w,k,name),g in z.groupby(['janela','modelo',field]):
            p=g.liquido
            stats.append(dict(janela=w,modelo=k,grupo=field,classe=name,n=len(g),ganhos=(p>0).sum(),
                perdas=(p<0).sum(),soma_ganhos=p.clip(lower=0).sum(),soma_perdas=p.clip(upper=0).sum(),
                bruto=g.bruto.sum(),custos=g.custo.sum(),liquido=p.sum(),pior=p.min(),
                perda_sem_05R=((p<0)&(g.mfe_R<.5)).sum(),perda_em_30min=((p<0)&(g.minutos<=30)).sum()))
    a=pd.DataFrame(stats)
    a.to_csv(OUT/'diagnostico_2021_2023.csv',index=False)
    core=a[a.janela!='2021 T4 Deriv']
    print(core[core.grupo=='total'].pivot(index='modelo',columns='janela',values='liquido').round(2))
    focus=core[(core.modelo=='15A')&core.grupo.isin(['faixa','motivo','regime','total'])]
    print(focus[['janela','grupo','classe','n','perdas','bruto','custos','liquido','perda_sem_05R']].round(2).to_string(index=False))
    base=d[(d.modelo!='15A')&((d.ano!=2021)|(d.fonte=='tick'))]
    print('Risco excedido',base[base.retorno<-.005000001][['fonte','entrada','modelo','retorno']])
    print('Spread 15A',prior.groupby(['fonte','spread_pts']).size().to_dict())
if __name__=='__main__':main()
