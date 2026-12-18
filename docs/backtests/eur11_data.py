"""EURUSD 1.1. Offline Deriv M1 ingestion and closed candle construction."""
from pathlib import Path
import os,re,struct,json,gzip,hashlib
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]
DATA=ROOT/'oracle-backtest-data'
P=DATA/'eurusd-11'
OUT=ROOT/'quantlab-results'/'eurusd-11'
OUT.mkdir(exist_ok=True)
def utc(x):return int(pd.Timestamp(x,tz='UTC').timestamp())
def fmt(x):return pd.Timestamp(x,unit='s',tz='UTC').strftime('%Y-%m-%d %H:%M')
END=utc('2026-12-18 17:00')
FOLDS=[utc(f'{y}-{m:02d}-01') for y in (2025,2026) for m in (1,4,7,10)]+[END]

def decode(p,y):
    raw=p.read_bytes()
    u=struct.Struct('<qddddqiq')
    first,last=utc(f'{y}-01-01'),utc(f'{y+1}-01-01')
    rows=[]
    for a in re.finditer(rb'[\x65-\x6b]\0\0\0\0',raw):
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

def res(m,step):
    return m.groupby(m.index//step*step).agg(dict(o='first',h='max',l='min',c='last',v='sum',s='min',rv='sum'))

def main():
    source=[]
    parts=[]
    for y in [2024,2025,2026]:
        p=next(Path(os.environ['APPDATA']).glob(f'MetaQuotes/Terminal/*/bases/Deriv-Demo/history/EURUSD/{y}.hcc')) if y!=2026 else P/'2026.hcc'
        d,sha=decode(p,y)
        d=d[d.index<END]
        parts.append(d)
        source.append(dict(year=y,sha=sha,n=len(d),start=fmt(d.index.min()),end=fmt(d.index.max())))
    m=pd.concat(parts)
    assert m.index.is_monotonic_increasing and m.index.is_unique
    print('gaps >3d',[(fmt(x),int(v/3600)) for x,v in m.index.to_series().diff().items() if v>259200][:16])
    for path in ['forex-validacao-agosto','forex-regime-dezembro']:
        obj=json.load(gzip.open(DATA/path/'deriv.json.gz'))['markets']['EURUSD']['bars']['M1']
        cmp=pd.DataFrame(obj['rows'],columns=m.reset_index().columns).set_index('t')
        common=m.index.intersection(cmp.index)
        same=(m.loc[common]==cmp.loc[common]).all(axis=1)
        print(path,len(cmp),len(common),same.sum(),(m.loc[common]!=cmp.loc[common]).sum().to_dict())
        assert len(common)>.99*len(cmp) and same.mean()>.995
    snap=DATA/'eurusd-10'/'snapshot.gz'
    tail=pd.DataFrame(json.load(gzip.open(snap))['bars']['1'],columns='t o h l c v s'.split()).set_index('t')
    tail['rv']=0
    common=m.index.intersection(tail.index)
    print('tail',len(common),(tail.loc[common]!=m.loc[common]).sum().to_dict())
    assert len(common)>500 and (tail.loc[common]==m.loc[common]).all(axis=1).mean()>.995
    tail=tail[(tail.index>m.index.max())&(tail.index<END)]
    m=pd.concat([m,tail])
    source.append(dict(year=2026,sha=hashlib.sha256(snap.read_bytes()).hexdigest(),n=len(tail),start=fmt(tail.index.min()),end=fmt(tail.index.max())))
    assert m.index.max()>=END-300 and m.index.is_monotonic_increasing and m.index.is_unique
    assert ((m[['o','h','l','c']]*1e5).round().sub(m[['o','h','l','c']]*1e5).abs().max()<1e-6).all()
    f=res(m,300)
    pd.to_pickle((m,f),P/'cache.pkl')
    pd.DataFrame(source).to_csv(OUT/'fontes.csv',index=False)
if __name__=='__main__':main()
