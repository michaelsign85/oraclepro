"""Reconcile the demo statement and re-evaluate each real entry at the M5 close."""
from collections import defaultdict
from datetime import datetime,timezone,timedelta
import json
import re
from statistics import median
from forex_study import inputs, ROOT, DATA, PAIRS, np, read_bundle, read_bars


def execution_costs(snapshot,markets,orders):
    submitted={r['attempt']:r for r in snapshot['quotes'] if r.get('attempt')
               and r['event']=='submit' and r['action']==1 and not r['position']}
    for pair in PAIRS:
        book=read_bars(markets[pair]['bars']['M1']).spread.to_dict()
        point=markets[pair]['specs']['point']
        premiums,slips=[],[]
        for fill in snapshot['quotes']:
            request=submitted.get(fill.get('attempt'))
            if not request or fill['event']!='result' or fill['symbol']!=pair or fill['code']!=10009:
                continue
            if orders.get(fill['deal'],{}).get('magic')!=202603:
                continue
            prev=book.get(request['at']//60*60-60)
            if prev is None:
                continue
            premiums.append(round((request['ask']-request['bid'])/point)-prev)
            sign=1 if request['side']==0 else -1
            slips.append(round(sign*(fill['filled_price']-request['requested_price'])/point))
        print(pair, 'entry samples',len(premiums),'spread differences',min(premiums),
              median(premiums),max(premiums),'median slippage',median(slips))


def audit():
    from modules.data_collector import DataPipeline
    from modules.ai_brain import AIBrain
    cfg,markets = inputs()
    pipe = DataPipeline(cfg)
    brain = AIBrain(cfg)
    old = read_bundle(DATA/'desempenho-demo-2026-12-15'/'deriv-demo.json.gz')
    recent = read_bundle(ROOT/'quotes.json.gz')
    live = {p['identifier']:p for p in recent['open']}
    signals = defaultdict(list)
    tz=timezone(timedelta(hours=-4))
    for line in recent['signals']:
        m = re.search(r'\[(\w+)\|forex\] Sinal: (\w+) \| (?:LSTM: ([0-9.]+)|Rede: (\w+))',line)
        if m:
            pair,side,prob,vote=m.groups()
            at = int(datetime.strptime(line[:19],'%Y-%m-%d %H:%M:%S').replace(tzinfo=tz).timestamp())
            if prob:
                # A legacy rounded 0.47 / 0.53 cannot identify an exact vote.
                score = float(prob)
                vote = ('BUY' if score>.53 else 'SELL' if score<.47 else
                        'uncertain' if score in (.47,.53) else 'NEUTRAL')
            signals[pair,side].append((at,vote))
    by_id = defaultdict(list)
    deals = {d['ticket']: d for d in old['deals']+recent['deals']}
    execution_costs(recent,markets,deals)
    for deal in sorted(deals.values(),key=lambda d:(d['time'],d['ticket'])):
        if deal['symbol'] in PAIRS:
            by_id[deal['position_id']].append(deal)
    results={}
    for pair in PAIRS:
        series=read_bars(markets[pair]['bars']['M5'])
        with np.load(ROOT/f'{pair}.npz') as z:
            scores=dict(zip(z['times'],z['scores']))
        positions=[]
        for key,rows in by_id.items():
            first=rows[0]
            if first['magic']!=202603 or first['symbol']!=pair or first['entry']!=0:
                continue
            if key in live:
                continue
            assert rows[-1]['entry']!=0
            net=round(sum(d[k] for d in rows for k in ['profit','commission','fee','swap']),2)
            at=first['time']
            side='BUY' if first['type']==0 else 'SELL'
            votes=[v for t,v in signals[pair,side] if 0<=at-t<=20]
            vote=votes[-1] if votes else 'unknown'
            bar=at//300*300
            signal='unknown'
            if bar in scores:
                frame=pipe.add_indicators(pipe.clean(series.loc[:bar-300].tail(500)))
                prob=float(scores[bar])
                brain.lstm.predict=lambda *a,**kw:(prob,abs(prob-.5)*2)
                signal=brain.generate_signal(frame,None,symbol=pair).direction
            positions.append(dict(time=at,net=net,side=side,vote=vote,closed_signal=signal))
        results[pair]=positions
        print(pair,len(positions),'wins',sum(p['net']>0 for p in positions),'net',round(sum(p['net'] for p in positions),2))
        for label,checker in [('BUY',lambda p:p['side']=='BUY'),('opposed',lambda p:p['vote'] in ('BUY','SELL') and p['vote']!=p['side']),
                              ('unclear',lambda p:p['vote'] in ('unknown','uncertain')),('changed',lambda p:p['closed_signal']!=p['side'])]:
            sub=list(filter(checker,positions))
            print(label,len(sub),round(sum(p['net'] for p in sub),2),sum(p['net']>0 for p in sub))
    print('cut',recent['at'],'open',[(p['symbol'],p['profit']) for p in live.values()])
    (ROOT/'audit.json').write_text(json.dumps(results))


if __name__=='__main__':
    audit()
