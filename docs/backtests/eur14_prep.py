"""Historical EURUSD candles and technical SELL H1/H4 signals, no MT5 connection."""
from eur11_data import *
from eur12 import tech,feature_table,trend
from eur11_data import OUT as FIRST
CACHE=DATA/'eurusd-14'
OUT=FIRST.parent/'eurusd-14'
for p in (CACHE,OUT):p.mkdir(exist_ok=True)
CUTS=[utc(f'{y}-{m:02d}-01') for y in (2024,2025,2026) for m in (1,4,7,10)]+[END]
def decode(p,y):
    raw=p.read_bytes()
    u=struct.Struct('<qddddqiq')
    first,last=utc(f'{y}-01-01'),utc(f'{y+1}-01-01')
    rows=[]
    for a in re.finditer(rb'[\x60-\x6b]\0\0\0\0',raw):
        i=a.start()-3
        if i<0 or i+60>len(raw):continue
        t,o,h,l,c,n,s,r=u.unpack_from(raw,i)
        if first<=t<last and t%60==0 and .7<l<=min(o,c)<=max(o,c)<=h<2 and 0<n<500000 and 0<=s<10000:
            rows.append((t,o,h,l,c,n,s,r))
    d=pd.DataFrame(rows,columns=['t','o','h','l','c','v','s','rv']).set_index('t').sort_index(kind='stable')
    d=d[~d.index.duplicated(keep='last')]
    delta=d.index.to_series().diff()
    d=d[(delta==60)|(delta.shift(-1)==60)].copy()
    print(y,len(d),fmt(d.index[0]),fmt(d.index[-1]),d.s.quantile([0,.5,.9,1]).tolist(),d.rv.abs().max(),flush=True)
    return d,hashlib.sha256(raw).hexdigest()


def main():
    parts=[]
    sources=[]
    for y in (2021,2022,2023):
        path=next(Path(os.environ['APPDATA']).glob(f'MetaQuotes/Terminal/*/bases/Deriv-Demo/history/EURUSD/{y}.hcc'))
        frame,sha=decode(path,y)
        assert len(frame)>200000 and frame.index.max()>utc(f'{y}-12-26')
        parts.append(frame)
        sources.append(dict(year=y,sha=sha,n=len(frame),start=fmt(frame.index[0]),end=fmt(frame.index[-1])))
    assert hashlib.sha256((P/'cache.pkl').read_bytes()).hexdigest()=='522aa187b4597fcd332ca7d3ffd9483384fde12cad637c0add579696a1bf5f42'
    m=pd.concat(parts+[pd.read_pickle(P/'cache.pkl')[0]])
    assert m.index.is_unique and m.index.is_monotonic_increasing and m.index[-1]==END-60
    assert ((m[['o','h','l','c']]*1e5).round().sub(m[['o','h','l','c']]*1e5).abs().max()<1e-6).all()
    pd.concat([pd.DataFrame(sources),pd.read_csv(FIRST/'fontes.csv')]).to_csv(OUT/'fontes.csv',index=False)
    h=res(m,3600)
    h.index+=3300
    d,_=feature_table(m,h)
    four=res(m,14400)
    d['h1']=trend(four,14400,100,20,50,d.index)
    rows=tech(d,m,-1,True)
    assert all(t%3600==0 for t,_,_ in rows)
    print('M1',len(m),'rows',pd.to_datetime([t for t,_,_ in rows],unit='s').year.value_counts().to_dict())
    # Require the previous test signals to survive the extra warmup.
    old=pd.read_pickle(DATA/'eurusd-13'/'signals.pkl')[0][-1][0]['B']
    recent=[r for r in rows if r[0]>=FOLDS[0]]
    assert [r[0] for r in recent]==[r[0] for r in old] and np.allclose(old,recent)
    # Trailing ATR14 from completed M15 bars, used only after close.
    q=res(m,900)
    tr=pd.concat([q.h-q.l,(q.h-q.c.shift()).abs(),(q.l-q.c.shift()).abs()],axis=1).max(axis=1)
    atr=tr.rolling(14).mean()*1e5
    atr.index+=900
    # Keep inputs few and fixed for the SELL-only regressor.
    x=d.loc[[t for t,_,_ in rows],['r','net','bb','macdh','vol','body','farlow','farhigh','hour','atr']].copy()
    x['hour']=np.sin((x.hour-8)*np.pi/12)
    x['cost_atr']=(d.spr+2)/(1e5*d.atr)
    x['slow']=d.slow
    x['h4mom']=four.c.pct_change(6).set_axis(four.index+14400).reindex(x.index,method='ffill')
    pd.to_pickle((m,rows,x,atr),CACHE/'data.pkl')
if __name__=='__main__':main()
