"""EURUSD Gen 1.24. Offline M1 management replay on fixed Gen 1.22 C signals."""
from eur120 import (P,CACHE,Replay,stats,stamp,CUTS,TRAIN_CUTS,gzip,json,pd,np,draw,
                    CASES,REF,prepare,read_tick)
from eur119 import baseline
from eur116 import trailing
from bisect import bisect_right
import eur119,eur120
OLD=REF.parent/'eurusd-122'
OUT=REF.parent/'eurusd-124'
from eur123 import earlier
from eur113 import frame
CODES=['23B','23D','A','B','C','D','E','F']
RULES=dict(zip(CODES,['1.23 B','1.23 D','Trailing 0,60R','Trailing 0,75R','Trailing 0,90R',
                     'Proteger 25%','Proteger 40%','Trailing por força H4']))
START=dict(zip(CODES,[1.,.5,.6,.75,.9,.5,.5,None]))

def strength(m):
    h=frame(m,14400)
    pos,neg=h.h.diff(),-h.l.diff()
    def smooth(x):return x.ewm(alpha=1/14,min_periods=14,adjust=False).mean()
    plus=smooth(pos.where((pos>0)&(pos>neg),0.))
    minus=smooth(neg.where((neg>0)&(neg>pos),0.))
    # The common smoothed TR denominator cancels from DX.
    return smooth(100*(plus-minus).abs()/(plus+minus).replace(0.,np.nan))

def strong(regime,adx):
    return regime=='alta' and adx>=25

def fraction_stop(mkt,i,raw,part):
    end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved=raw
    assert not swap and not reserved and reason!='lacuna'
    j=mkt.t.searchsorted(end)
    bid=mkt.c[i:j]
    if len(bid)<2:return (*raw,0)
    be=entry+mkt.slip
    profit=bid-be
    peak=np.maximum.accumulate(profit)
    # Protect a fraction of the largest net close. Only move forward and never use
    # the current low to fill a stop first proposed at the close of this minute.
    candidate=np.minimum(bid-22,be+np.floor(peak*part))
    valid=(peak>=risk*.50)&(candidate>=be)
    stops=np.r_[entry-sl,np.maximum.accumulate(np.where(valid,candidate,entry-sl))[:-1]]
    live=stops>=be
    hits=np.flatnonzero(live & (mkt.l[i:j]<=stops))
    if not len(hits):return (*raw,int(live.any()))
    k=int(hits[0])
    at=i+k
    opening=mkt.o[at]
    if opening>=entry+tp:return (*raw,1)
    tie=bool(opening>stops[k] and mkt.h[at]>=entry+tp)
    cost=(mkt.sp[i]+mkt.sp[at])/2+2*mkt.slip
    pnl=min(opening,stops[k])-be
    return (int(mkt.t[at]+60),risk,pnl,cost,0.,'TRAIL' if stops[k]>be else 'BE',
            tie,profit[:k],entry,sl,tp,0.,1)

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
        raw=mkt.sim(1,row,8,cut)
        if raw is None:continue
        outcomes={}
        for k in ('23B','23D','A','B','C'):
            tr=trailing(mkt,row,cut,START[k])
            protected=earlier(mkt,i,tr,.50) if START[k]>.50 else tr
            outcomes[k]=baseline(mkt,i,protected,v,ind,.50)
        for k,part in [('D',.25),('E',.4)]:
            outcomes[k]=baseline(mkt,i,fraction_stop(mkt,i,raw,part),v,ind,.50)
        adx=selection[stamp(sig)]
        outcomes['adx']=adx
        outcomes['F']=outcomes['23B' if strong(v.regime,adx) else '23D']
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
            trigger=.50
            i=mkt.t.searchsorted(t)
            spread=mkt.sp[i]
            if t not in scores:continue
            r=scores[t][code]
            pct=.50
            adx=scores[t]['adx']
            start=START[code] if code!='F' else (1. if strong(info.regime,adx) else .5)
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
            ledger.append(dict(**key,adx_h4=adx,inicio_trailing=start,spread_pts=spread,topo=info.top,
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
        h4=strength(m)
        selected={stamp(row[0]):float(h4.asof(v.Index)) for row,v in pool if stamp(row[0]) in selected}
        assert np.isfinite(list(selected.values())).all()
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
