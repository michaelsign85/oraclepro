"""Test the incremental profit lock against a streaming M1 implementation."""
from types import SimpleNamespace
from eur123_test import main as prior
from eur124 import strong,fraction_stop,strength,pd,np

def serial(m,raw,fraction):
    end,risk,net,fee,swap,reason,tie,path,entry,sl,tp,reserved=raw
    be=entry+m.slip
    peak=0
    stop=None
    for j in range(len(path)):
        if stop is not None and m.l[j]<=stop:
            return m.t[j]+60,min(stop,m.o[j])-be
        peak=max(peak,m.c[j]-be)
        if peak>=risk/2 and m.c[j]>=be+22:
            stop=max(stop or be,min(m.c[j]-22,be+int(peak*fraction)))
    return end,net

def main():
    prior()
    assert strong('alta',25) and not strong('alta',24.999)
    assert not strong('baixa',70) and not strong('misto',40)
    n=30
    m=SimpleNamespace(t=np.arange(n)*60,o=np.full(n,10001),c=np.full(n,10010),
              sp=np.full(n,8.),h=np.full(n,10150),l=np.full(n,9995),slip=1)
    def raw():
        return (60*n,100,9.,10.,0.,'prazo',False,m.c-10001,10000,99,160,0.)
    m.c[0]=10051
    m.o[1]=10051
    assert fraction_stop(m,0,raw(),.25)[:3]==(120,100,12)
    assert fraction_stop(m,0,raw(),.40)[:3]==(120,100,20)
    m.o[1]=9997
    assert fraction_stop(m,0,raw(),.4)[2]==-4
    m.c[0]=10050
    assert fraction_stop(m,0,raw(),.4)[5]=='prazo'
    rng=np.random.default_rng(124)
    for _ in range(750):
        m.c[:]=10001+rng.integers(-25,130,n)
        m.o[1:]=m.c[:-1]+rng.integers(-14,15,n-1)
        m.l[:]=np.minimum(m.o,m.c)-rng.integers(0,40,n)
        for fraction in (.25,.40):
            r=fraction_stop(m,0,raw(),fraction)
            assert (r[0],r[2])==serial(m,raw(),fraction)
    # Perturbing data beyond an H4 close must not change any earlier ADX.
    idx=np.arange(14400*60,14400*130,60)
    close=1.1+np.cumsum(rng.normal(0,.00001,len(idx)))
    x=pd.DataFrame(dict(o=close,c=close,h=close+.0001,l=close-.0001),index=idx)
    k=14400*110
    before=strength(x).loc[:k]
    x.loc[k:,'h']+=.2
    assert pd.notna(before.iloc[-1])
    pd.testing.assert_series_equal(before,strength(x).loc[:k])
    print('Gen 1.24 ADX, execução e 1500 proteções percentuais OK')
if __name__=='__main__':main()
