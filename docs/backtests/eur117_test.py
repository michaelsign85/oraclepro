"""Boundary cases for exits after a completed candle."""
from eur117 import early,np
from eur116_test import main as prior
from types import SimpleNamespace

def simulate(kind,closes,start=60,fill=10005,tt=None):
    times=start+60*np.arange(len(closes)+1) if tt is None else np.asarray(tt)
    market=SimpleNamespace(t=times,c=np.array(closes+[10000]),o=np.array([9991]+[10005]*(len(closes)-1)+[fill]),
                           sp=np.full(len(times),8),slip=1)
    path=np.array(closes)-10001
    base=(times[-1]+60,100,-100,10,0.,'SL',False,path,10000,99,165,0,0)
    return early(market,0,base,kind,10000,80,1.)
def main():
    prior()
    assert simulate(1,[9999],fill=9991)[2:4]==(-10,10)
    assert simulate(1,[10000,10003])[0]==120
    assert simulate(2,[9999,10001,10000,9999])[0]==300
    assert simulate(2,[9999,9999],tt=[60,180,240])[5]=='SL'
    assert simulate(3,[9999]*5)[0]==300
    assert simulate(3,[9999,9999,9999,10010])[5]=='SL'
    assert simulate(4,[9981,9980])[0]==180
    assert simulate(5,[10025]*15)[0]==960
    assert simulate(5,[10026]+[10000]*14)[5]=='SL'
    assert simulate(5,[10001]*14)[5]=='SL'
    assert simulate(1,[9999],fill=9890)[5]=='SL'
    assert simulate(0,[9999])[5]=='SL' and simulate(6,[9999])[5]=='SL'
    print('12 verificações de saídas 1.17 OK')
if __name__=='__main__':main()
