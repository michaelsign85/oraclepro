"""Offline Gen 1.8 audit. Compare recorded annual runs with a continuous capital path."""
import numpy as np
import pandas as pd
from gold18 import OUT, KEY, WINDOWS, CAP, replay

def compress(data,starts,span):
    end=np.ones(len(starts))
    peak=end.copy()
    low=end.copy()
    dd=np.zeros(len(starts))
    for t in range(span):
        c,h,l,d=data[starts+t].T
        dd=np.maximum(dd,np.maximum(d,1-end*l/peak))
        peak=np.maximum(peak,end*h)
        low=np.minimum(low,end*l)
        end*=c
    return np.stack([end,peak,low,dd],axis=1)

def audit_mc(frames,row):
    # Reconstruct the same calendar draws. Compress each distinct block once.
    span=row.block
    starts=np.concatenate([np.arange(len(a)-span+1)+sum(map(len,frames[:i])) for i,a in enumerate(frames)])
    data=np.concatenate(frames)
    rng=np.random.default_rng(row.seed)
    ix=rng.choice(len(starts),size=(row.reps,(row.days+span-1)//span))
    blocks=compress(data,starts,span)
    tail=compress(data,starts,row.days%span) if row.days%span else blocks
    equity=np.ones(row.reps)
    peak=equity.copy()
    dd=np.zeros(row.reps)
    for i,draw in enumerate(ix.T):
        c,h,l,d=(blocks if i+1<ix.shape[1] else tail)[draw].T
        dd=np.maximum(dd,np.maximum(d,1-equity*l/peak))
        peak=np.maximum(peak,equity*h)
        equity*=c
    net=(equity-1)*CAP
    dd*=100
    for name,x in [('net',net),('dd',dd)]:
        p=[5,50,95,99]
        np.testing.assert_allclose(np.percentile(x,p),[getattr(row,f'{name}_p{i}') for i in p],rtol=0,atol=1e-6)
    np.testing.assert_allclose(100*np.array([(net<0).mean(),(dd>=10).mean(),(dd>=20).mean()]),
        [row.prob_loss,row.prob_dd10,row.prob_dd20],rtol=0,atol=1e-6)
    return net,dd

def main():
    cases=pd.read_pickle(OUT/'candidatos.pkl')
    annual=pd.read_csv(OUT/'resumo.csv')
    mc=pd.read_csv(OUT/'monte_carlo.csv')
    orders=pd.read_csv(OUT/'operacoes.csv')
    assert len(annual)==36 and len(mc)==108 and len(orders)==annual.n.sum()
    frames={}
    for row in annual.itertuples():
        k=(row.scenario,row.model,row.risk_pct,row.year)
        a,d,frames[k]=replay(cases[k[0]],k[1],k[3],k[2],k[0])
        for field,val in a.items():
            if isinstance(val,str):
                assert val==getattr(row,field) or (not val and pd.isna(getattr(row,field)))
            else:assert abs(float(val)-float(getattr(row,field)))<1e-6
        ref=orders[(orders.scenario==k[0])&(orders.model==k[1])&(orders.risk_pct==k[2])&(orders.year==k[3])]
        pd.testing.assert_frame_equal(d,ref.reset_index(drop=True),check_dtype=False,rtol=0,atol=1e-7)
    print('Annual scenarios and trades OK',len(annual),len(orders),flush=True)
    trajectories={}
    for row in mc.itertuples():
        k=(row.scenario,row.model,row.risk_pct)
        years=[row.year] if row.year else [2025,2026]
        trajectories[k+(row.year,row.block)]=audit_mc([frames[k+(y,)] for y in years],row)
    print('Block cross-check OK',len(mc),mc.reps.sum(),flush=True)
    comparisons=[]
    for (scenario,model,risk,year,block),(n,d) in trajectories.items():
        if model!='1.6 E':continue
        f,g=trajectories[scenario,'1.5 F',risk,year,block]
        comparisons.append(dict(scenario=scenario,risk_pct=risk,year=year,block=block,
            E_higher_net=100*((n-f)>1e-6).mean(),E_lower_dd=100*((g-d)>1e-6).mean(),
            E_both=100*(((n-f)>1e-6)&((g-d)>1e-6)).mean()))
    results=[]
    alltrades=[]
    WINDOWS[0]=(WINDOWS[2025][0],WINDOWS[2026][1])
    for sc,pool in cases.items():
        for model in ('1.5 F','1.6 E'):
            for risk in (.5,.75,1.):
                a,d,_=replay(pool,model,0,risk,sc)
                a['year']='2025-2026'
                d['year']=d.entry.str[:4]
                a['net_2025']=d[d.year=='2025'].net.sum()
                a['net_2026']=d[d.year=='2026'].net.sum()
                ref=annual[(annual.scenario==sc)&(annual.model==model)&(annual.risk_pct==risk)&(annual.year==2025)].iloc[0]
                assert abs(a['net_2025']-ref.net)<1e-6
                results.append(a)
                alltrades.append(d)
    for name,df in [('continuo',pd.DataFrame(results)),('operacoes_continuo',pd.concat(alltrades)),('comparacao_pareada',pd.DataFrame(comparisons))]:
        df.to_csv(OUT/(name+'.csv'),encoding='utf-8-sig',index=False,float_format='%.8f')
    print('continuous scenarios',len(results))
if __name__=='__main__':main()
