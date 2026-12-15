"""Compare FX exits on the frozen list of routed entries or with fresh routing."""
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing as mp
import sys

from forex_full_session import TEST,PERIODS,engine,frame_for,fx,route,setup

RULES=('half','two','giveback')


def monitor(rule):
    memory={}
    def check(p,now,net):
        at=p['entry_at']
        r=net/p['risk_usd']
        last,prev,best=memory.get(at,(None,None,0))
        memory[at]=(now,r,max(best,r))
        if rule=='giveback' and best>=.5 and r<=.1:
            return 'FX_GIVEBACK'
        if now-at>=180:
            if rule=='half' and r<=-.5:
                return 'FX_HALF'
            if rule=='two' and last==now-60 and r<prev<=-.3:
                return 'FX_TWO'
    return check


def trial(pair,cost,rule,fixed,channel):
    try:
        def rows(name):
            return json.loads((engine.ROOT/f'combined-full-{name}-{cost}-{pair}.json').read_text())['rows']
        label='exit-'+('fixed-' if fixed else 'free-')+rule
        if fixed:
            baseline=rows('router')
            signals={p['entry_at']:(p['strategy'],p['sign']) for p in baseline}
            assert len(signals)==len(baseline)
        else:
            market=fx.inputs()[1][pair]
            signals=route(pair,frame_for(market,pair),cost,market)
        result=engine.simulate_path(pair,'combined',cost,channel,PERIODS[pair],
                    proposals=signals,output_label='combined-full-'+label,
                    fixed_entries=fixed,exit_check=monitor(rule))
        if fixed:
            keys=('entry_at','sign','entry','volume','initial_sl','tp','strategy','spread')
            def signature(group):
                return sorted(tuple(p[k] for k in keys) for p in group)
            after=rows(label)
            assert signature(baseline)==signature(after), (pair,cost,rule)
            original={p['entry_at']:p for p in baseline}
            for p in after:
                base=original[p['entry_at']]
                assert p['exit_at']<=base['exit_at']
                if p['reason'] not in ('FX_GIVEBACK','FX_TWO','FX_HALF'):
                    assert p['net']==base['net']
        return result
    finally:
        if channel:
            channel.send(None)
            channel.close()


def run(mode,rules):
    if mode not in ('fixed','free') or not set(rules)<=set(RULES):
        raise ValueError('Use fixed/free and a known exit rule')
    for month in TEST:
        with ProcessPoolExecutor(max_workers=3,initializer=setup,initargs=(month,)) as pool:
            for cost in ('quotes','stress'):
                for rule in rules:
                    jobs=[]
                    channels={}
                    for pair in PERIODS:
                        worker=None
                        if mode=='free' and pair!='USDJPY':
                            channels[pair],worker=mp.Pipe()
                        jobs.append(pool.submit(trial,pair,cost,rule,mode=='fixed',worker))
                    if channels:
                        engine.coordinate(channels)
                    print(month,[j.result() for j in jobs],flush=True)
                    for channel in channels.values():
                        channel.close()


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2:] or RULES)
