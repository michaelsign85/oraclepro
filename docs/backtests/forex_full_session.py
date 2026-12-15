"""Offline replay with the new 24-hour session on the same two historical windows."""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import sys
from forex_router import TEST,PERIODS,engine,configure,frame_for,fx
from forex_router_fit import OUT,route,train

OCT=OUT.parent/'forex-router-aug-sep'


def setup(month):
    configure(month)
    cfg,_=fx.inputs()
    cfg.trading.allowed_hours.update(start='00:00',end='23:59')


def job(pair,arm,cost,channel,october):
    try:
        if arm=='current':
            return engine.simulate_path(pair,'current',cost,None,output_label='current-full')
        market=fx.inputs()[1][pair]
        signals=route(pair,frame_for(market,pair),cost,market,reserve=arm=='reserve',
                      validation=('oct',) if october else TEST,output=OCT if october else OUT)
        return engine.simulate_path(pair,'combined',cost,channel,PERIODS[pair],
                                    proposals=signals,output_label='combined-full-'+arm)
    finally:
        if channel:
            channel.send(None)
            channel.close()


def run(arm,october=False):
    assert arm in ('router','current','reserve')
    for month in (('oct',) if october else TEST):
        with ProcessPoolExecutor(max_workers=3,initializer=setup,initargs=(month,)) as pool:
            for cost in ('quotes','stress'):
                channels={}
                futures=[]
                for pair in PERIODS:
                    worker=None
                    if pair!='USDJPY' and arm!='current':
                        channels[pair],worker=mp.Pipe()
                    futures.append(pool.submit(job,pair,arm,cost,worker,october))
                if channels:
                    engine.coordinate(channels)
                print(month,cost,[f.result() for f in futures],flush=True)
                for channel in channels.values():
                    channel.close()


if __name__=='__main__':
    if sys.argv[1]=='oct':
        train(months=('aug','sep'),validation=('oct',),output=OCT)
        for arm in ('router','reserve'):
            run(arm,october=True)
    else:
        run(sys.argv[1])
