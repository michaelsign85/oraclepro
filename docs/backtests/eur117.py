"""Gen 1.17. London BUY variants. Standalone local experiment, no trading APIs."""
from eur113 import (P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,pd,np,draw,
                    CASES,REF,frame,signals,order,protect,roll,early_cuts,OUT as PREV)
from eur116 import trailing
OUT=REF.parent/'eurusd-117'
OUT.mkdir(exist_ok=True)
TESTS=['Referência 1.16','Retorno M1','Dois M1 consecutivos','Fechamento M5',
       'Retorno de 0,25 ATR H1','15 min sem atingir 0,25R','Entrada B + trailing D']
RULES={base+str(k):TESTS[k] for base in 'BD' for k in range(6)}
RULES['BD6']=TESTS[6]
BE={k:(1.25 if k.startswith('D') or k=='BD6' else 1.) for k in RULES}

def prepare(m,feed,cuts):
    base=signals(m)
    z=base[(base.index>=cuts[0])&(base.index<cuts[-1])&base.index.isin(m.index)&base.B4].copy()
    old=pd.read_csv(PREV/(feed+'_sinais.csv'))
    assert old[old.B4].sinal.tolist()==[stamp(t) for t in z.index]
    q=frame(m,900)
    local=pd.to_datetime(q.index-900,unit='s',utc=True).tz_convert('Europe/London')
    day=pd.Series(local.strftime('%Y-%m-%d'),index=q.index)
    asia=q[(local.hour<8)&(q.n>=12)]
    hl=asia.groupby(day).agg(top=('h','max'),bottom=('l','min'))
    z=z.join(hl,on=day.loc[z.index])
    z['low']=q.l
    z['ratio']=(z.top-z.bottom)*1e5/z.atr
    assert (q.c.loc[z.index]>z.top).all() and day.loc[z.index].is_unique
    pool={k:[] for k in RULES}
    audit=[]
    for v in z.itertuples():
        t=int(v.Index)
        i=m.index.searchsorted(t)
        confirmed=m.c.iloc[i]>max(m.o.iloc[i],v.top)
        normal=1<=v.ratio<=3
        for k in RULES:
            delay=1 if (normal if k[0]=='B' else confirmed) else None
            if delay is None:continue
            start=t+60*delay
            pool[k].append((order(start,v.atr),v))
            audit.append(dict(modelo=k,rompimento=stamp(t),sinal=stamp(start),espera=delay,
                     maxima=v.top,minima=v.bottom,atr_pts=v.atr,amplitude_atr=v.ratio,
                     tendencia_h1=v.tendencia,regime_h4=v.regime,min_m15=v.low))
    pd.DataFrame(audit).to_csv(OUT/(feed+'_sinais.csv'),index=False)
    print(feed,{k:len(r) for k,r in pool.items()},flush=True)
    return pool

def early(mkt,i,base,kind,top,atr,trigger):
    """Only closes strictly before the original exit bar can trigger an order.
    Execute at the next quoted open. An existing stop or target at open wins.
    """
    end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved,activated=base
    if kind in (0,6) or not len(path):return base
    assert not reserved and not swap
    tt=mkt.t[i:i+len(path)]
    close=mkt.c[i:i+len(path)]
    inside=close<=top
    if kind==1:eligible=inside
    elif kind==2:eligible=np.r_[False,inside[:-1]&inside[1:]&(np.diff(tt)==60)]
    elif kind==3:eligible=inside&((tt+60)%300==0)
    elif kind==4:eligible=close<=top-.25*atr
    elif kind==5:
        if len(path)<15 or tt[14]-tt[0]!=840 or path[:15].max()>=.25*risk:return base
        eligible=np.arange(len(path))==14
    else:raise ValueError(kind)
    choices=np.flatnonzero(eligible)
    if not len(choices):return base
    n=int(choices[0])+1
    j=i+n
    price=mkt.o[j]
    if price>=entry+tp or price<=entry-sl:return base
    # If a pre-existing trailing stop is crossed at this open its fill
    # is at the same slipped bid as the immediate market exit.
    pnl=price-entry-mkt.slip
    cost=(mkt.sp[i]+mkt.sp[j])/2+2*mkt.slip
    active=int(path[:n].max()>=trigger*risk)
    return (int(mkt.t[j]),risk,pnl,cost,0.,'SAIDA_'+str(kind),False,path[:n],
            entry,sl,tp,reserved,active)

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
            trigger=BE[code]
            pct=.5
            i=mkt.t.searchsorted(t)
            spread=mkt.sp[i]
            original_exit=trailing(mkt,row,b,trigger)
            if original_exit is None:continue
            r=early(mkt,i,original_exit,int(code[-1]),round(info.top*1e5),info.atr,trigger)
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
            ledger.append(dict(**key,spread_pts=spread,topo=info.top,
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
    for feed in ['deriv','tick']:
        if feed=='deriv':
            m=deriv
            train_cuts=TRAIN_CUTS
            cuts=TRAIN_CUTS[3:]
        else:
            m=tickdata(deriv)
            train_cuts=[int(pd.Timestamp(f'{yr}-{month:02d}-01').timestamp()) for yr in [2019,2020,2021] for month in [1,4,7,10]]+[CUTS[0]]
            cuts=train_cuts[4:]
        pool=prepare(m,feed,cuts)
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
    (OUT/'replay.ok').write_text(str(len(ledger)))
if __name__=='__main__':main()
