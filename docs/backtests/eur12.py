"""EURUSD 1.2. No network, trading terminal, deployment or service dependencies."""
from eur11 import (P, OUT as PREV, FOLDS, END, fmt, res, trend, eligible, run,
                   Market, feature_table, XGBRegressor, pd, np)
from pathlib import Path
from hashlib import sha256

OUT=PREV.parent/'eurusd-12'
OUT.mkdir(exist_ok=True)
CUTOFFS=(.05,.10,.15,.20)
RATIOS=(.20,.30,.40)
TARGETS=(2.,2.5,3.)
LABELS={'T':'Técnica M5 da 1.1 B','X':'XGBoost da 1.1 C, EV > 0',
        'R':'M5 + H1 alinhados','A':'M15 + H1 alinhados','B':'H1 + H4 alinhados'}
CONTROLS={'R':'T','A':'R','B':'R'}
for prefix in ['T','X']:
    for tag,title in [('L','Londres'),('N','Nova York'),('O','Sobreposição'),('U','União')]:
        LABELS['C'+prefix+tag]=title
        CONTROLS['C'+prefix+tag]=prefix
    for ratio in RATIOS:
        k=f'D{prefix}{round(ratio*100)}'
        LABELS[k]=f'Custo/ATR ≤ {ratio:.0%}'
        CONTROLS[k]=prefix
    for target in TARGETS:
        k=f'F{prefix}{int(target*10)}'
        LABELS[k]=f'Alvo {target:g}R'
        CONTROLS[k]=prefix
for v in CUTOFFS:
    k=f'E{round(v*100):02d}'
    LABELS[k]=f'EV > {v:.2f}R'
    CONTROLS[k]='X'

def tech(d,m,side,aligned):
    net=d.net*side
    a=d.h1*side
    b=d.m15*side
    quality=(a>0) if aligned else ((a>0)|((a==0)&(b>=0))|(((d.r-50)*side<=-15)&~((a<0)&(b<0))))
    valid=eligible(d.index)&d.index.isin(m.index)&d.spr.notna()&d.atr.gt(0)
    signal=valid&quality&d.tr&(net*.8>=.35)&(side*d['hist']>0)&((d.bb-.5)*side<=.35)
    stop=d.atr*1.8e5
    target=d.atr*3*(.9+.3*(.6*d.net.abs()))*1e5
    return [(int(t),a,b) for t,a,b in zip(d.index[signal],stop[signal],target[signal])]

def frames(m,f):
    d,_=feature_table(m,f)
    result={'T':d}
    for key,step,upper in [('A',900,3600),('B',3600,14400)]:
        bars=res(m,step)
        # The shared feature_table timestamps each row at index + 300.
        # Align the final M5 slot so its output time is the full bar close.
        bars.index+=step-300
        z,_=feature_table(m,bars)
        assert (z.index%step==0).all()
        z['h1']=trend(res(m,upper),upper,100,20,50,z.index)
        result[key]=z
    return result

def train(d,market,s,rows,audit,forecasts):
    samples=[r for row in rows if (r:=market.sim(s,row)) is not None]
    x=d.loc[[r[0] for r in samples]].astype(float)
    y=np.array([r[3]/r[2] for r in samples])
    ends=np.array([r[1] for r in samples])
    ev={}
    for begin,finish in zip(FOLDS,FOLDS[1:]):
        train=(ends<begin)&(x.index+3600<begin)
        test=(x.index>=begin)&(x.index<finish)
        assert ends[train].max()<begin and not (train&test).any()
        reg=XGBRegressor(n_estimators=80,learning_rate=.04,max_depth=3,min_child_weight=30,
                         reg_lambda=10,subsample=.85,colsample_bytree=.85,random_state=1101,n_jobs=3,tree_method='hist')
        reg.fit(x.loc[train],y[train])
        values=reg.predict(x.loc[test])
        assert np.isfinite(values).all()
        ev.update(zip(x.index[test],values))
        side='BUY' if s>0 else 'SELL'
        audit.append(dict(lado=side,treino_desde=fmt(x.index[train].min()),ultimo_rotulo=fmt(ends[train].max()),
                          teste_inicio=fmt(begin),teste_fim_exclusivo=fmt(finish),treino=train.sum(),teste=test.sum(),
                          **{f'ev_{round(v*100)}':int((values>v).sum()) for v in (0.,*CUTOFFS)}))
        forecasts.extend((side,fmt(t),v,actual) for t,v,actual in zip(x.index[test],values,y[test]))
    return ev

def sessions(t):
    utc=pd.to_datetime(t,unit='s',utc=True)
    def local(name):
        hours=utc.tz_convert(name).hour
        return (hours>=8)&(hours<17)
    l=local('Europe/London')
    n=local('America/New_York')
    return dict(L=l,N=n,O=l&n,U=l|n)

def variants(fixed,d,ev,market):
    pool=fixed.copy()
    pool['X']=[row for row in pool['T'] if ev.get(row[0],-np.inf)>0]
    for v in CUTOFFS:
        pool[f'E{round(v*100):02d}']=[row for row in pool['X'] if ev[row[0]]>v]
    for prefix in ['T','X']:
        rows=pool[prefix]
        t=np.array([r[0] for r in rows])
        i=market.t.searchsorted(t)
        for code,mask in sessions(t).items():
            pool['C'+prefix+code]=[row for row,passed in zip(rows,mask) if passed]
        # Pessimistic round trip estimate using only data known at the open.
        frac=(market.sp[i]+2*market.slip)/(d.atr.loc[t].to_numpy()*1e5)
        for v in RATIOS:
            pool[f'D{prefix}{round(v*100)}']=[row for row,passed in zip(rows,frac<=v) if passed]
        for target in TARGETS:
            selected=[]
            for (at,dist,old),idx in zip(rows,i):
                sl=max(round(dist),22+market.sp[idx]+market.slip)
                if round(old)<max(22,1.2*sl):continue
                # 1R includes expected adverse stop fill. Preserve original eligibility.
                selected.append((at,dist,target*(sl+market.slip)))
            pool[f'F{prefix}{int(target*10)}']=selected
    assert pool.keys()==LABELS.keys()
    return pool

def main():
    cache=P/'cache.pkl'
    m,f=pd.read_pickle(cache)
    assert m.index.is_unique and m.index.is_monotonic_increasing and m.index[-1]==END-60
    assert (m.index.to_series().diff().dropna()>=60).all()
    print('Dados M1',len(m),'SHA256',sha256(cache.read_bytes()).hexdigest())
    cells=frames(m,f)
    d=cells['T']
    markets={'base':Market(m,False),'alto':Market(m,True)}
    trades,annual,quarterly,training,preds=[],[],[],[],[]
    for side in (1,-1):
        rows=tech(d,m,side,False)
        ev=train(d,markets['base'],side,rows,training,preds)
        fixed={'T':[r for r in rows if r[0]>=FOLDS[0]]}
        for key in ('R','A','B'):
            fixed[key]=[r for r in tech(cells['T' if key=='R' else key],m,side,True) if r[0]>=FOLDS[0]]
        for scenario,market in markets.items():
            pool=variants(fixed,d,ev,market)
            print(side,scenario,{k:len(v) for k,v in pool.items()})
            for key,signals in pool.items():
                assert all(x[0]<y[0] for x,y in zip(signals,signals[1:]))
                for year in [2025,2026]:
                    run(market,side,signals,key,year,scenario,trades,annual,quarterly)
    for name,items in [('anual',annual),('trimestral',quarterly),('operacoes',trades),('treinos',training)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.8f')
    pd.DataFrame(preds,columns=['lado','entrada','previsao_R','realizado_R_base_isolado']).to_csv(OUT/'previsoes.csv',index=False)
    print('OK',len(trades),len(annual),len(quarterly))
if __name__=='__main__':main()
