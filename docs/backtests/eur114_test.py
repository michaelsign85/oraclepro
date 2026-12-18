"""Tests for the London BUY variants, including closed-bar and gap handling."""
from eur114 import pd,np,entries,structural,trailing,Replay
from eur113_test import main as original,T

def simulate(rows):
    # ATR has 14 prior bars of small ranges in points.
    prices=[[100000,100003,99997,100000]]*14+rows
    m=pd.DataFrame(prices,columns=['o','h','l','c'],index=T+(np.arange(len(prices))-14)*60)/1e5
    m['s']=8
    return trailing(Replay(m,False,{'swap_long':-11.44}),(T,100,165),T+60*len(rows))
def main():
    original()
    m=pd.DataFrame([[12,11,13],[13,9,11],[11,10,12]],columns=['o','l','c'])
    assert entries(m,10)==(1,3)
    assert entries(m.iloc[1:],10)==(None,2)
    assert entries(m.iloc[:0],10)==(None,None)
    assert structural(T,100000,8,1,.999,100)==(T,119,238)
    assert structural(T,99890,8,1,.999,100) is None
    # Open at 100009, risk 101. M1 high alone cannot arm the stop.
    r=simulate([[100000,100155,99995,100108],[100108,100120,99900,99904]])
    assert r[5]=='SL' and r[2]==-101
    first=[100000,100130,99999,100120]
    r=simulate([first,[100120,100140,100020,100101]])
    assert r[5]=='TRAIL' and r[0]==T+120 and 0<r[2]<110
    r=simulate([first,[99990,100000,99905,99990]])
    assert r[5]=='TRAIL' and r[2]==-20
    r=simulate([first,[100180,100200,100000,100101]])
    assert r[5]=='TP' and r[2]==165
    print('9 verificações Londres OK')
if __name__=='__main__':main()
