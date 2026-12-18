"""EURUSD 1.4. Isolated variants of the H1/H4 short strategy. No orders."""
from eur14_prep import CACHE,OUT,CUTS,P,fmt,pd,np,json,gzip
from eur13 import Replay,roll,stats,stamp
from eur12 import XGBRegressor
from bisect import bisect_right
from math import ceil

RULES={
 'A8':('Referência 8h',8), 'A6':('Prazo 6h',6),'A10':('Prazo 10h',10),'A12':('Prazo 12h',12),
 'B':('Fechar antes do rollover',8),
 'C50':('Breakeven 0,50R',8),'C75':('Breakeven 0,75R',8),'C100':('Breakeven 1R',8),
 'D15':('Trailing 1,5 ATR',8),'D20':('Trailing 2 ATR',8),'D25':('Trailing 2,5 ATR',8),
 'E':('XGBoost EV > 0',8)}
TRAIN_CUTS=[int(pd.Timestamp(f'{y}-{q:02d}-01',tz='UTC').timestamp()) for y in (2021,2022,2023) for q in (1,4,7,10)]+CUTS
def train(mkt,rows,x):
    samples=[]
    for row in rows:
        t=row[0]
        cut=TRAIN_CUTS[bisect_right(TRAIN_CUTS,t)]
        result=mkt.sim(-1,row,8,cut)
        if result is not None:
            end,risk,net=result[:3]
            samples.append((t,end,net/risk))
    t,end,y=map(np.asarray,zip(*samples))
    X=x.loc[t].astype(float)
    audit,forecasts=[],[]
    keep=set()
    for begin,finish in zip(CUTS,CUTS[1:]):
        train=(t+8*3600<begin)&(end<begin)
        mask=(t>=begin)&(t<finish)
        assert train.sum()>=70 and end[train].max()<begin
        clf=XGBRegressor(n_estimators=64,max_depth=2,learning_rate=.04,min_child_weight=12,
            reg_lambda=10,subsample=.85,colsample_bytree=.85,random_state=1401,n_jobs=2,tree_method='hist')
        clf.fit(X.loc[train],y[train])
        pred=clf.predict(X.loc[mask]) if mask.any() else np.array([])
        assert np.isfinite(pred).all()
        keep.update(t[mask][pred>0])
        forecasts.extend(dict(entrada=stamp(i),previsao_R=v,realizado_isolado_R=r) for i,v,r in zip(t[mask],pred,y[mask]))
        audit.append(dict(teste=stamp(begin),fim_exclusivo=stamp(finish),inicio_treino=stamp(t[train].min()),
            ultimo_rotulo=stamp(end[train].max()),n_treino=train.sum(),n_teste=mask.sum(),aprovados=(pred>0).sum(),
            media_R_treino=y[train].mean()))
    for name,items in [('treinos',audit),('previsoes',forecasts)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False)
    return keep

def protect(mkt,row,cut,key,atr):
    # Use the unaltered static fill as the horizon. A tightened stop can only
    # shorten it. Revisions at a closed M1 are first effective on the next M1.
    t=row[0]
    rollover=roll(t//86400*86400)[0]
    if key=='B':cut=min(cut,rollover-600)
    result=mkt.sim(-1,row,RULES[key][1],cut)
    if result is None:return
    if key[0] not in 'CD':return (*result,0)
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
    trigger=(int(key[1:])/100 if key[0]=='C' else .75)*risk
    active=np.maximum.accumulate(profit)>=trigger
    if not active.any():return (*result,0)
    if key[0]=='C':
        # Lock the fill, allowance for market slippage and already paid swap.
        proposal=entry-mkt.slip-np.ceil(paid)
    else:
        # Chandelier from best M1 close and the latest fully closed M15 ATR.
        idx=atr[0].searchsorted(times+60,side='right')-1
        assert idx.min()>=0
        proposal=np.ceil(np.minimum.accumulate(ask)+int(key[1:])/10*atr[1][idx])
    proposal=np.maximum(proposal,ask+22)
    if key[0]=='C':
        # Until the broker distance permits the full move, leave the old SL.
        active=active&(proposal<=entry-mkt.slip-np.ceil(paid))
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
    return (exit_time,risk,net,cost,paid[k],'BE' if key[0]=='C' else 'TRAIL',tie,profit[:k],
            entry,sl,tp,reserved,1)
def run(mkt,scenario,code,year,rows,atr,ledger,annual,quarter):
    name,hours=RULES[code]
    key=dict(modelo=code,ano=year,lado='SELL',cenario=scenario)
    equity=10000.
    day=-1
    free=losses=0
    start=4*(year-2024)
    allpoints=[equity]
    first=len(ledger)
    for k in range(4):
        a,b=CUTS[start+k:start+k+2]
        path_q=[equity]
        first_q=len(ledger)
        for row in rows:
            t=row[0]
            if not a<=t<b or t<free:continue
            if day!=t//86400:
                day=t//86400
                opening=equity
            if equity<=.97*opening:continue
            r=protect(mkt,row,b,code,atr)
            if r is None:continue
            end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved,activated=r
            lot=min(50.,np.floor(equity*.5/risk)/100)
            if lot<.01:continue
            assert risk*lot<=equity*.005+1e-8 and t<end<=b
            before=equity
            path_q.extend(equity+path*lot)
            equity=round(equity+net*lot,8)
            path_q.append(equity)
            losses=losses+1 if net<0 else 0
            free=max(end,t+60*(60 if losses>=3 else 30 if losses else 15))
            intra=np.r_[before,before+path*lot,equity]/before
            ledger.append(dict(**key,trimestre=k+1,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
                risco=risk*lot,lote=lot,sl_pts=sl,tp_pts=tp,motivo=reason,ambiguo=tie,
                minutos=(end-t)//60,reserva_swap=reserved*lot,swap=swap*lot,execucao=fee*lot,
                bruto=(net+swap+fee)*lot,custo=(fee+swap)*lot,liquido=net*lot,saldo=equity,
                protegida=activated,antes=before,retorno=net*lot/before,max_rel=intra.max(),min_rel=intra.min(),
                dd_interno=(1-intra/np.maximum.accumulate(intra)).max()))
        allpoints.extend(path_q[1:])
        quarter.append(dict(**stats(key,ledger[first_q:],path_q),trimestre=k+1))
    result=stats(key,ledger[first:],allpoints)
    annual.append(dict(**result,controle="A8",regra=name,
        positivos=sum(o['liquido']>0 for o in quarter[-4:]),ativos=sum(o['n']>0 for o in quarter[-4:])))


def main():
    m,rows,x,atr=pd.read_pickle(CACHE/'data.pkl')
    spec=json.load(gzip.open(P.parent/'forex-20261215'/'deriv.json.gz'))['markets']['EURUSD']['specs']
    assert spec['swap_short']==-2.64 and spec['trade_tick_value']==1
    ledger,annual,quarters=[],[],[]
    for scenario in ['base','alto']:
        market=Replay(m,scenario=='alto',spec)
        if scenario=='base':
            keep=train(market,rows,x)
            print('Filtro',len(keep),flush=True)
        for code in RULES:
            pool=[r for r in rows if r[0]>=CUTS[0] and (code!='E' or r[0] in keep)]
            for year in (2024,2025,2026):
                run(market,scenario,code,year,pool,(atr.index.to_numpy(),atr.to_numpy()),ledger,annual,quarters)
        print(scenario,len(ledger),flush=True)
        del market
    for name,items in [('anual',annual),('trimestral',quarters),('operacoes',ledger)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.12f')
    print(pd.DataFrame(annual).query("cenario=='base'").pivot(index='modelo',columns='ano',values='liquido').round(2))
if __name__=='__main__':main()
