"""EURUSD Gen 1.10. Offline paired BD variants using the frozen Gen 1.8 signals."""
from eur14_prep import CACHE,OUT as PREV,P,fmt,pd,np,json,gzip
from eur13 import Replay,roll,stats,stamp
from eur14 import TRAIN_CUTS
CUTS=TRAIN_CUTS[4:]
from hashlib import sha256
REF=PREV.parent/'eurusd-19'
OUT=PREV.parent/'eurusd-110'
OUT.mkdir(exist_ok=True)
YEARS=tuple(range(2022,2027))
from eur19 import protect
RULES={
 '19A':'Gen 1.9 A · BE seletivo',
 '19E':'Gen 1.9 E · lote seletivo',
 'A':'BE seletivo + D a 0,75%',
 'B':'BE seletivo + D a 0,65%',
 'C':'BE seletivo + D a 1%',
 'D':'Risco uniforme de 0,75%',
 'E':'A com corte após 2 perdas',
 'F':'A com ajuste por ATR'}
def config(code,source,vol,reduced):
    trigger=.75 if source!='D' and code not in ('19E','D') else .5
    pct=.5
    if source!='B':
        pct={'19A':.5,'B':.65,'C':1.}.get(code,.75)
    if code=='D':pct=.75
    if code=='E' and reduced:pct*=.5
    if code=='F':pct/=min(2.,max(1.,vol))
    return trigger,pct

def run(mkt,scenario,code,year,rows,ledger,annual,quarter):
    name=RULES[code]
    key=dict(modelo=code,ano=year,lado='SELL',cenario=scenario)
    equity=10000.
    day=-1
    free=losses=0
    reduced=False
    start=4*(year-2022)
    allpoints=[equity]
    first=len(ledger)
    for k in range(4):
        a,b=CUTS[start+k:start+k+2]
        path_q=[equity]
        first_q=len(ledger)
        for row,source,vol in rows:
            t=row[0]
            if not a<=t<b or t<free:continue
            if day!=t//86400:
                day=t//86400
                opening=equity
            if equity<=.97*opening:continue
            trigger,pct=config(code,source,vol,reduced)
            r=protect(mkt,row,b,trigger,False)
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
            ledger.append(dict(**key,vol_rel=vol,reduzido=(code=='E' and reduced),origem=source,risco_pct=pct,gatilho=trigger,trimestre=k+1,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
                risco=risk*lot,lote=lot,sl_pts=sl,tp_pts=tp,motivo=reason,ambiguo=tie,
                minutos=(end-t)//60,reserva_swap=reserved*lot,swap=swap*lot,execucao=fee*lot,
                bruto=(net+swap+fee)*lot,custo=(fee+swap)*lot,liquido=net*lot,saldo=equity,
                protegida=activated,antes=before,retorno=net*lot/before,max_rel=intra.max(),min_rel=intra.min(),
                mfe_R=max(0.,net,path.max() if len(path) else 0.)/risk,
                dd_interno=(1-intra/np.maximum.accumulate(intra)).max()))
            # A zero closes a loss streak, but does not restore full sizing.
            if losses>=2:reduced=True
            if net>0:reduced=False
        allpoints.extend(path_q[1:])
        quarter.append(dict(**stats(key,ledger[first_q:],path_q),trimestre=k+1))
    result=stats(key,ledger[first:],allpoints)
    annual.append(dict(**result,controle="19A/19E",regra=name,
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
    pool=[(r,'BD' if u.passa_B and u.passa_D else 'B' if u.passa_B else 'D',u.vol_rel)
          for r,u in zip(pool,signals.itertuples()) if u.passa_BD]
    assert len(pool)==124 and all(np.isfinite(v) and v>0 for _,_,v in pool)
    for n in ['sinais.csv','treinos_B.csv','previsoes_B.csv']:
        (OUT/n).write_bytes((REF/n).read_bytes())
    (OUT/'origens.txt').write_text(''.join(sha256((REF/n).read_bytes()).hexdigest()+'  eurusd-19/'+n+'\n'
        for n in ['sinais.csv','treinos_B.csv','previsoes_B.csv','operacoes.csv','monte_carlo.csv']))
    print('Elegíveis',len(pool),'M1',len(m),flush=True)
    for scenario in ['base','alto']:
        market=Replay(m,scenario=='alto',spec)
        for code in RULES:
            for year in YEARS:
                run(market,scenario,code,year,pool,ledger,annual,quarters)
        print(scenario,len(ledger),flush=True)
        del market
    for name,items in [('anual',annual),('trimestral',quarters),('operacoes',ledger)]:
        pd.DataFrame(items).to_csv(OUT/(name+'.csv'),index=False,float_format='%.12f')
    (OUT/'fontes.csv').write_bytes((REF/'fontes.csv').read_bytes())
    (OUT/'replay.ok').write_text(str(len(ledger)))
    for cost in ['base','alto']:
        print(cost,pd.DataFrame(annual).query('cenario==@cost').pivot(index='modelo',columns='ano',values='liquido').round(2))
if __name__=='__main__':main()
