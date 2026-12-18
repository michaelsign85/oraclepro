"""EURUSD generation 1.3. Offline research, independent portfolios."""
from eur13_prep import P,PREV,CACHE,OUT,fmt,FOLDS,END,pd,np,json,gzip
from eur12 import Market,sessions
from functools import lru_cache

# Reference rule codes are from generation 1.2.
REF={'A1':'B','B1':'A','T':'T','X':'X','EV':'E05','3R':'FX30','U':'CXU','O':'CXO'}
RULES={
'A1':('H1 + H4 · 1h','A1',1),'A2':('H1 + H4 · 2h','A1',2),'A4':('H1 + H4 · 4h','A1',4),'A8':('H1 + H4 · 8h','A1',8),
'B1':('M15 + H1 · 1h','B1',1),'B2':('M15 + H1 · 2h','B1',2),'B4':('M15 + H1 · 4h','B1',4),
'T':('Técnica M5','T',1),'X':('XGBoost EV > 0','X',1),'EV':('XGBoost EV > 0,05R','X',1),
'3R':('XGBoost alvo 3R','X',1),'U':('XGBoost Londres ou NY','X',1),'O':('XGBoost sobreposição','X',1),
'C':('EV > 0,05R + alvo 3R','EV',1),'D':('EV > 0,05R + Londres ou NY','EV',1),
'DL':('EV > 0,05R + Londres','EV',1),'DN':('EV > 0,05R + NY','EV',1),
'E':('EV > 0,05R + sobreposição','EV',1),'FT':('Técnica + D1','T',1),
'FX':('XGBoost + D1','X',1),'FE':('EV > 0,05R + D1','EV',1)}
@lru_cache(None)
def roll(day):
    date=pd.Timestamp(day,unit='s',tz='UTC')
    stamp=(date.tz_localize(None)+pd.Timedelta(hours=17)).tz_localize('America/New_York')
    return int(stamp.timestamp()),date.dayofweek,(date.month==12 and date.day in (24,31))

class Replay(Market):
    def __init__(self,m,stress,spec):
        super().__init__(m,stress)
        self.spec=spec
        self.factor=1.5 if stress else 1.

    def sim(self,s,row,hours,cut):
        t,distance,reward=row
        i=self.t.searchsorted(t)
        assert self.t[i]==t
        sp=self.sp[i]
        slip=self.slip
        entry=self.o[i]+(sp if s>0 else 0)+s*slip
        st=max(round(distance),22+sp+slip)
        tp=round(reward)
        if tp<22 or tp<1.2*st:return
        rollover,dow,holiday=roll(t//86400*86400)
        limit=min(t+hours*3600,cut)
        if dow==4 or holiday:limit=min(limit,rollover-600)
        assert limit>t
        rate=-self.spec['swap_long' if s==1 else 'swap_short']*self.factor
        # A missing last pre-roll quote can push a boundary exit past rollover.
        # Reserve in advance, charge only positions carried into the next session.
        fee=rate*(3 if dow==2 else 1) if limit>=rollover else 0.
        end=self.t.searchsorted(limit)
        last=end-1
        a=slice(i,last+1)
        ask=0 if s==1 else self.sp[a]
        bad=(self.l[a] if s==1 else self.h[a])+ask
        good=(self.h[a] if s==1 else self.l[a])+ask
        stop=(bad-entry)*s<=-st
        target=(good-entry)*s>=tp
        hit=stop|target
        tie=False
        if hit.any():
            k=int(hit.argmax())
            j=i+k
            first=s*(self.o[j]+(self.sp[j] if s<0 else 0)-entry)
            tie=bool(stop[k] and target[k] and -st<first<tp)
            if first>=tp or (not stop[k] and first>-st):
                net=tp
                reason='TP'
            else:
                net=min(first,-st)-slip
                reason='SL'
        else:
            j=last
            reason='prazo' if limit==t+hours*3600 else 'corte'
            net=s*(self.c[j]+(self.sp[j] if s<0 else 0)-entry)-slip
        # Total attribution against midquotes, no second deduction.
        cost=(sp+self.sp[j])/2+slip*(1+(reason!='TP'))
        path=(self.c[i:j]+(self.sp[i:j] if s<0 else 0)-entry)*s-slip
        # If there was no quote in the final minute, mark the first available opening.
        exit_time=int(self.t[j]+60)
        if reason in ('prazo','corte') and exit_time<limit and end<len(self.t):
            j=end
            exit_time=int(self.t[j])
            assert exit_time<cut
            net=min(tp,s*(self.o[j]+(self.sp[j] if s<0 else 0)-entry)-slip)
            cost=(sp+self.sp[j])/2+2*slip
            path=(self.c[i:j]+(self.sp[i:j] if s<0 else 0)-entry)*s-slip
            reason='lacuna'
        swap=fee if self.t[j]>=rollover else 0.
        if swap:path=path-swap*(self.t[i:j]>=rollover)
        return exit_time,st+slip+fee,net-swap,cost,swap,reason,tie,path,entry,st,tp,fee

def variants(fixed,ev,trend,market):
    pool={'A'+str(k):fixed['B'] for k in [1,2,4,8]}
    pool.update({'B'+str(k):fixed['A'] for k in [1,2,4]})
    pool['T']=fixed['T']
    pool['X']=[r for r in pool['T'] if ev.get(r[0],-1)>0]
    pool['EV']=[r for r in pool['X'] if ev[r[0]]>.05]
    for main,key in [('X','3R'),('EV','C')]:
        pool[key]=[]
        for t,dist,target in pool[main]:
            i=market.t.searchsorted(t)
            stop=max(round(dist),22+market.sp[i]+market.slip)
            if round(target)>=max(22,1.2*stop):
                pool[key].append((t,dist,3*(stop+market.slip)))
        sess=sessions([r[0] for r in pool[main]])
        for sym,window in ([('U','U'),('O','O')] if main=='X' else [('D','U'),('DL','L'),('DN','N'),('E','O')]):
            pool[sym]=[r for r,ok in zip(pool[main],sess[window]) if ok]
    for key,main in [('FT','T'),('FX','X'),('FE','EV')]:
        pool[key]=[r for r in pool[main] if trend.at[r[0]]>0]
    assert pool.keys()==RULES.keys()
    return pool

stamp=lru_cache(None)(fmt)
def stats(key,g,curve):
    curve=np.asarray(curve)
    peak=np.maximum.accumulate(curve)
    pnl=np.array([r['liquido'] for r in g])
    return dict(**key,n=len(g),ganhos=int((pnl>0).sum()),bruto=sum(r['bruto'] for r in g),
        execucao=sum(r['execucao'] for r in g),swap=sum(r['swap'] for r in g),custos=sum(r['custo'] for r in g),
        liquido=pnl.sum(),dd_usd=max(peak-curve),dd_pct=100*max((peak-curve)/peak),
        prazo=sum(r['motivo']=='prazo' for r in g),corte=sum(r['motivo']=='corte' for r in g),
        pernoites=sum(r['swap']>0 for r in g),sem3=pnl.sum()-sum(sorted(pnl,reverse=True)[:3]),
        medio_R=np.mean([r['liquido']/r['risco'] for r in g]) if g else None)

def run(mkt,s,scenario,code,year,rows,trend,vola,ledger,annual,quarter):
    name,control,hours=RULES[code]
    key=dict(modelo=code,ano=year,lado='BUY' if s==1 else 'SELL',cenario=scenario)
    equity=10000.
    day=-1
    free=losses=0
    start=4*(year-2025)
    allpoints=[equity]
    first=len(ledger)
    for k in range(4):
        a,b=FOLDS[start+k:start+k+2]
        path_q=[equity]
        first_q=len(ledger)
        for row in rows:
            t=row[0]
            if not a<=t<b or t<free:continue
            if day!=t//86400:
                day=t//86400
                opening=equity
            if equity<=.97*opening:continue
            r=mkt.sim(s,row,hours,b)
            if r is None:continue
            end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved=r
            lot=min(50.,np.floor(equity*.5/risk)/100)
            if lot<.01:continue
            assert risk*lot<=equity*.005+1e-8 and t<end<=b
            path_q.extend(equity+path*lot)
            equity=round(equity+net*lot,8)
            path_q.append(equity)
            losses=losses+1 if net<0 else 0
            free=max(end,t+60*(60 if losses>=3 else 30 if losses else 15))
            ledger.append(dict(**key,trimestre=k+1,entrada=stamp(t),saida=stamp(end),preco=entry/1e5,
                risco=risk*lot,lote=lot,sl_pts=sl,tp_pts=tp,motivo=reason,ambiguo=tie,
                minutos=(end-t)//60,reserva_swap=reserved*lot,swap=swap*lot,execucao=fee*lot,
                bruto=(net+swap+fee)*lot,custo=(fee+swap)*lot,liquido=net*lot,saldo=equity,
                direcao_d1=int(trend.at[t]*s),vol_relativa=vola.at[t]))
        allpoints.extend(path_q[1:])
        quarter.append(dict(**stats(key,ledger[first_q:],path_q),trimestre=k+1))
    result=stats(key,ledger[first:],allpoints)
    annual.append(dict(**result,controle=control,regra=name,
        positivos=sum(o['liquido']>0 for o in quarter[-4:]),ativos=sum(o['n']>0 for o in quarter[-4:])))

def main():
    m,_=pd.read_pickle(P/'cache.pkl')
    spec=json.load(gzip.open(P.parent/'forex-20261215'/'deriv.json.gz'))['markets']['EURUSD']['specs']
    assert spec['swap_mode']==1 and spec['swap_rollover3days']==3 and spec['trade_tick_value']==1
    pack,alignment,vola=pd.read_pickle(CACHE/'signals.pkl')
    ledger,annual,quarter=[],[],[]
    for scenario in ['base','alto']:
        market=Replay(m,scenario=='alto',spec)
        for s in [1,-1]:
            fixed,ev=pack[s]
            trend=alignment*s
            pool=variants(fixed,ev,trend,market)
            for code in RULES:
                for year in [2025,2026]:
                    run(market,s,scenario,code,year,pool[code],trend,vola,ledger,annual,quarter)
            print(scenario,s,len(ledger),flush=True)
    for name,rows in [('operacoes',ledger),('anual',annual),('trimestral',quarter)]:
        pd.DataFrame(rows).to_csv(OUT/(name+'.csv'),index=False,float_format='%.8f')
    print('OK',len(ledger),len(annual),len(quarter))
if __name__=='__main__':main()
