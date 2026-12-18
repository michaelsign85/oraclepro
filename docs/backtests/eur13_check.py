"""Ledger checks, controls vs 1.2 and a descriptive breakdown by D1 and volatility."""
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[3]/'quantlab-results'
PREV=ROOT/'eurusd-12'
OUT=ROOT/'eurusd-13'
REF={'A1':'B','B1':'A','T':'T','X':'X','EV':'E05','3R':'FX30','U':'CXU','O':'CXO'}
KEY=['modelo','lado','ano','cenario']
def verify():
    a,q,t,u=[pd.read_csv(OUT/(k+'.csv')) for k in ['anual','trimestral','operacoes','treinos']]
    assert len(a)==21*8 and len(q)==len(a)*4 and len(u)==16
    assert (u.ultimo_rotulo<u.teste_inicio).all()
    assert not a.duplicated(KEY).any() and not q.duplicated(KEY+['trimestre']).any()
    assert not t.duplicated(KEY+['entrada']).any()
    assert (t.risco/(t.saldo-t.liquido)<=.005000001).all()
    assert np.allclose(t.bruto-t.custo,t.liquido,atol=1e-6)
    assert np.allclose(t.execucao+t.swap,t.custo,atol=1e-6)
    assert (t.swap<=t.reserva_swap+1e-6).all()
    assert (t.custo>0).all() and (t.lote.between(.01,50)).all()
    assert (t.minutos>0).all()
    assert (t.loc[t.motivo!='lacuna','minutos']<=60*t.loc[t.motivo!='lacuna','modelo'].map({'A2':2,'A4':4,'A8':8,'B2':2,'B4':4}).fillna(1)).all()
    daily=t[t.modelo.str.startswith('F')]
    assert ((daily.lado=='BUY')==(daily.direcao_d1==1)).all() and (daily.direcao_d1!=0).all()
    assert (t.query("modelo=='C'").tp_pts==3*t.query("modelo=='C'").sl_pts+3*t.query("modelo=='C'").cenario.map({'alto':3,'base':1})).all()
    assert not t.loc[t.modelo.isin(['C','D','DL','DN','E']),'swap'].any()
    idx=a.set_index(KEY).sort_index()
    for key,g in t.groupby(KEY):
        assert (g.entrada.values[1:]>=g.saida.values[:-1]).all()
        assert np.allclose(g.saldo,10000+g.liquido.cumsum(),rtol=0,atol=1e-5)
        row=idx.loc[key]
        assert len(g)==row.n
        assert abs(g.liquido.sum()-row.liquido)<1e-5 and abs(g.custo.sum()-row.custos)<1e-5
    cols='n ganhos bruto custos liquido prazo corte swap pernoites'.split()
    assert np.allclose(q.groupby(KEY)[cols].sum(),idx[cols],atol=1e-6)
    old=pd.read_csv(PREV/'operacoes.csv')
    old=old[old.modelo.isin(REF.values())].copy()
    old.modelo=old.modelo.map({v:k for k,v in REF.items()})
    new=t[t.modelo.isin(REF)].copy()
    new.motivo=new.motivo.replace({'prazo':'60min'})
    def canon(z):return z[old.columns].sort_values(KEY+['entrada']).reset_index(drop=True)
    pd.testing.assert_frame_equal(canon(new),canon(old),check_dtype=False,rtol=0,atol=1e-6)
    print('Reprodução',len(old),'negócios. Excesso de 0,5%',(t.liquido<-.005*(t.saldo-t.liquido)-1e-6).sum(),
          'pior %',(-100*t.liquido/(t.saldo-t.liquido)).max(),'empates',t.ambiguo.sum(),'lacunas',(t.motivo=='lacuna').sum())
    a['delta_liquido']=[r.liquido-idx.loc[(r.controle,r.lado,r.ano,r.cenario),'liquido'] for r in a.itertuples()]
    a['delta_dd_pp']=[r.dd_pct-idx.loc[(r.controle,r.lado,r.ano,r.cenario),'dd_pct'] for r in a.itertuples()]
    a.to_csv(OUT/'comparacao.csv',index=False,float_format='%.6f')
    parts=[]
    for field in ['direcao_d1','vol_relativa']:
        z=t.copy()
        z['classe']=z.direcao_d1.map({-1:'baixa',0:'lateral',1:'alta'}) if field=='direcao_d1' else pd.cut(z.vol_relativa,[-np.inf,.75,1.25,np.inf],labels=['baixa','normal','alta'])
        z['medida']=field
        z['netR']=z.liquido/z.risco
        parts.append(z.groupby(KEY+['medida','classe'],observed=True).agg(n=('entrada','size'),liquido=('liquido','sum'),custos=('custo','sum'),medio_R=('netR','mean')).reset_index())
    pd.concat(parts).to_csv(OUT/'regimes.csv',index=False,float_format='%.6f')
    print(a.query("cenario=='base'").pivot(index='modelo',columns=['lado','ano'],values='liquido').round(2).to_string())
    print('positivos nos dois anos',a.groupby(['modelo','lado','cenario']).liquido.min().loc[lambda x:x>0])
if __name__=='__main__':verify()
