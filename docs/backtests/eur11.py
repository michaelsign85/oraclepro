"""EURUSD 1.1 | offline-only M1 execution and 8 quarterly forward tests."""
from eur11_data import *
import sys
sys.path.append(str(DATA/'ouro-models-libs'))
from xgboost import XGBRegressor
from shadow.alpha_hunter import signals
from eur11_cnn import forex_features

def ema(c,n,w):
    z=c.ewm(span=n,adjust=False).mean()
    return z+(1-2/(n+1))**(w-1)*(c-z).shift(w-1)

def trend(d,step,k,fast,slow,t):
    a=ema(d.c,fast,k)
    gap=(a-ema(d.c,slow,k))/d.c
    slope=a-ema(d.c,fast,k-2).shift(2)
    sign=np.select([(gap>.00015)&(slope>0),(gap<-.00015)&(slope<0)],[1,-1])
    return pd.Series(sign,index=d.index+step).reindex(t,method='ffill').fillna(0)

def feature_table(m,f):
    x=forex_features(dict(columns='time open high low close tick_volume spread real_volume'.split(),rows=f.reset_index().to_numpy()))[0]
    x.index=x.index.astype('int64')
    r=x.rsi.reindex(f.index)
    hist=x.macd_hist.reindex(f.index)
    atr=x.atr.reindex(f.index)
    c=f.c
    a,b,g=[ema(c,n,481) for n in (5,13,34)]
    fast=(a-b)/b*100
    slow=(b-g)/g*100
    lo=f.l.rolling(8).min()
    stoch=((c-lo)/(f.h.rolling(8).max()-lo)*100).rolling(3).mean()
    mom=c.pct_change(8)*100
    mid=c.rolling(20).mean()
    bb=.5+(c-mid)/(4*c.rolling(20).std())
    def vote(s):
        z=r if s==1 else 100-r
        return (np.select([(s*fast>.005)&(s*a.diff(3)>0),s*fast>0],[.30,.15])+.15*(s*slow>.002)
                +np.select([z<28,z<38],[.2,.1])+np.select([(hist*s>0)&(hist.diff()*s>0),hist*s>0],[.20,.08])
                +.10*((stoch-50)*s< -25)+.05*(mom*s>.03)+.10*((bb-.5)*s<-.30))
    net=vote(1)-vote(-1)
    blocked=((net>.08)&(bb>.88))|((net<-.08)&(bb<.12))
    net=net.mask(blocked,0)
    tr=(ema(c,5,50)-ema(c,13,50)).abs()>.15*c.rolling(50).std()
    d=pd.DataFrame(dict(atr=atr,net=net,bb=bb,tr=tr,r=r,hist=hist,fast=fast,slow=slow,stoch=stoch,
                        mom=mom,macdh=hist/atr,body=(c-f.o)/atr,width=(f.h-f.l)/atr,
                        vol=atr/atr.rolling(288).mean(),tick=f.v/f.v.rolling(48).mean(),
                        farlow=(c-f.l.rolling(10).min())/atr,farhigh=(f.h.rolling(10).max()-c)/atr))
    d.index+=300
    q=res(m,900)
    d['h1']=trend(res(m,3600),3600,100,20,50,d.index)
    d['m15']=trend(q,900,60,8,21,d.index)
    d['hour']=d.index%86400/3600
    d['dow']=pd.to_datetime(d.index,unit='s').dayofweek
    d['spr']=m.s.reindex(d.index-60).to_numpy().clip(8)
    return d.replace([np.inf,-np.inf],np.nan),q

def eligible(t):
    return (t%86400>=7200)&(t%86400<=19*3600)&(t+3600<=END)

def candidates(m,f,d,q,s,pred,alpha):
    # t = first eligible open, stop and target in points measured from fill.
    tech=np.sign(d.net)*(d.net.abs()>.08)
    strength=d.net.abs()
    ok=eligible(d.index)&d.index.isin(m.index)&d.spr.notna()&d.atr.gt(0)
    higher=(d.h1*s>0)|((d.h1==0)&(d.m15*s>=0))|(((d.r-50)*s<=-15)&~((d.h1*s<0)&(d.m15*s<0)))
    gate=ok&d.tr&higher&(s*d['hist']>0)&((d.bb-.5)*s<=.35)
    pool={}
    for key,p in [('A',pred.reindex(d.index)),('B',pd.Series(.5,index=d.index))]:
        nn=np.sign(p-.5)*((p-.5).abs()>.03)
        conf=(p-.5).abs()*2
        good=((nn==s)&(((tech==s)&(conf+.5*strength>=.35))|((tech==0)&(conf>=.35))))|((nn==0)&(tech==s)&(.8*strength>=.35))
        mask=gate&good
        stop=d.atr*1.8*1e5
        take=d.atr*3*(.9+.3*((p-.5).abs()*.8+.6*strength))*1e5
        pool[key]=[(int(t),a,b) for t,a,b in zip(d.index[mask],stop[mask],take[mask])]
        if key=='B': # identical opportunities and exits for C, adding only an EV filter
            pool['C']=pool[key].copy()
    pool['D']=[(int(f.index[i]),atr*1.5e5,atr*3e5) for i,atr in alpha['Tendência',s,8]
               if d.h1.get(f.index[i],0)==s]
    line=(q.h.rolling(20).max() if s>0 else q.l.rolling(20).min()).shift()
    crosses=((q.c-line)*s>0)&((q.o-line)*s<=0)
    ret={}
    op,hi,lo,cl=[m[k].to_numpy() for k in 'ohlc']
    for a,l in line[crosses].items():
        if a<FOLDS[0]-7200:continue
        for w in range(1,5):
            start=a+w*900
            if start not in q.index or s*(q.at[start,'c']-l)<=0:break
            if q.at[start,'l']<=l<=q.at[start,'h']:break
        else:continue
        if start not in q.index or s*(q.at[start,'c']-l)<=0:continue
        i=m.index.searchsorted(start)
        for j in range(i+15,min(i+20,len(m)-1)):
            if m.index[j]!=start+(j-i)*60 or (cl[j]-l)*s<=0:break
            if (cl[j]-op[j])*s>0 and (cl[j]-(hi[j-1] if s>0 else lo[j-1]))*s>0:
                edge=lo[i:j+1].min() if s>0 else hi[i:j+1].max()
                ret[int(m.index[j]+60)]=edge*1e5-s
                break
    pool['E']=[(k,None,v) for k,v in sorted(ret.items())]
    edge=(f.l.rolling(10).min() if s>0 else f.h.rolling(10).max())*1e5-s
    edge.index+=300
    mask=ok&~d.tr&((d.bb.shift(1)-.5)*s<=-.5)&((d.bb-.5)*s>-.5)&((d.r-50)*s<=-10)&(s*d.body>0)
    pool['F']=[(int(t),None,e) for t,e in edge[mask].items()]
    return {k:[row for row in rows if eligible(row[0]) and row[0] in m.index and row[0]-60 in m.index] for k,rows in pool.items()}

class Market:
    def __init__(self,m,stress):
        self.t=m.index.to_numpy()
        self.o,self.h,self.l,self.c=[np.rint(m[k].to_numpy()*1e5).astype(int) for k in 'ohlc']
        self.sp=np.ceil(m.s.shift().fillna(8).clip(lower=8).to_numpy()*(1.5 if stress else 1.)).astype(int)
        self.slip=3 if stress else 1

    def sim(self,s,row):
        t,distance,reward=row
        i=self.t.searchsorted(t)
        sp=self.sp[i]
        slip=self.slip
        entry=self.o[i]+(sp if s>0 else 0)+s*slip
        # Stops are measured from execution. Structure for shorts is chart bid plus spread.
        if distance is None:
            sl=round(reward)+(sp if s<0 else 0)
            distance=s*(entry-sl)
            if distance<=0:return
            reward=2*distance
        st=max(round(distance),22+sp+slip)
        tp=round(reward) if row[1] is not None else 2*st
        if tp<22 or (row[1] is not None and tp<1.2*st):return
        end=self.t.searchsorted(t+3600)
        if end==len(self.t):end-=1
        last=end if self.t[end]<t+3600 else end-1
        a=slice(i,last+1)
        ask=0 if s==1 else self.sp[a]
        bad=(self.l[a] if s==1 else self.h[a])+ask
        good=(self.h[a] if s==1 else self.l[a])+ask
        stop=(bad-entry)*s<=-st
        target=(good-entry)*s>=tp
        hit=stop|target
        tie=False
        if hit.any():
            k=int(hit.argmax())
            j=i+k
            first=s*(self.o[j]+(self.sp[j] if s<0 else 0)-entry)
            tie=bool(stop[k] and target[k] and -st<first<tp)
            if first>=tp or (not stop[k] and first>-st):
                net=tp
                reason='TP'
            else:
                net=min(first,-st)-slip
                reason='SL'
        else:
            j=last
            reason='60min'
            net=s*(self.c[j]+(self.sp[j] if s<0 else 0)-entry)-slip
        # Total attribution against midquotes, no second deduction.
        cost=(sp+self.sp[j])/2+slip*(1+(reason!='TP'))
        path=(self.c[i:j]+(self.sp[i:j] if s<0 else 0)-entry)*s-slip
        return (t,int(self.t[j]+60),st+slip,net,cost,reason,tie,path,entry,st,tp)

def model_filter(d,market,s,rows,training):
    # Base execution is the supervised outcome, only completed earlier labels.
    sims=[r for row in rows if (r:=market.sim(s,row)) is not None]
    x=d.loc[[r[0] for r in sims]].astype(float)
    y=np.array([r[3]/r[2] for r in sims])
    end=np.array([r[1] for r in sims])
    keep=set()
    for a,b in zip(FOLDS,FOLDS[1:]):
        tr=(end<a)&(x.index+3600<a)
        test=(x.index>=a)&(x.index<b)
        assert tr.sum()>100 and end[tr].max()<a
        reg=XGBRegressor(n_estimators=80,learning_rate=.04,max_depth=3,min_child_weight=30,
                         reg_lambda=10,subsample=.85,colsample_bytree=.85,random_state=1101,n_jobs=3,tree_method='hist')
        reg.fit(x.loc[tr],y[tr])
        ev=reg.predict(x.loc[test])
        keep.update(x.index[test][ev>0])
        training.append([s,fmt(a),fmt(x.index[tr].min()),fmt(end[tr].max()),tr.sum(),test.sum(),(ev>0).sum(),y[tr].mean()])
    return [r for r in rows if r[0] in keep]

def run(market,s,rows,key,year,cost,trades,summary,quarter):
    side='BUY' if s>0 else 'SELL'
    equity=10000.
    base=len(trades)
    start=FOLDS[4*(year-2025)]
    finish=FOLDS[4*(year-2024)]
    day=-1
    free=losses=0
    points=[equity]
    paths=[[] for _ in range(4)]
    for t,dist,reward in rows:
        if not start<=t<finish or t<free:continue
        if day!=t//86400:
            day=t//86400
            opening=equity
        if equity<=.97*opening:continue
        r=market.sim(s,(t,dist,reward))
        if r is None:continue
        _,exit_,risk,net,fee,reason,tie,path,entry,sl,tp=r
        lot=min(50.,np.floor(equity*.5/risk)/100)
        if lot<.01:continue
        assert risk*lot<=equity*.005+1e-8 and exit_<=t+3600
        part=paths[int(np.searchsorted(FOLDS,t,side='right')-1)%4]
        if not part:part.append(equity)
        part.extend(equity+path*lot)
        points.extend(equity+path*lot)
        equity=round(equity+net*lot,6)
        points.append(equity)
        part.append(equity)
        losses=losses+1 if net<0 else 0
        free=max(exit_,t+60*(60 if losses>=3 else 30 if losses else 15))
        trades.append(dict(ano=year,cenario=cost,modelo=key,lado=side,entrada=fmt(t),saida=fmt(exit_),preco=entry/1e5,
                           risco=risk*lot,lote=lot,sl_pts=sl,tp_pts=tp,motivo=reason,ambiguo=tie,
                           bruto=(net+fee)*lot,custo=fee*lot,liquido=net*lot,saldo=equity))
    closed=trades[base:]
    def stat(rows,curve):
        peak=np.maximum.accumulate(curve)
        y=np.array([r['liquido'] for r in rows])
        return dict(ano=year,cenario=cost,modelo=key,lado=side,n=len(rows),ganhos=int((y>0).sum()),bruto=sum(r['bruto'] for r in rows),
                    custos=sum(r['custo'] for r in rows),liquido=y.sum(),dd_usd=max(peak-curve),dd_pct=max((peak-curve)/peak)*100)
    summary.append(stat(closed,points))
    for k in range(4):
        sub=[r for r in closed if (int(r['entrada'][5:7])-1)//3==k]
        curve=paths[k] or [10000.+sum(r['liquido'] for r in closed if (int(r['entrada'][5:7])-1)//3<k)]
        quarter.append(dict(trimestre=k+1,**stat(sub,curve)))

def main():
    m,f=pd.read_pickle(P/'cache.pkl')
    d,q=feature_table(m,f)
    alpha=signals(f.reset_index()[['t','o','h','l','c','s']].values.tolist(),'M15',FOLDS[0])
    markets={'base':Market(m,False),'alto':Market(m,True)}
    trades,summary,quarter,training=[],[],[],[]
    pre='--pre' in sys.argv
    pred=pd.Series(dtype=float) if pre else pd.read_pickle(P/'pred.pkl')
    for s in (1,-1):
        pool=candidates(m,f,d,q,s,pred,alpha)
        if pre:pool.pop('A')
        pool['C']=model_filter(d,markets['base'],s,pool['C'],training)
        print(s,{k:len(v) for k,v in pool.items()},flush=True)
        for key,rows in pool.items():
            for cost,market in markets.items():
                for year in [2025,2026]:
                    run(market,s,rows,key,year,cost,trades,summary,quarter)
    folder=P if pre else OUT
    for key,items in [('operacoes',trades),('anual',summary),('trimestral',quarter)]:
        df=pd.DataFrame(items)
        df.to_csv(folder/(key+'.csv'),index=False,float_format='%.6f')
    pd.DataFrame(training,columns='lado teste inicio fim_rotulo treino elegiveis aprovados media_R'.split()).to_csv(folder/'treino_c.csv',index=False)
    print(pd.DataFrame(summary).query("cenario=='base'").round(2).to_string(index=False))
if __name__=='__main__':main()
