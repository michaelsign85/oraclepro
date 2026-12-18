"""Read only local MT5 history. No login or broker calls."""
from pathlib import Path
import re,struct,hashlib,os
import pandas as pd
import numpy as np
OUT=Path(__file__).resolve().parents[3]/'quantlab-results'/'eurusd-111'
OUT.mkdir(exist_ok=True)
def utc(y):
    return int(pd.Timestamp(f'{y}-01-01',tz='UTC').timestamp())
def decode(y):
    path=next(Path(os.environ['APPDATA']).glob(f'MetaQuotes/Terminal/*/bases/Tickmill-Demo/history/EURUSD/{y}.hcc'))
    raw=path.read_bytes()
    u=struct.Struct('<qddddqiq')
    first,last=utc(y),utc(y+1)
    rows=[]
    for a in re.finditer(rb'[\x59-\x63]\0\0\0\0',raw):
        i=a.start()-3
        if i<0 or i+60>len(raw):continue
        t,o,h,l,c,n,s,r=u.unpack_from(raw,i)
        if first<=t<last and t%60==0 and .7<l<=min(o,c)<=max(o,c)<=h<2 and 0<n<500000 and 0<=s<10000:
            rows.append((t,o,h,l,c,n,s,r))
    d=pd.DataFrame(rows,columns=['t','o','h','l','c','v','s','rv']).set_index('t').sort_index(kind='stable')
    d=d[~d.index.duplicated(keep='last')]
    delta=d.index.to_series().diff()
    d=d[(delta==60)|(delta.shift(-1)==60)].copy()
    return d,dict(ano=y,sha=hashlib.sha256(raw).hexdigest(),n=len(d))
def main():
    parts=[]
    sources=[]
    for y in range(2018,2022):
        frame,src=decode(y)
        sources.append(src)
        print(y,len(frame),flush=True)
        if y==2018:continue
        assert len(frame)>300000
        parts.append(frame)
        ix=pd.to_datetime(frame.index,unit='s')
        print(ix.min(),ix.max(),frame.s.quantile([0,.5,.9,1]).tolist(),frame.rv.abs().max(),flush=True)
        q=ix[ix.to_series().diff()>pd.Timedelta('40h')]
        print(q.strftime('%a %H:%M').value_counts().head(4),q[9:14],flush=True)
    allm=pd.concat(parts)
    assert allm.index.is_unique and allm.index.is_monotonic_increasing
    assert ((allm[['o','h','l','c']]*1e5).round().sub(allm[['o','h','l','c']]*1e5).abs().max()<1e-6).all()
    allm.to_pickle(OUT/'tick.pkl')
    pd.DataFrame(sources).to_csv(OUT/'tick_fontes.csv',index=False)
if __name__=='__main__':main()
