"""Gen 1.20. London BUY variants. Standalone local experiment, no trading APIs."""
from eur113 import (P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,pd,np,draw,
                    CASES,REF,frame,signals,order,protect,roll,early_cuts,OUT as PREV)
from eur116 import trailing
OUT=REF.parent/'eurusd-120'
OUT.mkdir(exist_ok=True)
from xgboost import XGBRegressor
from bisect import bisect_right
from eur119 import baseline, tickdata as read_tick
import eur119
TESTS=['Referência','Regime D1','Expansão M15','Qualidade M15','Rejeição M1','Eficiência M15','XGBoost EV']
PARENTS=['B','BD6']
RULES={base+'-'+str(k):TESTS[k] for base in PARENTS for k in range(7)}
BE={k:1.25 if k.startswith('BD6') else 1. for k in RULES}
FEATURES=['dtrend','dslope','expansion','body','location','distance','hold','er','ratio',
          'vol_rel','tendencia','h4','rsi','custo','mom4','hora','semana']

def allowed(v,ev):
    return (True,not v.bear,v.expansion>=1.25,v.body>=.50 and v.location>=.75,
            v.hold>0,v.er>=.30,ev>0)

def daily(m,idx):
    # Last completed NY 17:00 session. A session ID represents its ending timestamp.
    local=pd.to_datetime(m.index,unit='s',utc=True).tz_convert('America/New_York').tz_localize(None)
    ends=(local-pd.Timedelta(hours=17)).normalize()+pd.Timedelta(hours=41)
    d=m.c.groupby(ends).last().to_frame('close')
    d.index=d.index.tz_localize('America/New_York').as_unit('ns').asi8//10**9
    fast=d.close.ewm(span=20,adjust=False,min_periods=20).mean()
    slow=d.close.ewm(span=50,adjust=False,min_periods=50).mean()
    d['dtrend']=(fast-slow)/d.close
    d['dslope']=fast.diff(5)/d.close
    d['bear']=(d.close<fast)&(fast<slow)&(d.dslope<0)
    d['last_day']=d.index
    return d.reindex(idx,method='ffill')

def features(m,q,z):
    d=daily(m,z.index)
    z=z.join(d[['dtrend','dslope','bear','last_day']])
    assert (z.last_day<=z.index).all()
    tr=np.maximum(q.h,q.c.shift())-np.minimum(q.l,q.c.shift())
    z['expansion']=tr/tr.shift().rolling(14).mean()
    width=(q.h-q.l).replace(0,np.nan)
    z['body']=(q.c-q.o)/width
    z['location']=(q.c-q.l)/width
    z['distance']=(q.c-z.top)*1e5/z.atr
    z['hold']=(m.c.reindex(z.index)-z.top)*1e5/z.atr
    z['er']=q.c.diff(10).abs()/q.c.diff().abs().rolling(10).sum()
    return z

def prepare(m,feed,cuts):
    base=signals(m)
    z=base[(base.index<cuts[-1])&base.index.isin(m.index)&base.B4].copy()
    q=frame(m,900)
    local=pd.to_datetime(q.index-900,unit='s',utc=True).tz_convert('Europe/London')
    day=pd.Series(local.strftime('%Y-%m-%d'),index=q.index)
    asia=q[(local.hour<8)&(q.n>=12)]
    hl=asia.groupby(day).agg(top=('h','max'),bottom=('l','min'))
    z=z.join(hl,on=day.loc[z.index])
    z['ratio']=(z.top-z.bottom)*1e5/z.atr
    assert (q.c.loc[z.index]>z.top).all() and day.loc[z.index].is_unique
    z=z[z.ratio.between(1,3)]
    z=features(m,q,z)
    rows=[(order(v.Index+60,v.atr),v) for v in z.itertuples()]
    test=[(row,v) for row,v in rows if row[0]>=cuts[0]]
    old=pd.read_csv(OUT.parent/'eurusd-117'/(feed+'_sinais.csv'))
    assert old[old.modelo=='B0'].sinal.tolist()==[stamp(r[0]) for r,v in test]
    sig=pd.DataFrame([dict(sinal=stamp(r[0]),rompimento=stamp(v.Index),topo=v.top,
            amplitude=v.ratio,atr_pts=v.atr,baixa=v.bear,dia=stamp(v.last_day),**{k:getattr(v,k) for k in FEATURES}) for r,v in rows])
    sig.to_csv(OUT/(feed+'_sinais.csv'),index=False)
    q['down']=(q.e20<q.e50)&(q.e20<q.e20.shift())
    assert np.isfinite(z.loc[z.index>=cuts[0],FEATURES]).all().all()
    print(feed,'avaliação',len(test),flush=True)
    return rows,test,(None,q.index.to_numpy(),None,None,None,None,None,q.down.to_numpy())

def fit(rows,market,ind,cuts,train_cuts,trigger,feed,parent,training):
    samples=[]
    for row,v in rows:
        t=row[0]
        if t>=cuts[-1]:continue
        # XGB handles missing early daily EMAs. Never backfill with future prices.
        assert np.isfinite([getattr(v,k) for k in FEATURES[2:]]).all()
        i=market.t.searchsorted(t)
        if i==len(market.t) or market.t[i]!=t:continue
        raw=trailing(market,row,train_cuts[bisect_right(train_cuts,t)],trigger)
        if raw is None:continue
        ref=baseline(market,i,raw,v,ind,trigger)
        samples.append(dict(start=t,end=ref[0],edge=ref[2]/ref[1],**{k:getattr(v,k) for k in FEATURES}))
    df=pd.DataFrame(samples)
    assert df.start.is_unique
    models={}
    for a,b in zip(cuts,cuts[1:]):
        train=df[(df.end<a)&(df.start+28800<a)]
        assert len(train)>=20 and train.end.max()<a
        reg=XGBRegressor(n_estimators=40,max_depth=2,learning_rate=.05,min_child_weight=3,
             reg_lambda=5,random_state=118,n_jobs=1,tree_method='hist',objective='reg:squarederror')
        reg.fit(train[FEATURES].to_numpy(),train.edge.to_numpy())
        models[a]=(reg,train.edge.mean())
        training.append(dict(fonte=feed,origem=parent,inicio=stamp(a),fim=stamp(b),
                     ultimo=stamp(train.end.max()),amostras=len(train),media_R=train.edge.mean()))
    df.to_csv(OUT/(feed+'_'+parent+'_amostras.csv'),index=False)
    print(feed,parent,'modelos',len(models),flush=True)
    return models

def decisions(rows,models,cuts):
    pred={}
    for a,b in zip(cuts,cuts[1:]):
        batch=[(r,v) for r,v in rows if a<=r[0]<b]
        if not batch:continue
        reg,avg=models[a]
        x=np.array([[getattr(v,k) for k in FEATURES] for _,v in batch])
        assert np.isfinite(x).all()
        for (r,v),ev in zip(batch,reg.predict(x)):
            pred[r[0]]=(float(ev),avg,allowed(v,ev))
    return pred

def score(rows,mkt,ind,cuts,trigger,feed,parent,scenario,pred,log):
    cache={}
    for row,v in rows:
        t=row[0]+CASES[scenario][2]*60
        if t>=cuts[-1]:continue
        b=cuts[bisect_right(cuts,row[0])]
        if t>=b:continue
        i=mkt.t.searchsorted(t)
        if i==len(mkt.t) or mkt.t[i]!=t:continue
        ev,avg,flags=pred[row[0]]
        raw=trailing(mkt,(t,*row[1:]),b,trigger)
        if raw is None:continue
        ref=baseline(mkt,i,raw,v,ind,trigger)
        cache[t]=(ref,flags)
        log.append(dict(fonte=feed,origem=parent,cenario=scenario,entrada=stamp(t),sinal=stamp(row[0]),
                previsto_R=ev,media_R=avg,realizado_R=ref[2]/ref[1],**{'f'+str(k):int(x) for k,x in enumerate(flags)}))
    return cache

def run(mkt,scenario,code,year,rows,ledger,annual,quarter,feed,cuts,tracks,ind,scores):
    name=RULES[code]
    delay=CASES[scenario][2]*60
    key=dict(fonte=feed,modelo=code,ano=year,lado='BUY',cenario=scenario)
    equity=10000.
    day=-1
    free=losses=0
    times=[cuts[0]]
    allpoints=[equity]
    first=len(ledger)
    for k,(a,b) in enumerate(zip(cuts,cuts[1:])):
        path_q=[equity]
        first_q=len(ledger)
        for original,info in rows:
            signal=original[0]
            if not a<=signal<b or signal<free:continue
            t=signal+delay
            if t>=b or not mkt.t[mkt.t.searchsorted(t):][:1].tolist()==[t]:continue
            row=(t,*original[1:])
            if day!=t//86400:
                day=t//86400
                opening=equity
            if equity<=.97*opening:continue
            trigger=BE[code]
            pct=.5
            i=mkt.t.searchsorted(t)
            spread=mkt.sp[i]
            if t not in scores:continue
            r,flags=scores[t]
            if not flags[int(code[-1])]:continue
            lot=min(50.,np.floor(equity*pct/r[1])/100)
            if lot<.01:continue
            end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved,activated=r
            assert risk*lot<=equity*pct/100+1e-8 and t<end<=b
            before=equity
            i=mkt.t.searchsorted(t)
            times.extend(mkt.t[i:i+len(path)]+60)
            times.append(end)
            path_q.extend(equity+path*lot)
            equity=round(equity+net*lot,8)
            path_q.append(equity)
            losses=losses+1 if net<0 else 0
            free=max(end,t+60*(60 if losses>=3 else 30 if losses else 15))
            intra=np.r_[before,before+path*lot,equity]/before
            ledger.append(dict(**key,spread_pts=spread,topo=info.top,
                sinal=stamp(signal),vol_rel=info.vol_rel,regime=info.regime,vol=info.vol,rompimento=stamp(info.Index),amplitude_atr=info.ratio,atr_pts=info.atr,risco_pct=pct,gatilho=trigger,trimestre=pd.Timestamp(a,unit="s").quarter,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
                risco=risk*lot,lote=lot,sl_pts=sl,tp_pts=tp,motivo=reason,ambiguo=tie,
                minutos=(end-t)//60,reserva_swap=reserved*lot,swap=swap*lot,execucao=fee*lot,
                bruto=(net+swap+fee)*lot,custo=(fee+swap)*lot,liquido=net*lot,saldo=equity,
                protegida=activated,antes=before,retorno=net*lot/before,max_rel=intra.max(),min_rel=intra.min(),
                mfe_R=max(0.,net,path.max() if len(path) else 0.)/risk,
                dd_interno=(1-intra/np.maximum.accumulate(intra)).max()))
        allpoints.extend(path_q[1:])
        quarter.append(dict(**stats(key,ledger[first_q:],path_q),trimestre=pd.Timestamp(a,unit="s").quarter))
    result=stats(key,ledger[first:],allpoints)
    assert len(times)==len(allpoints)
    times.append(cuts[-1]);allpoints.append(equity)
    tracks.append((times,allpoints))
    annual.append(dict(**result,**draw(times,allpoints),regra=name,
        positivos=sum(o['liquido']>0 for o in quarter[-(len(cuts)-1):]),ativos=sum(o['n']>0 for o in quarter[-(len(cuts)-1):])))




def main():
    deriv,rows,x,_=pd.read_pickle(CACHE/'data.pkl')
    spec=json.load(gzip.open(P.parent/'forex-20261215'/'deriv.json.gz'))['markets']['EURUSD']['specs']
    assert spec['swap_long']==-11.44 and spec['trade_tick_value']==1
    ledger,annual,quarters,chain=[],[],[],[]
    training,log=[],[]
    for feed in ['deriv','tick']:
        if feed=='deriv':
            m=deriv
            train_cuts=TRAIN_CUTS
            cuts=TRAIN_CUTS[3:]
        else:
            eur119.OUT=OUT  # redirect the legacy clock diagnostic to this run
            m=read_tick(deriv)
            train_cuts=[int(pd.Timestamp(f'{yr}-{month:02d}-01').timestamp()) for yr in [2019,2020,2021] for month in [1,4,7,10]]+[CUTS[0]]
            cuts=train_cuts[4:]
        allrows,pool,ind=prepare(m,feed,cuts)
        training_market=Replay(m,False,spec)
        models={p:decisions(pool,fit(allrows,training_market,ind,cuts,train_cuts,BE[p+'-0'],feed,p,training),cuts) for p in PARENTS}
        del training_market
        groups={}
        for a,b in zip(cuts,cuts[1:]):
            y=pd.Timestamp(a,unit='s').year
            groups.setdefault(y,[a]).append(b)
        for scenario,(mult,slip,_) in CASES.items():
            market=Replay(m,mult==1.5,spec)
            if mult==2:
                market.sp=market.sp*2
                market.slip=slip
                market.factor=mult
            assert market.slip==slip
            probs={p:score(pool,market,ind,cuts,BE[p+'-0'],feed,p,scenario,models[p],log) for p in PARENTS}
            for code in RULES:
                tracks=[]
                for year,folds in groups.items():
                    run(market,scenario,code,year,pool,ledger,annual,quarters,feed,folds,tracks,ind,probs[code.split('-')[0]])
                    if feed=='deriv' and year==2021:tracks.clear()
                times,eq=[],[]
                for ts,ys in tracks:
                    times.extend(ts)
                    eq.extend(np.asarray(ys)*((eq[-1]/10000.) if eq else 1.))
                chain.append(dict(fonte=feed,modelo=code,cenario=scenario,**draw(times,eq)))
            print(feed,scenario,len(ledger),flush=True)
            del market
        for name,items in [('anual',annual),('trimestral',quarters),('operacoes',ledger),('recuperacao',chain)]:
            pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.12f')
        pd.DataFrame(log).to_csv(OUT/'previsoes.csv',index=False)
        pd.DataFrame(training).to_csv(OUT/'treinos.csv',index=False)
    for n in ['fontes.csv','tick_fontes.csv']:(OUT/n).write_bytes((REF/n).read_bytes())
    pd.DataFrame(sorted(early_cuts),columns=['entrada','limite','ultimo_fechamento']).to_csv(OUT/'cortes.csv',index=False)
    (OUT/'replay.ok').write_text(str(len(ledger)))
if __name__=='__main__':main()
