"""EURUSD 1.6. Sell-only C50 entry filters with causal quarterly classification."""
from eur15 import (P,CACHE,PREV,CUTS,YEARS,TRAIN_CUTS,Replay,pd,np,stamp,gzip,json,protect,run)
from eur11_data import res
from xgboost import XGBClassifier
from bisect import bisect_right
OUT=PREV.parent/'eurusd-16'
OUT.mkdir(exist_ok=True)
LABELS={'C50':'Referência sem filtro extra','A':'ADX ≥ 20 e crescente',
        'B':'EMA20 e EMA50 H4 em queda','C':'Distância da mínima ≥ 0,50 ATR',
        'D':'Retomada de baixa M15','E':'Volatilidade relativa 0,75–1,25',
        'F':'XGBoost ≥ 50%','A1':'Só ADX ≥ 20','A2':'Só ADX crescente'}
def wilder(s,n=14):
    return s.ewm(alpha=1/n,adjust=False,min_periods=n).mean()
def features(m,x):
    h=res(m,3600)
    q=res(m,900)
    four=res(m,14400)
    h.index+=3600
    q.index+=900
    four.index+=14400
    def tr(a):
        return pd.concat([a.h-a.l,(a.h-a.c.shift()).abs(),(a.l-a.c.shift()).abs()],axis=1).max(axis=1)
    rng=tr(h)
    up=h.h.diff()
    down=-h.l.diff()
    plus=wilder(up.where((up>down)&(up>0),0))/wilder(rng)
    minus=wilder(down.where((down>up)&(down>0),0))/wilder(rng)
    adx=100*wilder((plus-minus).abs()/(plus+minus).replace(0,np.nan))
    out=x.copy()
    out['adx']=adx
    out['adx3']=adx.diff(3)
    for n in (20,50):
        diff=four.c.ewm(span=n,adjust=False).mean().diff(3)
        out['slope'+str(n)]=(diff/tr(four).rolling(14).mean()).reindex(x.index,method='ffill')
    atr=rng.rolling(14).mean()
    out['dist']=(h.c-h.l.rolling(20).min())/atr
    out['vol_rel']=atr/atr.shift(1).rolling(480,min_periods=300).median()
    # Last two closed M15 bars before the trigger must include a bullish bar.
    pullback=(q.c>q.o).astype(float).shift(1).rolling(2).max()>0
    intact=q.index.to_series().diff(2)==1800
    out['retomada']=(intact&pullback&(q.c<q.o)&(q.c<q.l.shift(1))).reindex(x.index,fill_value=False).astype(int)
    out['m15body']=(q.c-q.o)/tr(q).rolling(14).mean()
    return out.replace([np.inf,-np.inf],np.nan)

def estimate(rows,market,X):
    samples=[]
    for row in rows:
        t=row[0]
        cut=TRAIN_CUTS[bisect_right(TRAIN_CUTS,t)]
        r=protect(market,row,cut,'C50')
        if r is None:continue
        end,risk,net,_,_,_,_,path,*_=r
        # Reaching the trigger before liquidation, measured at closed M1 or exit.
        mfe=max(0.,net,path.max() if len(path) else 0.)/risk
        samples.append((t,end,int(mfe>=.50)))
    t,exits,y=map(np.asarray,zip(*samples))
    z=X.loc[t].astype(float)
    audit,forecasts=[],[]
    scores={}
    for a,b in zip(CUTS,CUTS[1:]):
        trn=(exits<a)&(t+28800<a)
        test=(t>=a)&(t<b)
        assert exits[trn].max()<a and trn.sum()>=30 and len(np.unique(y[trn]))==2
        clf=XGBClassifier(n_estimators=48,max_depth=2,min_child_weight=4,learning_rate=.045,
            reg_lambda=8,subsample=.85,colsample_bytree=.85,random_state=1601,n_jobs=2,
            objective='binary:logistic',eval_metric='logloss',tree_method='hist')
        clf.fit(z.loc[trn],y[trn])
        p=clf.predict_proba(z.loc[test])[:,1] if test.any() else np.empty(0)
        assert np.isfinite(p).all()
        rate=y[trn].mean()
        scores.update(zip(t[test],p))
        audit.append(dict(teste=stamp(a),fim_exclusivo=stamp(b),rotulo_final=stamp(exits[trn].max()),
            treino=trn.sum(),acerto_treino=rate,n_teste=test.sum(),aprovados=(p>=.5).sum()))
        forecasts.extend(dict(entrada=stamp(k),probabilidade=v,base_treino=rate,atingiu=int(hit))
                         for k,v,hit in zip(t[test],p,y[test]))
    pd.DataFrame(audit).to_csv(OUT/'treinos.csv',index=False)
    pd.DataFrame(forecasts).to_csv(OUT/'previsoes.csv',index=False)
    return scores

def filters(d,prob):
    a=d.adx>=20
    r=d.adx3>0
    return pd.DataFrame({'C50':True,'A':a&r,'B':(d.slope20<0)&(d.slope50<0),
                         'C':d.dist>=.50,'D':d.retomada==1,'E':d.vol_rel.between(.75,1.25),
                         'F':pd.Series(prob).reindex(d.index)>=.5,'A1':a,'A2':r},index=d.index)

def main():
    m,rows,x,_=pd.read_pickle(CACHE/'data.pkl')
    assert m.index.is_unique and m.index.is_monotonic_increasing and m.index[-1]==CUTS[-1]-60
    spec=json.load(gzip.open(P.parent/'forex-20261215'/'deriv.json.gz'))['markets']['EURUSD']['specs']
    assert spec['swap_short']==-2.64 and spec['trade_tick_value']==1
    print('Histórico',len(m),len(rows),flush=True)
    X=features(m,x)
    pool=[row for row in rows if row[0]>=CUTS[0]]
    assert len(pool)==403
    d=X.loc[[row[0] for row in pool]]
    assert d[['adx','adx3','slope20','slope50','dist','retomada','vol_rel']].notna().all().all()
    # Prefix replay: removing later bars must not change earlier filter values.
    test_time=d.index[len(d)//2]
    short=features(m.loc[:test_time-60],x.loc[:test_time])
    pd.testing.assert_frame_equal(short.loc[d.index[d.index<=test_time]],d.loc[:test_time])
    ledger,annual,quarters=[],[],[]
    for scenario in ('base','alto'):
        market=Replay(m,scenario=='alto',spec)
        if scenario=='base':
            prob=estimate(rows,market,X)
            mask=filters(d,prob)
            print('sinais',mask.sum().to_dict(),flush=True)
            audit=d.copy()
            audit['prob']=pd.Series(prob)
            audit=audit.join(mask.add_prefix('passa_'))
            audit.index=[stamp(i) for i in audit.index]
            audit.to_csv(OUT/'sinais.csv',index_label='entrada')
        for key,label in LABELS.items():
            accepted=[row for row,ok in zip(pool,mask[key]) if ok]
            for year in YEARS:
                tr,an,qt=[],[],[]
                run(market,scenario,'C50',year,accepted,tr,an,qt)
                for item in tr+an+qt:item['modelo']=key
                an[0]['regra']=label
                ledger.extend(tr)
                annual.extend(an)
                quarters.extend(qt)
        print(scenario,len(ledger),flush=True)
        del market
    for name,items in [('anual',annual),('trimestral',quarters),('operacoes',ledger)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.12f')
    (OUT/'fontes.csv').write_bytes((PREV/'fontes.csv').read_bytes())
    for cost in ['base','alto']:
        print(cost,pd.DataFrame(annual).query('cenario==@cost').pivot(index='modelo',columns='ano',values='liquido').round(2))
if __name__=='__main__':main()
