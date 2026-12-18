"""EURUSD Gen 1.9. Offline paired BD variants using the frozen Gen 1.8 signals."""
from eur14_prep import CACHE,OUT as PREV,P,fmt,pd,np,json,gzip
from eur13 import Replay,roll,stats,stamp
from eur14 import TRAIN_CUTS
CUTS=TRAIN_CUTS[4:]
from hashlib import sha256
REF=PREV.parent/'eurusd-18'
OUT=PREV.parent/'eurusd-19'
OUT.mkdir(exist_ok=True)
YEARS=tuple(range(2022,2027))
RULES={
 'BD':'Gen 1.8 · BD',
 'A':'BE 0,75R em B',
 'B':'BE 0,75R em todas',
 'C':'BE 1R em B',
 'D':'Trailing após 1R',
 'E':'Risco 0,75% em D',
 'F':'Risco 0,75% no acordo'}
def config(code,source):
    trigger=.5
    if code=='B' or (code=='A' and source!='D'):trigger=.75
    if code=='C' and source!='D':trigger=1.
    increase=(code=='E' and source!='B') or (code=='F' and source=='BD')
    return trigger,.75 if increase else .5
def atr14(mkt):
    prev=np.r_[mkt.c[0],mkt.c[:-1]]
    tr=np.maximum(mkt.h,prev)-np.minimum(mkt.l,prev)
    return pd.Series(tr).ewm(alpha=1/14,adjust=False,min_periods=14).mean().to_numpy()
def protect(mkt,row,cut,trigger,trail):
    # Use the unaltered static fill as the horizon. A tightened stop can only
    # shorten it. Revisions at a closed M1 are first effective on the next M1.
    t=row[0]
    rollover=roll(t//86400*86400)[0]
    result=mkt.sim(-1,row,8,cut)
    if result is None:return
    end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved=result
    i=mkt.t.searchsorted(t)
    j=mkt.t.searchsorted(end)
    # In a missing deadline bar, the fallback is the opening quote only.
    gap=(reason=='lacuna')
    z=j+int(gap)
    times=mkt.t[i:z]
    sp=mkt.sp[i:z]
    ask=mkt.c[i:z]+sp
    paid=reserved*(times>=rollover)
    profit=entry-ask-mkt.slip-paid
    active=np.maximum.accumulate(profit)>=trigger*risk
    if not active.any():return (*result,0)
    # Only request the full floor when broker distance permits it.
    floor=entry-mkt.slip-np.ceil(paid-1e-10)
    proposal=floor.copy()
    if trail:
        peak=np.maximum.accumulate(profit)
        distance=np.clip(3*mkt.atr[i:z],.25*risk,.75*risk)
        desired=entry-mkt.slip-np.ceil(paid+peak-distance-1e-10)
        permitted=np.maximum(desired,ask+22)
        proposal=np.where(peak>=risk,np.minimum(floor,permitted),floor)
        assert np.isfinite(proposal).all()
    active&=proposal>=ask+22
    new=np.minimum.accumulate(np.where(active,proposal,entry+sl))
    stop=np.r_[entry+sl,new[:-1]]
    changed=stop<entry+sl
    high=mkt.h[i:z]+sp
    if gap:high[-1]=mkt.o[j]+sp[-1]
    hit=changed&(high>=stop)
    if not hit.any():return (*result,int(changed.any()))
    k=int(hit.argmax())
    opening=mkt.o[i+k]+sp[k]
    if opening<=entry-tp:return (*result,1)
    exit_time=int(times[k]+(0 if gap and i+k==j else 60))
    tie=bool(opening<stop[k] and not (gap and i+k==j) and mkt.l[i+k]+sp[k]<=entry-tp)
    cost=(mkt.sp[i]+sp[k])/2+2*mkt.slip
    net=entry-max(opening,stop[k])-mkt.slip-paid[k]
    return (exit_time,risk,net,cost,paid[k],'TRAIL' if trail and (proposal[:k]<floor[:k]).any() else 'BE',tie,profit[:k],
            entry,sl,tp,reserved,1)

def run(mkt,scenario,code,year,rows,ledger,annual,quarter):
    name=RULES[code]
    key=dict(modelo=code,ano=year,lado='SELL',cenario=scenario)
    equity=10000.
    day=-1
    free=losses=0
    start=4*(year-2022)
    allpoints=[equity]
    first=len(ledger)
    for k in range(4):
        a,b=CUTS[start+k:start+k+2]
        path_q=[equity]
        first_q=len(ledger)
        for row,source in rows:
            t=row[0]
            if not a<=t<b or t<free:continue
            if day!=t//86400:
                day=t//86400
                opening=equity
            if equity<=.97*opening:continue
            trigger,pct=config(code,source)
            r=protect(mkt,row,b,trigger,code=='D')
            if r is None:continue
            end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved,activated=r
            lot=min(50.,np.floor(equity*pct/risk)/100)
            if lot<.01:continue
            assert risk*lot<=equity*pct/100+1e-8 and t<end<=b
            before=equity
            path_q.extend(equity+path*lot)
            equity=round(equity+net*lot,8)
            path_q.append(equity)
            losses=losses+1 if net<0 else 0
            free=max(end,t+60*(60 if losses>=3 else 30 if losses else 15))
            intra=np.r_[before,before+path*lot,equity]/before
            ledger.append(dict(**key,origem=source,risco_pct=pct,gatilho=trigger,trimestre=k+1,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
                risco=risk*lot,lote=lot,sl_pts=sl,tp_pts=tp,motivo=reason,ambiguo=tie,
                minutos=(end-t)//60,reserva_swap=reserved*lot,swap=swap*lot,execucao=fee*lot,
                bruto=(net+swap+fee)*lot,custo=(fee+swap)*lot,liquido=net*lot,saldo=equity,
                protegida=activated,antes=before,retorno=net*lot/before,max_rel=intra.max(),min_rel=intra.min(),
                mfe_R=max(0.,net,path.max() if len(path) else 0.)/risk,
                dd_interno=(1-intra/np.maximum.accumulate(intra)).max()))
        allpoints.extend(path_q[1:])
        quarter.append(dict(**stats(key,ledger[first_q:],path_q),trimestre=k+1))
    result=stats(key,ledger[first:],allpoints)
    annual.append(dict(**result,controle="BD",regra=name,
        positivos=sum(o['liquido']>0 for o in quarter[-4:]),ativos=sum(o['n']>0 for o in quarter[-4:])))



def main():
    m,rows,_,_=pd.read_pickle(CACHE/'data.pkl')
    assert CUTS[0]==int(pd.Timestamp('2022-01-01',tz='UTC').timestamp()) and len(CUTS)==21
    assert m.index.is_unique and m.index.is_monotonic_increasing and m.index[-1]==CUTS[-1]-60
    spec=json.load(gzip.open(P.parent/'forex-20261215'/'deriv.json.gz'))['markets']['EURUSD']['specs']
    assert spec['swap_short']==-2.64 and spec['trade_tick_value']==1
    ledger,annual,quarters=[],[],[]
    pool=[r for r in rows if r[0]>=CUTS[0]]
    assert all(r[0]<v[0] for r,v in zip(pool,pool[1:]))
    signals=pd.read_csv(REF/'sinais.csv',index_col='entrada')
    assert signals.index.tolist()==[stamp(r[0]) for r in pool]
    assert (signals.passa_BD==(signals.passa_B|signals.passa_D)).all()
    assert (signals.passa_B==((signals.adx3>0)&(signals.prob>=.50))).all()
    assert (signals.passa_D==(signals.m15 & signals.vol_rel.between(.75,1.25))).all()
    pool=[(r,'BD' if u.passa_B and u.passa_D else 'B' if u.passa_B else 'D')
          for r,u in zip(pool,signals.itertuples()) if u.passa_BD]
    assert len(pool)==124
    for n in ['sinais.csv','treinos_B.csv','previsoes_B.csv']:
        (OUT/n).write_bytes((REF/n).read_bytes())
    (OUT/'origens.txt').write_text(''.join(sha256((REF/n).read_bytes()).hexdigest()+'  eurusd-18/'+n+'\n'
        for n in ['sinais.csv','treinos_B.csv','previsoes_B.csv','operacoes.csv','monte_carlo.csv']))
    print('Elegíveis',len(pool),'M1',len(m),flush=True)
    for scenario in ['base','alto']:
        market=Replay(m,scenario=='alto',spec)
        market.atr=atr14(market)
        for code in RULES:
            for year in YEARS:
                run(market,scenario,code,year,pool,ledger,annual,quarters)
        print(scenario,len(ledger),flush=True)
        del market
    for name,items in [('anual',annual),('trimestral',quarters),('operacoes',ledger)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.12f')
    (OUT/'fontes.csv').write_bytes((PREV/'fontes.csv').read_bytes())
    (OUT/'replay.ok').write_text(str(len(ledger)))
    for cost in ['base','alto']:
        print(cost,pd.DataFrame(annual).query('cenario==@cost').pivot(index='modelo',columns='ano',values='liquido').round(2))
if __name__=='__main__':main()
