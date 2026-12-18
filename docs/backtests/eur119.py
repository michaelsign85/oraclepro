"""Gen 1.19. London BUY variants. Standalone local experiment, no trading APIs."""
from eur113 import (P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,pd,np,draw,
                    CASES,REF,frame,signals,order,protect,roll,early_cuts,OUT as PREV)
from eur116 import trailing
OUT=REF.parent/'eurusd-119'
OUT.mkdir(exist_ok=True)
from xgboost import XGBClassifier, XGBRegressor
from bisect import bisect_right
TESTS=['Referência 1.18','Valor esperado','Reavaliação M5','IA + M15 de baixa',
       'ADX crescente','Rompimento do suporte','Parcial com IA']
PARENTS=['B','BD6']
RULES={base+'-'+str(k):TESTS[k] for base in PARENTS for k in range(7)}
BE={k:1.25 if k.startswith('BD6') else 1. for k in RULES}
FEATURES=['loss','mfe','mae','elapsed','distance','move','rsi','macd','slope','trend','amplitude','vol']
THRESHOLD=.30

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
    rows=[(order(v.Index+60,v.atr),v) for v in z.itertuples()]
    test=[(row,v) for row,v in rows if row[0]>=cuts[0]]
    old=pd.read_csv(OUT.parent/'eurusd-117'/(feed+'_sinais.csv'))
    assert old[old.modelo=='B0'].sinal.tolist()==[stamp(r[0]) for r,v in test]
    sig=pd.DataFrame([dict(sinal=stamp(r[0]),rompimento=stamp(v.Index),topo=v.top,
            amplitude=v.ratio,atr_pts=v.atr) for r,v in rows])
    sig.to_csv(OUT/(feed+'_sinais.csv'),index=False)
    f=frame(m,300)
    macd=f.c.ewm(span=12,adjust=False).mean()-f.c.ewm(span=26,adjust=False).mean()
    f['macd']=macd*1e5
    f['slope']=f.macd.diff()
    q['trend']=(q.e20-q.e50)*1e5
    q['down']=(q.e20<q.e50)&(q.e20<q.e20.shift())
    up=q.h.diff()
    dn=-q.l.diff()
    avg=lambda u:u.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    plus=avg(up.where((up>dn)&(up>0),0.))
    minus=avg(dn.where((dn>up)&(dn>0),0.))
    adx=avg(100*(plus-minus).abs()/(plus+minus).replace(0,np.nan))
    print(feed,'sinais',len(rows),'avaliação',len(test),flush=True)
    return rows,test,(f.index.to_numpy(),q.index.to_numpy(),f.rsi.to_numpy(),
        f.macd.to_numpy(),f.slope.to_numpy(),np.rint(f.l.to_numpy()*1e5),
        q.trend.to_numpy(),q.down.to_numpy(),(adx.diff()>0).to_numpy(),np.rint(q.l.rolling(4).min().to_numpy()*1e5))

def fill(mkt,i,base,n,trigger,reason):
    if not n:return base
    end,risk,net,fee,swap,why,tie,path,entry,sl,tp,reserved,activated=base
    assert not reserved and not swap and 0<n<=len(path)
    j=i+n
    price=mkt.o[j]
    if price>=entry+tp or price<=entry-sl:return base
    pnl=price-entry-mkt.slip
    cost=(mkt.sp[i]+mkt.sp[j])/2+2*mkt.slip
    return (int(mkt.t[j]),risk,pnl,cost,0.,reason,False,path[:n],entry,sl,tp,reserved,
            int(path[:n].max()>=trigger*risk))

def baseline(mkt,i,raw,v,ind,trigger,gate=0):
    if not len(raw[7]):return raw
    tt=mkt.t[i:i+len(raw[7])]+60
    y=ind[1]
    w=y.searchsorted(tt,side='right')-1
    bid=mkt.c[i:i+len(tt)]
    ok=(bid<=round(v.top*1e5))&ind[7][w]
    if gate==4:ok &= ind[8][w]
    if gate==5:ok &= bid<ind[9][y.searchsorted(tt,side='left')-1]
    ix=np.flatnonzero(ok)
    return fill(mkt,i,raw,int(ix[0])+1,trigger,'M15') if len(ix) else raw

def events(mkt,i,ref,v,ind,first=False):
    path=ref[7]
    times=mkt.t[i:i+len(path)]+60
    js=np.flatnonzero((path<0)&(times>=mkt.t[i]+300)&(times%300==0))
    js=js[js>=4]
    if not len(js):return
    x,y,rsi,macd,slope,low,trend,down=ind[:8]
    risk=ref[1]
    top=round(v.top*1e5)
    for j in js:
        now=times[j]
        u=x.searchsorted(now,side='right')-1
        w=y.searchsorted(now,side='right')-1
        assert x[u]<=now and y[w]<=now
        price=mkt.c[i+j]
        feat=[path[j]/risk,max(0.,path[:j+1].max())/risk,path[:j+1].min()/risk,
               (now-mkt.t[i])/60,(price-top)/v.atr,(price-mkt.o[i+j-4])/v.atr,
               rsi[u],macd[u]/v.atr,slope[u]/v.atr,trend[w]/v.atr,v.ratio,v.vol_rel]
        assert np.isfinite(feat).all()
        yield int(j)+1,feat,bool(down[w])
        if first:return

def samples(rows,market,ind,train_cuts,trigger):
    records=[]
    for row,v in rows:
        t=row[0]
        i=market.t.searchsorted(t)
        if i==len(market.t) or market.t[i]!=t:continue
        raw=trailing(market,row,train_cuts[bisect_right(train_cuts,t)],trigger)
        if raw is None:continue
        ref=baseline(market,i,raw,v,ind,trigger)
        for n,feat,down in events(market,i,ref,v,ind,first=True):
            # Compare waiting with an executable exit at next bid, including slippage.
            now=fill(market,i,ref,n,trigger,'IMEDIATA')
            records.append(dict(start=t,decision=market.t[i+n-1]+60,end=ref[0],
                target=int(ref[2]>0),edge=(ref[2]-now[2])/ref[1],**dict(zip(FEATURES,feat))))
    return pd.DataFrame(records)

def predict(rows,market,ind,cuts,train_cuts,trigger,feed,parent,training,log):
    df=samples(rows,market,ind,train_cuts,trigger)
    assert df.start.is_unique
    models={}
    for a,b in zip(cuts,cuts[1:]):
        train=df[(df.end<a)&(df.start+28800<a)]
        pos=int(train.target.sum())
        clf=reg=None
        if len(train)>=25 and min(pos,len(train)-pos)>=5:
            opts=dict(n_estimators=40,max_depth=2,learning_rate=.05,min_child_weight=3,
                      reg_lambda=5,random_state=118,n_jobs=1,tree_method='hist')
            X=train[FEATURES].to_numpy()
            clf=XGBClassifier(**opts,eval_metric='logloss').fit(X,train.target.to_numpy())
            reg=XGBRegressor(**opts,objective='reg:squarederror').fit(X,train.edge.to_numpy())
        rate=train.target.mean()
        models[a]=(clf,reg,rate,train.edge.mean())
        training.append(dict(fonte=feed,origem=parent,inicio=stamp(a),fim=stamp(b),
                      ultimo=stamp(train.end.max()) if len(train) else '',amostras=len(train),
                      positivos=pos,frequencia=rate,treinado=clf is not None))
    df.to_csv(OUT/(feed+'_'+parent+'_amostras.csv'),index=False)
    print(feed,parent,'pares XGBoost',sum(v[0] is not None for v in models.values()),'/',len(models),flush=True)
    return models

def score(rows,mkt,ind,cuts,trigger,feed,parent,scenario,models,log):
    cache={}
    for a,b in zip(cuts,cuts[1:]):
        decisions=[]
        clf,reg,rate,avg=models[a]
        for row,v in rows:
            t=row[0]+CASES[scenario][2]*60
            if not a<=t<b:continue
            i=mkt.t.searchsorted(t)
            if i==len(mkt.t) or mkt.t[i]!=t:continue
            raw=trailing(mkt,(t,*row[1:]),b,trigger)
            if raw is None:continue
            ref=baseline(mkt,i,raw,v,ind,trigger)
            cache[t]=(raw,ref,{})
            for j,(n,feat,down) in enumerate(events(mkt,i,ref,v,ind)):
                decisions.append((t,n,mkt.t[i+n-1]+60,feat,down,j))
        if not decisions or clf is None:continue
        xx=np.array([v[3] for v in decisions])
        for (t,n,dec,feat,down,j),p,ev in zip(decisions,clf.predict_proba(xx)[:,1],reg.predict(xx)):
            raw,ref,actions=cache[t]
            if 2 in actions:continue
            if j==0:
                if ev<0:actions[1]=n
                if p<THRESHOLD:
                    actions[6]=n
                    if down:actions[3]=n
            if p<THRESHOLD:actions[2]=n
            now=fill(mkt,mkt.t.searchsorted(t),ref,n,trigger,'IMEDIATA')
            log.append(dict(fonte=feed,origem=parent,cenario=scenario,entrada=stamp(t),decisao=stamp(dec),
                      inicio=stamp(a),ordem=j+1,previsto_R=ev,media_R=avg,realizado_R=(ref[2]-now[2])/ref[1],
                      previsao=p,taxa_treino=rate,recuperou=int(ref[2]>0),baixa=down,encerrar=p<THRESHOLD))
    return cache

def partial(ref,exit_now,lot):
    # Round the closed portion down to a broker step. Each portion pays
    # its own round-trip friction. No extra charge on the original entry.
    if exit_now is ref or lot<.02:return ref,0.
    units=round(lot*100)
    fraction=(units//2)/units
    n=len(exit_now[7])
    assert 0<n<=len(ref[7]) and not ref[4]
    r=list(ref)
    for k in (2,3):r[k]=fraction*exit_now[k]+(1-fraction)*ref[k]
    r[7]=ref[7].astype(float).copy()
    r[7][n:]=exit_now[2]*fraction+ref[7][n:]*(1-fraction)
    return tuple(r),(units//2)/100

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
            raw,original_exit,actions=scores[t]
            kind=int(code[-1])
            lot=min(50.,np.floor(equity*pct/original_exit[1])/100)
            if lot<.01:continue
            partial_lot=0.
            if kind in (4,5):r=baseline(mkt,i,raw,info,ind,trigger,kind)
            else:
                r=fill(mkt,i,original_exit,actions.get(kind,0),trigger,'IA_'+str(kind))
                if kind==6:
                    leg=r
                    r,partial_lot=partial(original_exit,leg,lot)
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
            ledger.append(dict(**key,lote_parcial=partial_lot,hora_parcial=stamp(leg[0]) if partial_lot else "",
                parcial_usd=leg[2]*partial_lot if partial_lot else 0.,custo_parcial=leg[3]*partial_lot if partial_lot else 0.,
                spread_pts=spread,topo=info.top,
                saida_padrao=stamp(original_exit[0]),motivo_padrao=original_exit[5],
                liquido_mesmo_lote=original_exit[2]*lot,delta_saida=(net-original_exit[2])*lot,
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




def tickdata(deriv):
    m=pd.read_pickle(REF/'tick.pkl')
    # Server midnight corresponds to New York 17:00 on the previous date.
    ny=pd.to_datetime(m.index,unit='s')-pd.Timedelta(hours=7)
    m.index=ny.tz_localize('America/New_York').as_unit('ns').asi8//10**9
    m.index.name='t'
    assert m.index.is_unique and m.index.is_monotonic_increasing
    returns=lambda z: z.c.diff().where(z.index.to_series().diff()==60).clip(-.0005,.0005)
    a=returns(deriv.loc[:CUTS[0]])
    b=returns(m.loc[a.index[0]:])
    checks=[]
    for shift in [-3600,0,3600]:
        v=b.copy()
        v.index+=shift
        z=pd.concat([a,v],axis=1,join='inner').dropna()
        checks.append(dict(shift=shift,n=len(z),corr=z.iloc[:,0].corr(z.iloc[:,1])))
    print('Clock',checks,flush=True)
    pd.DataFrame(checks).to_csv(OUT/'relogio.csv',index=False)
    assert checks[1]['corr']>.55 and checks[1]['corr']>max(checks[0]['corr'],checks[2]['corr'])
    return m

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
            m=tickdata(deriv)
            train_cuts=[int(pd.Timestamp(f'{yr}-{month:02d}-01').timestamp()) for yr in [2019,2020,2021] for month in [1,4,7,10]]+[CUTS[0]]
            cuts=train_cuts[4:]
        allrows,pool,ind=prepare(m,feed,cuts)
        training_market=Replay(m,False,spec)
        models={p:predict(allrows,training_market,ind,cuts,train_cuts,BE[p+'-0'],feed,p,training,log) for p in PARENTS}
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
