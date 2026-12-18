"""EURUSD 1.11. Read-only data sources, independent walk-forward by feed."""
from eur110 import P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,protect,gzip,json,sha256
from eur111_data import OUT,pd,np
from eur16 import features,res
from eur12 import tech,feature_table,trend
from eur15 import protect as label
from xgboost import XGBClassifier
from bisect import bisect_right
REF=OUT.parent/'eurusd-110'
RULES={'B':.65,'A':.75,'R80':.8,'R85':.85,'R90':.90,'R95':.95,'C':1.}
CASES={'base':(1,1,0),'alto':(1.5,3,0),'extremo':(2.,5,0),
       '1min':(1,1,1),'5min':(1,1,5),'extremo5':(2.,5,5)}

def techrows(m):
    h=res(m,3600)
    h.index+=3300
    d,_=feature_table(m,h)
    four=res(m,14400)
    d['h1']=trend(four,14400,100,20,50,d.index)
    rows=tech(d,m,-1,True)
    x=d.loc[[t for t,_,_ in rows],['r','net','bb','macdh','vol','body','farlow','farhigh','hour','atr']].copy()
    x['hour']=np.sin((x.hour-8)*np.pi/12)
    x['cost_atr']=(d.spr+2)/(1e5*d.atr)
    x['slow']=d.slow
    x['h4mom']=four.c.pct_change(6).set_axis(four.index+14400).reindex(x.index,method='ffill')
    return rows,x

def estimate(rows,market,X,cuts,train_cuts,feed):
    samples=[]
    for row in rows:
        t=row[0]
        cut=train_cuts[bisect_right(train_cuts,t)]
        r=label(market,row,cut,'C50')
        if r is None:continue
        end,risk,net,_,_,_,_,path,*_=r
        # Reaching the trigger before liquidation, measured at closed M1 or exit.
        mfe=max(0.,net,path.max() if len(path) else 0.)/risk
        samples.append((t,end,int(mfe>=.50)))
    t,exits,y=map(np.asarray,zip(*samples))
    z=X.loc[t].astype(float)
    audit,forecasts=[],[]
    scores={}
    for a,b in zip(cuts,cuts[1:]):
        trn=(exits<a)&(t+28800<a)
        test=(t>=a)&(t<b)
        assert exits[trn].max()<a and trn.sum()>=30 and len(np.unique(y[trn]))==2
        clf=XGBClassifier(n_estimators=48,max_depth=2,min_child_weight=4,learning_rate=.045,
            reg_lambda=8,subsample=.85,colsample_bytree=.85,random_state=1601,n_jobs=2,
            objective='binary:logistic',eval_metric='logloss',tree_method='hist')
        clf.fit(z.loc[trn],y[trn])
        p=clf.predict_proba(z.loc[test])[:,1] if test.any() else np.empty(0)
        assert np.isfinite(p).all()
        rate=y[trn].mean()
        scores.update(zip(t[test],p))
        audit.append(dict(teste=stamp(a),fim_exclusivo=stamp(b),rotulo_final=stamp(exits[trn].max()),
            treino=trn.sum(),acerto_treino=rate,n_teste=test.sum(),aprovados=(p>=.5).sum()))
        forecasts.extend(dict(entrada=stamp(k),probabilidade=v,base_treino=rate,atingiu=int(hit))
                         for k,v,hit in zip(t[test],p,y[test]))
    pd.DataFrame(audit).to_csv(OUT/(feed+'_treinos.csv'),index=False)
    pd.DataFrame(forecasts).to_csv(OUT/(feed+'_previsoes.csv'),index=False)
    return scores


def prepare(m,rows,x,feed,cuts,train_cuts,spec):
    X=features(m,x)
    score=estimate(rows,Replay(m,False,spec),X,cuts,train_cuts,feed)
    pool=[r for r in rows if cuts[0]<=r[0]<cuts[-1]]
    times=[r[0] for r in pool]
    d=X.loc[times,['adx','adx3','vol_rel','retomada','slope20','slope50']].copy()
    d['prob']=pd.Series(score).reindex(d.index)
    d['B']=(d.adx3>0)&(d.prob>=.5)
    d['D']=(d.retomada==1)&d.vol_rel.between(.75,1.25)
    # Regimes fixed before replay. H4 EMA slopes and ATR use only closed bars.
    d['regime']=np.select([(d.slope20<0)&(d.slope50<0),(d.slope20>0)&(d.slope50>0)],['baixa','alta'],default='misto')
    d['vol']=np.select([d.vol_rel<.75,d.vol_rel>1.25],['baixa','alta'],default='normal')
    d['sinal']=[stamp(t) for t in times]
    if feed=='deriv':
        old=pd.read_csv(REF/'sinais.csv')
        test=d[d.index>=CUTS[0]]
        assert test.sinal.tolist()==old.entrada.tolist()
        assert (test.B.values==old.passa_B.values).all() and (test.D.values==old.passa_D.values).all()
        np.testing.assert_allclose(test.prob.values,old.prob.values,equal_nan=True,atol=1e-6)
    d.to_csv(OUT/(feed+'_sinais.csv'),index=False)
    print(feed,len(m),len(rows),len(d),d.groupby(d.sinal.str[:4])[['B','D']].sum(),flush=True)
    return [(row,('BD' if e.B and e.D else 'B' if e.B else 'D'),e) for row,e in zip(pool,d.itertuples()) if e.B or e.D]

def draw(times,values):
    s=np.array(values)
    dd=1-s/np.maximum.accumulate(s)
    low=int(dd.argmax())
    peak=int(s[:low+1].argmax())
    recovered=np.flatnonzero(s[low:]>=s[peak]-1e-8)
    end=low+int(recovered[0]) if len(recovered) else None
    return dict(dd_m1_pct=100*dd[low],pico=stamp(times[peak]),fundo=stamp(times[low]),
        recuperacao=stamp(times[end]) if end is not None else '',
        dias_recuperacao=(times[end]-times[peak])/86400 if end is not None else np.nan,
        dias_do_fundo=(times[end]-times[low])/86400 if end is not None else np.nan,
        dias_observados=(times[-1]-times[peak])/86400)

def run(mkt,scenario,code,year,rows,ledger,annual,quarter,feed,cuts,tracks):
    pctD=RULES[code]
    name=f'D {pctD:.2f}%'
    delay=CASES[scenario][2]*60
    key=dict(fonte=feed,modelo=code,ano=year,lado='SELL',cenario=scenario)
    equity=10000.
    day=-1
    free=losses=0
    times=[cuts[0]]
    allpoints=[equity]
    first=len(ledger)
    for k,(a,b) in enumerate(zip(cuts,cuts[1:])):
        path_q=[equity]
        first_q=len(ledger)
        for original,source,info in rows:
            signal=original[0]
            if not a<=signal<b or signal<free:continue
            t=signal+delay
            if t>=b or not mkt.t[mkt.t.searchsorted(t):][:1].tolist()==[t]:continue
            row=(t,*original[1:])
            if day!=t//86400:
                day=t//86400
                opening=equity
            if equity<=.97*opening:continue
            trigger=.75 if source!='D' else .50
            pct=.5 if source=='B' else pctD
            r=protect(mkt,row,b,trigger,False)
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
            ledger.append(dict(**key,sinal=stamp(signal),vol_rel=info.vol_rel,regime=info.regime,vol=info.vol,adx=info.adx,prob=info.prob,reduzido=False,origem=source,risco_pct=pct,gatilho=trigger,trimestre=pd.Timestamp(a,unit="s").quarter,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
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
    m=pd.read_pickle(OUT/'tick.pkl')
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
    assert spec['swap_short']==-2.64 and spec['trade_tick_value']==1
    ledger,annual,quarters,chain=[],[],[],[]
    for feed in ['deriv','tick']:
        if feed=='deriv':
            m=deriv
            train_cuts=TRAIN_CUTS
            cuts=TRAIN_CUTS[3:]
        else:
            m=tickdata(deriv)
            rows,x=techrows(m)
            train_cuts=[int(pd.Timestamp(f'{yr}-{month:02d}-01').timestamp()) for yr in [2019,2020,2021] for month in [1,4,7,10]]+[CUTS[0]]
            cuts=train_cuts[4:]
        pool=prepare(m,rows,x,feed,cuts,train_cuts,spec)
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
                    run(market,scenario,code,year,pool,ledger,annual,quarters,feed,folds,tracks)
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
    (OUT/'fontes.csv').write_bytes((REF/'fontes.csv').read_bytes())
    (OUT/'origens.txt').write_text(''.join(sha256((REF/n).read_bytes()).hexdigest()+'  eurusd-110/'+n+'\n'
        for n in ['sinais.csv','operacoes.csv','monte_carlo.csv']))
    (OUT/'replay.ok').write_text(str(len(ledger)))
if __name__=='__main__':main()
