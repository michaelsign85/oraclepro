"""Offline checks on long fills. Hand-computed M1 replay with a fixed spread."""
from eur113 import Replay,protect,np,pd
T=int(pd.Timestamp('2024-06-18 10:00',tz='UTC').timestamp())
def trial(rows):
    df=pd.DataFrame(rows,columns=['o','h','l','c'],index=T+np.arange(len(rows))*60)/1e5
    df['s']=8
    market=Replay(df,False,{'swap_long':-11.44})
    return protect(market,(T,100,165),T+len(rows)*60)
def main():
    # Bid 100000, ask 100008, long fill 100009. Stop 99909, target 100174.
    r=trial([[100000,100175,99980,100100]])
    assert r[2:4]==(165,9) and r[5]=='TP'
    r=trial([[100000,100180,99880,100000]])
    assert r[2:4]==(-101,10) and r[5]=='SL' and r[6]
    # A bar with a low below the future stop must survive until the next bar.
    first=[100000,100100,99960,100070]
    r=trial([first,[100070,100100,99999,100020]])
    assert r[5]=='BE' and r[0]==T+120 and r[2]==0 and r[7][0]==60
    r=trial([first,[99999,100020,99990,100015]])
    assert r[5]=='BE' and r[2]==-11
    # Intraminute high alone does not activate the stop.
    r=trial([[100000,100100,99960,100040],[100040,100050,99908,99910]])
    assert r[5]=='SL' and r[2]==-101
    # A missing last M1 cannot use a fill from the next quarter.
    m=pd.DataFrame({'o':[100000,99950],'h':[100020,99980],'l':[99960,99800],
                    'c':[100015,99830]},index=[T,T+600])/1e5
    m['s']=8
    r=protect(Replay(m,False,{'swap_long':-11.44}),(T,100,165),T+300)
    assert r[0]==T+60 and r[2]==5 and r[5]=='corte'
    print('6 verificações BUY OK')
if __name__=='__main__':main()
