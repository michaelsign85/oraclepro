"""Boundary conditions for isolated filters, NY sessions and timing."""
from types import SimpleNamespace
from eur119_test import main as prior
from eur120 import pd,np,daily,allowed,features,frame
def main():
    prior()
    v=dict(bear=False,expansion=1.25,body=.50,location=.75,hold=.001,er=.30)
    assert all(allowed(SimpleNamespace(**v),.001))
    for k,key,value in [(1,'bear',True),(2,'expansion',1.24),(3,'body',.49),
                        (3,'location',.749),(4,'hold',0),(5,'er',.299)]:
        flags=allowed(SimpleNamespace(**{**v,key:value}),.001)
        assert sum(flags)==6 and not flags[k]
    assert allowed(SimpleNamespace(**v),0)==(True,)*6+(False,)
    def epoch(ts):return int(pd.Timestamp(ts,tz='UTC').timestamp())
    for day,h in [('2025-01-10',22),('2025-06-10',21)]:
        t=epoch(day)+3600*h
        m=pd.DataFrame({'c':[1.,2.,3.,4.]},index=[t-86460,t-60,t,t+60])
        assert daily(m,[t-60,t]).close.tolist()==[1.,2.]
    a=epoch('2025-06-10 09:00')
    idx=np.arange(a-900*140,a+900,60)
    m=pd.DataFrame({'o':1.,'c':1.+np.arange(len(idx))*.00001,'h':1.02,'l':.999},index=idx)
    def f(m):
        return features(m,frame(m,900),pd.DataFrame({'top':1.,'atr':120},index=[a]))
    expected=f(m)
    m.loc[a+60:,'c']=.98
    pd.testing.assert_frame_equal(f(m),expected)
    m.loc[a,'c']=.98
    assert f(m).hold.iloc[0]<0<expected.hold.iloc[0]
    print('12 verificações adicionais 1.20 OK')
if __name__=='__main__':main()
