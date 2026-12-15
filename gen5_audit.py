"""Reconcile saved Gen 5 fills without trading dependencies."""
from pathlib import Path
from hashlib import sha256
import json
import math
import sys


def verify(folder):
    report = json.loads((folder/'report.json').read_text())
    gate = json.loads((folder/'gate.json').read_text())
    assert report['gate_sha'] == sha256((folder/'gate.json').read_bytes()).hexdigest()
    assert report['model'] == sha256((folder/'model.json').read_bytes()).hexdigest()
    assert all(report[k] == v for k,v in gate.items())
    n = 0
    for section, prefix in [('validation','validation'), ('test','test'), ('hourly','test-h1')]:
        data = json.loads((folder/(prefix+'-trades.json')).read_text())
        assert len(data)==36 and set(data)==set(report[section])
        for key,trades in data.items():
            s = report[section][key]
            family, side, arm, cost = key.split('/')
            assert len(trades)==s['n']
            assert sum(t['side']==1 for t in trades)==s['buy']
            assert sum(t['net']>0 for t in trades)==s['wins']
            balance = peak = 10000.
            dd = fees = last = 0.
            for t in trades:
                assert t['at']>last and t['at']<=t['close_at']<t['at']+48*3600
                last = t['close_at']
                assert 0 < t['risk'] <= balance*.003+1e-7
                assert t['qty']*t['entry']<=balance*.25+1e-7
                assert math.isclose(t['qty']*100,round(t['qty']*100))
                assert side == 'BOTH' or side == ('BUY' if t['side']==1 else 'SELL')
                assert arm=='CONTROL' or t['ev'] >= 1
                assert abs(t['commission']-t['qty']*(6 if cost=='stress' else 0))<1e-7
                fees += t['commission']+t['spread']+t['slippage']-t['swap']
                net = (t['exit']-t['entry'])*t['side']*t['qty']+t['swap']-t['commission']
                assert abs(t['net']-net)<1e-7
                balance += net
                peak = max(peak,balance)
                dd = max(dd,peak-balance)
            assert abs(balance-10000-s['net'])<.00501
            assert abs(fees-s['cost'])<.00501
            assert dd <= s['dd']+.00501
            n += len(trades)
    print('108 paths reconciled, fills including repeats:', n)
    return report


if __name__=='__main__':
    verify(Path(sys.argv[1]))
