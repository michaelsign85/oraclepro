"""XAU gen 1.2. Offline only. Freeze all samples before each quarterly fit."""
from pathlib import Path
import hashlib,sys
import numpy as np
import pandas as pd
from gold11 import ROOT,OUT as REF,P,fmt,res
OUT=REF.parent/'gold-12'
sys.path.append(str(P.parent/'ouro-models-libs'))
sys.path.insert(0,str(ROOT))
from shadow.market_models import gold_fit
import xgboost as xgb

def vectors(m,f,ps,task):
    # Vectorized equivalent of gold11.vec using only closed bars.
    isexit=task=='exit'
    pool=[r for r in ps if not isexit or r['review']]
    t=np.array([r['t'] for r in pool])
    side=np.array([r['sg'] for r in pool])
    size=np.array([r['dist'] for r in pool])
    sp=np.array([r['sp'] for r in pool])
    net=np.array([r['n'] for r in pool])
    age=np.zeros_like(t)
    pnl=np.zeros(len(t))
    if isexit:
        age=np.array([r['review'][0]*60 for r in pool])
        pnl=np.array([r['review'][1] for r in pool])/size
    at=t+age
    frame=m if isexit else f
    a=frame.index.to_numpy()
    idx=np.searchsorted(a,at)
    assert min(idx)>=13 and np.all(a[idx-1]+(60 if isexit else 300)==at)
    o,h,l,c=frame[['o','h','l','c']].to_numpy()[idx[:,None]-np.arange(13,0,-1)].transpose(2,0,1)
    seq=np.stack([side[:,None]*np.diff(c), (h-l)[:,1:], side[:,None]*(c-o)[:,1:]],axis=2)
    angle=2*np.pi*(at%86400)/86400
    x=np.column_stack([seq.reshape(len(t),36)/size[:,None],side,np.sin(angle),np.cos(angle),np.log(size),sp/size,age/600,pnl])
    y=pnl-net/size if isexit else net/size
    assert np.isfinite(x).all() and np.isfinite(y).all()
    return t,side,x.astype('float32'),y

def flags(m,t):
    flags={}
    for name,step in [('M15',900),('H1',3600),('H4',14400),('D1',86400)]:
        b=res(m,step)
        if name=='D1':
            b=b.loc[m.groupby(m.index//step*step).size()>=360]
        c=b.c
        fast=c.ewm(span=21,adjust=False).mean()
        slow=c.ewm(span=55,adjust=False).mean()
        k=np.searchsorted(b.index.to_numpy()+step,t,side='right')-1
        assert min(k)>=54 and np.all(b.index.to_numpy()[k]+step<=t)
        flags[name]=((c<fast)&(fast<slow)).to_numpy()[k]
    b=res(m,300)
    up=b.h.diff()
    down=-b.l.diff()
    w=lambda series:series.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    tr=w(np.maximum(b.h,b.c.shift())-np.minimum(b.l,b.c.shift()))
    plus=100*w(up.where((up>0)&(up>down),0.))/tr
    minus=100*w(down.where((down>0)&(down>up),0.))/tr
    adx=w(100*(plus-minus).abs()/(plus+minus))
    flags['ADX']=(adx.diff()>0).loc[t-300].to_numpy()
    return pd.DataFrame(dict(t=t,**flags)).set_index('t')

def main():
    wm,wf,wp=pd.read_pickle(OUT/'warmup.pkl')
    m,f,_=pd.read_pickle(P/'local_cache.pkl')
    rows=[pd.read_pickle(P/f'props{i}.pkl') for i in [0,1]]
    common=flags(pd.concat([wm,m]),np.unique([r['t'] for ps in rows for r in ps]))
    quarters=pd.date_range('2025-01-01','2027-01-01',freq='QS',tz='UTC').as_unit('s').asi8
    audit=[]
    forecasts=[common.loc[[r['t'] for r in ps]].copy() for ps in rows]
    for task in ['entry','exit']:
        v=[vectors(m,f,ps,task) for ps in rows]
        warm=vectors(wm,wf,wp,task)
        ts,side,x,y=[np.concatenate([w,z]) for w,z in zip(warm,v[1])]
        assert np.all(np.diff(ts)>0)
        for kind in ['pooled','separate']:
            out=[np.full(len(item[0]),np.nan) for item in v]
            for start,stop in zip(quarters,quarters[1:]):
                for sign in ([0] if kind=='pooled' else [1,-1]):
                    # Conservative one-hour maturity horizon even on early exits.
                    k=np.flatnonzero((ts+3600<start)&((side==sign) if sign else True))
                    assert len(k)>=150 and ts[k[-1]]+3600<start
                    train=[(int(ts[i]),int(ts[i]+3600),task,'stress',x[i],y[i]) for i in k]
                    raw=gold_fit(train,task).encode()
                    booster=xgb.Booster({'nthread':1})
                    booster.load_model(bytearray(raw))
                    audit.append(dict(train_from=fmt(ts[k[0]]),last_label_by=fmt(ts[k[-1]]+3600),
                        test_start=fmt(start),end_exclusive=fmt(stop),task=task,side=sign,
                        n=len(k),hash=hashlib.sha256(raw).hexdigest(),xgboost=xgb.__version__))
                    for i,(t,s,features,_) in enumerate(v):
                        q=(t>=start)&(t<stop)&((s==sign) if sign else True)
                        assert np.isnan(out[i][q]).all()
                        if q.any():out[i][q]=booster.inplace_predict(features[q])
            for dst,(t,_,_,_),pred in zip(forecasts,v,out):
                assert np.isfinite(pred).all()
                dst[kind+'_'+task]=pd.Series(pred,index=t)
            print(task,kind,'ok',flush=True)
    pd.DataFrame(audit).to_csv(OUT/'treinos.csv',index=False)
    for i,z in enumerate(forecasts):
        z.to_csv(OUT/f'sinais{i}.csv')
    print(len(audit),'fits done',flush=True)
if __name__=='__main__':main()
