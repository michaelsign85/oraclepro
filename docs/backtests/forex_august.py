"""Re-test Forex on an earlier window using only models trained before August."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import Counter
import multiprocessing as mp
import json
import sys

import numpy as np
import pandas as pd
import forex_study as fx

ROOT = fx.DATA/'forex-validacao-agosto'
REFERENCE = ROOT  # Frozen June/July weights and execution calibration for both periods.
TRAIN = ('2026-06-01','2026-07-31T20:45')
TEST = ('2026-08-03','2026-09-01')


def configure():
    fx.inputs.cache_clear()
    fx.ROOT = ROOT
    fx.WINDOWS = {'train':TRAIN,'test':TEST}


def train(pair):
    return fx.run('train', pair, 'original', 'stress')


def prepare():
    configure()
    fx.predict()
    with ProcessPoolExecutor(max_workers=3,initializer=configure) as pool:
        for job in as_completed([pool.submit(train,p) for p in fx.PAIRS]):
            print(job.result(),flush=True)
    fx.fit()


class Quotes:
    def __init__(self,pair,point,stress,channel):
        self.channel=channel
        self.curve=[]
        self.fallbacks=0
        self.missing=0
        self.count=Counter()
        self.pair=pair
        with np.load(ROOT/f'{pair}-quotes.npz') as data:
            ms,bid,ask=(data[k] for k in ('ms','bid','ask'))
        self.n=len(ms)
        starts,indices=np.unique(ms//60000*60,return_index=True)
        self.bounds=dict(zip(starts,zip(indices,np.r_[indices[1:],self.n])))
        observed=json.loads((REFERENCE/f'{pair}-spread-calibration.json').read_text())
        extra=np.median([raw[0]-raw[1] for raw in observed])
        # Preserve midpoint, round half-spreads outwards on the tick grid.
        padding=extra/2
        if stress:
            padding=np.ceil(((ask-bid)/point*.5+extra*1.5)/2-1e-8)
        self.bid=bid-point*padding
        self.ask=ask+point*padding

    def begin(self,at):
        self.i,self.j=self.bounds.get(at,(0,0))
        self.available=self.j>self.i
        self.missing+=int(not self.available)

    def quote(self,first):
        i=self.i if first else self.j-1
        return float(self.bid[i]),float(self.ask[i]-self.bid[i])

    @staticmethod
    def observe(p,prices):
        # Executable side until the first stop/target tick, never the whole exit bar.
        change=p['sign']*(prices-p['entry'])*p['volume']*100000
        p['mfe']=max(p.get('mfe',0.),float(change.max()))
        p['mae']=min(p.get('mae',0.),float(change.min()))

    def hit(self,p,slip):
        side=p['sign']
        prices=(self.bid if side==1 else self.ask)[self.i:self.j]
        stop=side*(prices-p['sl'])<=1e-10
        tp=side*(prices-p['tp'])>=-1e-10
        hits=np.flatnonzero(stop|tp)
        if getattr(self,'track_eur',False):
            self.observe(p,prices[:hits[0]+1] if len(hits) else prices)
        if not len(hits):
            return None
        j=hits[0]
        i=j+self.i
        spread=float(self.ask[i]-self.bid[i])
        if stop[j]:
            return float(prices[j]-side*slip),p['stop_source'],spread
        return p['tp'],'TP',spread

    def release(self,at,side,intraminute):
        if self.channel:
            self.channel.send((at,2 if intraminute else 0,side))

    def allow(self,at,side):
        if not self.channel:
            return True
        self.channel.send((at,1,side))
        if not self.channel.poll(240):
            raise TimeoutError('FX exposure coordinator')
        return self.channel.recv()


def coordinate(channels):
    # Both workers block at each eligible proposal. Stops within a minute
    # free exposure after that minute's entry, never before it.
    held=set()
    heads={}
    def read(pair):
        channel=channels[pair]
        if not channel.poll(240):
            raise TimeoutError(pair)
        event=channel.recv()
        if event is None:
            heads.pop(pair,None)
        else:
            heads[pair]=event
    for pair in channels:
        read(pair)
    while heads:
        pair=min(heads,key=lambda name:(*heads[name][:2],name))
        _,phase,side=heads[pair]
        if phase==1:
            ok=side not in held
            if ok:
                held.add(side)
            channels[pair].send(ok)
        else:
            held.remove(side)
        read(pair)
    assert not held


def simulate(pair,rule,cost,channel=None,period=5):
    try:
        return simulate_path(pair,rule,cost,channel,period)
    finally:
        if channel:
            channel.send(None)
            channel.close()


def simulate_path(pair,rule,cost,channel,period=5,*,gate=None,output_label=None,proposals=None,exit_check=None,fixed_entries=False,track_eur=False,eur_levels=None):
    if track_eur and (pair!='EURUSD' or proposals is None or not (output_label or '').startswith('combined-full-exit-eur-')):
        raise ValueError('EURUSD excursions require a separate experiment')
    if exit_check is not None and (proposals is None or not callable(exit_check) or not (output_label or '').startswith('combined-full-exit-')):
        raise ValueError('Exit experiments require routed proposals and a dedicated label')
    if fixed_entries and exit_check is None:
        raise ValueError('Fixed entries require an exit experiment')
    if (gate is not None or proposals is not None) and (rule!='combined' or not output_label):
        raise ValueError('Entry experiments require a separate combined output label')
    from modules.ai_brain import LSTMPredictor
    LSTMPredictor._setup_gpu=lambda self:None
    settings,markets=fx.inputs()
    if eur_levels is not None:
        if not track_eur or len(eur_levels)!=2 or not all(np.isfinite(v) and v>0 for v in eur_levels):
            raise ValueError('Invalid EURUSD study levels')
        from dataclasses import replace
        settings=replace(settings,risk=replace(settings.risk,atr_sl_multiplier=eur_levels[0],
                                               atr_tp_multiplier=eur_levels[1]))
    market=markets[pair]
    tape=Quotes(pair,market['specs']['point'],cost=='stress',channel)
    tape.track_eur=track_eur
    with np.load(ROOT/f'{pair}.npz') as data:
        scores=dict(zip(data['times'],data['scores']))
    entry_scores=scores
    if period!=5:
        if rule!='combined' or period not in (15,30):
            raise ValueError('Alternate horizons are for the combined closed-bar rules')
        with np.load(ROOT/f'{pair}-M{period}.npz') as data:
            entry_scores=dict(zip(data['times'],data['scores']))
    opening=None
    if rule=='current':
        opening=pd.read_csv(ROOT/f'{pair}-opening.csv.gz',index_col=0)
    if rule=='combined' and pair=='USDJPY':
        from xgboost import Booster
        model=Booster()
        model.load_model(REFERENCE/'fx-exit.json')
        model.set_param({'nthread':1})
        minutes=fx.read_bars(market['bars']['M1'])

    def allow(at,sign,distance,spread):
        if rule!='combined':
            return True
        if proposals is None and sign*(float(entry_scores[at])-.5)<-settings.ai.signal_thresholds.prob_offset-1e-9:
            tape.count['veto']+=1
        elif spread>.20*distance+1e-10:
            tape.count['spread']+=1
        elif gate is not None and (rejection:=gate(at,sign,spread)):
            tape.count[rejection]+=1
        elif not tape.allow(at,sign):
            tape.count['exposure']+=1
        else:
            return True
        return False

    def cut(p,at,net):
        if rule!='combined' or pair!='USDJPY':
            return False
        tape.count['reviews']+=1
        x=fx.matrix(pair,minutes,at,60,p['sign'],abs(p['entry']-p['initial_sl']),
                    p['spread'],at-p['entry_at'],net/p['risk_usd'])
        return model.inplace_predict(x[None,:])[0]>0

    stats,rows=fx.replay(settings,market,pair,None,*map(fx.utc,TEST),costs=cost,
            local_engine=True,variant=False,forex=dict(scores=scores,allow=allow,cut=cut,
                                                     tape=tape,opening=opening,proposals=proposals,
                                                     exit_check=exit_check,fixed_entries=fixed_entries,
                                                     entry_seconds=60*period,entry_scores=entry_scores))
    assert tape.fallbacks==tape.missing==0
    stats.update(ticks=tape.n,filters=dict(tape.count),
                 spread_cost=round(sum(p['spread_cost'] for p in rows),2))
    label=output_label or (rule if period==5 else f'{rule}-M{period}')
    key=f'{label}-{cost}-{pair}'
    np.save(ROOT/f'{key}.npy',np.asarray(tape.curve))
    (ROOT/f'{key}.json').write_text(json.dumps(dict(stats=stats,rows=rows),default=float))
    return key,stats['trades'],stats['net'],stats['max_drawdown']


def group(pool,rule,cost,period=5):
    channels={}
    jobs=[]
    for pair in fx.PAIRS:
        worker=None
        if rule=='combined' and pair!='USDJPY':
            channels[pair],worker=mp.Pipe()
        jobs.append(pool.submit(simulate,pair,rule,cost,worker,period))
    if channels:
        coordinate(channels)
    for job in as_completed(jobs):
        print(job.result(),flush=True)
    for channel in channels.values():
        channel.close()


if __name__=='__main__':
    if sys.argv[1:]==['prepare']:
        prepare()
    elif sys.argv[1:]==['test']:
        with ProcessPoolExecutor(max_workers=3,initializer=configure) as pool:
            for spec in [('current','quotes'),('combined','quotes'),('closed','quotes'),
                         ('combined','stress'),('current','stress')]:
                group(pool,*spec)
    else:
        raise SystemExit('Use prepare or test')
