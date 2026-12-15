"""One prospective public-data observation; OI is evidence only, never a model input."""
import argparse
import json
import math
from pathlib import Path
import sqlite3
import time

import pandas as pd
import requests

import gen4
from quantlab import expected as ev, independent as sim, meta, prospective as paper, review


def derivatives(session, endpoint):
    if endpoint not in ('fundingRate','openInterest'):
        raise ValueError('Only public funding and open interest')
    params={'symbol':'BTCUSDT'}
    if endpoint=='fundingRate':
        params['limit']=12
    with session.get('https://fapi.binance.com/fapi/v1/'+endpoint,params=params,allow_redirects=False,
                     stream=True,timeout=(5,12)) as response:
        if response.status_code!=200:
            raise ValueError(f'Public {endpoint}: HTTP {response.status_code}')
        body=bytearray()
        for chunk in response.iter_content(16384):
            body.extend(chunk)
            if len(body)>65536:
                raise ValueError('Oversized response')
        return json.loads(body)


def context(oi,received):
    value=float(oi['openInterest'])
    stamp=oi['time']
    if (oi['symbol']!='BTCUSDT' or type(stamp) is not int or not math.isfinite(value) or value<=0
            or not 0<=received-stamp<=120000):
        raise ValueError('Stale or invalid open interest')
    return dict(btc=value,source_ms=stamp,received_ms=received)


def funding_series(items,received):
    rates={}
    for row in items:
        stamp=row['fundingTime']
        rate=float(row['fundingRate'])
        if (row['symbol']!='BTCUSDT' or type(stamp) is not int or stamp>received or stamp in rates
                or not math.isfinite(rate)):
            raise ValueError('Invalid funding')
        rates[stamp]=rate*10000
    times=sorted(rates)
    if len(times)<9 or any(abs(b-a-28800000)>300000 for a,b in zip(times,times[1:])):
        raise ValueError('Unverified 8h funding schedule')
    return pd.Series([rates[t] for t in times],index=pd.to_datetime(times,unit='ms',utc=True))


def forecast(raw, rates, hour, model, gate):
    bars=paper.candles(raw,hour)
    bars['taker_buy']=[float(row[9]) for row in raw]
    bars['trade_count']=[int(row[8]) for row in raw]
    if not all(math.isfinite(v) for v in bars.taker_buy):
        raise ValueError('Nonfinite flow')
    idx=pd.date_range(bars.index[0],periods=paper.WINDOW+2,freq='h')
    last=ev.design(bars.reindex(idx),rates).tail(1)
    if last[['funding','funding_change']].isna().any().any():
        raise ValueError('Missing delayed funding context')
    scores=ev.score(meta.events(last),model)
    candidates=gen4.predictions(scores)
    passed=any(gate['rule']==row['rule']+':'+arm and row[arm] is not None and row[arm]>=ev.MIN_EV
               for row in candidates for arm in ev.SELECTABLE)
    state='PAPER_ONLY' if passed else 'ABSTAIN' if candidates else 'NO_SIGNAL'
    return bars,dict(version=ev.VERSION,symbol='BTCUSDT',asof=hour,entry=hour+sim.HOUR,
                     model=meta.digest(model),policy=meta.digest(gate),rule=gate['rule'],atr=float(last.atr.iloc[0]),
                     inputs=meta.digest([bars.to_numpy().tolist(),float(last.funding.iloc[0]),float(last.funding_change.iloc[0])]),
                     candidates=candidates,state=state)


def frozen(folder):
    def read(name):
        return json.loads((folder/f'{name}.json').read_bytes())
    model,gate,validation=read('model'),read('gate'),read('validation')
    if (meta.digest(model)!=validation['model'] or meta.digest(validation)!=gate['validation']
            or not (folder/'audit-vote.json').is_file()):
        raise ValueError('Evidence mismatch')
    judge=review.Reviewer(':memory:','astra' if gate['auditor']['source']==review.MODEL else 'local',0)
    try:
        if gen4.choose(validation,folder,judge)!=gate:
            raise ValueError('Policy mismatch')
    finally:
        judge.close()
    return model,gate


def observe(folder, ledger):
    model,gate=frozen(folder)
    ledger.parent.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(ledger,timeout=5)
    try:
        with requests.Session() as session:
            session.trust_env=False
            server=int(paper.get_json(session,'time')['serverTime'])//1000
            hour=server//sim.HOUR*sim.HOUR
            if abs(time.time()-server)>60 or server>=hour+sim.HOUR-60:
                raise ValueError('Observation clock invalid or too late')
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='forecasts'").fetchone():
                paper.verify(db)
                existing=db.execute('SELECT body FROM forecasts WHERE entry=?',(hour+sim.HOUR,)).fetchone()
                if existing:
                    row=json.loads(existing[0])
                    if row['model']!=meta.digest(model) or row['policy']!=meta.digest(gate):
                        raise ValueError('Wrong ledger for model')
                    return row,False,0
            raw=paper.get_json(session,'klines',dict(symbol='BTCUSDT',interval='1h',limit=paper.WINDOW,endTime=hour*1000-1))
            funding=derivatives(session,'fundingRate')
            rates=funding_series(funding,int(time.time()*1000))
            bars,proposal=forecast(raw,rates,hour,model,gate)
            # Fetch separately after predictions, so OI cannot influence them.
            oi=derivatives(session,'openInterest')
            proposal['open_interest']=context(oi,int(time.time()*1000))
        return paper.record(db,proposal,bars,max(server,int(time.time())))
    finally:
        db.close()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--ledger','--observe',type=Path,required=True)
    args=cli.parse_args()
    row,added,settled=observe(args.out,args.ledger)
    print(json.dumps(dict(added=added,settled=settled,recorded=paper.utc(row['recorded']),
          target=paper.utc(row['entry']),state=row['state'],policy=row['rule'],candidates=row['candidates'],
          oi_age_ms=row['open_interest']['received_ms']-row['open_interest']['source_ms'],
          signature=meta.digest(row)),indent=2))


if __name__=='__main__':
    main()
