"""EURUSD 1.22. Offline London BUY replay. Keep Gen 1.21 B-C as the control."""
from eur120 import (P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,pd,np,draw,
                    CASES,REF,early_cuts,fit,prepare,score,decisions,read_tick,FEATURES,XGBRegressor)
import eur119, eur120
OUT=REF.parent/'eurusd-122'
CODES='0ABCDEF'
TESTS=['B-C 1.21','EV ≥ 0,05R','EV ≥ 0,10R','D1 menos restritivo','Alta H4','Treino 12 meses','Treino 24 meses']
RULES=dict(zip(CODES,TESTS))
BE={k:1. for k in CODES}

def gates(v,ev,ev12,ev24):
    daily=not v.bear
    valid=daily and ev>0
    return (valid,daily and ev>=.05,daily and ev>=.10,
            (daily or v.dtrend>-.0025) and ev>0,valid and v.regime=='alta',
            daily and ev12>0,daily and ev24>0)

def past(df,a,months):
    start=int((pd.Timestamp(a,unit='s',tz='UTC')-pd.DateOffset(months=months)).timestamp())
    return df[(df.end<a)&(df.start+28800<a)&(df.start>=start)]

def rolling(df,cuts,months,feed,training):
    models={}
    for a,b in zip(cuts,cuts[1:]):
        train=past(df,a,months)
        assert len(train)>=20 and train.end.max()<a
        reg=XGBRegressor(n_estimators=40,max_depth=2,learning_rate=.05,min_child_weight=3,
             reg_lambda=5,random_state=118,n_jobs=1,tree_method='hist',objective='reg:squarederror')
        reg.fit(train[FEATURES].to_numpy(),train.edge.to_numpy())
        models[a]=(reg,train.edge.mean())
        training.append(dict(fonte=feed,origem=str(months)+'m',inicio=stamp(a),fim=stamp(b),
            ultimo=stamp(train.end.max()),amostras=len(train),media_R=train.edge.mean()))
    return models

def predictions(allrows,pool,market,ind,cuts,train_cuts,feed,training):
    original=fit(allrows,market,ind,cuts,train_cuts,1.,feed,'B',training)
    data=pd.read_csv(OUT/(feed+'_B_amostras.csv'),float_precision='round_trip')
    sets=[decisions(pool,models,cuts) for models in (original,rolling(data,cuts,12,feed,training),
                                                   rolling(data,cuts,24,feed,training))]
    pred={}
    extra={}
    for r,v in pool:
        t=r[0]
        x,y,z=[item[t][0] for item in sets]
        flags=gates(v,x,y,z)
        pred[t]=(x,sets[0][t][1],flags)
        extra[stamp(t)]=dict(ev12=y,ev24=z,d1_baixa=bool(v.bear),dist_d1=v.dtrend,h4=v.regime,vol=v.vol)
    return pred,extra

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
            i=mkt.t.searchsorted(t)
            spread=mkt.sp[i]
            if t not in scores:continue
            r,flags=scores[t]
            pct=.50
            if not flags[CODES.index(code)]:continue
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




def replay():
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
        pred,extra=predictions(allrows,pool,training_market,ind,cuts,train_cuts,feed,training)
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
            start=len(log)
            probs=score(pool,market,ind,cuts,1.,feed,'B',scenario,pred,log)
            for entry in log[start:]:entry.update(extra[entry['sinal']])
            for code in RULES:
                tracks=[]
                for year,folds in groups.items():
                    run(market,scenario,code,year,pool,ledger,annual,quarters,feed,folds,tracks,ind,probs)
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
def main():
    OUT.mkdir(exist_ok=True)
    # Legacy helpers write their diagnostics relative to the module output path.
    prev=eur119.OUT,eur120.OUT
    try:
        eur119.OUT=eur120.OUT=OUT
        replay()
    finally:
        eur119.OUT,eur120.OUT=prev
if __name__=='__main__':main()
