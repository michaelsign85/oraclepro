"""Offline 2024 walk-forward. Do not load any later fitted weights."""
import os,struct,re
from pathlib import Path
import pandas as pd, numpy as np
def tick():
    paths=list(Path(os.environ['APPDATA']).glob('MetaQuotes/Terminal/*/bases/Tickmill-Live/history/XAUUSD/2024.hcc'))
    assert len(paths)==1
    buf=paths[0].read_bytes()
    unpack=struct.Struct('<qddddqiq')
    rows=[]
    for a in re.finditer(rb'[\x65-\x67]\x00\x00\x00\x00',buf):
        i=a.start()-3
        if i<0 or i+60>len(buf):continue
        t,o,h,l,c,v,s,_=unpack.unpack_from(buf,i)
        if t%60 or not 1704067200<=t<1735689600 or not 1000<l<=min(o,c)<=max(o,c)<=h<15000 or not 0<v<500000 or not 0<=s<10000:continue
        rows.append((t,o,h,l,c,v,s))
    x=pd.DataFrame(rows,columns=['t','o','h','l','c','v','s']).set_index('t').sort_index(kind='stable')
    x=x[~x.index.duplicated(keep='last')]
    dt=x.index.to_series().diff()
    return x[(dt==60)|(dt.shift(-1)==60)].copy()

import hashlib
from gold18_fit import prepare,filters,signals as breaks,CASES,vectors,gold_fit,xgb,prepare_path,change,BASE
from gold11 import signals,fmt
from gold18 import utc
from gold110 import features
OUT=BASE.parent/'gold-112'
FOLDS={'Tickmill':list(map(utc,['2024-04-01','2024-07-01','2024-09-24'])),
       'Deriv':list(map(utc,['2024-11-01','2025-01-01']))}

def fit(source,family,m,f,proposals,test,log):
    edges=FOLDS[source]
    hist=prepare(m,proposals,1.5,.05)
    for task in ['entry','exit']:
        ts,_,x,y=vectors(m,f,hist,task)
        assert np.all(np.diff(ts)>0)
        vecs=[vectors(m,f,p,task) for p in test]
        pred=[np.full(len(z[0]),np.nan) for z in vecs]
        for a,b in zip(edges,edges[1:]):
            i=np.flatnonzero(ts+3600<a)
            print(source,family,task,fmt(a),len(i),flush=True)
            assert len(i)>=150 and ts[i[-1]]+3600<a
            train=[(int(ts[j]),int(ts[j]+3600),task,'stress',x[j],y[j]) for j in i]
            raw=gold_fit(train,task).encode()
            model=xgb.Booster({'nthread':1})
            model.load_model(bytearray(raw))
            log.append(dict(source=source,family=family,task=task,n=len(i),train_from=fmt(ts[0]),
                last_label_by=fmt(ts[i[-1]]+3600),test_start=fmt(a),end_exclusive=fmt(b),
                hash=hashlib.sha256(raw).hexdigest()))
            for (t,side,X,_),out in zip(vecs,pred):
                mask=(t>=a)&(t<b)
                assert np.isnan(out[mask]).all()
                if mask.any():out[mask]=model.inplace_predict(X[mask])
        for pool,(t,*_),scores in zip(test,vecs,pred):
            assert np.isfinite(scores).all()
            mapping=dict(zip(t,scores))
            for r in pool:
                if task=='entry':r['entry1']=float(mapping[r['t']])
                elif r['review']:r['exit_scores'][1]=float(mapping[r['t']])

def run(source,m,log):
    edges=FOLDS[source]
    start,end=edges[0],edges[-1]
    assert m.index.is_monotonic_increasing and m.index.is_unique and m.index[-1]<end
    f,ss=signals(m)
    b,tags=breaks(m,f,0)
    times=np.unique([e[0] for e in ss+b if e[0]>=start])
    flags=filters(m,times)
    feat=features(m,times)
    first=times[len(times)//2]
    pd.testing.assert_frame_equal(feat.loc[times<first],features(m[m.index<first],times[times<first]))
    attrs=feat.to_dict('index')
    orders=[r for r in ss if r[0]>=start and r[2]<0 and flags.at[r[0],'downM15'] and flags.at[r[0],'downH1']]
    buy=[r for r in b if r[0]>=start and 'F' in tags[r[0]] and flags.at[r[0],'H1']]
    sells=[prepare(m,orders,*cost) for cost in CASES.values()]
    buys=[prepare(m,buy,*cost) for cost in CASES.values()]
    fit(source,'original',m,f,ss,sells,log)
    fit(source,'breakout',m,f,b,buys,log)
    idx=dict(zip(m.index.to_numpy(),range(len(m))))
    prices=m[['o','h','l']].to_numpy()
    width=(1.5*(np.maximum(m.h,m.c.shift())-np.minimum(m.l,m.c.shift())).rolling(14).mean().shift()).to_numpy()
    out={}
    for (name,(mult,_)),ss,bb in zip(CASES.items(),sells,buys):
        sp=m.s.where(m.s>0).ffill().shift().to_numpy()*.01*mult
        rows=[change(r,prepare_path(r,prices,idx,sp,width),'D')[0] for r in ss if r['entry1']>0]+[r for r in bb if r['entry1']>0]
        for r in rows:
            assert start<=r['t'] and r['t']+3600<=end
            r.update(attrs[r['t']])
        out[name]=sorted(rows,key=lambda r:r['t'])
        print(source,name,len(rows),flush=True)
    return out

def main():
    OUT.mkdir(exist_ok=True)
    log=[]
    d=pd.read_pickle(BASE/'warmup.pkl')[0]
    x=tick()
    summer=(x.index>=utc('2024-03-10'))&(x.index<utc('2024-11-03'))
    x.index=x.index-np.where(summer,10800,7200)
    # Only the overlapping part is used to check the time alignment, never for scoring Tickmill.
    overlap=pd.concat([x.c.diff(),d.c.diff()],axis=1).dropna()
    for chunk in [overlap[overlap.index<utc('2024-11-03')],overlap[overlap.index>=utc('2024-11-03')]]:
        corr=chunk.corr().iloc[0,1]
        print('clock alignment',len(chunk),corr,flush=True)
        assert corr>.85
    x=x[x.index<FOLDS['Tickmill'][-1]].copy()
    assert x.index[-1]<d.index[0]
    x.s=x.s.clip(lower=15)
    for label,m in [('Tickmill',x),('Deriv',d)]:
        result=run(label,m,log)
        pd.to_pickle(result,OUT/(label+'.pkl'))
    pd.DataFrame(log).to_csv(OUT/'treinos_2024.csv',index=False)
if __name__=='__main__':main()
