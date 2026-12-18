from gold11 import *
def replay(ps,model,side,control,yy,stress):
    label=['Antigo','Novo','Técnica'][model]
    balance=10000.
    top=10000.
    worst=dd=0.
    last=free=0
    day=0
    records=[]
    def mark(equity):
        nonlocal top,worst,dd
        top=max(top,equity)
        worst=max(worst,top-equity)
        dd=max(dd,100*(1-equity/top))
    for r in ps:
        t,sg=r['t'],r['sg']
        if t<free or t-last<900 or (side!='Ambos' and side!=('BUY' if sg>0 else 'SELL')):continue
        if model!=2 and r['entry'+str(model)]<=0:continue
        if day!=t//86400:day=t//86400;start=balance
        if balance<=.97*start:continue
        slip=r['slip']
        # One lot is 100 ounces; volume step 0.01 lot = one ounce.
        units=min(100,math.floor(balance*.005/(r['dist']+slip)+1e-10))
        if units<1:continue
        assert units*(r['dist']+slip)<=balance*.005+1e-6
        n,s,why,a=r['n'],r['s'],r['reason'],r['mins']
        review=r['review']
        if model!=2 and not control and review and r['exit_scores'][model]>0:
            a,n,s=review
            why='XGB'
        last=t
        free=t+60*a
        for pnl in r['marks'][:a if why=='XGB' else a-1]:mark(balance+units*pnl)
        spread=(r['sp']+s)*.5*units
        execution=units*slip*(1 if why=='TP' else 2)
        net=round(n*units,2)
        cost=spread+execution
        records.append(dict(year=yy,scenario='Alto' if stress else 'Base',mode='Comum' if control else 'Própria',
             strategy=label,portfolio=side,entry=fmt(t),month=fmt(t)[:7],side='BUY' if sg>0 else 'SELL',setup=r['setup'],
             entry_price=r['price'],stop=r['stop'],target=r['target'],lot=units/100,risk=units*(r['dist']+slip),
             mins=a,reason=why,spread=spread,slippage=execution,cost=cost,gross=net+cost,net=net,
             equity=round(balance+net,2),old=r['entry0'],new=r['entry1']))
        balance=round(balance+net,2)
        mark(balance)
    trades=pd.DataFrame(records)
    assert len(trades)>0 and abs(trades.net.sum()+10000-balance)<.01
    assert np.allclose(trades.gross-trades.cost,trades.net)
    info={k:records[0][k] for k in ['year','scenario','mode','strategy','portfolio']}
    info.update(n=len(trades),wins=(trades.net>0).sum(),win_pct=100*(trades.net>0).mean(),
        gross=trades.gross.sum(),spread=trades.spread.sum(),slip=trades.slippage.sum(),cost=trades.cost.sum(),
        net=balance-10000,dd_usd=worst,dd_pct=dd,pf=trades.net.clip(lower=0).sum()/-trades.net.clip(upper=0).sum(),
        early=(trades.reason=='XGB').sum(),ambiguous=(trades.reason=='SL_duplo').sum(),worst=trades.net.min(),
        max_risk=(trades.risk/(trades.equity-trades.net)).max()*100)
    return info,trades

def results():
    summary=[]
    trades=[]
    for stress in (False,True):
        ps=pd.read_pickle(P/f'props{int(stress)}.pkl')
        for year in (2025,2026):
            rows=[r for r in ps if (r['t']<1767225600)==(year==2025)]
            for ctrl in (False,True):
                for model in (2,0,1):
                    for side in ('BUY','SELL','Ambos'):
                        info,deal=replay(rows,model,side,ctrl,year,stress)
                        summary.append(info)
                        trades.append(deal)
    totals=pd.DataFrame(summary)
    full=pd.concat(trades,ignore_index=True)
    keys=['year','scenario','mode','strategy','portfolio','month']
    monthly=full.groupby(keys).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for file,x in [('resumo',totals),('mensal',monthly),('operacoes',full)]:
        x.to_csv(OUT/(file+'.csv'),index=False,float_format='%.6f',encoding='utf-8-sig')
    print(totals.query("scenario=='Base' and mode=='Própria'")[['year','strategy','portfolio','n','win_pct','cost','net','dd_usd','dd_pct','pf','early']].round(2).to_string(index=False))
    print(totals.query("portfolio=='Ambos'")[['year','strategy','scenario','mode','net','dd_pct']].round(2).to_string(index=False))
if __name__=='__main__':
    if '--cached' not in sys.argv:generate()
    results()
