"""Reconcile QuantLab ledgers and calendar-day realized P&L."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys


def verify(path):
    d = json.loads((path/'report.json').read_text())
    gate = (path/'gate.json').read_bytes()
    assert sha256(gate).hexdigest()==d['gate_sha']
    assert all(d[k]==v for k,v in json.loads(gate).items())
    count = 0
    scenarios = 0
    curves = {}
    periods = ['validation','test','hourly'] + (['extra'] if 'extra' in d else [])
    for period in periods:
        book = json.loads((path/(period+'-trades.json')).read_text())
        names = d.get('exits', ('ORIGINAL','BE','TRAIL','PARTIAL'))
        assert set(book)=={name+'/'+cost for name in names for cost in ('base','stress')}
        assert book.keys()==d[period].keys()
        scenarios += len(book)
        start = datetime(2025 if period in ('validation','extra') else 2026,1,1,tzinfo=timezone.utc).timestamp()
        curves[period] = {}
        for key,trades in book.items():
            name,cost = key.split('/')
            buy_exit, sell_exit = d.get('exits', {}).get(name, (name, name))
            step = 900 if period in ('test','extra') else 3600
            fee = 6 if cost=='stress' else 0
            slip = 2 if cost=='stress' else .002
            daily = [0.]*(366 if period in ('validation','extra') else 349)
            summary = d[period][key]
            assert len(trades)==summary['n']
            assert sum(t['side']==1 for t in trades)==summary['buy']
            assert sum(t['net']>1e-7 for t in trades)==summary['wins']
            assert sum(t['gap'] for t in trades)==summary['gaps']
            if 'exits' in d:
                for side, field in ((1,'buy_adjusted'),(-1,'sell_adjusted')):
                    assert sum(t['side']==side and bool(t['updates']) for t in trades)==summary[field]
                if 'filters' in d:
                    assert summary['buy_adjusted']==0
            gross_costs = 0.
            last = start-step
            peak = balance = 10000.
            drawdown = 0.
            for t in trades:
                direction = t['side']
                arm = buy_exit if direction == 1 else sell_exit
                assert direction in (1,-1) and t['at']>=last+step
                last = t['close_at']
                assert t['at']<=last<t['at']+(24 if direction==1 else 12)*3600
                assert t['entry']*t['qty']<=.25*balance+1e-7
                assert 0<t['risk']<=.003*balance+1e-7
                stop = t['initial']
                for at,new in t['updates']:
                    assert t['at']<=at<last and (new-stop)*direction>0
                    assert arm in ('BE','TRAIL')
                    stop = new
                assert t['stop']==stop
                legs = t['legs']
                if legs[-1]['reason'] in ('TRAIL', 'BE'):
                    assert t['updates'] and legs[-1]['reason'] == arm
                assert 1<=len(legs)<=2 and legs[-1]['time']==last
                if len(legs)==2:
                    assert arm=='PARTIAL' and legs[0]['reason']=='1R'
                    assert legs[0]['price']==t['trigger'] and legs[0]['volume']<=legs[1]['volume']
                assert abs(sum(l['volume'] for l in legs)-t['qty'])<1e-8
                subtotal = 0.
                for leg in legs:
                    assert t['at']<=leg['time']<=last
                    qty = leg['volume']
                    assert qty>=.01 and abs(qty*100-round(qty*100))<1e-7
                    assert abs(leg['commission']-qty*fee)<1e-7
                    assert abs(leg['slippage']-qty*slip*(1 if leg['reason'] in ('TP','1R') else 2))<1e-7
                    net = direction*(leg['price']-t['entry'])*qty-qty*fee+leg['swap']
                    assert abs(net-leg['net'])<1e-7
                    subtotal += net
                    daily[1+int((leg['time']-start)//86400)] += net
                    gross_costs += leg['spread']+leg['commission']+leg['slippage']-leg['swap']
                assert abs(subtotal-t['net'])<1e-7
                balance += subtotal
                peak = max(peak,balance)
                drawdown = max(drawdown,peak-balance)
            assert abs(balance-10000-summary['net'])<.00501
            assert abs(gross_costs-summary['cost'])<.00501
            assert drawdown<=summary['dd']+.00501
            for i in range(1,len(daily)):
                daily[i] += daily[i-1]
            assert abs(daily[-1]-summary['net'])<.00501
            curves[period][key] = [round(v,2) for v in daily]
            count += len(trades)
    print(scenarios,'simulations checked. Positions across scenarios:', count)
    return d,curves


if __name__=='__main__':
    verify(Path(sys.argv[1]))
