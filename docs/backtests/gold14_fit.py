"""Gen 1.4: independent breakout proposals and quarterly out-of-sample XGBoost."""
import hashlib
import numpy as np
import pandas as pd
from gold11 import P, OUT as REF, prepare, fmt
from gold12_fit import gold_fit, vectors, xgb
BASE=REF.parent/'gold-12'
OUT=REF.parent/'gold-14'
OUT.mkdir(exist_ok=True)
FIRST=1736322300
def rules(f):
    # Level frozen immediately before the breakout. No upper Bollinger veto.
    c,h,l=f.c,f.h,f.l
    top=h.shift().rolling(20).max()
    broken=(c>top)&(f.index.to_series().diff(20)==20*300)
    follow=broken.shift(fill_value=False)&(c>top.shift())&(f.index.to_series().diff()==300)
    # First retest of each broken level in 1..6 bars, cancel on close below.
    retest=np.zeros(len(f),bool)
    t=f.index.to_numpy()
    for k in np.flatnonzero(broken):
        level=top.iloc[k]
        for j in range(k+1,min(k+7,len(f))):
            if t[j]-t[k]!=300*(j-k) or c.iloc[j]<=level:break
            if l.iloc[j]<=level:
                retest[j]=True
                break
    tr=np.maximum(h,c.shift())-np.minimum(l,c.shift())
    w=lambda z:z.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    u=h.diff()
    d=-l.diff()
    pos=w(u.where((u>0)&(u>d),0.))
    neg=w(d.where((d>0)&(d>u),0.))
    adx=w(100*(pos-neg).abs()/(pos+neg))
    strong=(f.v>f.v.shift().rolling(20).mean())&(adx.diff()>0)
    return pd.DataFrame(dict(D=follow,E=retest,F=follow&strong.shift(fill_value=False),
                          atr=tr.rolling(14).mean()),index=f.index)

def signals(m,f,start):
    a=rules(f)
    sel=a.D|a.E
    entries=[]
    tags={}
    for i in np.flatnonzero(sel):
        t=int(f.index[i])+300
        if t<start or t not in m.index or t%86400<600 or t%86400>85800:continue
        atr=a.atr.iloc[i]
        code=''.join(k for k in 'DEF' if a[k].iloc[i])
        tags[t]=code
        entries.append((t,i,1,'BREAK_'+code,round(2*atr,2),round(3*atr,2)))
    return entries,tags

def main():
    wm,wf,_=pd.read_pickle(BASE/'warmup.pkl')
    m,f,_=pd.read_pickle(P/'local_cache.pkl')
    a=rules(f)
    cutoff=1767225600
    pd.testing.assert_frame_equal(a.loc[a.index<cutoff],rules(f.loc[f.index<cutoff]))
    assert not (a.F & ~a.D).any()
    wp=prepare(wm,wf,signals(wm,wf,0)[0],True)
    ss,tags=signals(m,f,FIRST)
    print('history',len(wp),'proposals',len(ss),flush=True)
    ps=[prepare(m,f,ss,bool(i)) for i in range(2)]
    for pool in ps:
        for r in pool:
            # prepare computes historical helper scores; discard all of them.
            r['tags']=tags[r['t']]
            r['entry0']=r['entry1']=None
            r['exit_scores']=[None,None]
    audits=[]
    quarters=pd.date_range('2025-01-01','2027-01-01',freq='QS',tz='UTC').as_unit('s').asi8
    for task in ('entry','exit'):
        v=[vectors(m,f,pool,task) for pool in ps]
        warm=vectors(wm,wf,wp,task)
        ts,sg,x,y=[np.concatenate([u,z]) for u,z in zip(warm,v[1])]
        assert np.all(np.diff(ts)>0) and np.all(sg==1)
        pred=[np.full(len(z[0]),np.nan) for z in v]
        for start,end in zip(quarters,quarters[1:]):
            last=np.flatnonzero(ts+3600<start)
            assert len(last)>=150 and ts[last[-1]]+3600<start
            train=[(int(ts[k]),int(ts[k]+3600),task,'stress',x[k],y[k]) for k in last]
            raw=gold_fit(train,task).encode()
            model=xgb.Booster({'nthread':1})
            model.load_model(bytearray(raw))
            audits.append(dict(train_from=fmt(ts[0]),last_label_by=fmt(ts[last[-1]]+3600),test_start=fmt(start),
                end_exclusive=fmt(end),task=task,side=1,n=len(last),hash=hashlib.sha256(raw).hexdigest(),xgboost=xgb.__version__))
            for (t,_,features,_),dst in zip(v,pred):
                sel=(t>=start)&(t<end)
                assert np.isnan(dst[sel]).all()
                if sel.any():dst[sel]=model.inplace_predict(features[sel])
        for pool,(t,_,_,_),out in zip(ps,v,pred):
            assert np.isfinite(out).all()
            by_time=dict(zip(t,out))
            for r in pool:
                if task=='entry':r['entry1']=float(by_time[r['t']])
                elif r['review']:r['exit_scores'][1]=float(by_time[r['t']])
        print('trained',task,flush=True)
    for i,pool in enumerate(ps):
        assert all(np.isfinite(r['entry1']) and (not r['review'] or np.isfinite(r['exit_scores'][1])) for r in pool)
        pd.to_pickle(pool,OUT/f'breaks{i}.pkl')
    folds=pd.read_csv(BASE/'treinos.csv').query('side==0').copy()
    final=pd.concat([folds.assign(family='original'),pd.DataFrame(audits).assign(family='breakout')])
    assert len(final)==32 and (final.last_label_by<final.test_start).all()
    final.to_csv(OUT/'treinos.csv',index=False)
    print('OK',len(final),flush=True)
if __name__=='__main__':main()
