"""Offline replay of Deriv Demo SELL 4820193981. Reads local MT5 tick export."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'deployed/pilot/engine'))
from modules.btc_demo import protective_stop

ZONE = timezone(timedelta(hours=-4))
INFO = NS(point=.001, trade_tick_size=.001, digits=3, trade_contract_size=1.,
          trade_stops_level=20000, trade_freeze_level=0)


def replay(ticks, phase_ms, interval_ms=10000, latency_ms=300, extra_slippage=0.):
    p = NS(price_open=42847.90, type=1, sl=43912.935, swap=0., volume=.10)
    due = ticks[0][0]+phase_ms
    pending = None
    moves = []
    for ms, bid, ask in ticks:
        # First quote crossing the active SL, including gaps. The new SL must
        # still be legal on arrival. No retroactive fills at the candle low.
        if ask >= p.sl:
            return ms, round((p.price_open-ask-extra_slippage)*p.volume, 2), moves
        if pending and ms >= pending[0]:
            _, reason, level = pending
            if level >= ask+INFO.trade_stops_level*INFO.point and level < p.sl:
                p.sl = level
                moves.append((ms, reason, level))
            pending = None
        if ms < due or pending:
            continue
        due += interval_ms
        proposed = protective_stop(p, 1065.035, NS(bid=bid, ask=ask), INFO)
        if proposed:
            pending = (ms+latency_ms, *proposed)
    raise ValueError('No exit before end of recording')


def clock(ms):
    return datetime.fromtimestamp(ms/1000,ZONE).strftime('%H:%M:%S')


if __name__ == '__main__':
    with open(sys.argv[1], encoding='ascii') as source:
        ticks = json.loads(next(line[5:] for line in source if line.startswith('BARS ')))
    assert len(ticks)==99663 and all(a[0]<=b[0] for a,b in zip(ticks,ticks[1:]))
    assert all(0<bid<ask for ms,bid,ask in ticks)
    for interval, lag, slip in ((10000,300,0.),(12000,1000,3.),(20000,1500,5.)):
        outcomes = [replay(ticks,offset,interval,lag,slip) for offset in range(0,interval,1000)]
        pnl = [net for _,net,_ in outcomes]
        print(interval,lag,slip,len(pnl),min(pnl),max(pnl),clock(outcomes[0][0]))
        print([(clock(ms),reason,sl) for ms,reason,sl in outcomes[0][2]])
