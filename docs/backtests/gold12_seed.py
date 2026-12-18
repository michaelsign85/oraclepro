from gold11 import OUT as prior,df,signals,prepare
from pathlib import Path
OUT=prior.parent/'gold-12'
OUT.mkdir(exist_ok=True)
import pandas as pd,numpy as np
import struct,re,datetime,base64,gzip
from pathlib import Path
year=2024
import os
data=Path(os.environ['DERIV_XAU_HCC_2024']).read_bytes()
rows=[]
fmt=struct.Struct('<qddddqiq')
for m in re.finditer(rb'[\x65-\x67]\x00\x00\x00\x00',data):
 i=m.start()-3
 if i<0 or i+60>len(data):continue
 t,o,h,l,c,v,s,a=fmt.unpack_from(data,i)
 if t%60 or not 1704067200<=t<1735689600 or not 1000<l<=min(o,c)<=max(o,c)<=h<15000 or not 0<v<500000 or not 0<=s<10000:continue
 row=[t,*[round(x*100) for x in (o,h,l,c)],v,s]
 rows.append(row)
assert len(rows)>30000,len(rows)
(OUT/'m1-2024.gz').write_bytes(gzip.compress(b''.join(struct.pack('<7i',*r) for r in rows),3))
print(len(rows),min(rows),max(rows))

x=df(np.asarray(rows,dtype='int64'))
m=x[~x.index.duplicated(keep='last')].copy()
m=m[(m.index.to_series().diff()==60)|(m.index.to_series().diff(-1)==-60)].copy()
m=m.astype({'o':float,'h':float,'l':float,'c':float})
m[['o','h','l','c']]/=100
print(len(m),pd.to_datetime(m.index[[0,-1]],unit='s'),m.groupby(m.index//86400).size().describe(),m.s.median(),flush=True)
f,ss=signals(m)
ps=prepare(m,f,ss,True)
print(len(ps),flush=True)
pd.to_pickle((m,f,ps),OUT/'warmup.pkl')
