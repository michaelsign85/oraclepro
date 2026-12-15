"""Verify internally consistent FX paths and export aggregate results only."""
from datetime import datetime, timezone
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[3]/'oracle-backtest-data'/'forex-20261215'
PAIRS = ('EURUSD','GBPUSD','USDJPY')
ARMS = ('original','neutral','spread','entry','exit','both')


def summary(doc):
    rows = doc['rows']
    stats = doc['stats']
    assert stats['trades']==len(rows)
    assert round(sum(p['net'] for p in rows),2)==stats['net']
    assert all(p['entry_at'] <= p['exit_at'] and p['entry_at']%300==0
               and p['risk_usd']>0 and 0<p['volume']<=.1 for p in rows)
    assert all(180 <= p['shadow']['at']-p['entry_at'] < 600 and p['shadow']['net']<0
               for p in rows if 'shadow' in p)
    assert all('shadow' in p and p['exit_at']==p['shadow']['at']
               for p in rows if p['reason']=='FX_MODEL_EXIT')
    groups = {}
    for name,select in [
        ('buy',lambda p:p['direction']=='BUY'),
        ('sell',lambda p:p['direction']=='SELL'),
        ('opposed',lambda p:p['vote'] not in ('NEUTRAL',p['direction'])),
        ('nov',lambda p:datetime.fromtimestamp(p['entry_at'],timezone.utc).month==11),
        ('dec',lambda p:datetime.fromtimestamp(p['entry_at'],timezone.utc).month==12)]:
        subset = [p for p in rows if select(p)]
        groups[name] = [len(subset),round(sum(p['net'] for p in subset),2)]
    return dict(stats,groups=groups)


def collect(root=ROOT,arms=ARMS):
    result={}
    for cost in ('base','stress','measured'):
        for rule in (('original','exit','veto') if cost=='measured' else arms):
            block={}
            for pair in PAIRS:
                doc=json.loads((root/f'test-{pair}-{rule}-{cost}.json').read_text())
                for row in doc['rows']:
                    # Independently reconcile quote-currency P&L against the USD ledger.
                    conversion = row['exit'] if pair=='USDJPY' else 1.
                    gross = row['sign']*(row['exit']-row['entry'])*row['volume']*100000/conversion
                    assert abs(gross+row['swap']-row['commission']-row['net'])<1e-6
                if rule in ('original','neutral','spread','entry','veto'):
                    assert not doc['stats']['exit_reasons'].get('FX_MODEL_EXIT')
                block[pair]=summary(doc)
            result[f'{rule}-{cost}']=block
            print(rule,cost, sum(x['trades'] for x in block.values()),
                  round(sum(x['net'] for x in block.values()),2),
                  [(x['trades'],x['net'],x['max_drawdown']) for x in block.values()])
    return result


if __name__=='__main__':
    result=collect()
    (ROOT/'summary.json').write_text(json.dumps(result,indent=2))
