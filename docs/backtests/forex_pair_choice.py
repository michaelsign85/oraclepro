"""Freeze each pair's strategy using October only, then simulate the next two months."""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp

from forex_pairs import ARMS,PERIODS,ROOT,forecasts,proposals,setup,engine,fx,frame_for,TEST
from forex_router_results import month_path,measure


def choice(stats):
    # Do not chase a single exceptional day or a handful of lucky trades.
    eligible=[a for a in ARMS if stats[a]['trades']>=10 and stats[a]['without_best_day']>0]
    return max(eligible,key=lambda a:stats[a]['without_best_day'],default='skip')


def exploratory(stats):
    # A separate diagnostic: test the best positive single rule from October
    # even with too little evidence to pass the robustness check.
    from forex_router import SINGLE
    return max((a for a in SINGLE if stats[a]['net']>0),
               key=lambda a:stats[a]['net'],default='skip')


def freeze(selector=choice):
    data={pair:{} for pair in PERIODS}
    for arm in ARMS:
        path,rows=month_path('oct','full-pair-'+arm,'quotes')
        for pair in PERIODS:
            data[pair][arm]=measure([r for r in rows if r['pair']==pair],path[pair])
    return {pair:selector(stats) for pair,stats in data.items()}


def job(pair,arm,cost,channel):
    try:
        signals={}
        if arm!='skip':
            market=fx.inputs()[1][pair]
            scores=forecasts(pair,frame_for(market,pair),cost,market,validation=TEST,
                             output=ROOT/'nov-dec'/pair)
            signals=proposals(*scores,arm)
        return engine.simulate_path(pair,'combined',cost,channel,PERIODS[pair],
                                    proposals=signals,output_label='combined-full-pair-frozen')
    finally:
        if channel:
            channel.send(None)
            channel.close()


if __name__=='__main__':
    print('Robustness check',freeze(),flush=True)
    chosen=freeze(exploratory)
    print('October rule',chosen,flush=True)
    for month in TEST:
        with ProcessPoolExecutor(max_workers=3,initializer=setup,initargs=(month,)) as pool:
            for cost in ('quotes','stress'):
                channels={}
                jobs=[]
                for pair in PERIODS:
                    conn=None
                    if pair!='USDJPY':
                        channels[pair],conn=mp.Pipe()
                    jobs.append(pool.submit(job,pair,chosen[pair],cost,conn))
                engine.coordinate(channels)
                print(month,cost,[f.result() for f in jobs],flush=True)
                for channel in channels.values():
                    channel.close()
