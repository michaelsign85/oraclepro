"""Gold 1.4. Fixed walk-forward SELL, isolated BUY filters and paired portfolios."""
import numpy as np
import pandas as pd
from gold11 import P,OUT as PREV,res
from gold11_portfolio import replay
BASE=PREV.parent/'gold-12'
REF=PREV.parent/'gold-13'
OUT=PREV.parent/'gold-14'
def filters(m,t):
    result={}
    for name,step in [('M15',900),('H1',3600),('H4',14400)]:
        b=res(m,step)
        c=b.c
        e=c.ewm(span=21,adjust=False).mean()
        slow=c.ewm(span=55,adjust=False).mean()
        end=b.index.to_numpy()+step
        j=np.searchsorted(end,t,side='right')-1
        assert min(j)>=54 and (end[j]<=t).all()
        result[name]=((c>e)&(e>slow)).to_numpy()[j]
        result['down'+name]=((c<e)&(e<slow)).to_numpy()[j]
    b=res(m,300)
    e=b.c.ewm(span=21,adjust=False).mean()
    pull=(b.c.shift()>e.shift())&(b.l<=e)&(b.c>e)&(b.c>b.o)
    return pd.DataFrame(dict(**result,pull=pull.loc[t-300].to_numpy()),index=t)

def orig(i,a,z):
    ps=pd.read_pickle(P/f'props{i}.pkl')
    assert z.t.is_unique and np.array_equal(z.t,[r['t'] for r in ps])
    f=a.loc[z.t]
    assert np.array_equal(f.downM15&f.downH1,z.M15&z.H1)
    out=[]
    for r,score,x,p,h1,h4,down in zip(ps,z.pooled_entry,z.pooled_exit,f.pull,f.H1,f.H4,z.M15&z.H1):
        if r['sg']==-1:
            if not down or score<=0:continue
            tags='S'
        else:
            if not p or not (h1 or h4):continue
            tags=('B' if h1 else '')+('C' if h4 else '')
        assert np.isfinite(score) and bool(r['review'])==np.isfinite(x)
        out.append(dict(r,entry1=score,exit_scores=[None,x if r['review'] else None],tags=tags))
    return out

def sample(sell,buy,code,policy,yr,stress,side):
    # Keep the chronological SELL unchanged. In a tie it takes priority.
    if policy=='Tech':
        buy=[dict(r,entry1=1.,exit_scores=[None,0.]) for r in buy]
    else:
        buy=[r for r in buy if r['entry1']>0]
    rows=sorted(sell+buy,key=lambda r:r['t'])
    info,d=replay(rows,1,side,False,yr,stress)
    d['experiment']=code
    d['policy']=policy
    d['entry_score']=d['new'].mask((d.side=='BUY')&(policy=='Tech'))
    assert not ((d.side=='BUY')&(policy=='Tech')&(d.reason=='XGB')).any()
    sales=d[d.side=='SELL']
    buys=d[d.side=='BUY']
    info.update(experiment=code,policy=policy,buys=len(buys),sells=len(sales),buy_net=buys.net.sum(),
                sell_net=sales.net.sum(),positive_months=(d.groupby('month').net.sum()>0).sum(),
                ex_best_month=d.net.sum()-d.groupby('month').net.sum().max(),
                buy_exits=(buys.reason=='XGB').sum(),buy_allowed=len(buy))
    return info,d

def main():
    warm=pd.read_pickle(BASE/'warmup.pkl')[0]
    m=pd.concat([warm,pd.read_pickle(P/'local_cache.pkl')[0]])
    signals=[pd.read_csv(BASE/f'sinais{i}.csv') for i in [0,1]]
    t=np.unique(np.concatenate([z.t.values for z in signals]))
    flags=filters(m,t)
    boundary=1767225600
    pd.testing.assert_frame_equal(flags.loc[flags.index<boundary],filters(m[m.index<boundary],t[t<boundary]))
    records=[]
    deals=[]
    for i,z in enumerate(signals):
        pools=orig(i,flags,z)+pd.read_pickle(OUT/f'breaks{i}.pkl')
        for year in [2025,2026]:
            ps=[r for r in pools if (r['t']<boundary)==(year==2025)]
            sells=[r for r in ps if r['sg']==-1]
            base,book=sample(sells,[],'A','SELL',year,bool(i),'Ambos')
            base.update(delta=0,dd_change=0,missed=0,extra=0,buy_proposals=0)
            records.append(base)
            deals.append(book)
            for code in 'BCDEF':
                buy=[r for r in ps if code in r['tags']]
                assert len(buy)==len(set(r['t'] for r in buy)) and all(r['sg']==1 for r in buy)
                for variant in ['Tech','XGB']:
                    for side in ('Ambos','BUY'):
                        if side=='BUY' and variant=='XGB' and not any(r['entry1']>0 for r in buy):
                            print('empty',year,i,code,variant)
                            continue
                        r,d=sample(sells,buy,code,variant,year,bool(i),side)
                        r['buy_proposals']=len(buy)
                        if side=='Ambos':
                            times=set(d.loc[d.side=='SELL','entry'])
                            r.update(delta=r['net']-base['net'],dd_change=r['dd_pct']-base['dd_pct'],
                                missed=len(set(book.entry)-times),extra=len(times-set(book.entry)))
                        records.append(r)
                        deals.append(d)
            print('done',i,year,flush=True)
    s=pd.DataFrame(records).drop(columns=['strategy','mode'])
    d=pd.concat(deals,ignore_index=True).drop(columns=['strategy','mode','old','new'])
    keys=['scenario','year','experiment','policy','portfolio']
    ref=pd.read_csv(REF/'resumo.csv')
    cmp=['net','cost','dd_pct','dd_usd','n','wins','early']
    a=s[s.experiment=='A'].sort_values(keys[:2])
    b=ref[ref.experiment=='A'].sort_values(keys[:2])
    assert len(a)==len(b)==4
    np.testing.assert_allclose(a[cmp],b[cmp],atol=.000001,rtol=0)
    assert s.max_risk.max()<=.500001 and s[s.portfolio=='Ambos'].shape[0]==44
    for k,z in d.groupby(keys):
        assert (z.risk<=(z.equity-z.net)*.005+.00001).all()
        assert np.allclose(z.equity,10000+z.net.cumsum(),atol=.0001,rtol=0)
        assert z.entry.is_monotonic_increasing and z.entry.is_unique
        times=pd.to_datetime(z.entry).dt.as_unit('ns').astype('int64')//10**9
        assert (np.diff(times)>=np.maximum(900,z.mins.to_numpy()[:-1]*60)).all()
    monthly=d.groupby(keys+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for file,data in [('resumo',s),('mensal',monthly),('operacoes',d)]:
        data.to_csv(OUT/(file+'.csv'),index=False,encoding='utf-8-sig',float_format='%.7f')
    print('reference matched',len(a),len(s),len(d))
    print(s[s.portfolio=='Ambos'][['year','scenario','experiment','policy','buys','cost','net','dd_pct','delta','buy_net','missed']].round(2).to_string(index=False))
if __name__=='__main__':main()
