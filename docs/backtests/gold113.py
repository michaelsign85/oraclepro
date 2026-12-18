"""Gen 1.13 XAUUSD. Only SELL proposals change; no live system imports or calls."""
from gold112 import (OUT as PRIOR,PREV,SPANS,OLD,MODELS,CASES,KEY,CENTER,features,P,utc,
                     stamp,replay,DAY,pd,np)
from gold112_fit import tick
from gold17 import prepare_path,change,outcome
OUT=PRIOR.parent/'gold-113'
RULES={'A':'Gen 1.12','B':'Evitar volatilidade alta H1','C':'Evitar alta diária',
       'D':'Evitar fundo M5','D2':'Evitar reação M5','E':'Confirmar baixa H4',
       'E15':'ADX H1 ≥ 15','E20':'ADX H1 ≥ 20','E25':'ADX H1 ≥ 25','E30':'ADX H1 ≥ 30',
       'F':'Breakeven 0,50R','G':'Exploratório · evitar D1 lateral'}
MAIN=['A','B','C','D','E','F']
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
    h=bars(3600)
    rel=atr(h)/h.c
    limit=rel.shift().rolling(480,min_periods=240).quantile(.90)
    out['vol_ratio']=closed(rel/limit,3600)
    out['hot']=out.vol_ratio>1
    d=bars(DAY)
    d=d[d.v>=360]
    out['d1_score']=closed((d.c-d.c.shift(5))/atr(d),DAY)
    out['d1']=np.select([out.d1_score>1,out.d1_score< -1],['Alta','Baixa'],default='Lateral')
    q=bars(14400)
    e=q.c.ewm(span=21,adjust=False).mean()
    slow=q.c.ewm(span=55,adjust=False).mean()
    out['h4']=closed(pd.Series(np.select([(q.c<e)&(e<slow),(q.c>e)&(e>slow)],['Baixa','Alta'],default='Lateral'),index=q.index),14400)
    f=bars(300)
    bottom=f.l.rolling(20).min()
    out['dist_floor']=closed((f.c-bottom)/atr(f),300)
    out['near']=out.dist_floor<=.50
    out['bounce']=closed(((f.l==bottom).rolling(3).max()==1)&(f.c>f.o)&(f.c>f.c.shift()),300)
    out['adx_group']=pd.cut(out.adx,[0,15,20,25,30,np.inf],right=False,labels=['<15','15–20','20–25','25–30','30+']).astype(str)
    assert not out.isna().any().any() and np.isfinite(out.select_dtypes('number')).all().all()
    return out

def keep(rule,x):
    if x['sg']==1 or rule in ('A','F'):return True
    if rule=='B':return not x['hot']
    if rule=='C':return x['d1']!='Alta'
    if rule=='G':return x['d1']!='Lateral'
    if rule=='D':return not x['near']
    if rule=='D2':return not x['bounce']
    if rule=='E':return x['h4']=='Baixa'
    return x['adx']>=int(rule[1:])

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
    idx=dict(zip(m.index.to_numpy(),range(len(m))))
    prices=m[['o','h','l']].to_numpy()
    width=np.ones(len(m))
    for sc,mult in zip(CASES,[1,1.5,2]):
        sp=m.s.where(m.s>0).ffill().shift().to_numpy()*.01*mult
        for r in pools[sc]:
            r.update(attrs[r['t']])
            if r['sg']==1:continue
            # Starting from the 0.75R stop, an earlier BE cannot prolong any trade.
            path=prepare_path(r,prices,idx,sp,width)
            baseline=outcome(r)
            assert outcome(change(r,path,'D')[0])==baseline
            early=change(r,path,'C')[0]
            assert outcome(early)[2]<=baseline[2]
            n=baseline[2]+int(baseline[1]=='XGB')
            r['peak_r']=max(0.,max(path[0][:n]))/r['dist']
            r['early']=early.copy()
    return pools

def aggregate(d,by):
    return d.groupby(by,observed=True).agg(n=('net','size'),losses=('loss','sum'),loss_usd=('negative','sum'),
        wins=('win','sum'),gains=('positive','sum'),cost=('cost','sum'),gross=('gross','sum'),
        net=('net','sum'),avg=('net','mean'),loss_after_half=('reversed','sum')).reset_index()

def main():
    OUT.mkdir(exist_ok=True)
    check=pd.read_csv(PRIOR/'resumo.csv').query('rule==@CENTER').set_index(KEY[:-1])
    before=pd.read_csv(PRIOR/'operacoes.csv').query('rule==@CENTER')
    archive={k:z for k,z in before.groupby(KEY[:-1])}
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
                        modified=[r['early'] if code=='F' and r['sg']==-1 else r for r in pool if keep(code,r)]
                        a,z,_,_=replay(modified,model,period,CENTER,sc)
                        if code=='A':
                            expected=check.loc[k]
                            for col in ('n','net','cost','dd_pct','dd_usd','strict','dd_days','sell_net','buy_net'):
                                assert abs(a[col]-expected[col])<1e-5,(k,col,a[col],expected[col])
                            cols=['entry','side','lot','reason','exit_m1','net','cost','equity']
                            pd.testing.assert_frame_equal(z[cols],archive[k][cols].reset_index(drop=True),check_dtype=False,atol=1e-6,rtol=0)
                            base=a.copy()
                            original=z.copy()
                            fixed={(utc(r.entry),1 if r.side=='BUY' else -1):round(r.equity-r.net,2) for r in z.itertuples()}
                            buys=original[original.side=='BUY']
                            sells=original[original.side=='SELL']
                            for r in sells.itertuples():
                                item=lut[r.entry,r.side]
                                extra={c:item[c] for c in ['vol_ratio','hot','d1','d1_score','h4','near','dist_floor','bounce','adx_group','peak_r']}
                                audit.append(dict(scenario=sc,model=model,period=period,entry=r.entry,net=r.net,cost=r.cost,
                                         gross=r.gross,lot=r.lot,reason=r.reason,adx=r.adx,**extra))
                        hold,hd,_,_=replay(modified,model,period,CENTER,sc,fixed)
                        keys=['entry','lot','exit_m1','reason','price','cost','net']
                        pd.testing.assert_frame_equal(buys[keys].reset_index(drop=True),
                            hd.loc[hd.side=='BUY',keys].reset_index(drop=True))
                        if code=='A':pd.testing.assert_frame_equal(hd,z)
                        left=sells.set_index('entry').net
                        right=hd.loc[hd.side=='SELL'].set_index('entry').net
                        assert right.index.isin(left.index).all()
                        affected=left.loc[~left.index.isin(right.index)]
                        delta=right.reindex(left.index,fill_value=0)-left
                        if code!='F':assert abs(affected.sum()+delta.sum())<1e-5
                        if code=='F':assert affected.empty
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
    j['loss']=j.net<0
    j['win']=j.net>0
    j['negative']=j.net.clip(upper=0)
    j['positive']=j.net.clip(lower=0)
    j['reversed']=j.loss & (j.peak_r>=.5-1e-9)
    assert len(s)==len(SPANS)*6*len(RULES) and len(d)==s.n.sum()
    groups=['scenario','model','period']
    g=[]
    for col in ['d1','h4','hot','near','bounce','adx_group','reason']:
        g.append(aggregate(j,groups+[col]).rename(columns={col:'bucket'}).assign(factor=col))
    monthly=d.assign(month=d.entry.str[:7]).groupby(KEY+['month']).agg(n=('net','size'),net=('net','sum'),cost=('cost','sum')).reset_index()
    for name,x in [('resumo',s),('controle_fixo',pd.DataFrame(blocked)),('operacoes',d),('sell',j),
                   ('diagnostico',pd.concat(g,ignore_index=True)),('mensal',monthly)]:
        x.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.8f')
    print(len(s),len(j),len(d))
    print(s[(s.period=='2025-2026')&(s.scenario=='Base')][['model','rule','sells','cost','net','dd_pct','fixed_delta','delta_buy']].round(2).to_string(index=False))
if __name__=='__main__':main()
