"""Check Gen 5.6 entries, size and balances, independently mark all open tickets per bar."""
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

import gen5 as sim
from gen55 import load


def check(book, tape, plan, metrics, *, trace=None, budgets=None, buy_stops=False):
    equity = [sim.CAPITAL]
    realized = sim.CAPITAL
    active = []
    last = -1
    for t in book:
        assert last < t['at'] <= t['close_at'] < t['at'] + (24 if t['side']==1 else 12)*3600
        last = t['at']
        assert len(t['legs']) == 1
        assert t['side']==-1 or buy_stops or not t['updates']
        assert t['qty'] >= .01 and abs(t['qty']*100-round(t['qty']*100)) < 1e-8
    entries = {t['at']:t for t in book}
    previous = None
    for i in range(len(tape.times)):
        t = int(tape.times[i])
        if not active and t not in entries:
            continue
        bid, _, _, close, spread = tape.quotes[i]
        if not np.isfinite(bid):
            continue
        if active:
            for pos in active:
                trade = pos[0]
                rate = tape.spec['swap_long' if trade['side']==1 else 'swap_short']
                pos[1] += sim.rollover(previous[0],t,previous[1],trade['qty'],rate,tape.spec)
        previous = (t,close)
        if t in entries:
            tr = entries[t]
            risk,limit = plan['risk'],plan['limit']
            if budgets is not None:
                risk,limit = budgets[t]
                assert 0 < risk <= plan['risk'] and 0 < limit <= plan['limit']
            assert len(active)<plan['slots'] and abs(realized-tr['balance']) < 1e-6
            assert not plan['same_side'] or all(v['side']==tr['side'] for v,_ in active)
            assert bool(active)==tr['second']
            gross = sum((bid if p['side']==1 else bid+spread)*p['qty'] for p,_ in active)
            entry = bid + (spread if tr['side']==1 else 0.) + tr['side']*tape.slip
            assert abs(gross-tr['reserved'])<1e-6 and abs(tr['entry']-entry)<1e-6
            assert gross + entry*tr['qty'] <= realized*limit + 1e-6
            unit = abs(entry-tr['initial'])+tape.slip+tape.fee
            assert abs(unit*tr['qty']-tr['risk'])<1e-6 and tr['risk']<=realized*risk+1e-6
            assert min((realized*limit-gross)/entry, realized*risk/unit,
                       tape.spec['volume_max']) <= tr['qty']+.01000001
            active.append([tr,0.])

        def floating(price):
            return sum((a['side']*(price+(spread if a['side']==-1 else 0)-a['entry'])-tape.fee)
                       *a['qty']+swap for a,swap in active)

        equity.append(realized + floating(bid))
        for trade, swap in active.copy():
            if trade['close_at'] != t:
                continue
            leg = trade['legs'][0]
            assert abs(leg['swap']-swap)<1e-6 and leg['time']==t
            assert abs(leg['commission']-tape.fee*trade['qty'])<1e-6
            net = (trade['side']*(leg['price']-trade['entry'])-tape.fee)*trade['qty'] + swap
            assert abs(net-trade['net'])<1e-6
            if leg['reason'] in ('TIME','END'):
                continue
            realized += net
            active.remove([trade,swap])
        equity.append(realized + floating(close))
        for trade, swap in active.copy():
            if trade['close_at']==t:
                realized += trade['net']
                active.remove([trade,swap])
        equity.append(realized + floating(close))
        if trace is not None:
            # One observed open, then the close before and after timed exits.
            trace.append((t, *equity[-3:]))
    assert not active
    costs = sum(leg['commission']+leg['slippage']+leg['spread']-leg['swap']
                for tr in book for leg in tr['legs'])
    peak = np.maximum.accumulate(equity)
    dd = peak-np.asarray(equity)
    assert len(book)==metrics['n']
    assert abs(realized-sim.CAPITAL-metrics['net'])<.00501
    assert abs(costs-metrics['cost'])<.00501
    assert abs(max(dd)-metrics['dd'])<.00501
    assert abs(max(100*dd/peak)-metrics['dd_pct'])<.000501


def verify(root, archive, old):
    report = json.loads((root/'report.json').read_text())
    for file in (archive, old):
        assert sha256(file.read_bytes()).hexdigest()==report['inputs'][file.name]
    config = (root/'config.json').read_bytes()
    assert sha256(config).hexdigest()==report['config_sha']
    assert all(report[k]==v for k,v in json.loads(config).items())
    data = load(archive)
    total = count = 0
    for year, bars in [('2025',load(old)), ('2026',data['M15'])]:
        raw = (root/(year+'-trades.json')).read_bytes()
        assert sha256(raw).hexdigest()==report[year]['ledger_sha']
        ledgers = json.loads(raw)
        assert set(ledgers)=={name+'/'+cost for name in report['plans'] for cost in ('base','stress')}
        quotes = sim.read_frame(bars,900)
        for cost in ('base','stress'):
            tape = sim.Market.make(quotes,data['specs'],900,cost=='stress')
            for name,plan in report['plans'].items():
                key = name+'/'+cost
                check(ledgers[key],tape,plan,report[year]['metrics'][key])
                total += len(ledgers[key])
                count += 1
    print(count, 'simulations reconciled,',total,'positions including repeats')


if __name__=='__main__':
    verify(*(Path(p) for p in sys.argv[1:]))
