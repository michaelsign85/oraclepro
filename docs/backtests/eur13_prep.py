"""Rebuild and audit walk-forward predictions and closed-bar signals only."""
from eur12 import (pd,np,P,OUT as PREV,frames,tech,train,Market,FOLDS,END,res,trend,sha256,fmt)
import json,gzip
OUT=PREV.parent/'eurusd-13'
CACHE=P.parent/'eurusd-13'
for folder in (OUT,CACHE):folder.mkdir(exist_ok=True)
def main():
    path=P/'cache.pkl'
    assert sha256(path.read_bytes()).hexdigest()=='522aa187b4597fcd332ca7d3ffd9483384fde12cad637c0add579696a1bf5f42'
    m,f=pd.read_pickle(path)
    assert m.index[-1]==END-60 and m.index.is_unique and m.index.is_monotonic_increasing
    cells=frames(m,f)
    d=cells['T']
    daily=res(m,86400)
    calendar=pd.to_datetime(daily.index,unit='s',utc=True)
    daily=daily[calendar.dayofweek<5]
    # Last completed weekday candle. No use of today's partial high or close.
    alignment=trend(daily,86400,100,20,50,d.index)
    vola=d.atr/d.atr.rolling(20*288,min_periods=3000).median()
    markets=Market(m,False)
    audit,pred,pack=[],[],{}
    for s in (1,-1):
        rows=tech(d,m,s,False)
        ev=train(d,markets,s,rows,audit,pred)
        pool={'T':[r for r in rows if r[0]>=FOLDS[0]]}
        for key in ['A','B']:
            pool[key]=[r for r in tech(cells[key],m,s,True) if r[0]>=FOLDS[0]]
        pack[s]=(pool,ev)
        print('Pronto',s,len(ev),flush=True)
    a=pd.DataFrame(audit)
    p=pd.DataFrame(pred,columns=['lado','entrada','previsao_R','realizado_R_base_isolado'])
    assert len(a)==16 and (a.ultimo_rotulo<a.teste_inicio).all()
    pd.testing.assert_frame_equal(p,pd.read_csv(PREV/'previsoes.csv'),check_dtype=False,rtol=0,atol=1e-7)
    a.to_csv(OUT/'treinos.csv',index=False)
    p.to_csv(OUT/'previsoes.csv',index=False)
    pd.to_pickle((pack,alignment,vola),CACHE/'signals.pkl')
    print(len(p),'previsões conferidas')
if __name__=='__main__':main()
