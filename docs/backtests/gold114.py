"""Gen 1.14 XAUUSD. Only SELL proposals change; no live system imports or calls."""
from gold112 import (OUT as PRIOR,PREV,SPANS,OLD,MODELS,CASES,KEY,CENTER,features,P,utc,
                     stamp,replay,DAY,pd,np)
from gold112_fit import tick
from gold112 import CAP,paths
OUT=PRIOR.parent/'gold-114'
OLD_DIR=PRIOR.parent/'gold-113'
GRID={f'M{n}_{a}':(n,a/100) for n in (10,20,30) for a in (25,50,75,100)}
RULES={'A':'Sem veto adicional','D2':'Reação de alta (20)',**{k:f'{n} velas · {a:.2f} ATR' for k,(n,a) in GRID.items()}}
CHECK={'A':'A','D2':'D2','M20_50':'D'}
SOURCES={'Deriv':['2025-2026','2025','2026'],'Deriv 2024':['Deriv 2024'],
         'Tickmill':['Tickmill 2024','Tickmill abr-jun','Tickmill jul-set']}
def flags(m,times):
    def bars(step):
        return m.groupby(m.index//step*step).agg({'o':'first','h':'max','l':'min','c':'last','v':'size'})
    def closed(x,step):
        end=x.index.to_numpy()+step
        j=np.searchsorted(end,times,side='right')-1
        assert j.min()>0 and (end[j]<=times).all()
        return x.iloc[j].set_axis(times)
    def atr(x):
        return (np.maximum(x.h,x.c.shift())-np.minimum(x.l,x.c.shift())).rolling(14).mean()
    out=features(m,times)[['adx','h1_end']]
    f=bars(300)
    bottom=f.l.rolling(20).min()
    for n in (10,20,30):
        out[f'dist{n}']=closed((f.c-f.l.rolling(n).min())/atr(f),300)
    assert (out.dist10<=out.dist20).all() and (out.dist20<=out.dist30).all()
    out['bounce']=closed(((f.l==bottom).rolling(3).max()==1)&(f.c>f.o)&(f.c>f.c.shift()),300)
    assert not out.isna().any().any() and np.isfinite(out.select_dtypes('number')).all().all()
    return out

def keep(rule,x):
    if x['sg']==1 or rule=='A':return True
    if rule=='D2':return not x['bounce']
    n,a=GRID[rule]
    return x[f'dist{n}']>a

def prepare(source):
    if source=='Tickmill':
        m=tick()
        summer=(m.index>=utc('2024-03-10'))&(m.index<utc('2024-11-03'))
        m.index=m.index-np.where(summer,10800,7200)
        m=m[m.index<utc('2024-09-24')].copy()
        m.s=m.s.clip(lower=15)
    else:
        m=pd.read_pickle(PRIOR.parent/'gold-12'/'warmup.pkl')[0]
        if source=='Deriv':m=pd.concat([m,pd.read_pickle(P/'local_cache.pkl')[0]])
    pools=pd.read_pickle(PREV/'candidatos.pkl' if source=='Deriv' else PRIOR/(source.split()[0]+'.pkl'))
    ts=np.unique([r['t'] for p in pools.values() for r in p])
    data=flags(m,ts)
    cut=ts[len(ts)//2]
    pd.testing.assert_frame_equal(data.loc[ts<cut],flags(m[m.index<cut],ts[ts<cut]))
    attrs=data.to_dict('index')
    for pool in pools.values():
        for r in pool:r.update(attrs[r['t']])
    return pools

def main():
    OUT.mkdir(exist_ok=True)
    frames={}
    check=pd.read_csv(OLD_DIR/'resumo.csv').set_index(KEY)
    before=pd.read_csv(OLD_DIR/'operacoes.csv')
    archive={k:z for k,z in before[before.rule.isin(CHECK.values())].groupby(KEY)}
    tr=pd.read_csv(PRIOR/'treinos.csv')
    assert len(tr)==44 and (tr.last_label_by<tr.test_start).all()
    tr.to_csv(OUT/'treinos.csv',index=False)
    stats=[]
    books=[]
    audit=[]
    blocked=[]
    for source,periods in SOURCES.items():
        pools=prepare(source)
        for sc,pool in pools.items():
            lut={(stamp(r['t']),'BUY' if r['sg']==1 else 'SELL'):r for r in pool}
            assert len(lut)==len(pool)
            for period in periods:
                for model in MODELS:
                    k=sc,model,period
                    for code in RULES:
                        modified=[r for r in pool if keep(code,r)]
                        a,z,_,frame=replay(modified,model,period,CENTER,sc)
                        if code in CHECK:
                            key=k+(CHECK[code],)
                            expected=check.loc[key]
                            for col in ('n','net','cost','dd_pct','dd_usd','strict','dd_days','sell_net','buy_net'):
                                assert abs(a[col]-expected[col])<1e-5,(k,col,a[col],expected[col])
                            cols=['entry','side','lot','reason','exit_m1','net','cost','equity']
                            pd.testing.assert_frame_equal(z[cols],archive[key][cols].reset_index(drop=True),check_dtype=False,atol=1e-6,rtol=0)
                        if code=='A':
                            base=a.copy()
                            original=z.copy()
                            fixed={(utc(r.entry),1 if r.side=='BUY' else -1):round(r.equity-r.net,2) for r in z.itertuples()}
                            buys=original[original.side=='BUY']
                            sells=original[original.side=='SELL']
                            for r in sells.itertuples():
                                item=lut[r.entry,r.side]
                                extra={c:item[c] for c in ['dist10','dist20','dist30','bounce']}
                                audit.append(dict(scenario=sc,model=model,period=period,entry=r.entry,net=r.net,cost=r.cost,
                                         gross=r.gross,lot=r.lot,reason=r.reason,adx=r.adx,**extra))
                        hold,hd,_,frozen=replay(modified,model,period,CENTER,sc,fixed)
                        if frame is not None:
                            frames[(sc,model,code,'dinamico')]=frame
                            frames[(sc,model,code,'fixo')]=frozen
                        keys=['entry','lot','exit_m1','reason','price','cost','net']
                        pd.testing.assert_frame_equal(buys[keys].reset_index(drop=True),
                            hd.loc[hd.side=='BUY',keys].reset_index(drop=True))
                        if code=='A':pd.testing.assert_frame_equal(hd,z)
                        left=sells.set_index('entry').net
                        right=hd.loc[hd.side=='SELL'].set_index('entry').net
                        assert right.index.isin(left.index).all()
                        affected=left.loc[~left.index.isin(right.index)]
                        delta=right.reindex(left.index,fill_value=0)-left
                        assert abs(affected.sum()+delta.sum())<1e-5
                        assert abs(delta.sum()-(hold['net']-base['net']))<1e-5
                        b=z[z.side=='BUY']
                        sell=z[z.side=='SELL']
                        for rec in (a,hold):
                            rec.update(rule=code,delta_net=rec['net']-base['net'],delta_dd=rec['dd_pct']-base['dd_pct'],
                                       delta_cost=rec['cost']-base['cost'])
                        a.update(sell_cost=sell.cost.sum(),sell_losses=(sell.net<0).sum(),sell_loss_usd=sell.net.clip(upper=0).sum(),
                            adjusted_buys=len(set(b.entry)^set(buys.entry)),delta_buy=a['buy_net']-base['buy_net'],
                            fixed_delta=hold['delta_net'],other_delta=a['net']-hold['net'],
                            improved=(delta>.001).sum(),worsened=(delta<-.001).sum(),
                            recovered= a['recovered'],saved=delta.clip(lower=0).sum(),sacrificed=-delta.clip(upper=0).sum())
                        stats.append(a)
                        blocked.append(hold)
                        z['rule']=code
                        books.append(z)
        print(source,'controls matched',flush=True)
    s=pd.DataFrame(stats)
    d=pd.concat(books,ignore_index=True)
    j=pd.DataFrame(audit)
    assert len(s)==len(SPANS)*6*len(RULES) and len(d)==s.n.sum()
    assert len(frames)==len(RULES)*12
    np.savez_compressed(OUT/'diario.npz',**{'|'.join(k):v for k,v in frames.items()})
    monthly=d.assign(month=d.entry.str[:7]).groupby(KEY+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for name,x in [('resumo',s),('controle_fixo',pd.DataFrame(blocked)),('operacoes',d),('sell',j),
                   ('mensal',monthly)]:
        x.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.8f')
    print(len(s),len(j),len(d))
    print(s[(s.period=='2025-2026')&(s.scenario=='Base')][['model','rule','sells','cost','net','dd_pct','fixed_delta','delta_buy']].round(2).to_string(index=False))
if __name__=='__main__':main()
