"""BTC Gen 5.29: isolated changes to complementary SELL, local Deriv archives only."""
from collections import Counter
from gen528 import (OUT as G528, PRIOR, ref, gen520, inputs, make_tape, performance, play,
                    equity_series, daily, risks, DAY, CAP, PERIODS, PLANS, RISKS, pd, np,
                    drawdown, losses, iso, json)

OUT=ref.WORK/'gen529-btc'
ARMS=['sell','complement','d7','d14','d21','loss2','loss3','recover','size75','size50']
CASES=[(risk,arm) for risk in RISKS for arm in ARMS]
SCALE={'size75':.75,'size50':.50}


def features(closed,at):
    # Standalone SELL is always the same shadow book, never this arm's results.
    past=[x for x in closed if x['close']<at]
    views={d:performance(past,at,window=d) for d in (7,14,21,30)}
    pnl=[round(x['net'],2) for x in past if x['close']>=at-30*DAY and round(x['net'],2)!=0]
    run=0
    for x in reversed(pnl):
        if run*x<0:
            break
        run+=1 if x>0 else -1
    weak=views[30]['weak']
    return dict(sell=False,complement=weak,d7=views[7]['weak'],d14=views[14]['weak'],
                d21=views[21]['weak'],loss2=run<=-2,loss3=run<=-3,recover=weak and run<2,
                size75=weak,size50=weak,run=run,last=max((x['close'] for x in past),default=0),
                **{f'n{d}':v['n'] for d,v in views.items()})


def starts(year):
    return [int(pd.Timestamp(year=year,month=i,day=1,tz='UTC').timestamp()) for i in (1,4,7,10)]


def select(paths,year,risk,log):
    # Expanding sample. The day containing the new quarter's open is excluded.
    # Use normalized marked equity, including intraday drawdowns, without flattening at folds.
    choices={}
    for begin in starts(year):
        scores=[]
        for arm in ARMS:
            row=dict(mode=risk,begin=iso(begin),arm=arm)
            for case in ('base','stress'):
                past=[]
                for y,(lo,hi) in PERIODS.items():
                    if lo>=begin:
                        break
                    n=(min(hi,begin)-lo)//DAY
                    past.append(paths[f'{y}_M15_{case}_{risk}_{arm}'][:n])
                data=np.concatenate(past)
                assert len(data)==(begin-PERIODS[2024][0])//DAY
                net,dd,_=risks(data[None,:,:])[0]
                row.update({case+'_net':net,case+'_dd':dd})
            row.update(train_days=len(data),worst_dd=max(row['base_dd'],row['stress_dd']),
                       floor_net=min(row['base_net'],row['stress_net']))
            scores.append(row)
        # If no strategy meets 4% in both scenarios take the smallest worst DD.
        ok=[x for x in scores if x['worst_dd']<=4]
        best=max(ok,key=lambda x:(x['floor_net'],-x['worst_dd'])) if ok else min(
            scores,key=lambda x:(x['worst_dd'],-x['floor_net']))
        choices[begin]=best['arm']
        log.extend([dict(**x,selected=x is best,fallback=not ok) for x in scores])
    return choices


def route(arm,core,br,indicators,choices):
    ev,scales,labels={},{},{}
    for at in sorted(core.keys()|br.keys()):
        rule=arm if arm!='walk' else choices[max(i for i in choices if i<=at)]
        if at in core:
            ev[at]=('sell',core[at])
        elif indicators[at][rule]:
            ev[at]=('break_sell',br[at])
            scales[at]=SCALE.get(rule,1.)
        labels[at]=rule
    return ev,scales,labels


def replay():
    OUT.mkdir(exist_ok=True)
    spec,h,m,core,br,_=inputs(regime_out=None)
    check=pd.read_csv(G528/'annual.csv').set_index('tag')
    prior=pd.read_csv(PRIOR/'annual.csv').set_index('tag')
    folds,quarters,checks=[],[],[]
    shadow,rules={},{}
    policy=gen520.Policy('35',.35,.75,gen520.widths(h))
    m5=ref.gen5.read_frame(ref.load(ref.HISTORY/'gen55-deriv-m1-m5.json.gz')['M5'],300)
    stats,books,decisions,months,paths=[],[],[],[],{}
    for year,(lo,hi) in PERIODS.items():
        c={a:v for a,v in core.items() if lo<=a<hi}
        b={a:v for a,v in br.items() if lo<=a<hi}
        for interval in (['M15','M5'] if year==2026 else ['M15']):
            stages=[('base',False),('stress',False)]
            if year>2024:
                stages+=[('base',True),('stress',True)]
            for case,walk in stages:
                tape,t,q,quotes=make_tape(m if interval=='M15' else m5,spec,case=='stress',
                                          900 if interval=='M15' else 300)
                # First replay all fixed candidates. Then apply the frozen quarterly choices.
                pairs=[(r,'walk') for r in RISKS] if walk else CASES
                for risk,arm in pairs:
                    if walk and interval=='M15' and case=='base':
                        rules[year,risk]=select(paths,year,risk,folds)
                    index=year,interval,case,risk
                    if arm=='sell':
                        shadow[index]={t0:{'sell':False} for t0 in b}
                    choices=rules.get((year,risk),{})
                    ev,scale,labels=route(arm,c,b,shadow[index],choices)
                    book,logs=play(arm,risk,ev,tape,t,q,quotes,policy,hi,break_scale=scale)
                    if arm=='sell':
                        shadow[index]={a0:features(book,a0) for a0 in b}
                        checks.extend([dict(year=year,interval=interval,scenario=case,mode=risk,
                                           at=at,coincident=at in c,**f) for at,f in shadow[index].items()])
                    ts,eq=equity_series(book,t,tape.seconds,lo,hi)
                    tr=pd.DataFrame(book)
                    tr['rule']=tr['at'].map(labels)
                    parent=f'{year}_{interval}_{case}_{risk}'
                    tag=parent+'_'+arm
                    meta=dict(tag=tag,arm=arm,mode=risk,year=year,scenario=case,interval=interval)
                    dd=drawdown(ts,eq,hi)
                    r=dict(**meta,**dd,**losses(tr.net.to_numpy()),dd_pct=dd['dd_pct_path'],
                           dd=(np.maximum.accumulate(eq)-eq).max(),n=len(tr),signals=len(ev),
                           net=tr.net.sum(),cost=tr.cost.sum(),swap=tr.swap.sum(),fee=tr.fee.sum(),
                           spread=tr.spread.sum(),slip=tr.slip.sum(),worst=tr.net.min(),
                           gaps=int((tr.max_gap>60).sum()),max_pct=tr.total_pct.max(),
                           overlap=int((tr.simultaneous==2).sum()),releases=int((tr.reason=='priority').sum()),
                           break_n=int((tr.source=='break_sell').sum()),without_best=tr.net.sum()-tr.net.nlargest(5).sum(),
                           blocks=json.dumps(Counter(x['decision'] for x in logs)))
                    if arm in ('sell','complement'):
                        comparisons=[check.loc[tag]]
                        if arm=='sell' and interval=='M15':
                            comparisons.append(prior.loc[parent])
                        for row in comparisons:
                            for k in ('net','cost','n','dd_pct','dd','worst','streak','dd_days'):
                                assert abs(r[k]-row[k])<1e-6,(tag,k,r[k],row[k])
                    if interval=='M15':
                        d=daily(ts,eq,lo,hi)
                        np.testing.assert_allclose(risks(d[None,:,:])[0,:2],[r['net'],r['dd_pct']],atol=1e-6)
                        paths[tag]=d
                    closed=pd.to_datetime(tr.close,unit='s',utc=True).dt.strftime('%Y-%m')
                    month=tr.groupby(closed).agg(net=('net','sum'),cost=('cost','sum'),n=('net','size'))
                    ix=pd.date_range(iso(lo)[:7]+'-01',iso(hi-1)[:10],freq='MS').strftime('%Y-%m')
                    months.append(month.reindex(ix,fill_value=0.).rename_axis('month').reset_index().assign(**meta))
                    if year>2024:
                        for start,stop in zip(starts(year),starts(year)[1:]+[hi]):
                            i,j=ts.searchsorted([start,stop])
                            path=np.r_[eq[max(i-1,0)],eq[i:j]]
                            hh=np.maximum.accumulate(path)
                            quarters.append(dict(**meta,begin=iso(start),until=iso(stop),
                                selected=choices[start] if walk else arm,
                                net=path[-1]-path[0],dd_pct=100*(1-path/hh).max()))
                    stats.append(r)
                    books.append(tr.assign(**meta))
                    decisions.append(pd.DataFrame(logs).assign(**meta))
                print(year,interval,case,walk,len(stats),flush=True)
                del quotes
    assert len(stats)==258 and len(paths)==192
    pd.DataFrame(checks).to_csv(OUT/'indicators.csv',index=False)
    pd.DataFrame(folds).to_csv(OUT/'selection.csv',index=False)
    pd.DataFrame(quarters).to_csv(OUT/'quarters.csv',index=False)
    np.savez_compressed(OUT/'days.npz',**paths)
    pd.DataFrame(stats).to_csv(OUT/'annual.csv',index=False)
    pd.concat(months,ignore_index=True).to_csv(OUT/'monthly.csv',index=False)
    for name,data in [('trades',books),('decisions',decisions)]:
        frame=pd.concat(data,ignore_index=True)
        for key in ['at','close']:
            if key in frame:
                frame[key]=pd.to_datetime(frame[key],unit='s',utc=True)
        frame.to_csv(OUT/(name+'.csv'),index=False,float_format='%.10f')


if __name__=='__main__':
    replay()
