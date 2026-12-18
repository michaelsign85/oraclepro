"""Unit checks and a sequential reference for the additional BE stop."""
from types import SimpleNamespace
from eur122_test import main as prior
from eur123 import earlier,risk_pct,np,BE

def main():
    prior()
    for r in ('alta','baixa','misto'):
        assert risk_pct('E',r)==(.5 if r=='alta' else 0.)
        assert risk_pct('F',r)==(.25 if r=='baixa' else .5)
        for k in '0ABCD':assert risk_pct(k,r)==.5
    m=SimpleNamespace(t=np.arange(10)*60,sp=np.full(10,8),slip=1,c=np.full(10,10000),
        o=np.full(10,10000),l=np.full(10,9990),h=np.full(10,10120))
    def raw(why='SL',risk=100):
        return (540,risk,-risk,10.,0.,why,False,m.c[:8]-10001,10000,99,160,0.,0)
    m.c[1]=10036
    m.o[2]=10030
    assert earlier(m,0,raw(),.35)[:6]==(180,100,0,10.,0.,'BE')
    assert earlier(m,0,raw(),.50)[5]=='SL'
    m.o[2]=9995
    assert earlier(m,0,raw(),.35)[2]==-6
    m.c[1]=10021
    assert earlier(m,0,raw(risk=40),.35)[5]=='SL'
    m.c[:]=10000
    m.c[7]=10101
    assert earlier(m,0,raw('TRAIL'),.50)[5]=='TRAIL'
    rng=np.random.default_rng(123)
    for _ in range(500):
        m.c[:]=10001+rng.integers(-30,90,10)
        m.o[1:]=m.c[:-1]
        m.l[:]=np.minimum(m.o,m.c)-rng.integers(0,20,10)
        for threshold in [.35,.5,.75]:
            armed=False
            expected=None
            for j in range(9):
                if armed and m.l[j]<=10001:
                    expected=(j+1)*60,min(m.o[j]-10001,0)
                    break
                if m.c[j]-10001>=threshold*100:armed=True
            result=earlier(m,0,raw(),threshold)
            if expected is not None:assert (result[0],result[2])==expected and result[5]=='BE'
            else:assert result[5]=='SL'
    print('Gen 1.23 H4, execução, gaps e 1500 comparações sequenciais OK')
if __name__=='__main__':main()
