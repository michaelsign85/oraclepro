"""Oracle Pro XAUUSD 1.6. Offline, paired, quarterly walk-forward ablation."""
from gold14_portfolio import BASE,OUT as REF,P,filters,orig,sample
import numpy as np
import pandas as pd
from gold15 import volume_adx, OUT as PRIOR
OUT=REF.parent/'gold-16'
OUT.mkdir(exist_ok=True)

def variants(a):
    # All six experiments start from Gen 1.5 F. EV is measured in initial R.
    baseline=a.H1 & (a.EV>0)
    return dict(A=baseline, B=baseline&(a.adx>20), C=baseline&(a.adx>25),
        D=baseline&(a.adx>30), E=baseline&(a.EV>=.05), F=baseline&(a.EV>=.10),
        G=baseline&(a.adx>25)&(a.EV>=.10))

def main():
    train=pd.read_csv(REF/'treinos.csv')
    dates=pd.date_range('2025-01-01','2027-01-01',freq='QS').strftime('%Y-%m-%d %H:%M').tolist()
    assert len(train)==32 and (train.last_label_by<train.test_start).all()
    for _,v in train.groupby(['family','task']):
        assert v.test_start.tolist()==dates[:-1] and v.end_exclusive.tolist()==dates[1:]
        assert v['hash'].nunique()==8
    train.to_csv(OUT/'treinos.csv',index=False)
    m,f,_=pd.read_pickle(P/'local_cache.pkl')
    m=pd.concat([pd.read_pickle(BASE/'warmup.pkl')[0],m])
    sources=[pd.read_csv(BASE/f'sinais{i}.csv') for i in (0,1)]
    pools=[pd.read_pickle(REF/f'breaks{i}.pkl') for i in (0,1)]
    ts=np.unique(np.concatenate([s.t.to_numpy() for s in sources]+[np.array([r['t'] for r in pool]) for pool in pools]))
    boundary=1767225600
    flags=filters(m,ts)
    va=volume_adx(f)
    # Future bars must have no effect on 2025 classifications.
    pd.testing.assert_frame_equal(flags.loc[ts<boundary],filters(m.loc[m.index<boundary],ts[ts<boundary]))
    pd.testing.assert_frame_equal(va.loc[va.index<boundary],volume_adx(f.loc[f.index<boundary-600]))
    stats=[]
    orders=[]
    checks=[]
    for i,(z,pool) in enumerate(zip(sources,pools)):
        original=orig(i,flags,z)
        sells=[r for r in original if r['sg']==-1]
        buy=[r for r in pool if 'F' in r['tags']]
        t=[r['t'] for r in buy]
        assert len(set(t))==len(t) and all(r['sg']==1 for r in buy)
        a=va.loc[t].copy()
        assert a.rising.all() and (a.ratio>1).all()
        a['H1']=flags.loc[t,'H1']
        a['EV']=[r['entry1'] for r in buy]
        assert np.isfinite(a.to_numpy(dtype=float)).all()
        masks=variants(a)
        for code,mask in masks.items():
            a[code]=mask
        assert (a.D<=a.C).all() and (a.C<=a.B).all() and (a.B<=a.A).all()
        assert (a.F<=a.E).all() and (a.E<=a.A).all() and (a.G==(a.C&a.F)).all()
        checks.append(a.assign(scenario='Alto' if i else 'Base',utc=pd.to_datetime(t,unit='s')))
        for year in (2025,2026):
            inside=(a.index<boundary)==(year==2025)
            ss=[r for r in sells if (r['t']<boundary)==(year==2025)]
            for code in masks:
                chosen=[buy[j] for j in np.flatnonzero(inside & a[code])]
                assert chosen
                for side in ('Ambos','BUY'):
                    info,deals=sample(ss,chosen,code,'XGB',year,bool(i),side)
                    if code=='A' and side=='Ambos':base=info
                    if side=='Ambos':
                        info.update(delta=info['net']-base['net'],delta_dd=info['dd_pct']-base['dd_pct'])
                    info['ex_best_trade']=info['net']-deals.net.max()
                    stats.append(info)
                    orders.append(deals.drop(columns=['strategy','mode','old','new','policy']))
            print(year,i,flush=True)
    s=pd.DataFrame(stats).drop(columns=['strategy','mode','policy'])
    d=pd.concat(orders,ignore_index=True)
    keys=['scenario','year','portfolio','experiment']
    prev=pd.read_csv(PRIOR/'resumo.csv')
    ref=prev[prev.experiment=='F'].sort_values(keys[:3])
    check=s[s.experiment=='A'].sort_values(keys[:3])
    cols=['n','wins','cost','net','dd_usd','dd_pct','buy_net','sell_net','early']
    assert len(ref)==len(check)==8 and len(s)==56
    np.testing.assert_allclose(ref[cols],check[cols],atol=.000001,rtol=0)
    assert s.max_risk.max()<=.500001
    for key,z in d.groupby(keys):
        assert (z.risk<=(z.equity-z.net)*.005+.00001).all() and (z.entry_score>0).all()
        assert np.allclose(z.equity,10000+z.net.cumsum(),atol=.0001,rtol=0)
        times=pd.to_datetime(z.entry).dt.as_unit('ns').astype('int64')//10**9
        assert (np.diff(times)>=np.maximum(900,z.mins.to_numpy()[:-1]*60)).all()
        if key[-1] in ('F','G'):assert (z[z.side=='BUY'].entry_score>=.10).all()
    # Match the prior experiment trade by trade, not just aggregate returns.
    old=pd.read_csv(PRIOR/'operacoes.csv')
    cols=['scenario','year','portfolio','entry','side','lot','net','equity','reason']
    pd.testing.assert_frame_equal(d[d.experiment=='A'][cols].reset_index(drop=True),
        old[old.experiment=='F'][cols].reset_index(drop=True),check_dtype=False,atol=.000001,rtol=0)
    previous_flags=pd.read_csv(PRIOR/'filtros.csv')
    assert np.array_equal(pd.concat(checks).A,previous_flags.F)
    monthly=d.groupby(keys+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for file,x in [('resumo',s),('mensal',monthly),('operacoes',d),('filtros',pd.concat(checks))]:
        x.to_csv(OUT/(file+'.csv'),index=False,float_format='%.8f',encoding='utf-8-sig')
    print('Gen 1.5 F matched',len(ref),'portfolios',len(s),'rows',len(d))
    print(s[s.portfolio=='Ambos'][['scenario','year','experiment','buys','sells','cost','net','dd_pct','delta','ex_best_month','positive_months']].round(2).to_string(index=False))
if __name__=='__main__':main()
