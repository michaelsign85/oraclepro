"""Gen 1.16. London BUY variants. Standalone local experiment, no trading APIs."""
from eur113 import (P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,pd,np,draw,
                    CASES,REF,frame,signals,order,protect,roll,early_cuts,OUT as PREV)
from eur114 import entries
OUT=REF.parent/'eurusd-116'
OUT.mkdir(exist_ok=True)
RULES={'B4':'Original 1.13','A':'Confirmação + amplitude + trailing',
       'B':'Espera 1 min + amplitude + trailing','C':'Confirmação + trailing 0,75R',
       'D':'Confirmação + trailing 1,25R','E':'Confirmação + trailing amplo',
       'F':'Confirmação + trailing + spread até 1 pip'}
BE={'B4':.5,'A':1.,'B':1.,'C':.75,'D':1.25,'E':1.,'F':1.}
def spread_ok(points):
    return points<=10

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
        one=m.iloc[i:i+30]
        n=np.flatnonzero(one.index!=t+60*np.arange(len(one)))
        a,b=entries(one.iloc[:int(n[0])] if len(n) else one,v.top)
        normal=1<=v.ratio<=3
        offset={'B4':0,'A':a if normal else None,'B':1 if normal else None,
                'C':a,'D':a,'E':a,'F':a}
        for k,delay in offset.items():
            if delay is None:continue
            start=t+60*delay
            pool[k].append((order(start,v.atr),v))
            audit.append(dict(modelo=k,rompimento=stamp(t),sinal=stamp(start),espera=delay,
                     maxima=v.top,minima=v.bottom,atr_pts=v.atr,amplitude_atr=v.ratio,
                     tendencia_h1=v.tendencia,regime_h4=v.regime,min_m15=v.low))
    pd.DataFrame(audit).to_csv(OUT/(feed+'_sinais.csv'),index=False)
    print(feed,{k:len(r) for k,r in pool.items()},flush=True)
    return pool

def trailing(mkt,row,cut,trigger=1.,wide=False):
    t=row[0]
    assert t+8*3600<roll(t//86400*86400)[0]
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
    # Use only closed bids. Compute ATR with carry-in from the previous 14 bars.
    lo=max(1,i-13)
    tr=np.maximum(mkt.h[lo:z],mkt.c[lo-1:z-1])-np.minimum(mkt.l[lo:z],mkt.c[lo-1:z-1])
    atr=np.full(len(bid),np.nan)
    if len(tr)>=14:
        vals=np.convolve(tr,np.ones(14)/14,'valid')
        atr[-len(vals):]=vals
    peak=np.maximum.accumulate(bid)
    trail=np.floor(peak-(np.maximum(.50*risk,4*atr) if wide else np.maximum(.35*risk,3*atr)))
    proposal=np.maximum(proposal,np.minimum(bid-22,np.where(np.isfinite(trail),trail,proposal)))
    active=(np.maximum.accumulate(profit)>=trigger*risk)&(proposal<=bid-22)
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
    return (exit_time,risk,net,cost,paid[k],('TRAIL' if stop[k]>entry+mkt.slip else 'BE'),tie,profit[:k],entry,sl,tp,reserved,1)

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
            if code=='F' and not spread_ok(spread):continue
            if code=='B4':r=protect(mkt,row,b)
            else:r=trailing(mkt,row,b,trigger,code=='E')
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
            # Measure post-entry reversals on a fixed horizon for diagnostics only.
            j=mkt.t.searchsorted(t+900)
            back15=bool((mkt.c[i:j]<=round(info.top*1e5)).any()) if j-i==15 else None
            ledger.append(dict(**key,spread_pts=spread,retorno_faixa_15m=back15,sinal=stamp(signal),vol_rel=info.vol_rel,regime=info.regime,vol=info.vol,rompimento=stamp(info.Index),amplitude_atr=info.ratio,atr_pts=info.atr,risco_pct=pct,gatilho=trigger,trimestre=pd.Timestamp(a,unit="s").quarter,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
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
