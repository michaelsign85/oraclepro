"""Counterfactual early exits at the same lot, plus independently sized accounts."""
from pathlib import Path
import pandas as pd
import numpy as np
OUT=Path(__file__).resolve().parents[3]/'quantlab-results'/'eurusd-117'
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
    print(z[z.janela=='Recorte 2021–23'][['modelo','n','saidas','liquido','ganho','sacrificado','delta','ganho_virou_perda']].round(2).to_string(index=False))
    print(g.pivot_table(index='modelo',columns=['fonte','ano'],values='liquido',aggfunc='sum').round(2).to_string())
    print(t[t.ano.ge(2022)|(t.fonte=='tick')].pivot_table(index='modelo',columns=['fonte','cenario'],values='liquido',aggfunc='sum').round(2).to_string())
    print('Excessos',g[(g.retorno<-.00500001)&(g.ano.ge(2022)|(g.fonte=='tick'))].groupby(['fonte','entrada']).retorno.agg(['size','min']))
    print('Saídas adicionais',t.motivo.str.startswith('SAIDA_').sum(),'swap',t.swap.sum())
if __name__=='__main__':main()
