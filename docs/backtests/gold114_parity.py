"""Offline parity and safety tests, no broker calls."""
from gold11 import P,select,res,vec
from gold114 import OUT,utc,pd,np
from modules.gold114_demo import Gold114,signal,VERSION
from types import SimpleNamespace as NS
from unittest.mock import Mock
from tempfile import TemporaryDirectory
from pathlib import Path
import time
def test():
    fake=Mock()
    acct=NS(server='Deriv-Demo',login=41356269,currency='USD',trade_mode=0,balance=10000,equity=10000)
    fake.account_info.return_value=acct
    with TemporaryDirectory() as td:
        policy=Gold114(OUT/'frozen',Path(td),fake,202603)
        acct.trade_mode=2
        try:policy.demo()
        except RuntimeError:pass
        else:raise AssertionError('real account')
        acct.trade_mode=0
        policy.risk_pct=.5
        assert policy.lots(5,1)==.09
        now=int(time.time())//60*60
        p=NS(symbol='XAUUSD',type=1,ticket=567,volume=.01,magic=202603,price_open=3000.,tp=2970.,sl=3010.,profit=8,swap=0,time=now-130)
        fake.positions_get.return_value=[p]
        fake.symbol_info_tick.return_value=NS(ask=2992.,time=time.time())
        executor=Mock()
        executor.modify_position.return_value=True
        assert not policy.managed(p)
        policy.filled(NS(ticket=567,price=3000.,sl=3010.,tp=2970.,volume=.01),(-1,.12,now-120))
        assert policy.managed(p)
        policy.monitor(None,executor)
        executor.modify_position.assert_called_once_with(567,2999.98,2970.)
        policy.db.execute('UPDATE fills SET start=?',(now-3600,))
        policy.last_minute=0
        executor.close_position.return_value=NS(success=True,retcode=10009)
        policy.monitor(None,executor)
        executor.close_position.assert_called_once_with(567,'XAUUSD')
        m,f,_=pd.read_pickle(P/'local_cache.pkl')
        q,h=res(m,900),res(m,3600)
        def window(b,step,t):
            i=b.index.searchsorted(t//step*step)
            return b.iloc[i-500:i]
        d=pd.read_csv(OUT/'operacoes.csv').query("scenario=='Base' and period=='2025-2026' and model=='1.5 F' and rule=='M30_75' and entry>='2026-10-01'")
        pool=pd.read_pickle(OUT.parent/'gold-18'/'candidatos.pkl')['Base']
        cache={r['t']:r for r in pool}
        prices=f[['o','h','l','c']].to_numpy()
        for row in d.itertuples():
            t=utc(row.entry)
            plan,why=signal(window(f,300,t),window(q,900,t),window(h,3600,t),lambda *args:select(None,*args))
            r=cache[t]
            assert plan and plan[0]==row.side and abs(plan[2]+.02-r['dist'])<1e-6,(row.entry,plan,why,r['setup'])
            x=vec(prices,f.index.get_loc(t-300),t,r['sg'],r['dist'],r['sp'])
            family='breakout' if r['sg']>0 else 'original'
            assert abs(policy.weights[family+'-entry'].score(x)-row.ev)<1e-5
        print('Match',len(d),d.side.value_counts().to_dict(),flush=True)
        assert d.side.nunique()==2 and len(d)>30
        policy.db.close()
if __name__=='__main__':test()
