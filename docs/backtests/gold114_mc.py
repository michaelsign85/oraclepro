"""Paired calendar-block bootstrap from the continuous Gen 1.14 paths."""
from gold114 import OUT, SPANS, CAP, CASES, MODELS, RULES, DAY, np, pd, paths
N=10000
HORIZON=365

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

def simulate(frames,span,seed):
    # Reconstruct the same calendar draws. Compress each distinct block once.

    starts=np.concatenate([np.arange(len(a)-span+1)+sum(map(len,frames[:i])) for i,a in enumerate(frames)])
    data=np.concatenate(frames)
    rng=np.random.default_rng(seed)
    ix=rng.choice(len(starts),size=(N,(HORIZON+span-1)//span))
    blocks=compress(data,starts,span)
    tail=compress(data,starts,HORIZON%span) if HORIZON%span else blocks
    equity=np.ones(N)
    peak=equity.copy()
    dd=np.zeros(N)
    for i,draw in enumerate(ix.T):
        c,h,l,d=(blocks if i+1<ix.shape[1] else tail)[draw].T
        dd=np.maximum(dd,np.maximum(d,1-equity*l/peak))
        peak=np.maximum(peak,equity*h)
        equity*=c
    net=(equity-1)*CAP
    dd*=100

    # Check against expanded calendar paths for each configuration.
    days=(starts[ix[:16,:,None]]+np.arange(span)).reshape(16,-1)[:,:HORIZON]
    np.testing.assert_allclose(paths(data[days]),np.column_stack([net,dd])[:16],rtol=0,atol=1e-6)
    return net,dd

def main():
    out=[]
    cut=(SPANS['2025'][1]-SPANS['2025'][0])//DAY
    with np.load(OUT/'diario.npz') as archive:
        data={tuple(k.split('|')):archive[k] for k in archive.files}
    assert len(data)==len(RULES)*12
    for sc in CASES:
        for model in MODELS:
            for mode in ('dinamico','fixo'):
                for span in (7,28):
                    seed=180000+span
                    results={}
                    for rule in RULES:
                        frame=data[sc,model,rule,mode]
                        results[rule]=simulate((frame[:cut],frame[cut:]),span,seed)
                    base,dd0=results['A']
                    for rule,(net,dd) in results.items():
                        row=dict(scenario=sc,model=model,mode=mode,rule=rule,block=span,seed=seed,
                            reps=N,days=HORIZON,loss_pct=(net<0).mean()*100,
                            dd10=(dd>=10).mean()*100,dd20=(dd>=20).mean()*100,
                            beat_net=(net>base+.005).mean()*100,lower_dd=(dd<dd0-1e-7).mean()*100,
                            both=((net>base+.005)&(dd<dd0-1e-7)).mean()*100)
                        for name,x in [('net',net),('dd',dd),('delta',net-base)]:
                            for p in (5,50,95,99):row[f'{name}_p{p}']=np.percentile(x,p)
                        out.append(row)
        print(sc,'OK',flush=True)
    df=pd.DataFrame(out)
    assert len(df)==len(RULES)*24 and np.isfinite(df.select_dtypes('number')).all().all()
    assert (df.dd_p95>=df.dd_p50).all() and (df.dd10>=df.dd20).all()
    df.to_csv(OUT/'monte_carlo.csv',index=False,encoding='utf-8-sig',float_format='%.8f')
    print(len(df),df.reps.sum())
if __name__=='__main__':main()
