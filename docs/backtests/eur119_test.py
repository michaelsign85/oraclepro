"""Tests for management variants and closed-bar timing."""
from types import SimpleNamespace
from eur118_test import main as prior
from eur119 import baseline,events,partial,fill,np
def main():
    prior()
    m=SimpleNamespace(t=np.arange(20)*60,o=np.full(20,100000),c=np.full(20,99999),
                      slip=1,sp=np.full(20,8))
    f=np.arange(0,1500,300)
    q=np.arange(0,2700,900)
    ind=(f,q,f+40,f,-f,f,q,np.array([True,True,True]),np.array([False,True,True]),
         np.array([99995,99999,100001]))
    v=SimpleNamespace(top=1.,atr=80,ratio=2,vol_rel=1.)
    path=np.full(17,-11.)
    raw=(1080,100,-100,10.,0.,'SL',False,path,100009,99,165,0.,0)
    assert baseline(m,0,raw,v,ind,1.)[0]==60
    assert baseline(m,0,raw,v,ind,1.,4)[0]==900
    assert baseline(m,0,raw,v,ind,1.,5) is raw
    m.c[14]=99994
    assert baseline(m,0,raw,v,ind,1.,5)[0]==900
    assert [j for j,_,_ in events(m,0,raw,v,ind)]==[5,10,15]
    first=list(events(m,0,raw,v,ind,True))
    assert len(first)==1 and first[0][0]==5
    m.c[5:]=100035
    path[5:]=35
    assert list(events(m,0,raw,v,ind,True))==first
    p=fill(m,0,raw,5,1.,'IA_6')
    assert p[2]==-10 and p[3]==10
    assert partial(raw,p,.01)[1]==0
    r,l=partial(raw,p,.05)
    assert l==.02 and r[2]==-64 and r[3]==10
    assert (r[7][:5]==path[:5]).all() and (r[7][5:]==17).all()
    assert partial(raw,p,.06)[0][2]==-55
    assert partial(raw,raw,.04)[1]==0
    print('13 verificações adicionais 1.19 OK')
if __name__=='__main__': main()
