"""BTC Gen 5.22. Offline ablation on identical Gen 5.21 signals and quote windows."""
from itertools import product
from gen521 import (ref, gen520, history, simulate, PLANS, bull_bear, head_trader,
                    strategy_killer, pd, np, json)

OUT=ref.WORK/'gen522-btc'
RISKS=['R050_35','R075_35']
ARMS=[''.join(c for c,v in zip('BHK',bits) if v) or '-' for bits in product((0,1),repeat=3)]


def gate(arm, log):
    """B: direction and spread. H: extra point and budget. K: hard failure.
    The one-position rule and Risk Wall cooldown remain across all eight arms.
    """
    def check(book,at,side,debate,risk,balance):
        history30=[dict(start=r['at'],net=round(r['net'],2),fees=r['swap']-r['fee'],extra=None)
                   for r in book if r['close']>=at-30*86400]
        row=strategy_killer.assess(('BTCUSD','F'),history30,0,None,0)
        view=head_trader.performance(dict(at=at,pending=0,rows=[row]),'BTCUSD','F',at)
        view.update(model='F',symbol='BTCUSD')
        direction='BUY' if side==1 else 'SELL'
        aligned=debate['choice']==direction
        score=debate[direction.lower()]['score']
        reason=None
        if 'K' in arm and view['grade']=='fail':
            reason='killer'
        elif 'B' in arm and not aligned:
            reason='flat' if debate['choice']=='FLAT' else 'opposite'
        elif 'B' in arm and 'H' in arm and score<view['minimum']:
            reason='extra_point'
        elif 'H' in arm and risk>balance*.015*view['share']+1e-8:
            reason='budget'
        if arm=='BHK':
            actual=head_trader.decide(view,dict(side=direction,bar=at,model='F'),debate,at)
            assert bool(actual)==(reason in ('killer','flat','opposite','extra_point'))
        streak=until=0
        for r in book:
            if r['close']<at-86400:
                continue
            if round(r['net'],2)>0:
                streak=until=0
            if round(r['net'],2)<0:
                streak+=1
                if streak>=3:
                    until=r['close']+3600
        if until>at and not reason:
            reason='cooldown'
        log.append(dict(at=at,direction=direction,score=score,choice=debate['choice'],
                        n30=row['n'],weak=view['weak'],status=view['grade'],decision=reason or 'pass'))
        return reason
    return check


def cached_trades():
    # Each cache only sees one year, fee scenario, delay and stop policy.
    # The entry check already sets volume. Future path is independent of balance.
    cache={}
    def trade(m,spec,t,q,quotes,at,side,atr,balance,end,mode,delay,qty):
        key=at,side,atr,qty
        if key not in cache:
            cache[key]=ref.trade(m,spec,t,q,quotes,at,side,atr,balance,end,mode,delay,qty)
        a=cache[key]
        return dict(a) if a else None
    return trade


def buy_audit(h,events,times):
    audit=json.loads((ref.FIT/'audit.json').read_bytes())
    proposals=ref.gen5.signals(h)
    _,scales=ref.factors(h)
    buy=proposals[(proposals.side==1)&(proposals.rule=='TREND_4H')]
    found=[]
    for fold in audit['folds'][-8:]:
        tag=fold['start']
        start=int(pd.Timestamp(tag,tz='UTC').timestamp())
        end=ref.UNTIL if tag=='2026-10-01' else int(pd.Timestamp(fold['end'],tz='UTC').timestamp())
        assert pd.Timestamp(fold['last_cal_plus_24h']).timestamp()<start
        model=ref.btc_shadow.Trees((ref.FIT/(tag+'.json')).read_bytes(),fold)
        ceiling=float(model.base)+sum(max(x for x,c in zip(tree['split_conditions'],tree['left_children']) if c<0)
                                       for tree in model.trees)
        upper=fold['offset']+fold['slope']*ceiling
        for ix,r in buy.iterrows():
            at=int(ix.timestamp())
            if not start<=at<end:
                continue
            ev=model.score(r)
            scale=scales[at]
            assert np.isfinite(ev) and ev<=upper+.0001
            result,_=ref.btc_demo.vote(dict(side=1,reason='TREND_4H',er=None,atr=r.atr,
                                            scale=scale,ev={'F':ev}))
            assert (result=='BUY')==(ev>=.75 and 0<scale<1)
            i,j=times.searchsorted([at,at+86400])
            found.append(dict(at=ix,year=ix.year,fold=tag,ev=ev,scale=scale,ev_ok=ev>=.75,
                              vol_ok=0<scale<1,eligible=result=='BUY',ceiling=upper,
                              quoted=i<len(times) and times[i]-at<300,
                              full_day=(j-i==8640),slope=fold['slope'],offset=fold['offset']))
    b=pd.DataFrame(found)
    assert set(b.loc[b.eligible,'at'].map(lambda x:int(x.timestamp())))=={a for a,s,v in events if s==1}
    b.to_csv(OUT/'buy.csv',index=False,float_format='%.9f')
    folds=b.groupby('fold').agg(n=('ev','size'),max_ev=('ev','max'),positive=('ev',lambda x:sum(x>=0)),
         ev_ok=('ev_ok','sum'),vol_ok=('vol_ok','sum'),eligible=('eligible','sum'),
         quoted=('quoted','sum'),upper=('ceiling','first'))
    folds.to_csv(OUT/'folds.csv',float_format='%.6f')
    print(folds.round(4).to_string(),flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    spec,h,events,ctx=ref.inputs()
    data=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    assert data.shape==(808276,10) and data[:,1].sum()==37272817
    buy_audit(h,events,data[:,0])
    pre=history(data,events)
    modes={'35':gen520.Policy('35',.35,.75,gen520.widths(h))}
    prior=pd.read_csv(ref.WORK/'gen521-btc'/'summary.csv')
    summaries,books,logs=[],[],[]
    for year,lo,end in [(2025,ref.VALID,ref.TEST),(2026,ref.TEST,ref.UNTIL)]:
        ev=[e for e in events if lo<=e[0]<end]
        a=data[(data[:,0]>=lo)&(data[:,0]<end)]
        t=a[:,0]
        for case,delay in [('base',0),('stress',0),('base',10)]:
            q=a[:,2:]/1000
            if case=='stress':
                q[:,4:]=np.maximum(q[:,4:],q[:,:4]+25.)
            quotes=q.tolist()
            tape=ref.gen5.Market.make(h,spec,3600,case=='stress')
            debates={}
            for at,side,atr in ev:
                i=t.searchsorted(at+delay)
                if i<len(t) and t[i]-at<300:
                    debates[at]=bull_bear.analyze('BTCUSD',pre[at],int(t[i]),q[i,0],q[i,4],int(t[i]))
            trade=cached_trades()
            for label,arm in product(RISKS,ARMS):
                log=[]
                s,b=simulate(year,case,delay,label,modes,tape,t,q,quotes,ev,ctx,debates,True,
                             veto_fn=gate(arm,log),trade_fn=trade)
                if arm=='BHK':
                    orig=prior.query("year==@year and scenario==@case and delay==@delay and mode==@label and filters").iloc[0]
                    for key in ('n','buy','cost','net','dd','dd_pct','worst'):
                        assert abs(s[key]-orig[key])<.00001,(key,s[key],orig[key])
                s.update(arm=arm,max_n30=max(r['n30'] for r in log),sell=s['n']-s['buy'],
                         buy_net=b.loc[b.side==1,'net'].sum(),sell_net=b.loc[b.side==-1,'net'].sum())
                summaries.append(s)
                books.append(b.assign(arm=arm))
                logs.append(pd.DataFrame(log).assign(year=year,scenario=case,delay=delay,mode=label,arm=arm))
            print(year,case,delay,'OK',flush=True)
            del trade,quotes
    assert len(summaries)==96
    for name,df in [('summary',pd.DataFrame(summaries)),('trades',pd.concat(books)),('decisions',pd.concat(logs))]:
        for k in ('at','close'):
            if k in df:
                df[k]=pd.to_datetime(df[k],unit='s',utc=True)
        df.to_csv(OUT/(name+'.csv'),index=False,float_format='%.8f')


if __name__=='__main__':
    main()
