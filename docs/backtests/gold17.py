"""Offline XAUUSD Gen 1.7. M1 protective stops with unchanged chronological signals."""
import numpy as np
import pandas as pd
import math
from gold14_portfolio import BASE, OUT as GEN14, P, filters, orig
from gold11_portfolio import replay
from gold11 import fmt
REF=GEN14.parent/'gold-16'
OUT=GEN14.parent/'gold-17'
OUT.mkdir(exist_ok=True)
RULES={'A':(None,None),'B':(.35,None),'C':(.50,None),'D':(.75,None),
       'E':(None,.75),'F':(None,1.),'G':(.50,1.)}
MODELS={'1.5 F':'A','1.6 E':'E'}

def outcome(r):
    if r['review'] and r['exit_scores'][1]>0:
        a,n,s=r['review']
        return n,'XGB',a
    return r['n'],r['reason'],r['mins']

def prepare_path(r,m1,idx,sp,width):
    j=idx[r['t']]
    n=r['mins']
    assert j>=15 and j+n<=len(m1)
    direction=r['sg']
    section=slice(j,j+n)
    o,h,l=m1[section].T
    s=sp[section]
    # Express all price movements as signed distance from the actual entry.
    move=(o-r['price']) if direction>0 else r['price']-(o+s)
    adverse=(l-r['price']) if direction>0 else r['price']-(h+s)
    assert np.all(np.isfinite(width[section])) and abs(s[0]-r['sp'])<1e-7
    return move,adverse,s,width[section]

def change(r,path,code):
    be,trail=RULES[code]
    baseline,why,mins=outcome(r)
    meta=dict(baseline=baseline,base_reason=why,updates=0,be_at=-1,trail_at=-1,
              active_stop=r['stop'],gap=False)
    if code=='A':return r,meta
    moves,adverse,sp,width=path
    locked=-r['dist']
    sg=r['sg']
    slip=r['slip']
    kind=None
    peak=0.
    # Existing stops at gaps, opening TP, then model exit, then M1 revision.
    # Only after the revision do we test the minute's adverse extreme.
    for j in range(1,min(len(moves),mins+1)):
        move=moves[j]
        if move>=sg*(r['target']-r['price']):break
        gap=move<=locked+1e-9
        if not gap:
            if why=='XGB' and j==mins:break
            peak=max(peak,move)
            if be is not None and meta['be_at']==-1 and peak+1e-9>=be*r['dist']:
                meta['be_at']=j
            if trail is not None and meta['trail_at']==-1 and peak+1e-9>=trail*r['dist']:
                meta['trail_at']=j
            level=locked
            if meta['be_at']>=0 and slip>level:
                level=slip
            if meta['trail_at']>=0:
                level=max(level,math.floor((peak-width[j])*100+1e-7)/100)
            # At least one price tick between new stop and opening quote.
            level=min(level,math.floor((move-.01)*100+1e-7)/100)
            if level>locked+1e-9:
                locked=level
                kind='BE' if meta['be_at']>=0 and abs(locked-slip)<1e-7 else 'TRAIL'
                meta['updates']+=1
                meta['active_stop']=r['price']+sg*locked
        if kind and (gap or adverse[j]<=locked+1e-9):
            meta['gap']=bool(gap)
            fill=min(move,locked)-slip
            if abs(fill)<1e-8:fill=0.
            # Clear a later model exit, since the position has now closed.
            return dict(r,n=fill,reason=kind,mins=j+1,s=sp[j],review=None),meta
        if gap:break
    return r,meta

def tests():
    # Future extremes never arm a stop. Test both directions and price gaps.
    for sign in (1,-1):
        r=dict(sg=sign,dist=1.,slip=.02,price=100.,stop=100.-sign,
               target=100.+sign*1.5,mins=4,n=-1.02,reason='SL',review=None)
        path=([-.1,.4,.8,-.25],[-.5,-.1,.4,-1.1],[.1]*4,[.3]*4)
        assert change(r,path,'B')[0]['n']==0
        assert change(r,path,'C')[0]['n']==-.27
        assert change(r,path,'E')[0]['n']==.48
        assert change(r,path,'F')[0]['n']==-1.02
        assert change(r,path,'G')[0]['reason']=='BE'
        r.update(review=(1,-.2,.1),exit_scores=[None,1.])
        assert outcome(change(r,path,'B')[0])[1]=='XGB'
    print('stop tests OK',flush=True)

def main():
    tests()
    tr=pd.read_csv(REF/'treinos.csv')
    dates=pd.date_range('2025-01-01','2027-01-01',freq='QS').strftime('%Y-%m-%d %H:%M').tolist()
    assert len(tr)==32 and (tr.last_label_by<tr.test_start).all()
    for _,v in tr.groupby(['family','task']):
        assert v.test_start.tolist()==dates[:-1] and v.end_exclusive.tolist()==dates[1:]
    tr.to_csv(OUT/'treinos.csv',index=False)
    prior=pd.read_csv(REF/'filtros.csv')
    m=pd.read_pickle(P/'local_cache.pkl')[0]
    times=m.index.to_numpy()
    idx=dict(zip(times,range(len(times))))
    m1=m[['o','h','l']].to_numpy()
    w=1.5*(np.maximum(m.h,m.c.shift())-np.minimum(m.l,m.c.shift())).rolling(14).mean().shift()
    assert np.isfinite(w.iloc[20:]).all()
    width=w.to_numpy()
    sources=[pd.read_csv(BASE/f'sinais{i}.csv') for i in [0,1]]
    ts=np.unique(np.concatenate([z.t.values for z in sources]))
    flags=filters(pd.concat([pd.read_pickle(BASE/'warmup.pkl')[0],m]),ts)
    allstats=[]
    allorders=[]
    for i,z in enumerate(sources):
        scenario=['Base','Alto'][i]
        sp=m.s.where(m.s>0).ffill().shift().to_numpy()*.01*(1.5 if i else 1)
        sell=[r for r in orig(i,flags,z) if r['sg']==-1]
        buys=[r for r in pd.read_pickle(GEN14/f'breaks{i}.pkl') if 'F' in r['tags']]
        masks=prior[prior.scenario==scenario]
        assert np.array_equal(pd.to_datetime(masks.utc).dt.as_unit('ns').astype('int64')//10**9,[r['t'] for r in buys])
        assert np.allclose(masks.EV,[r['entry1'] for r in buys],atol=1e-7)
        rows=sorted(sell+[r for r,ok in zip(buys,masks.A) if ok],key=lambda r:r['t'])
        assert all(r['entry1']>0 for r in rows)
        accepted={model:set(masks.loc[masks[mask],'utc'].str[:16]) for model,mask in MODELS.items()}
        for year in (2025,2026):
            proposals=[r for r in rows if (r['t']<1767225600)==(year==2025)]
            paths=[prepare_path(r,m1,idx,sp,width) for r in proposals]
            keys=[(fmt(r['t']),'BUY' if r['sg']==1 else 'SELL') for r in proposals]
            assert len(set(keys))==len(keys)
            controls={}
            for code in RULES:
                variants=[change(r,path,code) for r,path in zip(proposals,paths)]
                lookup=dict(zip(keys,variants))
                for model in MODELS:
                    ps=[r for (stamp,side),(r,_) in lookup.items() if side=='SELL' or stamp in accepted[model]]
                    for port in ('Ambos','BUY','SELL'):
                        if model=='1.6 E' and port=='SELL':continue
                        info,d=replay(ps,1,port,False,year,bool(i))
                        tuples=list(zip(d.entry,d.side))
                        extra=pd.DataFrame([lookup[k][1] for k in tuples])
                        d=pd.concat([d.drop(columns=['strategy','mode','old','new']),extra],axis=1)
                        d['model']=model
                        d['rule']=code
                        d['original_net']=np.round(d.baseline*d.lot*100,2)
                        hits=d.reason.isin(['BE','TRAIL'])
                        assert (d.loc[hits,'updates']>0).all()
                        assert not ((d.reason=='BE')&(~d.gap)&(d.net.abs()>.001)).any()
                        if code=='A':
                            controls[model,port]=(info.copy(),tuples,d.lot.to_numpy())
                        ref,ids,lots=controls[model,port]
                        fixed=np.array([round(outcome(lookup[k][0])[0]*int(round(lot*100)),2) for k,lot in zip(ids,lots)])
                        base_amounts=controls[model,port][0]['net']
                        delta=info['net']-base_amounts
                        info.update(model=model,rule=code,buys=int((d.side=='BUY').sum()),sells=int((d.side=='SELL').sum()),
                            changed=int((d.updates>0).sum()),be=int((d.reason=='BE').sum()),trail=int((d.reason=='TRAIL').sum()),
                            gaps=int(d.gap.sum()),delta=delta,dd_delta=info['dd_pct']-ref['dd_pct'],
                            fixed_net=fixed.sum(),fixed_delta=fixed.sum()-base_amounts,other_delta=info['net']-fixed.sum(),
                            added=len(set(tuples)-set(ids)),removed=len(set(ids)-set(tuples)),
                            positive_months=(d.groupby('month').net.sum()>0).sum(),
                            ex_best_month=info['net']-d.groupby('month').net.sum().max())
                        allstats.append(info)
                        allorders.append(d)
            print('done',year,scenario,flush=True)
    summarize(allstats,allorders)

def summarize(stats,orders):
    s=pd.DataFrame(stats).drop(columns=['strategy','mode'])
    d=pd.concat(orders,ignore_index=True)
    keys=['scenario','year','model','portfolio','rule']
    assert len(s)==140 and s.max_risk.max()<=.500001
    old=pd.read_csv(REF/'resumo.csv')
    ref=old[old.experiment.isin(MODELS.values())].copy()
    ref['model']=ref.experiment.map({v:k for k,v in MODELS.items()})
    a=s[(s.rule=='A')&(s.portfolio!='SELL')]
    cols=['n','cost','dd_pct','dd_usd','net','early','wins']
    assert len(a)==len(ref)==16
    np.testing.assert_allclose(a.sort_values(keys[:-1])[cols],ref.sort_values(keys[:-1])[cols],rtol=0,atol=.000001)
    assert (s.loc[s.rule=='A','fixed_delta'].abs()<.001).all()
    assert (d.risk<=(d.equity-d.net)*.005+.00001).all()
    for k,g in d.groupby(keys):
        assert np.allclose(g.equity,10000+g.net.cumsum(),rtol=0,atol=.001)
        times=pd.to_datetime(g.entry).dt.as_unit('ns').astype('int64')//10**9
        assert (np.diff(times)>=np.maximum(900,g.mins.to_numpy()[:-1]*60)).all()
    monthly=d.groupby(keys+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for file,x in [('resumo',s),('mensal',monthly),('operacoes',d)]:
        x.to_csv(OUT/(file+'.csv'),index=False,float_format='%.8f',encoding='utf-8-sig')
    print('Matched 16 controls;',len(s),'cases;',len(d),'rows')
    print(s[(s.scenario=='Base')&(s.portfolio=='Ambos')][['year','model','rule','n','cost','net','dd_pct','delta','fixed_delta','be','trail']].round(2).to_string(index=False))
if __name__=='__main__':main()
