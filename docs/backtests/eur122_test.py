"""Time boundary, entry combinations and regression tests."""
from types import SimpleNamespace
from itertools import product
from eur121_test import main as previous
from eur122 import pd,gates,past

def main():
    previous()
    n=0
    for bear,distance,h4,ev,ev12,ev24 in product([True,False],[-.0025,-.0024],
           ['alta','misto','baixa'],[-.02,0,.001,.05,.10],[-.1,.2],[0,.2]):
        v=SimpleNamespace(bear=bear,dtrend=distance,regime=h4)
        base,a,b,c,d,e,f=gates(v,ev,ev12,ev24)
        assert base==((not bear) and ev>0)
        assert (a,b)==((not bear) and ev>=.05,(not bear) and ev>=.10)
        assert c==(ev>0 and not (bear and distance<=-.0025))
        assert d==(base and h4=='alta')
        assert (e,f)==(ev12>0 and not bear,ev24>0 and not bear)
        n+=1
    a=int(pd.Timestamp('2024-04-01',tz='UTC').timestamp())
    for months in [12,24]:
        first=int(pd.Timestamp(str(2024-months//12)+'-04-01',tz='UTC').timestamp())
        df=pd.DataFrame({'start':[first-1,first,a-28801,a-28800,first+1],
                         'end':[first,first+60,a-1,a-1,a]})
        assert past(df,a,months).index.tolist()==[1,2]
    print('Gen 1.22',n,'combinações e 2 janelas OK')
if __name__=='__main__': main()
