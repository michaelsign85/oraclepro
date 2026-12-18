"""XAUUSD Gen 1.3. Reuse only the chronological joint forecasts of Gen 1.2.
All decisions use closed bars. No brokerage calls or model promotion."""
import numpy as np
import pandas as pd
from gold11 import P, res, OUT as prior
from gold11_portfolio import replay

REF=prior.parent/'gold-12'
OUT=prior.parent/'gold-13'
OUT.mkdir(exist_ok=True)

def masks(m,ts):
    up={}
    dn={}
    for name,step in [('M15',900),('H1',3600),('H4',14400),('D1',86400)]:
        b=res(m,step)
        if name=='D1':
            b=b.loc[m.groupby(m.index//step*step).size()>=360]
        c=b.c
        e=c.ewm(span=21,adjust=False).mean()
        slow=c.ewm(span=55,adjust=False).mean()
        ends=b.index.to_numpy()+step
        k=np.searchsorted(ends,ts,side='right')-1
        assert k.min()>=54 and (ends[k]<=ts).all()
        up[name]=((c>e)&(e>slow)).to_numpy()[k]
        dn[name]=((c<e)&(e<slow)).to_numpy()[k]
    b=res(m,300)
    e=b.c.ewm(span=21,adjust=False).mean()
    # Touch from above and recovery on a closed bullish M5.
    pull=(b.c.shift()>e.shift())&(b.l<=e)&(b.c>e)&(b.c>b.o)
    # A close above the preceding 20 highs followed by a second close above that level.
    top=b.h.shift().rolling(20).max()
    confirm=(b.c.shift()>top.shift())&(b.c>top.shift())&(b.index.to_series().diff(21)==21*300)
    return pd.DataFrame(dict(sell=dn['M15']&dn['H1'],B=up['D1'],C=up['H4'],
        D=up['M15']&up['H1'],E=pull.loc[ts-300].to_numpy(),
        F=confirm.loc[ts-300].to_numpy(),G=True),index=ts)

def validate_folds():
    folds=pd.read_csv(REF/'treinos.csv').query('side==0').copy()
    assert len(folds)==16 and (folds.last_label_by<folds.test_start).all()
    assert folds['hash'].str.fullmatch('[a-f0-9]{64}').all()
    schedule=pd.date_range('2025-01-01','2027-01-01',freq='QS').strftime('%Y-%m-%d %H:%M').tolist()
    for task in ['entry','exit']:
        z=folds[folds.task==task].sort_values('test_start')
        assert list(z.test_start)==schedule[:-1] and list(z.end_exclusive)==schedule[1:]
    folds.to_csv(OUT/'treinos.csv',index=False)

def main():
    validate_folds()
    warm=pd.read_pickle(REF/'warmup.pkl')[0]
    m=pd.read_pickle(P/'local_cache.pkl')[0]
    m=pd.concat([warm,m])
    assert m.index.is_unique and m.index.is_monotonic_increasing
    signals=[pd.read_csv(REF/f'sinais{i}.csv') for i in (0,1)]
    t=np.unique(np.concatenate([z.t.to_numpy() for z in signals]))
    flags=masks(m,t)
    # Truncating future observations must not affect historical flags.
    cutoff=1767225600
    pd.testing.assert_frame_equal(flags.loc[flags.index<cutoff],masks(m[m.index<cutoff],t[t<cutoff]))
    stats=[]
    orders=[]
    for i,z in enumerate(signals):
        props=pd.read_pickle(P/f'props{i}.pkl')
        assert np.array_equal(z.t,[r['t'] for r in props]) and z.t.is_unique
        filt=flags.loc[z.t]
        assert np.array_equal(filt.sell,z.M15&z.H1)
        rows=[]
        for r,e,x in zip(props,z.pooled_entry,z.pooled_exit):
            assert np.isfinite(e) and np.isfinite(x)==bool(r['review'])
            rows.append(dict(r,entry1=e,exit_scores=[None,x if r['review'] else None]))
        buy=np.array([r['sg']==1 for r in rows])
        approved=z.pooled_entry.to_numpy()>0
        for year in (2025,2026):
            inside=(z.t.to_numpy()<cutoff)==(year==2025)
            base=None
            for code in 'ABCDEFG':
                allow=np.zeros(len(z),bool) if code=='A' else filt[code].to_numpy()
                include=inside & np.where(buy,allow,filt.sell.to_numpy())
                chosen=[rows[k] for k in np.flatnonzero(include & approved)]
                for port in (['Ambos'] if code=='A' else ['Ambos','BUY']):
                    if port=='BUY' and not any(r['sg']==1 for r in chosen):
                        print('No BUY signals',i,year,code)
                        continue
                    info,d=replay(chosen,1,port,False,year,i==1)
                    d['experiment']=code
                    d['portfolio']=port
                    if code=='A':
                        base=d.copy()
                    sales=d[d.side=='SELL']
                    buys=d[d.side=='BUY']
                    info.update(experiment=code,raw_buy=int(sum(include&buy)),
                        eligible_buy=int(sum(include&buy&approved)),buys=len(buys),
                        sells=len(sales),buy_net=buys.net.sum(),sell_net=sales.net.sum(),
                        positive_months=(d.groupby('month').net.sum()>0).sum(),
                        ex_best_month=d.net.sum()-d.groupby('month').net.sum().max())
                    if port=='Ambos':
                        info.update(delta=info['net']-base.net.sum(),
                            missing_sells=len(set(base.entry)-set(sales.entry)),
                            added_sells=len(set(sales.entry)-set(base.entry)),
                            sell_delta=sales.net.sum()-base.net.sum())
                        assert abs(info['delta']-info['buy_net']-info['sell_delta'])<.001
                    stats.append(info)
                    orders.append(d)
            print('finished',i,year,flush=True)
    totals=pd.DataFrame(stats).drop(columns=['strategy','mode'])
    full=pd.concat(orders,ignore_index=True).drop(columns=['strategy','mode','old']).rename(columns={'new':'entry_score'})
    keys=['year','scenario','portfolio','experiment']
    ref=pd.read_csv(REF/'resumo.csv')
    ref=ref[(ref.training=='pooled')&(ref.experiment=='D')]
    for code,port in [('A','SELL'),('G','Ambos')]:
        a=totals[(totals.experiment==code)&(totals.portfolio=='Ambos')].sort_values(keys[:2])
        b=ref[ref.portfolio==port].sort_values(keys[:2])
        cols=['n','wins','net','cost','dd_usd','dd_pct','early']
        assert len(a)==len(b)==4
        np.testing.assert_allclose(a[cols],b[cols],rtol=0,atol=.000001)
    assert totals.max_risk.max()<=.500001
    for k,d in full.groupby(keys):
        assert np.allclose(10000+d.net.cumsum(),d.equity,atol=1e-5,rtol=0)
        assert d.entry.is_monotonic_increasing and d.entry.is_unique
        assert (d.risk<=(d.equity-d.net)*.005+.00001).all()
        t=pd.to_datetime(d.entry).dt.as_unit('ns').astype('int64')//10**9
        assert (np.diff(t)>=np.maximum(d.mins.to_numpy()[:-1]*60,900)).all()
    monthly=full.groupby(keys+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for file,data in [('resumo',totals),('mensal',monthly),('operacoes',full)]:
        data.to_csv(OUT/(file+'.csv'),index=False,encoding='utf-8-sig',float_format='%.7f')
    print('8 checks vs Gen 1.2 OK',len(full))
    print(totals[totals.portfolio=='Ambos'][['year','scenario','experiment','buys','sells','cost','net','dd_pct','delta','buy_net','missing_sells']].round(2).to_string(index=False))
    print(totals[(totals.portfolio=='BUY')&(totals.scenario=='Base')][['year','experiment','n','net','dd_pct']].round(2).to_string(index=False))
if __name__=='__main__':main()
