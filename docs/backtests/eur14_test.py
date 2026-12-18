"""Small deterministic checks of short stop activation, gaps, and time cutoffs."""
from eur14 import protect, Replay, np,pd
from eur11_data import utc
def replay(close,high,rule,opens=None):
    t=utc('2025-03-04 10:00')
    # Bid in points relative to 1.10000. Entry 109999, ask = bid + 8.
    ts=t+np.arange(480)*60
    price=np.full(len(ts),-20)
    price[:len(close)]=close
    first=np.r_[0,price[:-1]]
    if opens is not None:first[:len(opens)]=opens
    top=np.maximum(first,price)
    top[:len(high)]=np.maximum(top[:len(high)],high)
    low=np.minimum(first,price)
    m=pd.DataFrame(dict(o=first,h=top,l=low,c=price),index=ts).add(110000)/100000
    m['s']=8
    market=Replay(m,False,{'swap_short':-2.64})
    atr=np.full(len(ts),30.)
    return protect(market,(t,99,200),t+86400,rule,(ts,atr)),t

def main():
    # First bar reaches trigger at close, but its earlier high cannot hit a new SL.
    r,t=replay([-65,-15],[10,5],'C50')
    assert r[0]==t+120 and r[2]==0 and r[5]=='BE'
    r,t=replay([-65,-15],[10,5],'C75')
    assert r[5]=='prazo' and r[-1]==0
    r,t=replay([-65,5],[10,10],'C50',[0,5])
    assert r[2]==-15 and r[5]=='BE'
    r,t=replay([-90,-80,-45],[0,-70,-40],'D15')
    assert r[5]=='TRAIL' and r[0]==t+180 and r[2]==35
    r,t=replay([-90,-80,-45],[0,-70,-40],'A8')
    assert r[5]=='prazo'
    print('OK. Proteção no minuto seguinte, limiar, gap, trailing e referência.')
if __name__=='__main__':main()
