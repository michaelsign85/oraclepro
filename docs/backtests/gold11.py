"""Gold 1.1 - local simulation only. No trading terminal or networking."""
from pathlib import Path
from datetime import datetime,timezone
import ast,base64,gzip,json,math,sys,tempfile,logging
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT/'deployed/pilot/engine'
sys.path.insert(0,str(ENGINE))
from modules.gold_xgb import Trees
P=ROOT.parent/'oracle-backtest-data/gold11'
OUT=ROOT.parent/'quantlab-results/gold-11'
OUT.mkdir(exist_ok=True)
def fmt(t):return datetime.fromtimestamp(int(t),timezone.utc).strftime('%Y-%m-%d %H:%M')
def method(module,name):
    # Load just the pure methods, never import MT5 or instantiate the live engine.
    node=next(x for x in ast.walk(ast.parse((ENGINE/'modules'/module).read_text(encoding='utf-8-sig'))) if isinstance(x,ast.FunctionDef) and x.name==name)
    ctx=dict(pd=pd,np=np,logger=logging.getLogger('offline'))
    exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),node],type_ignores=[])),module,'exec'),ctx)
    return ctx[name]
select=method('automatic_gold.py','_select_strategy')
settings=json.loads((ENGINE/'settings-demo.json').read_bytes())
profile=settings['symbol_strategies']['XAUUSD']
def models():
    entries=json.loads((OUT.parent/'gold-01/features.json').read_bytes())['models']
    exits=json.loads((P/'exits.json').read_bytes())
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'model.json'
        def unpack(i,blob,task):
            path.write_bytes(base64.b64decode(blob))
            return Trees(path,task,trial=bool(i))
        return [[unpack(i,b,task) for i,b in enumerate(blobs)] for blobs,task in [(entries,'entry'),(exits,'exit')]]
def ema(x,n,w):
    # Last EMA calculated over a finite window of w bars, adjust=False.
    a=2/(n+1)
    c=x.ewm(span=n,adjust=False).mean()
    return c+(1-a)**(w-1)*(x-c).shift(w-1)
def signals(m):
    f=res(m,300)
    h=res(m,3600)
    c=f.c
    u,b,l=[ema(c,n,200) for n in (8,21,55)]
    slow=100*(b-l)/l
    fast=100*(u-b)/b
    slope=u-u.shift(3)
    dc=c.diff()
    gain=dc.clip(lower=0).rolling(7).mean()
    loss=(-dc).clip(lower=0).rolling(7).mean()
    rsi=100-100/(1+gain/loss.replace(0,np.finfo(float).eps))
    mid=c.rolling(20).mean()
    bb=(.5+(c-mid)/(4*c.rolling(20).std().replace(0,np.nan))).fillna(.5)
    lo=f.l.rolling(14).min()
    k=((c-lo)*100/(f.h.rolling(14).max()-lo).replace(0,np.nan)).rolling(3).mean().fillna(50)
    macd=u-b
    hist=macd-macd.ewm(span=5,adjust=False).mean()
    step=hist.diff()
    mom=(c-c.shift(10))*100/c.shift(10)
    def vote(sign):
        r=rsi if sign>0 else 100-rsi
        return (np.select([(sign*fast>.008)&(sign*slope>0),sign*fast>0],[.30,.15])
            +.15*(sign*slow>.003)+np.select([r<25,r<35],[.2,.1])
            +np.select([(hist*sign>0)&(step*sign>0),hist*sign>0],[.2,.08])
            +.1*((k<20) if sign>0 else (k>80))+.05*(sign*mom>.05)+.1*((bb<.2) if sign>0 else (bb>.8)))
    net=vote(1)-vote(-1)
    valid=((net>.1)&(bb<=profile['bb_block_buy_pct']))|((net<-.1)&(bb>=profile['bb_block_sell_pct']))
    conf=abs(net)*.8
    ranging=(ema(c,8,50)-ema(c,21,50)).abs()<=c.rolling(50).std()*profile['trend_threshold']
    conf=conf.mask(ranging&(abs(net)>=.25)&(conf<profile['ranging_confidence']),profile['ranging_confidence'])
    atr=(np.maximum(f.h,c.shift())-np.minimum(f.l,c.shift())).rolling(14).mean()
    hr=h.h-h.l
    a,z=ema(h.c,21,100),ema(h.c,55,100)
    strong=abs(a-z)/h.c>.0005
    regime=pd.Series(np.select([hr.rolling(14).mean()>2*hr.rolling(50).mean(),
        (h.c>a)&(a>z)&strong,(h.c<a)&(a<z)&strong],['HIGH_VOLATILITY','TREND_UP','TREND_DOWN'],'RANGE'),index=h.index)
    regime.iloc[:99]=None
    ind=pd.DataFrame(dict(price=c,ema8=u,ema21=b,ema55=l,rsi=rsi.mask((gain+loss)==0,50),atr=atr,
                         macd_hist=hist,macd_hist_prev=hist.shift(),bb_position=bb))
    out=[]
    closes=f.index+300
    for i in np.flatnonzero(valid&(conf>=.20)&(atr>0)):
        t=int(closes[i])
        if i<240 or t%86400<600 or t%86400>85800 or t not in m.index:continue
        reg=regime.get(t//3600*3600-3600)
        if not reg or t-f.index[i-12]!=3900:continue
        side=('BUY' if net.iloc[i]>0 else 'SELL') if conf.iloc[i]>=.40 else None
        strategy,direction,_=select(None,reg,ind.iloc[i].to_dict(),side)
        if direction is None:continue
        stop=2*atr.iloc[i]*(1.2 if reg=='HIGH_VOLATILITY' else 1)*(.8 if strategy=='RANGE_BOUNCE' else 1)
        tp=3*atr.iloc[i]*(.7 if strategy=='RANGE_BOUNCE' else 1)
        out.append((t,i,1 if direction=='BUY' else -1,strategy,round(stop,2),round(tp,2)))
    return f,out
def periods(x):return pd.to_datetime(x.index[[0,-1]],unit='s')
api=json.load(gzip.open(P/'deriv.gz'))
def df(x):return pd.DataFrame(x,columns=['ts','o','h','l','c','v','s']).set_index('ts').sort_index(kind='stable')
def res(x,m):
 return x.groupby(x.index//m*m).agg({'o':'first','h':'max','l':'min','c':'last','v':'sum','s':'min'})
def raw(y):
 x=df(np.frombuffer(gzip.open(P/f'm1-{y}.gz').read(),'<i4').reshape(-1,7).astype('int64'))
 x=x.astype({'o':float,'h':float,'l':float,'c':float})
 x[['o','h','l','c']]/=100
 return x

def market():
    x=pd.concat([raw(y) for y in (2025,2026)])
    m=x[~x.index.duplicated(keep='last')].copy()
    for period,rows in api.items():
        expected=df(rows)
        rebuilt=res(m,int(period)*60)
        assert (rebuilt.loc[expected.index]==expected).all().all()
    # Drop summary records in the archive that have no neighboring minutes.
    m=m[(m.index.to_series().diff()==60)|(m.index.to_series().diff(-1)==-60)]
    return m

def scores(model,x):
    values=np.asarray(x,dtype=np.float32)
    y=np.full(len(x),model.base,dtype=np.float32)
    assert np.isfinite(values).all() and values.shape[1]==43
    for l,r,k,p in model.trees:
        i=np.zeros(len(x),dtype=int)
        l,r,k=map(np.asarray,(l,r,k))
        while (l[i]>=0).any():
            i=np.where(l[i]<0,i,np.where(values[np.arange(len(i)),k[i]]<p[i],l[i],r[i]))
        y+=p[i]
    for j in range(0,len(x),101):assert y[j]==model.score(values[j])
    return y

def vec(arr,i,t,sg,dist,sp,age=0,pnl=0):
    o,h,l,c=arr[i-12:i+1,:4].T
    seq=np.column_stack((sg*np.diff(c)/dist,(h[1:]-l[1:])/dist,sg*(c[1:]-o[1:])/dist))
    angle=2*np.pi*(t%86400)/86400
    return np.r_[seq.ravel(),sg,np.sin(angle),np.cos(angle),np.log(dist),sp/dist,age/600,pnl]

def prepare(m,f,ss,stress):
    entry,leave=models()
    minute=m.to_numpy()
    five=f.to_numpy()
    stamps=m.index.to_numpy()
    spread=m.s.where(m.s>0).ffill().shift().to_numpy()*.01*(1.5 if stress else 1)
    slip=.05 if stress else .02
    props=[]
    vectors=[]
    reviews=[]
    idx=[]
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
        vectors.append(vec(five,i,t,sg,dist,sp))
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
                reviews.append(vec(minute,x-1,t+60*a,sg,dist,sp,60*a,n/dist))
                review=(a,n,s)
                idx.append(len(props))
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
    for b in range(2):
        for r,sc in zip(props,scores(entry[b],vectors)):r['entry'+str(b)]=float(sc)
        for i,sc in zip(idx,scores(leave[b],reviews)):props[i]['exit_scores'][b]=float(sc)
    print('stress',stress,len(props),'incomplete',gaps,'reviews',len(reviews),flush=True)
    return props

def generate():
    m=market()
    f,ss=signals(m)
    print('minutes',len(m),'proposals',len(ss),flush=True)
    for stress in (False,True):
        ps=prepare(m,f,ss,stress)
        pd.to_pickle(ps,P/f'props{int(stress)}.pkl')
