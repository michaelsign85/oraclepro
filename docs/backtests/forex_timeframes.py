"""Compare closed Forex entry bars while holding M1 management and M5 reanalysis fixed."""
from concurrent.futures import ProcessPoolExecutor
import sys
import numpy as np

import forex_august as engine
from forex_august import fx

REFERENCE = engine.ROOT
MONTHS = {'aug':(REFERENCE,engine.TEST),
          'dec':(fx.DATA/'forex-regime-dezembro',('2026-12-01','2026-12-15')),
          'nov':(fx.DATA/'forex-liquido-novembro',('2026-11-02','2026-12-01')),
          'oct':(fx.DATA/'forex-entrada-outubro',('2026-10-01','2026-10-30T20:45')),
          'sep':(fx.DATA/'forex-validacao-setembro',('2026-09-01','2026-10-01'))}
PERIODS=(5,15,30)


def half_hour(payload):
    frame=fx.read_bars(payload)
    if not (frame.index%900==0).all():
        raise ValueError('M15 timestamps must be quarter hours')
    grouped=frame.groupby(frame.index//1800*1800)
    agg=grouped.agg(dict(open='first',high='max',low='min',close='last',
                         tick_volume='sum',spread='last',volume='sum'))
    # No invented candles across missing quarters or weekend gaps.
    agg=agg.loc[grouped.size()==2].rename(columns={'volume':'real_volume'})
    return dict(columns=['time',*agg.columns],rows=[list(row) for row in agg.itertuples(name=None)])


def configure(month):
    engine.ROOT,engine.TEST=MONTHS[month]
    engine.configure()
    _,markets=fx.inputs()
    for pair in fx.PAIRS:
        payload=markets[pair]['bars']
        if 'M30' not in payload:
            payload['M30']=half_hour(payload['M15'])


def predict(month):
    from tensorflow.keras.models import load_model
    from modules.data_collector import DataPipeline
    configure(month)
    settings,markets=fx.inputs()
    model=load_model(fx.ENGINE/'models/lstm_forex.keras',compile=False)
    pipe=DataPipeline(settings)
    cfg=settings.ai.lstm
    start,end=map(fx.utc,engine.TEST)
    for pair in fx.PAIRS:
        for minutes in PERIODS:
            bars=fx.read_bars(markets[pair]['bars'][f'M{minutes}'])
            frame=pipe.add_indicators(pipe.clean(bars))
            t,x=fx.inference_sequences(frame,cfg.features,cfg.sequence_length)
            t=t+minutes*60
            assert t.min()<start
            mask=(t>=start)&(t<end)
            scores=model.predict(x[mask],batch_size=512,verbose=0).ravel()
            times=t[mask]
            assert len(times)==len(scores) and np.isfinite(scores).all()
            if minutes==5 and month=='aug':
                with np.load(REFERENCE/f'{pair}.npz') as saved:
                    lookup=dict(zip(saved['times'],saved['scores']))
                np.testing.assert_allclose(scores,[lookup[k] for k in times],atol=1e-5)
                continue
            filename=f'{pair}.npz' if minutes==5 else f'{pair}-M{minutes}.npz'
            np.savez(engine.ROOT/filename,times=times,scores=scores)
            print(month,pair,minutes,len(times),flush=True)


def run(month):
    with ProcessPoolExecutor(max_workers=3,initializer=configure,initargs=(month,)) as pool:
        for cost in ('quotes','stress'):
            for period in PERIODS:
                if month=='aug' and period==5:
                    continue  # Identical experiment already on disk.
                engine.group(pool,'combined',cost,period)


def baseline(month):
    import forex_opening
    configure(month)
    forex_opening.prepare(root=engine.ROOT,window=engine.TEST)
    with ProcessPoolExecutor(max_workers=3,initializer=configure,initargs=(month,)) as pool:
        for cost in ('quotes','stress'):
            engine.group(pool,'current',cost)


if __name__=='__main__':
    action,month=sys.argv[1:]
    {'predict':predict,'test':run,'baseline':baseline}[action](month)
