"""XAU Gen 1.8. Offline reconstruction of the three execution scenarios."""
import hashlib
import numpy as np
import pandas as pd
from gold17 import BASE,P,OUT as PREV,GEN14,change,prepare_path
from gold14_portfolio import filters
from gold14_fit import signals,FIRST
from gold12_fit import vectors,gold_fit,xgb

OUT=PREV.parent/'gold-18'
OUT.mkdir(exist_ok=True)
CASES={'Base':(1,.02),'Alto':(1.5,.05),'Extremo':(2,.10)}

# Same M1 execution conventions as gold11.prepare, without helper-model predictions.
def prepare(m,ss,mult,slip):
    minute=m.to_numpy()
    stamps=m.index.to_numpy()
    spread=m.s.where(m.s>0).ffill().shift().to_numpy()*.01*mult
    props=[]
    gaps=0
    for t,i,sg,setup,st,tp in ss:
        if 20*3600<=t%86400<23*3600:continue
        j=np.searchsorted(stamps,t)
        if j+59>=len(m) or stamps[j+59]-t!=3540 or stamps[j-1]!=t-60:
            gaps+=1
            continue
        sp=spread[j]
        if not 0<sp<=.450000001:continue
        bid=minute[j,0]
        q=bid+(sp if sg==1 else 0)
        stop=q-sg*st
        target=q+sg*tp
        price=q+sg*slip
        dist=abs(price-stop)
        if st<=sp or dist<=0:continue
        marks=[]
        review=None
        for a in range(60):
            x=j+a
            s=spread[x]
            o,h,l,c=minute[x,:4]+(s if sg<0 else 0.)
            stop_hit=l<=stop if sg==1 else h>=stop
            target_hit=h>=target if sg==1 else l<=target
            gap_sl=sg*(o-stop)<=0
            gap_tp=sg*(o-target)>=0
            # At the open, server-side stops and limits precede an early exit.
            if not gap_sl and not gap_tp and 3<=a<10 and review is None and sg*(o-price)<0:
                n=sg*(o-price)-slip
                review=(a,n,s)
            if gap_tp or (target_hit and not stop_hit):
                final=target
                reason='TP'
                break
            if stop_hit:
                final=(o if gap_sl else stop)-sg*slip
                reason='SL' if not target_hit or gap_sl else 'SL_duplo'
                break
            if a==59:
                final=c-sg*slip
                reason='60m'
                break
            marks.append(sg*(c-price))
        props.append(dict(t=t,sg=sg,setup=setup,sp=sp,price=price,dist=dist,stop=stop,target=target,
            review=review,marks=np.asarray(marks),n=sg*(final-price),s=s,reason=reason,mins=a+1,
            exit_scores=[None,None],slip=slip))
    return props

def score(family,m,f,wm,wf,wp,history,pools,audit):
    for task in ['entry','exit']:
        warm=vectors(wm,wf,wp,task)
        src=vectors(m,f,history,task)
        ts,side,x,y=[np.concatenate([w,z]) for w,z in zip(warm,src)]
        assert np.all(np.diff(ts)>0)
        vv=[vectors(m,f,pool,task) for pool in pools]
        predictions=[np.full(len(v[0]),np.nan) for v in vv]
        folds=audit[(audit.family==family)&(audit.task==task)]
        assert len(folds)==8
        for row in folds.itertuples():
            start,end=[int(pd.Timestamp(u,tz='UTC').timestamp()) for u in (row.test_start,row.end_exclusive)]
            k=np.flatnonzero(ts+3600<start)
            assert len(k)==row.n and ts[k[-1]]+3600<start
            train=[(int(ts[i]),int(ts[i]+3600),task,'stress',x[i],y[i]) for i in k]
            raw=gold_fit(train,task).encode()
            assert hashlib.sha256(raw).hexdigest()==row.hash, (family,task,start)
            model=xgb.Booster({'nthread':1})
            model.load_model(bytearray(raw))
            for (t,_,a,_),pred in zip(vv,predictions):
                idx=(t>=start)&(t<end)
                assert np.isnan(pred[idx]).all()
                if idx.any():pred[idx]=model.inplace_predict(a[idx])
        for pool,pred,(t,*_) in zip(pools,predictions,vv):
            assert np.isfinite(pred).all()
            by_time=dict(zip(t,pred))
            for r in pool:
                if task=='entry':r['entry1']=float(by_time[r['t']])
                elif r['review']:r['exit_scores'][1]=float(by_time[r['t']])
        print(family,task,'8 hashes OK',flush=True)

def main():
    m,f,ss=pd.read_pickle(P/'local_cache.pkl')
    wm,wf,wp=pd.read_pickle(BASE/'warmup.pkl')
    audit=pd.read_csv(PREV/'treinos.csv')
    assert len(audit)==32 and (audit.last_label_by<audit.test_start).all()
    b,tags=signals(m,f,FIRST)
    flags=filters(pd.concat([wm,m]),np.unique([r[0] for r in ss+b]))
    modes=list(CASES.values())
    sells=[prepare(m,[r for r in ss if r[2]<0 and flags.at[r[0],'downM15'] and flags.at[r[0],'downH1']],*mode) for mode in modes]
    buys=[prepare(m,[r for r in b if 'F' in tags[r[0]] and flags.at[r[0],'H1']],*mode) for mode in modes]
    score('original',m,f,wm,wf,wp,pd.read_pickle(P/'props1.pkl'),sells,audit)
    warm=prepare(wm,signals(wm,wf,0)[0],1.5,.05)
    score('breakout',m,f,wm,wf,warm,pd.read_pickle(GEN14/'breaks1.pkl'),buys,audit)
    idx=dict(zip(m.index.to_numpy(),range(len(m))))
    prices=m[['o','h','l']].to_numpy()
    width=(1.5*(np.maximum(m.h,m.c.shift())-np.minimum(m.l,m.c.shift())).rolling(14).mean().shift()).to_numpy()
    cases={}
    for (name,(mult,_)),ss,bb in zip(CASES.items(),sells,buys):
        sp=m.s.where(m.s>0).ffill().shift().to_numpy()*.01*mult
        a=[change(r,prepare_path(r,prices,idx,sp,width),'D')[0] for r in ss if r['entry1']>0]
        c=[r for r in bb if r['entry1']>0]
        cases[name]=sorted(a+c,key=lambda r:r['t'])
        print(name,len(a),len(c),flush=True)
    audit.to_csv(OUT/'treinos.csv',index=False)
    pd.to_pickle(cases,OUT/'candidatos.pkl')
if __name__=='__main__':main()
