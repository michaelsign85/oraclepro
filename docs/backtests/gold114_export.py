"""Rebuild the four frozen walk-forward models for the Q4 2026 demo."""
from gold18_fit import vectors,gold_fit,prepare,signals,GEN14,BASE,P,pd,np,hashlib
from gold114 import OUT
def export():
    out=OUT/'frozen'
    out.mkdir(exist_ok=True)
    m,f,_=pd.read_pickle(P/'local_cache.pkl')
    wm,wf,wp=pd.read_pickle(BASE/'warmup.pkl')
    log=pd.read_csv(OUT/'treinos.csv')
    for family in ['original','breakout']:
        hist=pd.read_pickle(P/'props1.pkl' if family=='original' else GEN14/'breaks1.pkl')
        if family=='breakout':
            wp=prepare(wm,signals(wm,wf,0)[0],1.5,.05)
        for task in ('entry','exit'):
            row=log[(log.family==family)&(log.task==task)&(log.test_start=='2026-10-01 00:00')].iloc[0]
            ts,_,x,y=[np.concatenate([a,b]) for a,b in zip(vectors(wm,wf,wp,task),vectors(m,f,hist,task))]
            idx=np.flatnonzero(ts+3600<int(pd.Timestamp(row.test_start,tz='UTC').timestamp()))
            assert len(idx)==row.n
            raw=gold_fit([(int(ts[i]),int(ts[i]+3600),task,'stress',x[i],y[i]) for i in idx],task).encode()
            assert hashlib.sha256(raw).hexdigest()==row.hash
            (out/f'{family}-{task}.json').write_bytes(raw)
            print(family,task,row.hash,flush=True)
if __name__=='__main__':export()
