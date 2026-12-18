"""EURUSD Gen 1.23. Offline M1 management replay on fixed Gen 1.22 C signals."""
from eur120 import (P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,pd,np,draw,
                    CASES,REF,prepare,read_tick)
from eur119 import baseline
from eur116 import trailing
from bisect import bisect_right
import eur119,eur120
OLD=REF.parent/'eurusd-122'
OUT=REF.parent/'eurusd-123'
CODES='0ABCDEF'
RULES=dict(zip(CODES,['1.22 C','BE 0,35R','BE 0,50R','BE 0,75R','Trailing 0,50R','Alta H4','Risco menor na baixa H4']))
BE=dict(zip(CODES,[1.,.35,.5,.75,.5,1.,1.]))

def risk_pct(k,regime):
    if k=='E' and regime!='alta':return 0.
    return .25 if k=='F' and regime=='baixa' else .50

def earlier(mkt,i,raw,threshold):
    """Overlay a flat break-even stop on the original trailing path.
    The original trailing stop always dominates flat BE once installed."""
    end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved,activated=raw
    assert not swap and not reserved and reason!='lacuna'
    count=mkt.t.searchsorted(end)-i
    if count<2:return raw
    stop=entry+mkt.slip
    bids=mkt.c[i:i+count]
    allowed=(np.maximum.accumulate(bids-stop)>=threshold*risk)&(bids>=stop+22)
    # Stop is live only after the triggering minute. End excludes the next quote.
    hits=np.flatnonzero(np.maximum.accumulate(allowed[:-1]) & (mkt.l[i+1:i+count]<=stop))
    if not len(hits):return (*raw[:-1],int(activated or allowed[:-1].any()))
    k=int(hits[0])+1
    j=i+k
    price=mkt.o[j]
    exit_time=int(mkt.t[j])+60
    # The old stop may already have trailed above BE in this minute.
    if exit_time==end and reason in ('TRAIL','BE'):return raw
    if price>=entry+tp:return raw
    assert k<=len(path) and exit_time<=end
    cost=(mkt.sp[i]+mkt.sp[j])/2+2*mkt.slip
    return (exit_time,risk,min(stop,price)-stop,cost,0.,'BE',
            bool(price>stop and mkt.h[j]>=entry+tp),path[:k],entry,sl,tp,0.,1)

def simulate(mkt,pool,ind,cuts,scenario,selection):
    cache={}
    for row,v in pool:
        sig=row[0]
        if stamp(sig) not in selection:continue
        t=sig+60*CASES[scenario][2]
        i=mkt.t.searchsorted(t)
        cut=cuts[bisect_right(cuts,sig)]
        if i==len(mkt.t) or mkt.t[i]!=t or t>=cut:continue
        row=(t,*row[1:])
        raw=trailing(mkt,row,cut,1.)
        if raw is None:continue
        outcomes={'0':baseline(mkt,i,raw,v,ind,1.)}
        for k in 'ABC':
            outcomes[k]=baseline(mkt,i,earlier(mkt,i,raw,BE[k]),v,ind,BE[k])
        outcomes['D']=baseline(mkt,i,trailing(mkt,row,cut,.50),v,ind,.50)
        outcomes['E']=outcomes['F']=outcomes['0']
        cache[t]=outcomes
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
            i=mkt.t.searchsorted(t)
            spread=mkt.sp[i]
            if t not in scores:continue
            r=scores[t][code]
            pct=risk_pct(code,info.regime)
            if pct==0:continue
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
    # Only information available before entry. Never load realised P/L for decisions.
    signals=pd.read_csv(OLD/'previsoes.csv',usecols=['fonte','sinal','cenario','previsto_R','d1_baixa','dist_d1','f3','h4'])
    signals=signals[signals.cenario=='base'].copy()
    assert not signals.duplicated(['fonte','sinal']).any()
    assert np.array_equal((signals.previsto_R>0)&(~signals.d1_baixa|(signals.dist_d1>-.0025)),signals.f3)
    signals.to_csv(OUT/'sinais_fixos.csv',index=False)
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
        sel=signals[(signals.fonte==feed)&(signals.f3==1)].set_index('sinal')
        selected={stamp(r[0]):v.regime for r,v in pool if stamp(r[0]) in sel.index}
        assert selected==sel.h4.to_dict()
        print(feed,'Gen 1.22 C',len(sel),'sinais',flush=True)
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
            probs=simulate(market,pool,ind,cuts,scenario,selected)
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
    for n in ['fontes.csv','tick_fontes.csv']:(OUT/n).write_bytes((REF/n).read_bytes())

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
