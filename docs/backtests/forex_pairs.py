"""Offline per-pair versus pooled XGBoost, with identical risk and execution."""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import sys

import numpy as np

from forex_full_session import setup
from forex_router import TRAIN,TEST,SINGLE,PERIODS,fx,frame_for,engine
from forex_router_fit import training_rows,fit_router,forecasts,select

ROOT=fx.DATA/'forex-individual-20261215'
FOLDS={'oct':(TRAIN[:2],('oct',)), 'nov-dec':(TRAIN,TEST)}
ARMS=('all','reserve',*SINGLE)


def train_pairs(fold):
    rows=training_rows(*FOLDS[fold])
    for pair in PERIODS:
        subset=[r for r in rows if r[3]==pair]
        fit_router(subset,ROOT/fold/pair,pair=pair)


def proposals(candidates,scores,fees,arm):
    if arm not in ARMS or not len(candidates)==len(scores)==len(fees):
        raise ValueError('Unknown strategy or inconsistent predictions')
    if not np.isfinite(fees).all() or np.any(fees<0) or not np.isfinite(scores).all():
        raise ValueError('Invalid costs or predictions')
    if arm in SINGLE:
        # Restrict the selection before ranking. A competing signal may have won.
        eligible=[i for i,c in enumerate(candidates) if c[1]==arm]
        return select([candidates[i] for i in eligible],scores[eligible])
    return select(candidates,scores-fees if arm=='reserve' else scores)


def worker(fold,pair,cost,arms,channel):
    try:
        market=fx.inputs()[1][pair]
        frame=frame_for(market,pair)
        candidates,scores,fees=forecasts(pair,frame,cost,market,
                       validation=FOLDS[fold][1],output=ROOT/fold/pair)
        results={}
        for arm in arms:
            signals=proposals(candidates,scores,fees,arm)
            label='combined-full-pair-'+arm
            result=engine.simulate_path(pair,'combined',cost,channel,PERIODS[pair],
                                        proposals=signals,output_label=label)
            results[arm]=[int(result[1]),float(result[2]),float(result[3])]
            if channel:
                channel.send(None)
        return results
    except BaseException:
        if channel:
            channel.send(None)
        raise
    finally:
        if channel:
            channel.close()


def replay(fold,arms):
    if not arms or not set(arms)<=set(ARMS):
        raise ValueError('No valid variant')
    for month in FOLDS[fold][1]:
        with ProcessPoolExecutor(max_workers=3,initializer=setup,initargs=(month,)) as pool:
            for cost in ('quotes','stress'):
                # Separate coordination per simulation. Keep the same market tape
                # and forecasts in memory across arms, never the open positions.
                channels={}
                jobs={}
                for pair in PERIODS:
                    conn=None
                    if pair!='USDJPY':
                        channels[pair],conn=mp.Pipe()
                    jobs[pair]=pool.submit(worker,fold,pair,cost,arms,conn)
                try:
                    for _ in arms:
                        engine.coordinate(channels)
                        for future in jobs.values():
                            if future.done():
                                future.result()
                    print(month,cost,{p:f.result() for p,f in jobs.items()},flush=True)
                finally:
                    for channel in channels.values():
                        channel.close()


if __name__=='__main__':
    for fold in FOLDS:
        if sys.argv[1]=='train':
            train_pairs(fold)
        elif sys.argv[1]=='run':
            replay(fold,sys.argv[2:] or ARMS)
        else:
            raise ValueError('Use train or run')
