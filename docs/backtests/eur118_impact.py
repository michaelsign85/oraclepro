"""Counterfactual early exits at the same lot, plus independently sized accounts."""
from pathlib import Path
import pandas as pd
import numpy as np
OUT=Path(__file__).resolve().parents[3]/'quantlab-results'/'eurusd-118'
def main():
    t=pd.read_csv(OUT/'operacoes.csv')
    g=t[t.cenario=='base']
    groups={'Deriv 2022–26':g.ano>=2022,'Tickmill 2020–21':g.fonte=='tick',
            'Deriv T4 2021':(g.ano==2021)&(g.fonte=='deriv'),
            'Recorte 2021–23':((g.ano==2021)&(g.fonte=='tick'))|g.ano.between(2022,2023),
            'Deriv 2024–26':g.ano>=2024}
    out=[]
    for w,mask in groups.items():
        for k,d in g[mask].groupby('modelo'):
            ix=d.motivo.str.startswith('SAIDA_')
            p=d.liquido_mesmo_lote
            change=d.delta_saida
            gain=change.clip(lower=0)
            loss=-change.clip(upper=0)
            assert np.allclose(change[~ix],0)
            out.append(dict(janela=w,modelo=k,n=len(d),saidas=ix.sum(),liquido=d.liquido.sum(),
                melhoraram=(change>0).sum(),pioraram=(change<0).sum(),ganho= gain.sum(),
                sacrificado=loss.sum(),delta=change.sum(),perda_reduzida=gain[p<0].sum(),
                lucro_cortado=loss[p>0].sum(),ganho_virou_perda=((p>0)&(d.liquido<0)).sum(),
                perda_virou_ganho=((p<0)&(d.liquido>0)).sum(),pior=d.retorno.min()*100))
    z=pd.DataFrame(out)
    z.to_csv(OUT/'impacto_saidas.csv',index=False)
    train=pd.read_csv(OUT/'treinos.csv')
    assert (train.ultimo.dropna()<train.loc[train.ultimo.notna(),'inicio']).all()
    pred=pd.read_csv(OUT/'previsoes.csv')
    assert not pred.duplicated(['fonte','cenario','origem','entrada']).any()
    assert (pred.inicio<=pred.entrada).all() and (pred.decisao>pred.entrada).all()
    assert (pd.to_datetime(pred.decisao).dt.minute%5==0).all()
    x=t[t.modelo.str.endswith('-6')].copy()
    x['origem']=x.modelo.str.split('-').str[0]
    ev=pred.merge(x,on=['fonte','cenario','origem','entrada'],validate='1:1')
    assert len(ev)==len(pred)
    assert (ev.recuperou==(ev.liquido_mesmo_lote>0)).all()
    ev['executado']=ev.motivo=='SAIDA_6'
    assert ev.executado.sum()==(x.motivo=='SAIDA_6').sum()
    assert (ev[ev.executado].encerrar).all()
    assert (ev.decisao<=ev.saida).all()
    ev['janela']=np.where(ev.fonte=='tick','Tickmill 2020–21',np.where(ev.ano==2021,'Deriv T4 2021','Deriv 2022–26'))
    rows=[]
    for keys,sub in ev.groupby(['janela','cenario','origem']):
        q=sub.dropna(subset=['previsao'])
        rows.append(dict(janela=keys[0],cenario=keys[1],origem=keys[2],elegiveis=len(sub),n=len(q),
                    p_media=q.previsao.mean(),recuperacao=q.recuperou.mean(),
                    brier=((q.previsao-q.recuperou)**2).mean(),referencia=((q.taxa_treino-q.recuperou)**2).mean(),
                    alertas=q.encerrar.sum(),executadas=q.executado.sum(),recuperariam=q.loc[q.executado,'recuperou'].sum()))
    b=pd.DataFrame(rows)
    b.to_csv(OUT/'avaliacao_xgb.csv',index=False)
    print(b[b.cenario=='base'].round(4).to_string(index=False))
    print(train.groupby(['fonte','origem']).treinado.agg(['sum','size']))
    print(z[(z.modelo.str.endswith('-6'))&(z.janela.isin(['Deriv 2022–26','Tickmill 2020–21']))].round(2).to_string(index=False))
    print(z[z.janela=='Recorte 2021–23'][['modelo','n','saidas','liquido','ganho','sacrificado','delta','ganho_virou_perda']].round(2).to_string(index=False))
    print(g.pivot_table(index='modelo',columns=['fonte','ano'],values='liquido',aggfunc='sum').round(2).to_string())
    print(t[t.ano.ge(2022)|(t.fonte=='tick')].pivot_table(index='modelo',columns=['fonte','cenario'],values='liquido',aggfunc='sum').round(2).to_string())
    print('Excessos',g[(g.retorno<-.00500001)&(g.ano.ge(2022)|(g.fonte=='tick'))].groupby(['fonte','entrada']).retorno.agg(['size','min']))
    print('Saídas adicionais',t.motivo.str.startswith('SAIDA_').sum(),'swap',t.swap.sum())
if __name__=='__main__':main()
