"""Volatility 100 Gen 1.2. Offline weekend study, Manaus UTC-4, closed candles only."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import sys, json, gzip, logging
from datetime import datetime, timezone
from dataclasses import replace
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace as NS
import pandas as pd
import replay_synthetics as replay

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT/'deployed/pilot/engine'
DATA = ROOT.parent/'oracle-backtest-data/v100-gen12'
BUNDLE = DATA/'deriv-v100.json.gz'
SYMBOL = 'Volatility 100 Index'
BEGIN, END = (replay.epoch(d)+14400 for d in ('2026-10-20','2026-12-19'))
sys.path.insert(0,str(ENGINE))

def settings():
    from config.config import load_settings
    s = load_settings(ENGINE/'settings-demo.json')
    return replace(s, automatic_synthetics=replace(s.automatic_synthetics, enabled=True, active_symbols=[SYMBOL]))

def weekend(ts):
    return datetime.fromtimestamp(ts-14400, timezone.utc).weekday()>=5

def history():
    data=json.load(gzip.open(BUNDLE))
    for tf,pack in data['bars'].items():
        rows=pack['rows']
        assert rows[0][0]<BEGIN and rows[-1][0]>=END-3600
        assert all(a[0]<b[0] for a,b in zip(rows,rows[1:]))
    return data

def signals(chunk):
    vars(replay._OFFLINE).update(ORDER_TYPE_BUY=0,ORDER_TYPE_SELL=1,
                                 **{'TIMEFRAME_'+k:v for k,v in replay.PERIOD_MINUTES.items()})
    sys.modules['MetaTrader5']=replay._OFFLINE
    from modules.automatic_synthetics import VolatilityEngine
    engine=VolatilityEngine(settings())
    bars=history()['bars']['M5']
    df=pd.DataFrame(bars['rows'],columns=bars['columns']).set_index('time')
    df.index=pd.to_datetime(df.index,unit='s')
    out={}
    for idx,(ts,*_) in enumerate(bars['rows']):
        if idx%4==chunk and BEGIN<=ts+300<END and weekend(ts+300):
            frame=df.iloc[idx-299:idx+1]
            assert len(frame)==300
            out[str(ts)]=engine.evaluate(SYMBOL,frame)
    return out

def prepare():
    with ProcessPoolExecutor(max_workers=4) as pool:
        out={k:v for group in pool.map(signals,range(4)) for k,v in group.items()}
    assert len(out)==16*288
    (DATA/'signals.json').write_text(json.dumps(out,allow_nan=False))
    print(len(out),'closed M5',sum(1 for v in out.values() if v[1]),'signals')

# All changed decision gates apply only to SELL. BUY retains the original H1 veto.
CASES=['H1','free','penalty','M15','both','M1','cut60','cut120','cut180']
EXTRA=['sell','sellFree','sellPB','sellM15','sellEither','sellPB10']

def accept(case, h1, m15, m1, score):
    if case=='free':
        return True
    if case=='M15':
        return not m15
    if case=='sellEither':
        return not (h1 or m15)
    if not h1:
        return True
    if case=='both':
        return not m15
    if case=='penalty':
        return score-.35 >= .4
    if case=='M1':
        return m1
    return False

def sessions(data):
    times=[t for t,*_ in data['bars']['M1']['rows'] if BEGIN<=t<END and weekend(t)]
    start=prev=times[0]
    for t in times[1:]:
        if t!=prev+60:
            yield start,prev+60
            start=t
        prev=t
    yield start,prev+60

def forward_model(data,cache):
    """One expanding-window fit per Saturday. Labels are net on completed H1-control trades."""
    sys.path.append(str(DATA.parent/'ouro-models-libs'))
    from xgboost import XGBRegressor
    bars=data['bars']['M5']
    df=pd.DataFrame(bars['rows'],columns=bars['columns']).set_index('time')
    x=pd.DataFrame(index=df.index)
    x['spread']=df.spread
    x['range']=(df.high-df.low).rolling(14).mean()
    x['vol']=df.close.pct_change().rolling(12).std()
    for n in [1,3,12,48]:
        x['ret'+str(n)]=df.close.pct_change(n)
    x=x.loc[sorted(int(k) for k,v in cache.items() if v[1])].copy()
    x['buy']=[int(cache[str(k)][1]=='BUY') for k in x.index]
    x['score']=[cache[str(k)][3] for k in x.index]
    for strategy in ['VOL_REVERSAL','VOL_TREND_PULLBACK','VOL_MEAN_REVERT']:
        x[strategy]=[int(cache[str(k)][0]==strategy) for k in x.index]
    assert not x.isna().any().any()
    targets=[t for w in json.loads((DATA/'H10.json').read_bytes()) for t in w['ledger']]
    scores={}
    first=BEGIN+4*86400
    for i in range(4,8):
        cutoff=first+i*7*86400
        train=[t for t in targets if t['closed']<cutoff]
        idx=[t['opened']//300*300-300 for t in train]
        unseen=x[(x.index+300>=cutoff)&(x.index+300<cutoff+2*86400)]
        assert max(idx)<min(unseen.index) and max(t['closed'] for t in train)<cutoff
        model=XGBRegressor(n_estimators=40,max_depth=2,learning_rate=.05,
                           min_child_weight=10,reg_lambda=5,n_jobs=1,random_state=12)
        model.fit(x.loc[idx].to_numpy(),[t['net'] for t in train])
        scores.update(zip(unseen.index,model.predict(unseen.to_numpy())))
        print('fit',iso(cutoff),len(idx),'examples',len(unseen),'scores',flush=True)
    return scores

def iso(t):
    return datetime.fromtimestamp(t,timezone.utc).replace(tzinfo=None).isoformat()

class Lab:
    def __init__(self,case,fee,cached):
        self.case,self.fee,self.cached=case,fee,cached
        self.contra=False
        self.until=0
        self.count=0

    def allowed(self,now,trades):
        # Single-asset equivalent of the 24h Risk Wall, ignoring other demo assets.
        if len(trades)!=self.count:
            self.count=len(trades)
            losses=[]
            for deal in reversed(trades):
                if deal['closed']<now-86400 or round(deal['net'],2)>0:
                    break
                if round(deal['net'],2)<0:
                    losses.append(deal['closed'])
            self.until=losses[0]+3600 if len(losses)>=3 else 0
        return now>=self.until

    def install(self,worker,bars,close,modify):
        from modules.synthetic_protection import SyntheticGuard
        from functools import lru_cache
        class MemoryGuard(SyntheticGuard):
            def __init__(self):
                self.magic=worker._settings.trading.magic_number
                self.states={}
            def save(self):
                pass
        worker.synthetic_guard=MemoryGuard()
        # Keep the old replay's boolean close adapter for risk_manager.
        def exit_guard(ticket):
            price=replay._OFFLINE.symbol_info_tick(SYMBOL).bid
            ok=close(ticket)
            return NS(success=ok,price=price,retcode=int(ok))
        worker.executor=NS(get_open_positions=worker.executor.get_open_positions,
                           modify_position=modify,close_position=exit_guard)
        engine=worker.auto_synth_engine
        original=engine._check_vol_htf_trend
        def evaluate(symbol,frame):
            assert symbol==SYMBOL
            engine.volatility._current_symbol=symbol
            signal=self.cached[str(frame.index[-1].value//10**9)]
            if self.case=='xgb' and signal[1]:
                if self.scores[frame.index[-1].value//10**9]<=0:
                    return 'NO_TRADE',None,'XGBoost EV <= 0',0.0
            if self.case in EXTRA and (signal[1]=='BUY' or
                    (self.case.startswith('sellPB') and signal[0]!='VOL_TREND_PULLBACK')):
                return 'NO_TRADE',None,'Isolated side',0.0
            self.score=signal[3]
            return signal
        engine.volatility.evaluate=evaluate

        @lru_cache(maxsize=8)
        def up(stamp):
            prices=bars(SYMBOL,'M15',80).close
            assert prices.index[-1].value==stamp
            fast=prices.ewm(span=20,adjust=False).mean().iloc[-1]
            slow=prices.ewm(span=50,adjust=False).mean().iloc[-1]
            return prices.iloc[-1]>fast>slow

        def veto(symbol,direction):
            blocked=original(symbol,direction)
            self.contra=bool(blocked)
            if direction!='SELL':
                return blocked
            m15=up(bars(symbol,'M15',80).index[-1].value)
            minute=bars(symbol,'M1',2)
            m1=(minute.index[-1]-minute.index[-2]==pd.Timedelta(minutes=1)
                and minute.close.iloc[-1]<minute.low.iloc[-2]
                and minute.close.iloc[-1]<minute.open.iloc[-1])
            case={'sellFree':'free','sellM15':'M15'}.get(self.case,self.case)
            return None if accept(case,bool(blocked),m15,m1,self.score) else 'VOL_HTF_CONTRA: '+self.case
        engine._check_vol_htf_trend=veto
        if self.case.startswith('cut'):
            # Isolated copy of the supervisor method, only changing the observation age.
            import inspect,textwrap
            from modules.risk_manager import RiskManager
            fn=RiskManager.smart_position_monitor
            src=textwrap.dedent(inspect.getsource(fn))
            old='minimum_age = 180 if pos.symbol == early_symbol else 600'
            assert src.count(old)==1 and self.case in CASES
            ns={}
            exec(compile(src.replace(old,'minimum_age = '+str(int(self.case[3:]))),
                         '<offline-spm>','exec'),fn.__globals__,ns)
            worker.risk.smart_position_monitor=ns[fn.__name__].__get__(worker.risk)

def run(task):
    case,stress=task
    logging.disable(logging.CRITICAL)
    data=history()
    cache=json.loads((DATA/'signals.json').read_text())
    assert len(cache)==4608
    results=[]
    cfg=settings()
    if case=='xgb':
        scores=forward_model(data,cache)
    if case=='sellPB10':
        cfg=replace(cfg,automatic_synthetics=replace(cfg.automatic_synthetics,spread_atr_max_ratio=.10))
    for start,finish in sessions(data):
        if case=='xgb' and start<BEGIN+32*86400:
            continue
        clipped={'specs':data['specs'],'bars':{}}
        for tf,pack in data['bars'].items():
            warm={'M1':200,'M5':400,'M15':110,'H1':110}[tf]*replay.PERIOD_MINUTES[tf]*60
            clipped['bars'][tf]=dict(columns=pack['columns'],rows=[r for r in pack['rows'] if start-warm<=r[0]<finish])
        lab=Lab(case,0,cache)
        if case=='xgb':
            lab.scores=scores
        metrics,ledger=replay.simulate(clipped,cfg,SYMBOL,cooldown=True,stress=stress,
                period=(iso(start),iso(finish)),experiment=lab)
        results.append(dict(start=start,finish=finish,metrics=metrics,ledger=ledger))
    file=DATA/(case+str(int(stress))+'.json')
    file.write_text(json.dumps(results,allow_nan=False))
    print(case,stress,sum(len(s['ledger']) for s in results),round(sum(s['metrics']['net'] for s in results),2),flush=True)

if __name__=='__main__':
    from itertools import product
    if sys.argv[1:]==['prepare']:
        prepare()
    elif sys.argv[1:2]==['run'] and set(sys.argv[2:])<=set(CASES+EXTRA+['xgb']):
        with ProcessPoolExecutor(max_workers=5) as pool:
            list(pool.map(run,product(sys.argv[2:] or CASES+EXTRA,[False,True])))
    else:
        raise SystemExit('Use prepare or run [case ...]')
