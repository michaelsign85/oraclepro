"""Paired 365-day calendar block bootstrap, net of costs, using Gen 5.27 seeds."""
from gen528 import OUT, CASES, PERIODS, DAY, np, pd, risks, G527
from gen527 import SEED, REPS


def compress(days,block):
    n=len(days)-block+1
    ix=np.arange(n)[:,None]+np.arange(block)
    paths=days[ix]
    close,high,low,internal=paths.transpose(2,0,1)
    end=np.cumprod(close,axis=1)
    before=np.column_stack((np.ones(n),end[:,:-1]))
    return np.column_stack((end[:,-1],(before*high).max(axis=1),(before*low).min(axis=1),
                            risks(paths)[:,1]/100))


def bootstrap(years,filename):
    prior=pd.read_csv(G527/filename)
    lengths=[(PERIODS[y][1]-PERIODS[y][0])//DAY for y in years]
    rows=[]
    with np.load(OUT/'days.npz') as source:
        for block in [7,28]:
            first=np.concatenate([np.arange(n-block+1)+sum(lengths[:i]) for i,n in enumerate(lengths)])
            rng=np.random.default_rng(SEED+block)
            starts=rng.choice(first,size=(REPS,(365+block-1)//block))
            assert 365%block==1
            for scenario in ['base','stress']:
                draws={}
                for risk,arm in CASES:
                    frame=np.concatenate([source[f'{y}_M15_{scenario}_{risk}_{arm}'] for y in years])
                    assert frame.shape==(sum(lengths),4)
                    packed=compress(frame,block)
                    sample=packed[starts]
                    sample[:,-1]=frame[starts[:,-1]]
                    # Validate block summaries against the daily engine, including drawdown.
                    ix=(starts[:100,:,None]+np.arange(block)).reshape(100,-1)[:,:365]
                    pnl,dd=risks(sample)[:,:2].T
                    np.testing.assert_allclose(np.column_stack((pnl,dd))[:100],risks(frame[ix])[:,:2],atol=1e-7)
                    draws[risk,arm]=pnl
                    row=dict(mode=risk,arm=arm,block=block,scenario=scenario,n=len(pnl),
                             seed=SEED+block,negative_pct=100*(pnl<0).mean(),
                             dd5_pct=100*(dd>=5).mean(),dd10_pct=100*(dd>=10).mean())
                    for name,values in [('net',pnl),('dd',dd)]:
                        for p in [5,50,95,99]:
                            row[f'{name}_p{p}']=np.percentile(values,p)
                    for ctrl in ['sell','dual','split']:
                        if (risk,ctrl) in draws and ctrl!=arm:
                            row['beat_'+ctrl]=100*(pnl>draws[risk,ctrl]+1e-7).mean()
                    if arm in ('sell','dual'):
                        prev=prior[(prior.scenario==scenario)&(prior.block==block)&
                                   (prior['mode']==risk)&(prior.arm==arm)].iloc[0]
                        for k in ['net_p5','net_p50','negative_pct','dd_p95','dd_p99']:
                            assert abs(row[k]-prev[k])<1e-6,(risk,arm,k,row[k],prev[k])
                    rows.append(row)
                print(filename,block,scenario,len(rows),flush=True)
    assert len(rows)==88
    pd.DataFrame(rows).to_csv(OUT/filename,index=False)


if __name__=='__main__':
    bootstrap(list(PERIODS),'monte.csv')
    bootstrap([2025,2026],'monte_recent.csv')
