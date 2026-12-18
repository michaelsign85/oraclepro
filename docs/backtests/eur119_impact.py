"""Counterfactual early exits at the same lot, plus independently sized accounts."""
from pathlib import Path
import pandas as pd
import numpy as np
OUT=Path(__file__).resolve().parents[3]/'quantlab-results'/'eurusd-119'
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
            ix=(d.saida!=d.saida_padrao)|(d.lote_parcial>0)|((d.delta_saida.abs()>1e-8))
            p=d.liquido_mesmo_lote
            change=d.delta_saida
            gain=change.clip(lower=0)
            loss=-change.clip(upper=0)
            assert np.allclose(change[~ix],0)
            out.append(dict(janela=w,modelo=k,n=len(d),saidas=ix.sum(),parciais=(d.lote_parcial>0).sum(),liquido=d.liquido.sum(),
                melhoraram=(change>0).sum(),pioraram=(change<0).sum(),ganho= gain.sum(),
                sacrificado=loss.sum(),delta=change.sum(),perda_reduzida=gain[p<0].sum(),
                lucro_cortado=loss[p>0].sum(),ganho_virou_perda=((p>0)&(d.liquido<0)).sum(),
                perda_virou_ganho=((p<0)&(d.liquido>0)).sum(),pior=d.retorno.min()*100))
    z=pd.DataFrame(out)
    z.to_csv(OUT/'impacto_saidas.csv',index=False)
    train=pd.read_csv(OUT/'treinos.csv')
    assert (train.ultimo.dropna()<train.loc[train.ultimo.notna(),'inicio']).all()
    pred=pd.read_csv(OUT/'previsoes.csv')
    assert not pred.duplicated(['fonte','cenario','origem','entrada','ordem']).any()
    assert (pred.inicio<=pred.entrada).all() and (pred.decisao>pred.entrada).all()
    assert (pd.to_datetime(pred.decisao).dt.minute%5==0).all()
    for (src,base),q in train.groupby(['fonte','origem']):
        d=pd.read_csv(OUT/(src+'_'+base+'_amostras.csv'))
        assert d.start.is_unique and (d.start<d.decision).all() and (d.decision<=d.end).all()
        for fold in q.itertuples():
            a=int(pd.Timestamp(fold.inicio,tz='UTC').timestamp())
            seen=d[(d.start+28800<a)&(d.end<a)]
            assert len(seen)==fold.amostras and seen.target.sum()==fold.positivos
    keys=['fonte','cenario','origem','entrada']
    x=t[t.modelo.str.endswith('-0')].copy()
    x['origem']=x.modelo.str.split('-').str[0]
    ev=pred.merge(x,on=keys,validate='m:1')
    assert len(ev)==len(pred) and (ev.recuperou==(ev.liquido>0)).all()
    assert (ev.decisao<=ev.saida).all()
    ev['janela']=np.where(ev.fonte=='tick','Tickmill 2020–21',np.where(ev.ano==2021,'Deriv T4 2021','Deriv 2022–26'))
    for k in [1,2,3,6]:
        gate={1:(ev.previsto_R<0)&(ev.ordem==1),2:ev.encerrar,3:ev.encerrar&ev.baixa&(ev.ordem==1),6:ev.encerrar&(ev.ordem==1)}[k]
        opts=ev[gate].set_index(keys)
        assert opts.index.is_unique
        out=t[(t.modelo.str.endswith('-'+str(k)))&((t.lote_parcial>0) if k==6 else (t.motivo=='IA_'+str(k)))].copy()
        out['origem']=out.modelo.str.split('-').str[0]
        out=out.set_index(keys)
        assert (opts.loc[out.index,'decisao']<=out['hora_parcial' if k==6 else 'saida']).all()
    rows=[]
    for keys,sub in ev.groupby(['janela','cenario','origem']):
        q=sub[sub.ordem==1]
        rows.append(dict(janela=keys[0],cenario=keys[1],origem=keys[2],n=len(q),
                    p_media=q.previsao.mean(),recuperacao=q.recuperou.mean(),
                    brier=((q.previsao-q.recuperou)**2).mean(),referencia=((q.taxa_treino-q.recuperou)**2).mean(),
                    decisoes=len(sub),alertas=sub.encerrar.sum(),ev_mae=(q.previsto_R-q.realizado_R).abs().mean(),
                    ref_mae=(q.media_R-q.realizado_R).abs().mean(),ev_neg=(q.previsto_R<0).sum()))
    b=pd.DataFrame(rows)
    b.to_csv(OUT/'avaliacao_xgb.csv',index=False)
    print(b[b.cenario=='base'].round(4).to_string(index=False))
    print(train.groupby(['fonte','origem']).treinado.agg(['sum','size']))
    print(z[z.janela.isin(['Deriv 2022–26','Tickmill 2020–21'])][['janela','modelo','saidas','melhoraram','pioraram','ganho','sacrificado','delta','ganho_virou_perda']].round(2).to_string(index=False))
    print(z[z.janela=='Recorte 2021–23'][['modelo','liquido','delta']].round(2).to_string(index=False))
    print(g.pivot_table(index='modelo',columns=['fonte','ano'],values='liquido',aggfunc='sum').round(2).to_string())
    print(t[t.ano.ge(2022)|(t.fonte=='tick')].pivot_table(index='modelo',columns=['fonte','cenario'],values='liquido',aggfunc='sum').round(2).to_string())
    print('Excessos',g[(g.retorno<-.00500001)&(g.ano.ge(2022)|(g.fonte=='tick'))].groupby(['fonte','entrada']).retorno.agg(['size','min']))
    print('Parciais',len(t[t.lote_parcial>0]),'swap',t.swap.sum())
if __name__=='__main__':main()
