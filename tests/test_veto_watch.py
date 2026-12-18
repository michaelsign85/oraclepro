from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'docs/backtests'))
from shadow.veto_watch import proposals,calculate


def test_published_rejection_and_approved_are_distinct():
    event=dict(at=100,symbol='EURUSD',proposed='SELL',sl=1.01,tp=.99,lot=.1,
               reason='Veto Bull vs Bear',allowed=False)
    check=dict(event,reason='Spread elevado')
    rows=list(proposals([event,dict(event,allowed=True),dict(event,allowed=True,outcome='Sem confirmação'),
                         dict(event,allowed=True,outcome='Recusada · Risk Wall | teto')],[check],{}))
    assert len(rows)==2 and rows[0]['reason']=='Spread elevado'
    assert rows[1]['reason'].startswith('Recusada')
    assert rows[0]['lot']==.1


def test_maturity_and_missing_are_not_gains():
    row=dict(symbol='EURUSD',side='BUY',at=1,lot=.1,sl=.99,tp=1.01,values={})
    bars={t:[1,1,1,1,10] for t in range(0,3780,60)}
    calculate(row,bars,1000)
    assert row['values']=={}
    calculate(row,bars,1020)
    assert row['values']=={'15':-1.2}
    del bars[600]
    calculate(row,bars,4000)
    assert row['values']=={'15':-1.2,'30':None,'60':None}


def test_currency_units():
    bars={t:[45000,45000,45000,45000,15000] for t in range(0,3780,60)}
    row=dict(symbol='BTCUSD',side='SELL',at=1,lot=.1,sl=47000,tp=42000,values={})
    calculate(row,bars,4000)
    assert row['values']['30']==-1.5
