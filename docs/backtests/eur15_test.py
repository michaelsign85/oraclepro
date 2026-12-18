"""Deterministic isolated SELL fixtures. Prices in points around 1.10000."""
from eur15 import protect,Replay,np,pd
from eur11_data import utc
def replay(key,low=-65,opening=None,hour=10):
    t=utc(f'2025-03-04 {hour:02d}:00')
    price=np.full(740,-20)
    price[0]=low
    op=np.r_[0,price[:-1]]
    if opening is not None:op[1]=opening
    hi=np.maximum(op,price)
    hi[0]=hi[1]=10
    m=pd.DataFrame(dict(o=op,h=hi,l=np.minimum(op,price),c=price),index=t+np.arange(len(price))*60).add(110000)/100000
    m['s']=8
    market=Replay(m,False,{'swap_short':-2.64})
    return protect(market,(t,99,200),t+86400,key),t

def test():
    for rule,expect in [('C50',0),('E10',10),('E20',20)]:
        r,t=replay(rule)
        assert r[0]==t+120 and r[2]==expect and r[-1]==1
    assert replay('E10',opening=5)[0][2]==-15
    assert replay('D60')[0][5]=='prazo'
    assert replay('D30',low=-45)[0][5]=='BE'
    assert replay('D40',low=-45)[0][5]=='prazo'
    for key,h in [('A10',10),('B12',12),('C50',8)]:
        r,t=replay(key,low=-20)
        assert r[0]==t+h*3600
    r,t=replay('C',low=-20,hour=18)
    assert r[0]==utc('2025-03-04 21:50') and r[4]==0
    print('OK. Stops, gatilhos, salto, durações e corte antes da virada.')
if __name__=='__main__':test()
