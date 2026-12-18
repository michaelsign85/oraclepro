"""Closed bar timing, exact thresholds and prefix-invariance checks."""
from types import SimpleNamespace
from eur117_test import main as prior
from eur118 import pd,np,condition,inspect_trade,early
def case(kind,**override):
    z=dict(inside=np.array([True,True,False,True]),prices=np.array([1,2,3,1]),
           path=np.array([-20,-50,-55,-60]),risk=100,macd=np.array([1,-1,-1,-1]),
           slope=np.array([-1,1,-1,-1]),rsi=np.array([45,44,44,46]),low=np.array([1,3,5,0]),
           down=np.array([False,True,True,True]),times=np.arange(4)*60)
    z.update(override)
    return condition(kind,**z).astype(int).tolist()
def main():
    prior()
    assert case(1)==[0,1,0,0]
    assert case(2)==[0,0,0,1]
    assert case(3)==[0,1,0,0]
    assert case(4)==[0,1,0,1]
    assert case(5)==[0,0,0,1]
    assert not any(case(5,path=np.array([-20,-50,-49,-60])))
    assert not any(case(5,times=np.array([0,60,120,240])))
    x=np.arange(0,3600,300)
    y=np.arange(0,3600,900)
    ind=(x,y,x+40,x,-x,x,y,y<0)
    v=SimpleNamespace(top=1.,atr=100,ratio=2,vol_rel=1.)
    t=np.arange(0,1800,60)
    m=SimpleNamespace(t=t,c=np.repeat(99999,len(t)),o=np.repeat(100000,len(t)),slip=1,sp=np.repeat(8,len(t)))
    path=np.arange(16)-20
    base=(1020,100,-100,10,0.,'SL',False,path,100009,99,165,0.,0)
    n,f=inspect_trade(m,0,base,v,ind,6)
    assert n==5 and f[6]==340
    path[5:]=90
    m.c[5:]=101000
    assert inspect_trade(m,0,base,v,ind,6)==(n,f)
    assert early(m,0,base,6,v,ind,{},1)==base
    assert early(m,0,base,6,v,ind,{0:5},1)[0:4]==(300,100,-10,10)
    path[:5]=10
    assert inspect_trade(m,0,base,v,ind,6)==(0,None)
    print('12 verificações adicionais 1.18 OK')
if __name__=='__main__':main()
