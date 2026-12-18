"""Gen 1.13. Offline EURUSD BUY strategies. Times denote completed bars, UTC."""
from eur111 import P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,sha256,pd,np,draw,CASES,OUT as REF
from eur13 import roll
from xgboost import XGBRegressor
from bisect import bisect_right
OUT=REF.parent/'eurusd-113'
OUT.mkdir(exist_ok=True)
RULES={'B1':'Rompimento H1 + H4','B2':'Reteste EMA20','B3':'Retomada M15',
       'B4':'Abertura de Londres','B5':'Varredura de mínima','B6':'XGBoost BUY'}
def frame(m,step):
    z=m.groupby(m.index//step).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),n=('c','size'))
    z.index=(z.index+1)*step
    z['atr']=(np.maximum(z.h,z.c.shift())-np.minimum(z.l,z.c.shift())).rolling(14).mean()
    for p in [20,50]:
        z['e'+str(p)]=z.c.ewm(span=p,adjust=False,min_periods=p).mean()
    up=z.c.diff().clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    mag=z.c.diff().abs().ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    z['rsi']=100*up/mag
    return z

def signals(m):
    q=frame(m,900)
    h=frame(m,3600)
    f=frame(m,14400)
    hi=h.h.shift().rolling(20).max()
    lo=h.l.shift().rolling(20).min()
    trend=((f.e20>f.e50)&(f.e20>f.e20.shift(3))).reindex(h.index,method='ffill',fill_value=False)
    d=pd.DataFrame(index=h.index)
    d['B1']=trend&(h.c>hi)&(h.c.shift()<=hi.shift())
    d['B2']=trend&(h.e20>h.e50)&(h.c.shift()>h.e20.shift())&(h.l<=h.e20)&(h.c>h.e20)&(h.c>h.o)
    d['regime']=np.where(trend.to_numpy(dtype=bool,na_value=False),'alta',np.where((f.e20<f.e50).reindex(h.index,method='ffill',fill_value=False).to_numpy(dtype=bool,na_value=False),'baixa','misto'))
    d['atr']=h.atr*1e5
    d['vol_rel']=h.atr/h.atr.shift().rolling(480,min_periods=300).median()
    d['vol']=np.select([d.vol_rel<.75,d.vol_rel>1.25],['baixa','alta'],default='normal')
    d['hora']=np.sin((h.index%86400)/86400*2*np.pi)
    d['cos_hora']=np.cos((h.index%86400)/86400*2*np.pi)
    d['semana']=(h.index//86400+3)%7
    d['mom1']=h.c.diff()/h.atr
    d['mom4']=h.c.diff(4)/h.atr
    d['tendencia']=(h.e20-h.e50)/h.atr
    d['h4']=((f.e20-f.e50)/f.atr).reindex(h.index,method='ffill')
    d['retorno']=(h.c-h.e20)/h.atr
    d['max20']=(hi-h.c)/h.atr
    d['min20']=(h.c-lo)/h.atr
    d['rsi']=h.rsi
    d['corpo']=(h.c-h.o)/h.atr
    d['n_hora']=h.n
    d['ultimo_h']=d.index
    z=d.reindex(q.index,method='ffill')
    hourly=z.index%3600==0
    for k in ['B1','B2']:z[k]=z[k].eq(True)&hourly
    z['custo']=m.s.clip(lower=8).reindex(q.index-60).to_numpy()/z.atr
    z['B3']=(z.tendencia>0)&((q.c<q.o).shift().rolling(2).max()>0)&(q.c>q.o)&(q.c>q.h.shift())&(q.rsi>=55)&(q.rsi>q.rsi.shift())&(q.index.to_series().diff(2)==1800)
    local=pd.to_datetime(q.index-900,unit='s',utc=True).tz_convert('Europe/London')
    day=pd.Series(local.strftime('%Y-%m-%d'),index=q.index)
    asian=q.h.where((local.hour<8)&(q.n>=12))
    top=asian.groupby(day).transform('max')
    valid=asian.groupby(day).transform('count')>=30
    broken=(local.hour>=8)&(local.hour<12)&valid&(q.c>top)
    z['B4']=broken&(broken.groupby(day).cumsum()==1)
    support=q.l.shift().rolling(20).min()
    z['B5']=(q.l<support)&(q.c>support)&(q.c>q.o)&(q.index.to_series().diff(20)==18000)
    z['B6']=hourly
    ok=(z.index%86400>=7200)&(z.index%86400<=19*3600)&(q.n>=12)&(z.n_hora>=50)&(z.index-z.ultimo_h<3600)
    return z[ok&z.atr.gt(0)].replace([np.inf,-np.inf],np.nan).dropna().copy()

early_cuts=set()
def protect(mkt,row,cut):
    # If the next quote would cross a quarterly boundary, liquidate at
    # the final quoted close within this fold. Never borrow the next fold.
    t=row[0]
    rollover,dow,holiday=roll(t//86400*86400)
    limit=min(t+8*3600,cut)
    if holiday or dow==4:limit=min(limit,rollover-600)
    j=mkt.t.searchsorted(limit)
    if j and mkt.t[j-1]+60<limit and (j==len(mkt.t) or mkt.t[j]>=cut):
        cut=int(mkt.t[j-1])+60
        early_cuts.add((stamp(t),stamp(limit),stamp(cut)))
    result=mkt.sim(1,row,8,cut)
    if result is None:return
    end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved=result
    i=mkt.t.searchsorted(row[0])
    j=mkt.t.searchsorted(end)
    gap=reason=='lacuna'
    z=j+int(gap)
    times=mkt.t[i:z]
    paid=reserved*(times>=roll(row[0]//86400*86400)[0])
    bid=mkt.c[i:z]
    profit=bid-entry-mkt.slip-paid
    proposal=entry+mkt.slip+np.ceil(paid-1e-10)
    active=(np.maximum.accumulate(profit)>=.5*risk)&(proposal<=bid-22)
    if not active.any():return (*result,0)
    stop=np.r_[entry-sl,np.maximum.accumulate(np.where(active,proposal,entry-sl))[:-1]]
    changed=stop>entry-sl
    low=mkt.l[i:z].copy()
    if gap:low[-1]=mkt.o[j]
    hit=changed&(low<=stop)
    if not hit.any():return (*result,int(changed.any()))
    k=int(hit.argmax())
    opening=mkt.o[i+k]
    if opening>=entry+tp:return (*result,1)
    exit_time=int(times[k]+(0 if gap and i+k==j else 60))
    tie=bool(opening>stop[k] and not (gap and i+k==j) and mkt.h[i+k]>=entry+tp)
    cost=(mkt.sp[i]+mkt.sp[i+k])/2+2*mkt.slip
    net=min(opening,stop[k])-entry-mkt.slip-paid[k]
    return (exit_time,risk,net,cost,paid[k],'BE',tie,profit[:k],entry,sl,tp,reserved,1)

def order(t,atr):
    return (int(t),1.8*atr,3.*atr)

def prepare(m,feed,cuts,train_cuts,spec):
    z=signals(m)
    border=z.index[len(z)//2]
    sample=signals(m.loc[:border-60])
    pd.testing.assert_frame_equal(z.loc[:border],sample,check_dtype=False)
    z=z[z.index.isin(m.index)&(z.index<cuts[-1])].copy()
    q=z[z.B6].copy()
    cols=['hora','cos_hora','semana','mom1','mom4','tendencia','h4','retorno','max20','min20','rsi','corpo','vol_rel','custo']
    X=q[cols].astype(float)
    market=Replay(m,False,spec)
    labels=[]
    for t,atr in q.atr.items():
        result=protect(market,order(t,atr),train_cuts[bisect_right(train_cuts,t)])
        if result is None:continue
        end,risk,net=result[:3]
        labels.append((t,end,net/risk))
    y=pd.DataFrame(labels,columns=['time','end','r']).set_index('time')
    log=[]
    z['ev']=np.nan
    for a,b in zip(cuts,cuts[1:]):
        obs=y[(y.index+28800<a)&(y.end<a)]
        ix=X.index[(X.index>=a)&(X.index<b)]
        assert len(obs)>=300 and obs.end.max()<a and ix.min()>=a
        model=XGBRegressor(n_estimators=48,max_depth=2,min_child_weight=4,learning_rate=.045,
            reg_lambda=8,subsample=.85,colsample_bytree=.85,random_state=1601,n_jobs=2,
            objective='reg:squarederror',tree_method='hist')
        model.fit(X.loc[obs.index],obs.r)
        pred=model.predict(X.loc[ix])
        assert np.isfinite(pred).all()
        z.loc[ix,'ev']=pred
        log.append(dict(teste=stamp(a),fim=stamp(b),treino=len(obs),ultimo=stamp(obs.end.max()),
                media=obs.r.mean(),n=len(ix),selecionados=int((pred>.10).sum())))
    pd.DataFrame(log).to_csv(OUT/(feed+'_treinos.csv'),index=False)
    audit=z[z.ev.notna()][['ev']].join(y[['r']])
    audit.index=[stamp(t) for t in audit.index]
    audit.to_csv(OUT/(feed+'_previsoes.csv'),index_label='sinal')
    z['B6']=z.ev>.10
    z=z[(z.index>=cuts[0])&z[list(RULES)].any(axis=1)].copy()
    z['sinal']=[stamp(t) for t in z.index]
    z.to_csv(OUT/(feed+'_sinais.csv'),index=False)
    print(feed,z[list(RULES)].sum().to_dict(),'swap',spec['swap_long'],flush=True)
    return {k:[(order(v.Index,v.atr),v) for v in z[z[k]].itertuples()] for k in RULES}

def run(mkt,scenario,code,year,rows,ledger,annual,quarter,feed,cuts,tracks):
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
            trigger=.5
            pct=.5
            r=protect(mkt,row,b)
            if r is None:continue
            end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved,activated=r
            lot=min(50.,np.floor(equity*pct/risk)/100)
            if lot<.01:continue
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
            ledger.append(dict(**key,sinal=stamp(signal),vol_rel=info.vol_rel,regime=info.regime,vol=info.vol,ev=info.ev if code=='B6' else np.nan,atr_pts=info.atr,risco_pct=pct,gatilho=trigger,trimestre=pd.Timestamp(a,unit="s").quarter,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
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
    import sys
    resume='--resume-tick' in sys.argv
    if resume:
        def cached(name):
            frame=pd.read_csv(OUT/(name+'.csv'),float_precision='round_trip')
            return frame[frame.fonte=='deriv'].to_dict('records')
        ledger,annual,quarters,chain=map(cached,['operacoes','anual','trimestral','recuperacao'])
        assert len(annual)==216 and len(quarters)==756 and len(chain)==36
        assert sum(r['n'] for r in annual)==len(ledger)
        print('Deriv verificada',len(ledger),flush=True)
    for feed in (['tick'] if resume else ['deriv','tick']):
        if feed=='deriv':
            m=deriv
            train_cuts=TRAIN_CUTS
            cuts=TRAIN_CUTS[3:]
        else:
            m=tickdata(deriv)
            train_cuts=[int(pd.Timestamp(f'{yr}-{month:02d}-01').timestamp()) for yr in [2019,2020,2021] for month in [1,4,7,10]]+[CUTS[0]]
            cuts=train_cuts[4:]
        pool=prepare(m,feed,cuts,train_cuts,spec)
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
            for code in RULES:
                tracks=[]
                for year,folds in groups.items():
                    run(market,scenario,code,year,pool[code],ledger,annual,quarters,feed,folds,tracks)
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
    for n in ['fontes.csv','tick_fontes.csv']:(OUT/n).write_bytes((REF/n).read_bytes())
    pd.DataFrame(sorted(early_cuts),columns=['entrada','limite','ultimo_fechamento']).to_csv(OUT/'cortes.csv',index=False)
    print('Horários com corte de sessão antecipado',len(early_cuts),flush=True)
    (OUT/'replay.ok').write_text(str(len(ledger)))
if __name__=='__main__':main()
