"""Fixed-gen and chronological XAUUSD comparisons."""
from gold11_portfolio import replay
from gold11 import OUT as REF,P
import numpy as np
import pandas as pd
OUT=REF.parent/'gold-12'
def run():
    stats=[]
    orders=[]
    for i in (0,1):
        ps=pd.read_pickle(P/f'props{i}.pkl')
        sig=pd.read_csv(OUT/f'sinais{i}.csv')
        assert np.array_equal(sig.t,[r['t'] for r in ps])
        sell=np.array([r['sg']<0 for r in ps])
        filters={'A':np.ones(len(ps),bool),'B':sig.D1.values,'C':sig.H4.values,
                 'D':(sig.M15&sig.H1).values,'E':sig.ADX.values}
        for kind in ['fixed','pooled','separate']:
            if kind=='fixed':
                rows=ps
            else:
                rows=[]
                for r,e,x in zip(ps,sig[kind+'_entry'],sig[kind+'_exit']):
                    assert np.isfinite(e) and np.isfinite(x)==bool(r['review'])
                    rows.append(dict(r,entry1=e,exit_scores=[None,x if r['review'] else None]))
            for variant,mask in (filters.items() if kind!='separate' else [('F',filters['A'])]):
                chosen=[r for r,keep in zip(rows,mask|~sell) if keep and r['entry1']>0]
                for yr in (2025,2026):
                    sub=[r for r in chosen if (r['t']<1767225600)==(yr==2025)]
                    for side in ('Ambos','SELL','BUY'):
                        if variant in 'BCDE' and side=='BUY':continue
                        if not any(side=='Ambos' or (r['sg']>0)==(side=='BUY') for r in sub):
                            print('No eligible orders',i,kind,variant,yr,side,flush=True)
                            stats.append(dict(year=yr,scenario='Alto' if i else 'Base',mode='Própria',
                                strategy='Novo',portfolio=side,experiment=variant,training=kind,
                                n=0,wins=0,win_pct=np.nan,gross=0,spread=0,slip=0,cost=0,net=0,
                                dd_usd=0,dd_pct=0,pf=np.nan,early=0,ambiguous=0,worst=0,max_risk=0))
                            continue
                        info,deal=replay(sub,1,side,False,yr,bool(i))
                        info.update(experiment=variant,training=kind)
                        deal['experiment']=variant
                        deal['training']=kind
                        stats.append(info)
                        orders.append(deal)
            print(i,kind,len(stats),flush=True)
    totals=pd.DataFrame(stats).drop(columns=['strategy','mode'])
    full=pd.concat(orders,ignore_index=True).drop(columns=['strategy','mode','old']).rename(columns={'new':'entry_score'})
    keys=['year','scenario','portfolio','training','experiment']
    previous=pd.read_csv(REF/'resumo.csv')
    previous=previous[(previous.strategy=='Novo')&(previous['mode']=='Própria')].set_index(keys[:3])
    check=totals[(totals.experiment=='A')&(totals.training=='fixed')].set_index(keys[:3])
    cols=['net','n','cost','dd_usd','dd_pct','early']
    assert len(check)==12
    np.testing.assert_allclose(previous.sort_index()[cols],check.sort_index()[cols],rtol=0,atol=.000001)
    assert totals.max_risk.max()<=.5000001
    for key,z in full.groupby(keys):
        assert (z.risk<=(z.equity-z.net)*.005+.00001).all()
        assert np.allclose(z.equity,10000+z.net.cumsum(),atol=.0001,rtol=0)
        assert z.entry.is_monotonic_increasing and z.entry.is_unique
        assert (z.entry_score>0).all()
    monthly=full.groupby(keys+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for name,x in [('resumo',totals),('mensal',monthly),('operacoes',full)]:
        x.to_csv(OUT/(name+'.csv'),index=False,float_format='%.7f',encoding='utf-8-sig')
    print('Gen 1.1 matched',len(check),'cases',len(totals),'trades',len(full))
    print(totals[totals.portfolio=='Ambos'][['scenario','training','year','experiment','n','cost','net','dd_pct']].round(2).to_string(index=False))
if __name__=='__main__':run()
