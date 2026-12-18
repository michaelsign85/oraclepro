"""Joint sampling of historical days, retaining intra-day marked drawdowns."""
from gen527 import OUT, RISKS, ARMS, SEED, REPS, PERIODS, DAY, np, pd, risks


def simulate_paths(years_included,filename):
    annual=pd.read_csv(OUT/'annual.csv').set_index('tag')
    lengths=[(PERIODS[y][1]-PERIODS[y][0])//DAY for y in years_included]
    rows=[]
    with np.load(OUT/'days.npz') as source:
        for block in (7,28):
            first=np.concatenate([np.arange(n-block+1)+sum(lengths[:i]) for i,n in enumerate(lengths)])
            rng=np.random.default_rng(SEED+block)
            starts=rng.choice(first,size=(REPS,(365+block-1)//block))
            ix=(starts[:,:,None]+np.arange(block)).reshape(REPS,-1)[:,:365]
            assert ix.min()>=0 and ix.max()<sum(lengths)
            for scenario in ['base','stress']:
                for risk in RISKS:
                    draws={}
                    for arm in ARMS:
                        years=[]
                        for yr,n in zip(years_included,lengths):
                            tag=f'{yr}_M15_{scenario}_{risk}_{arm}'
                            part=source[tag]
                            assert part.shape==(n,4) and np.isfinite(part).all()
                            np.testing.assert_allclose(risks(part[None,:,:])[0,:2],
                                                       annual.loc[tag,['net','dd_pct']].astype(float),atol=1e-6)
                            years.append(part)
                        frame=np.concatenate(years)
                        sample=np.concatenate([risks(frame[ix[j:j+250]]) for j in range(0,REPS,250)])
                        draws[arm]=sample
                        net,dd,days=sample.T
                        assert np.isfinite(sample).all() and (dd>=0).all()
                        row=dict(mode=risk,arm=arm,block=block,scenario=scenario,n=len(net),
                                 seed=SEED+block,negative_pct=100*(net<0).mean(),
                                 dd5_pct=100*(dd>=5).mean(),dd10_pct=100*(dd>=10).mean())
                        for name,values in [('net',net),('dd',dd),('days',days)]:
                            for p in [5,50,95,99]:
                                row[f'{name}_p{p}']=np.percentile(values,p)
                        for ctrl in ['sell','break_sell','dual','raw_buy']:
                            if ctrl in draws and arm!=ctrl:
                                row['beat_'+ctrl]=100*(net>draws[ctrl][:,0]).mean()
                        rows.append(row)
                print(block,scenario,len(rows),flush=True)
    assert len(rows)==72
    pd.DataFrame(rows).to_csv(OUT/filename,index=False)


if __name__=='__main__':
    simulate_paths(list(PERIODS),'monte.csv')
    simulate_paths([2025,2026],'monte_recent.csv')
