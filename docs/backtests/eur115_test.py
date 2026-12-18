"""Check the 0.75R and 1R fixed stops with synthetic closed minutes."""
from eur114_test import main as prior,T
from eur115 import fixed,Replay,np,pd,BE
def trial(close,level,opening=None):
    if opening is None:opening=close
    m=pd.DataFrame([[100000,100160,99950,close],[opening,max(opening,100100),99900,99950]],
                   columns=['o','h','l','c'],index=[T,T+60])/1e5
    m['s']=8
    return fixed(Replay(m,False,{'swap_long':-11.44}),(T,100,165),T+120,level)
def main():
    prior()
    # Entry 100009, net at close is close - 100010. R = 101.
    assert trial(100085,BE['D'])[2]==-101
    assert trial(100086,BE['D'])[2]==0
    assert trial(100086,BE['E'])[5]=='SL'
    assert trial(100110,BE['E'])[2]==-101
    assert trial(100111,BE['E'])[2]==0
    assert trial(100140,BE['E'])[5]=='BE'
    assert trial(100140,BE['D'],99998)[2]==-12
    assert trial(100111,BE['D'],100180)[5]=='TP'
    print('8 verificações adicionais de proteção M1 OK')
if __name__=='__main__':main()
