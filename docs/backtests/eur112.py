"""Gen 1.12. Reuse the quarterly predictions, testing each intervention in isolation."""
from eur111 import P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,protect,gzip,json,sha256,pd,np,techrows,draw,CASES,OUT as REF
OUT=REF.parent/'eurusd-112'
OUT.mkdir(exist_ok=True)
RULES={'Base':'B ou D','T1':'Só B','T2':'D com retorno negativo','T3':'D com queda de pelo menos 1%',
       'T4':'EMA20 abaixo da EMA50','T5':'Meio risco contra a tendência','T6':'D com XGBoost'}
def daily(m,times):
    days=m.groupby(m.index//86400).c.agg(['last','size'])
    close=days.loc[days['size']>=1000,'last']
    features=pd.DataFrame(dict(ret20=close.pct_change(20)*100,dia=close.index))
    for n in (20,50):
        features['ema'+str(n)]=close.ewm(span=n,adjust=False,min_periods=n).mean()
    prior=pd.Index(times)//86400-1
    f=features.reindex(prior,method='ffill').reset_index(drop=True)
    assert (f.dia.to_numpy()<=prior).all()
    return f

def prepare(m,rows,feed,cuts):
    pool=[r for r in rows if cuts[0]<=r[0]<cuts[-1]]
    times=[r[0] for r in pool]
    d=pd.read_csv(REF/(feed+'_sinais.csv'))
    assert d.sinal.tolist()==[stamp(t) for t in times]
    assert (d.B==((d.adx3>0)&(d.prob>=.50))).all()
    assert (d.D==((d.retomada==1)&d.vol_rel.between(.75,1.25))).all()
    f=daily(m,times)
    n=len(times)//2
    pd.testing.assert_frame_equal(f.iloc[:n],daily(m.loc[:times[n-1]-60],times[:n]))
    d=d.join(f)
    assert d.loc[d.B|d.D,['ret20','ema20','ema50']].notna().all().all()
    d['passa_Base']=d.B|d.D
    d['passa_T1']=d.B
    d['passa_T2']=d.B|(d.D & (d.ret20<0))
    d['passa_T3']=d.B|(d.D & (d.ret20<=-1))
    d['passa_T4']=d.passa_Base & (d.ema20<d.ema50)
    d['passa_T5']=d.passa_Base
    d['passa_T6']=d.B|(d.D & (d.prob>=.50))
    d.to_csv(OUT/(feed+'_sinais.csv'),index=False)
    print(feed,d.filter(like='passa_').sum().to_dict(),flush=True)
    return [(row,('BD' if e.B and e.D else 'B' if e.B else 'D'),e) for row,e in zip(pool,d.itertuples()) if e.B or e.D]

def run(mkt,scenario,code,year,rows,ledger,annual,quarter,feed,cuts,tracks):
    name=RULES[code]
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
            if not getattr(info,'passa_'+code):continue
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
            reduced=(code=='T5' and info.ema20>info.ema50)
            pct=.25 if reduced else .50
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
            ledger.append(dict(**key,sinal=stamp(signal),vol_rel=info.vol_rel,regime=info.regime,vol=info.vol,adx=info.adx,prob=info.prob,reduzido=reduced,ret20=info.ret20,ema20=info.ema20,ema50=info.ema50,origem=source,risco_pct=pct,gatilho=trigger,trimestre=pd.Timestamp(a,unit="s").quarter,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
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
        pool=prepare(m,rows,feed,cuts)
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
    names=['fontes.csv','tick_fontes.csv','tick_treinos.csv','deriv_treinos.csv','tick_previsoes.csv','deriv_previsoes.csv']
    for n in names:(OUT/n).write_bytes((REF/n).read_bytes())
    (OUT/'origens.txt').write_text(''.join(sha256((REF/n).read_bytes()).hexdigest()+'  eurusd-111/'+n+'\n'
        for n in names+['deriv_sinais.csv','tick_sinais.csv','operacoes.csv']))
    (OUT/'replay.ok').write_text(str(len(ledger)))
if __name__=='__main__':main()
