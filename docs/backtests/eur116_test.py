"""Offline controls for closed minute activation, SL priority and the spread gate."""
from eur115_test import main as prior
from eur114_test import T
from eur116 import pd,np,trailing,spread_ok,BE,Replay
def trial(close,code,opening=None):
    rows=[[100000,100003,99997,100000]]*14
    if opening is None:opening=close
    rows.extend([[100000,100160,99980,close],[opening,max(opening,100160),99900,99950]])
    m=pd.DataFrame(rows,columns=['o','h','l','c'],index=T+(np.arange(16)-14)*60)/1e5
    m['s']=8
    return trailing(Replay(m,False,{'swap_long':-11.44}),(T,100,165),T+120,BE[code],code=='E')
def main():
    prior()
    # R = 101. Net liquidation price change = close - 100010.
    for code,threshold in [('A',101),('C',76),('D',127),('E',101)]:
        assert trial(100010+threshold-1,code)[5]=='SL'
        assert trial(100010+threshold,code)[5]=='TRAIL'
    assert 0<trial(100140,'E')[2]<trial(100140,'A')[2]
    assert trial(100140,'E',99998)[2]==-12
    assert trial(100140,'C',100180)[5]=='TP'
    assert spread_ok(10) and not spread_ok(11)
    print('12 verificações 1.16 OK')
if __name__=='__main__':main()
