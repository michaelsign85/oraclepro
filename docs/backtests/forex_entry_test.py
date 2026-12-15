"""Offline comparison of frozen per-pair forecasts with coordinated execution."""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import sys

from forex_timeframes import MONTHS, configure, engine, fx

OUT=MONTHS['oct'][0]
PERIODS={'EURUSD':15,'GBPUSD':15,'USDJPY':5}
ARMS=('m5','mixed','hours','model','both')


def job(pair,arm,cost,channel,month='oct'):
    try:
        minutes=5 if arm=='m5' else PERIODS[pair]
        gate=None
        if arm in ('hours','model','both'):
            from forex_entry_fit import build_gate
            gate=build_gate(pair,arm,cost,month)
        if arm in ('net','prob'):
            from forex_net import build_net_gate
            gate=build_net_gate(pair,arm,cost)
        return engine.simulate_path(pair,'combined',cost,channel,minutes,gate=gate,
                                    output_label='combined-'+arm)
    finally:
        if channel:
            channel.send(None)
            channel.close()


def run(arms,month='oct'):
    valid={'mixed','model','net','prob'} if month=='nov' else set(ARMS)
    if month not in ('oct','nov') or not arms or not set(arms)<=valid:
        raise ValueError('Specify test arms')
    with ProcessPoolExecutor(max_workers=3,initializer=configure,initargs=(month,)) as pool:
        for cost in ('quotes','stress'):
            for arm in arms:
                channels={}
                futures=[]
                for pair in PERIODS:
                    worker=None
                    if pair!='USDJPY':
                        channels[pair],worker=mp.Pipe()
                    futures.append(pool.submit(job,pair,arm,cost,worker,month))
                engine.coordinate(channels)
                for f in futures:
                    print(f.result(),flush=True)
                for channel in channels.values():
                    channel.close()


if __name__=='__main__':
    run(sys.argv[1:])
