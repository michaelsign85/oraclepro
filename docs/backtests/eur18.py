"""EURUSD 1.8. Offline entry and exit ablations on the B/D controls."""
from hashlib import sha256
from bisect import bisect_right
from eur15 import P,CACHE,CUTS,YEARS,Replay,pd,np,stamp,gzip,json,run,RULES,protect,TRAIN_CUTS
from eur16 import features,res
from xgboost import XGBRegressor

BASE=P.parents[1]/'quantlab-results'
PREV=BASE/'eurusd-17'
OUT=BASE/'eurusd-18'
OUT.mkdir(exist_ok=True)
LABELS={'C50':'C50 original','B':'B · ADX + XGBoost','D':'D · M15 + volatilidade',
        'BD':'B ou D, uma posição','D5':'D · retomada M5','D30':'D · retomada M30',
        'DV':'D · volatilidade 0,65–1,35','BN':'B · XGBoost líquido','B75':'B · breakeven 0,75R'}

def ret(m,index,step):
    q=res(m,step)
    q.index+=step
    bull=(q.c>q.o).shift(1).rolling(2).max()>0
    complete=q.index.to_series().diff(2)==2*step
    return (complete&bull&(q.c<q.o)&(q.c<q.l.shift(1))).reindex(index,fill_value=False)

def predict(rows,X,market):
    samples=[]
    for row in rows:
        t=row[0]
        r=protect(market,row,TRAIN_CUTS[bisect_right(TRAIN_CUTS,t)],'C50')
        if r is not None:
            end,risk,net=r[:3]
            samples.append((t,end,net/risk))
    t,exits,y=map(np.asarray,zip(*samples))
    z=X.loc[t].astype(float)
    audit,forecasts=[],[]
    for a,b in zip(CUTS,CUTS[1:]):
        train=(exits<a)&(t+8*3600<a)
        test=(t>=a)&(t<b)
        assert exits[train].max()<a and train.sum()>=30 and np.isfinite(y[train]).all()
        reg=XGBRegressor(n_estimators=48,max_depth=2,min_child_weight=4,learning_rate=.045,
            reg_lambda=8,subsample=.85,colsample_bytree=.85,random_state=1601,n_jobs=2,
            objective='reg:squarederror',tree_method='hist')
        reg.fit(z.loc[train],y[train])
        pred=reg.predict(z.loc[test]) if test.any() else np.empty(0)
        assert np.isfinite(pred).all()
        rate=y[train].mean()
        audit.append(dict(teste=stamp(a),fim_exclusivo=stamp(b),rotulo_final=stamp(exits[train].max()),
            treino=train.sum(),media_R=rate,n_teste=test.sum(),positivos=(pred>0).sum()))
        forecasts.extend(dict(entrada=stamp(k),previsto_R=float(v),realizado_R=r,media_treino=rate)
                        for k,v,r in zip(t[test],pred,y[test]))
    pd.DataFrame(audit).to_csv(OUT/'treinos.csv',index=False)
    p=pd.DataFrame(forecasts).set_index('entrada')
    p.to_csv(OUT/'previsoes.csv')
    return p.previsto_R

def prepare(m,rows,pool,x,market):
    old=pd.read_csv(PREV/'sinais.csv',index_col='entrada')
    times=pd.Index([r[0] for r in pool])
    assert len(old)==403 and old.index.tolist()==[stamp(t) for t in times]
    X=features(m,x)
    pd.testing.assert_frame_equal(X.loc[times[:201]],features(m.loc[:times[200]-60],x.loc[:times[200]]).loc[times[:201]])
    for col in ['adx3','vol_rel','retomada']:
        np.testing.assert_allclose(old[col],X.loc[times,col])
    sig=old[['adx3','vol_rel','retomada','prob']].copy()
    for step in (5,15,30):
        q=ret(m,times,step*60)
        assert q.iloc[:201].equals(ret(m.loc[:times[200]-60],times[:201],step*60))
        sig['m'+str(step)]=q.to_numpy()
    assert (sig.m15==sig.retomada).all()
    sig['ev']=predict(rows,X,market)
    adx=sig.adx3>0
    vol=sig.vol_rel.between(.75,1.25)
    b=adx&(sig.prob>=.50)
    d=sig.m15&vol
    assert b.equals(old.passa_B) and d.equals(old.passa_D)
    mask=pd.DataFrame(dict(C50=True,B=b,D=d,BD=b|d,D5=vol&sig.m5,D30=vol&sig.m30,
            DV=sig.m15&sig.vol_rel.between(.65,1.35),BN=adx&(sig.ev>0),B75=b))
    sig.join(mask.add_prefix('passa_')).to_csv(OUT/'sinais.csv')
    for name in ['treinos','previsoes']:
        (OUT/(name+'_B.csv')).write_bytes((PREV/(name+'.csv')).read_bytes())
    (OUT/'fontes.csv').write_bytes((PREV/'fontes.csv').read_bytes())
    (OUT/'origens.txt').write_text(''.join(sha256((PREV/n).read_bytes()).hexdigest()+'  eurusd-17/'+n+'\n'
        for n in ['sinais.csv','treinos.csv','previsoes.csv','operacoes.csv']))
    print('Sinais',mask.sum().to_dict(),'duplos',sum(b&d),flush=True)
    return mask
def main():
    m,rows,x,_=pd.read_pickle(CACHE/'data.pkl')
    assert m.index.is_unique and m.index.is_monotonic_increasing and m.index[-1]==CUTS[-1]-60
    spec=json.load(gzip.open(P.parent/'forex-20261215'/'deriv.json.gz'))['markets']['EURUSD']['specs']
    assert spec['swap_short']==-2.64 and spec['trade_tick_value']==1
    pool=[row for row in rows if row[0]>=CUTS[0]]
    RULES['BE75']=('Gen 1.8',8,.75,0)
    ledger,annual,quarters=[],[],[]
    for scenario in ('base','alto'):
        market=Replay(m,scenario=='alto',spec)
        if scenario=='base':mask=prepare(m,rows,pool,x,market)
        for key,label in LABELS.items():
            accepted=[row for row,ok in zip(pool,mask[key]) if ok]
            for year in YEARS:
                tr,an,qt=[],[],[]
                run(market,scenario,'BE75' if key=='B75' else 'C50',year,accepted,tr,an,qt)
                for item in tr+an+qt:item['modelo']=key
                an[0]['regra']=label
                an[0]['controle']={'B75':'B','BN':'B','D5':'D','D30':'D','DV':'D','BD':'B e D'}.get(key,'C50')
                ledger.extend(tr)
                annual.extend(an)
                quarters.extend(qt)
        print(scenario,len(ledger),flush=True)
        del market
    for name,items in [('anual',annual),('trimestral',quarters),('operacoes',ledger)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.12f')
    (OUT/'replay.ok').write_text(str(len(ledger)))
    for cost in ['base','alto']:
        print(cost,pd.DataFrame(annual).query('cenario==@cost').pivot(index='modelo',columns='ano',values='liquido').round(2))
if __name__=='__main__':main()
