"""Follow unresolved 2024 equity peaks using later data from the same feed only."""
from gold112 import OUT,PREV,P,SPANS,MODELS,CENTER,CASES,features,stamp,replay,pd,np,DAY,utc
from gold112_fit import run,tick,FOLDS
from gold18 import CAP

def marked(pool,book):
    lookup={(r['t'],r['sg']):r for r in pool}
    path=[CAP]
    ts=[0]
    for tr in book.itertuples():
        t=utc(tr.entry)
        r=lookup[t,1 if tr.side=='BUY' else -1]
        size=round(100*tr.lot)
        count=(utc(tr.exit_m1)-t)//60-int(tr.reason!='XGB')
        path.extend(path[-1]+size*r['marks'][:count])
        ts.extend(range(t+60,t+60*(count+1),60))
        path.append(tr.equity)
        ts.append(utc(tr.exit_m1))
    return np.array(ts),np.array(path)

def main():
    x=tick()
    summer=(x.index>=utc('2024-03-10'))&(x.index<utc('2024-11-03'))
    x.index=x.index-np.where(summer,10800,7200)
    x.s=x.s.clip(lower=15)
    FOLDS['Tickmill']=[utc(t) for t in ['2024-04-01','2024-07-01','2024-10-01','2025-01-01']]
    log=[]
    tickfull=run('Tickmill',x,log)
    pd.DataFrame(log).to_csv(OUT/'treinos_acompanhamento.csv',index=False)
    forward=pd.read_pickle(PREV/'candidatos.pkl')
    m=pd.concat([pd.read_pickle(OUT.parent/'gold-12'/'warmup.pkl')[0],pd.read_pickle(P/'local_cache.pkl')[0]])
    f=features(m,np.unique([r['t'] for pool in forward.values() for r in pool])).to_dict('index')
    for pool in forward.values():
        for r in pool:r.update(f[r['t']])
    deriv=pd.read_pickle(OUT/'Deriv.pkl')
    d=pd.read_csv(OUT/'operacoes.csv')
    s=pd.read_csv(OUT/'resumo.csv')
    result=[]
    extended=[]
    for src in ['Deriv','Tickmill']:
        p=src+' 2024'
        key=src+' follow'
        start,cut=SPANS[p]
        end=utc('2025-01-01') if src=='Tickmill' else SPANS['2026'][1]
        SPANS[key]=(start,end)
        for sc in CASES:
            pool=tickfull[sc] if src=='Tickmill' else deriv[sc]+forward[sc]
            for model in MODELS:
                row=s[(s.model==model)&(s.rule==CENTER)&(s.scenario==sc)&(s.period==p)].iloc[0]
                if row.recovered:continue
                a,b,_,_=replay(pool,model,key,CENTER,sc)
                if src=='Tickmill':
                    extended.append(a)
                pre=b[b.entry<stamp(cut)]
                old=d[(d.model==model)&(d.rule==CENTER)&(d.scenario==sc)&(d.period==p)]
                cols=['entry','side','net','lot','equity','reason']
                pd.testing.assert_frame_equal(pre[cols].reset_index(drop=True),old[cols].reset_index(drop=True))
                ts,eq=marked(pool,b)
                peak=utc(row.peak)
                prev=eq[ts<cut].max()
                assert abs(eq[ts==peak].max()-prev)<1e-6
                assert abs(100*(1-eq[ts<cut][-1]/prev)-row.end_dd)<.00001
                later=ts[(ts>=cut)&(eq>=prev)]
                stop=later[0] if len(later) else end
                result.append(dict(period=p,scenario=sc,model=model,peak=row.peak,peak_usd=prev,
                    end_test=stamp(cut),recovered=bool(len(later)),until=stamp(stop),days=(stop-peak)/DAY))
    z=pd.DataFrame(result)
    extra=pd.DataFrame(extended)
    assert len(extra)==6
    extra.to_csv(OUT/'tickmill_ate_dezembro.csv',index=False,encoding='utf-8-sig')
    print(extra[['scenario','model','net','dd_pct','ex10','strict','n']].round(2))
    z.to_csv(OUT/'acompanhamento.csv',index=False,encoding='utf-8-sig')
    print(z.round(2).to_string(index=False))
if __name__=='__main__':main()
