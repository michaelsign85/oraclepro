"""Offline BTCUSD features. The high/low of the current ten seconds is NEVER a decision input."""
import os
import sys
import json
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.signal import lfilter

import btc_stop_compare as ref

OUT = ref.WORK/'gen519-btc'
OUT.mkdir(exist_ok=True)
MODEL = ref.HISTORY/'replay-ouro/pilot/engine/models/lstm_crypto.keras'


def ema(v,n):
    a=2./(n+1)
    return lfilter([a],[1,a-1],v,axis=1,zi=v[:,:1]*(1-a))[0]


def roll(x,n):
    s=np.cumsum(x,axis=1)
    s[:,n:]-=s[:,:-n].copy()
    return s/n


def indicators(c,hi,lo):
    dx=np.diff(c,axis=1,prepend=c[:,:1])
    gain,loss=roll(dx.clip(min=0),7),roll((-dx).clip(min=0),7)
    rsi=100-100/(1+gain/np.maximum(loss,np.finfo(float).eps))
    macd=ema(c,8)-ema(c,21)
    hist=macd-ema(macd,5)
    return rsi,macd,hist,loss


def stochastic(c,h,l,n):
    win=np.lib.stride_tricks.sliding_window_view
    high=win(h,n,axis=1).max(-1)
    low=win(l,n,axis=1).min(-1)
    v=(c[:,n-1:]-low)/np.where(high==low,np.nan,high-low)*100
    return np.nan_to_num(win(v,3,axis=1).mean(-1),nan=50.)


def votes(c,h,l,rsi,hist,crypto):
    # _check_early_exit calls _technical_signal without symbol_strategy.
    fast,mid,slow=(10,25,60) if crypto else (5,13,34)
    os1,os2,ob1,ob2=(22,35,78,65) if crypto else (28,38,72,62)
    d=12 if crypto else 8
    impulse,filt,threshold,netlimit=(.015,.006,.10,.15) if crypto else (.005,.002,.03,.08)
    c=c[:,19:]
    ef=ema(c,fast)
    a=ef[:,-1]; b=ema(c,mid)[:,-1]; z=ema(c,slow)[:,-1]
    cross=(a-b)/b*100
    cross2=(b-z)/z*100
    r=rsi[:,-1]; m=hist[:,-1]; m0=hist[:,-2]
    k=stochastic(c[:,-16:],h[:,-16:],l[:,-16:],14 if crypto else 8)[:,-1]
    mom=(c[:,-1]-c[:,-1-d])/c[:,-1-d]*100
    mean=c[:,-20:].mean(1); std=c[:,-20:].std(1,ddof=1)
    bb=.5+(c[:,-1]-mean)/np.where(std>0,4*std,np.inf)
    def side(s):
        v=np.where((s*cross>impulse)&(s*(a-ef[:,-4])>0),.30,np.where(s*cross>0,.15,0.))
        v+=.15*(s*cross2>filt)
        v+=np.where(r<os1,.20,np.where(r<os2,.10,0.)) if s>0 else np.where(r>ob1,.20,np.where(r>ob2,.10,0.))
        v+=np.where((s*m>0)&(s*(m-m0)>0),.20,np.where(s*m>0,.08,0.))
        v+=.10*((k<(20 if crypto else 25)) if s>0 else (k>(80 if crypto else 75)))
        v+=.05*(s*mom>threshold)
        v+=.10*((bb<.2) if s>0 else (bb>.8))
        return v
    net=side(1)-side(-1)
    blocked=((net>netlimit)&(bb>(.85 if crypto else .88)))|((net< -netlimit)&(bb<(.15 if crypto else .12)))
    net[blocked]=0
    return np.where(abs(net)>netlimit,np.sign(net),0),abs(net)


def source():
    ticks=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    raw=ref.read_ticks([ref.WORK/'gen519-pre-M5.txt'])
    archive=ref.load(ref.HISTORY/'gen55-deriv-m1-m5.json.gz')['M5']
    old=np.array(archive['rows'])
    assert (old[:,7]==0).all()
    # Distinct M5s, with prehistory before each evaluation window.
    bars={int(a[0]):a[2:6]/1000 for a in raw}
    bars.update({int(a[0]):a[1:5] for a in old})
    t=ticks[:,0]
    group=t//300*300
    starts=np.r_[0,np.where(np.diff(group)!=0)[0]+1]
    ends=np.r_[starts[1:],len(t)]
    cur=np.empty((len(t),3))
    for i,j in zip(starts,ends):
        chunk=ticks[i:j,2:6]/1000
        h=np.maximum.accumulate(chunk[:,1])
        l=np.minimum.accumulate(chunk[:,2])
        cur[i:j,0]=chunk[:,0]
        cur[i:j,1]=np.maximum(chunk[:,0],np.r_[chunk[0,0],h[:-1]])
        cur[i:j,2]=np.minimum(chunk[:,0],np.r_[chunk[0,0],l[:-1]])
        full=np.array([chunk[0,0],h[-1],l[-1],chunk[-1,-1]])
        bars[group[i]]=full
    bt=np.array(sorted(bars))
    candles=np.array([bars[x] for x in bt])
    idx=np.searchsorted(bt,group)
    assert min(idx)>=499
    span=group-bt[idx-499]
    print('M5 count, max lookback hours',len(bt),span.max()/3600,flush=True)
    assert max(span)<=45*3600
    return t,starts,idx,cur,candles


def window(idx,cur,bars,n):
    prev=bars[idx[:,None]+np.arange(1-n,0)]
    return tuple(np.column_stack([prev[:,:,i],cur[:,k]]) for k,i in enumerate([3,1,2]))


def fast(c,h,l):
    rsi,macd,hist,loss=indicators(c,h,l)
    tech,strength=votes(c,h,l,rsi,hist,False)
    r=np.where(loss[:,-1]==0,50,rsi[:,-1])
    r0=np.where(loss[:,-3]==0,50,rsi[:,-3])
    ranges=h-l
    mean=c[:,-20:].mean(1); std=c[:,-20:].std(1,ddof=1)
    return np.column_stack([ranges[:,-20:].mean(1),ranges[:,-14:].mean(1),c[:,-1],
        h[:,-1],l[:,-1],mean+2*std,mean-2*std,r,r0,macd[:,-1],hist[:,-1],hist[:,-2],
        tech,strength,rsi[:,-1],rsi[:,-3],hist[:,-3]])


def neural(c,h,l):
    rsi,macd,hist,_=indicators(c,h,l)
    direction,strength=votes(c,h,l,rsi,hist,True)
    last=c[:,-50:]
    ranging=abs(ema(last,10)[:,-1]-ema(last,25)[:,-1])<=.12*last.std(1,ddof=1)
    tr=h-l
    tr[:,1:]=np.maximum(tr[:,1:],np.maximum(abs(h[:,1:]-c[:,:-1]),abs(l[:,1:]-c[:,:-1])))
    atr=roll(tr,14)
    windows=np.lib.stride_tricks.sliding_window_view(c,20,axis=1)
    mean=windows.mean(-1); std=windows.std(-1,ddof=1)
    bb=np.clip(.5+(c[:,19:]-mean)/np.where(std>0,4*std,np.inf),0,1)
    features=[c,h,l,np.zeros_like(c),atr,rsi,macd,hist,bb,stochastic(c,h,l,14),
              (c[:,10:]/c[:,:-10]-1)*100]
    seq=[]
    for v in features:
        # Same 481-row min/max as original M5. create_sequences excludes the developing bar.
        v=v[:,-481:]
        low=v.min(1,keepdims=True); span=v.max(1,keepdims=True)-low
        seq.append((v[:,-61:-1]-low)/np.where(span>0,span,1))
    return np.stack(seq,axis=-1).astype('float32'),np.column_stack([direction,strength,ranging])


def combine(prob,ctx):
    direction,strength,ranging=ctx.T
    v=np.where(prob>.53,1,np.where(prob<.47,-1,0))
    conf=abs(prob-.5)*2
    agree=(v==direction)&(v!=0)
    strong=(v!=0)&(conf>=.4)
    allowed=(direction!=0)&(strength>=.15)&~((v*direction<0)&(strength<.50))
    score=np.where(agree,np.minimum(1.,conf+strength*.5),
          np.where(strong,np.where(direction==0,conf,0),np.where(allowed,strength*.8,0)))
    final=np.where(agree|strong,v,direction)
    # A directional technical vote below .15 cannot pass the .40 crypto threshold.
    ok=np.where(ranging>0,(score>=.48)|((score>0)&(strength>=.25)),score>=.4)
    return np.where(ok,final,0)


def prepare():
    t,starts,idx,cur,bars=source()
    easy=[]
    for i in range(0,len(t),4096):
        k=slice(i,i+4096)
        easy.append(fast(*window(idx[k],cur[k],bars,60)))
    fast_data=np.vstack(easy)
    assert np.isfinite(fast_data).all()
    np.save(OUT/'technical.npy',fast_data)
    print('technical',fast_data.shape,flush=True)
    os.environ['TF_CPP_MIN_LOG_LEVEL']='3'
    os.environ['TF_NUM_INTRAOP_THREADS']='3'
    os.environ['TF_NUM_INTEROP_THREADS']='1'
    from tensorflow import keras
    model=keras.models.load_model(MODEL,compile=False)
    probs=[]; signals=[]
    for i in range(0,len(starts),384):
        k=starts[i:i+384]
        x,params=neural(*window(idx[k],cur[k],bars,500))
        probs.append(model(x,training=False).numpy().reshape(-1))
        signals.append(params)
    pred=np.concatenate(probs).astype(float)
    assert np.isfinite(pred).all()
    response=combine(pred,np.vstack(signals))
    aira=np.zeros(len(t))
    aira[starts]=response
    np.savez(OUT/'network.npz',t=t,aira=aira,starts=starts,pred=pred,ctx=np.vstack(signals))
    print('model',sha256(MODEL.read_bytes()).hexdigest(),'M5',len(starts),np.unique(response,return_counts=True))


if __name__=='__main__':
    prepare()
