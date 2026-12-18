"""XAUUSD 01. Offline reconciliation and isolated entry/exit diagnostics."""
import base64, json, sys, re, tempfile
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'deployed/pilot/engine'),str(ROOT)]
from modules import gold_xgb as gold, bull_bear as debate
from shadow.ai_demo import reference
OUT=ROOT.parent/'quantlab-results/gold-01'
g=json.loads((OUT/'snapshot.json').read_bytes())
audit=json.loads((OUT/'features.json').read_bytes())
events=g['events']
cut=g['cut']
fmt=lambda t: datetime.fromtimestamp(t,timezone.utc).strftime('%d/%m %H:%M')
m1={r[0]:tuple(r[1:]) for r in g['bars']['1']}
m5=g['bars']['5']
start=min(x['ts'] for x in events if x['event']=='ready' and x['info'].get('policy')=='candidate-only-v2')
byid={x['id']:x for x in g['demo']['rows']}
fills={x['info']['bar']:x['info'] for x in events if x['event']=='fill'}
with tempfile.TemporaryDirectory() as folder:
    models=[]
    for i,blob in enumerate(audit['models']):
        file=Path(folder)/'entry.json'
        file.write_bytes(base64.b64decode(blob))
        models.append(gold.Trees(file,'entry',trial=bool(i)))

def simulate(q,stress):
    # Static stop/target on closed M1, conservative exclusions identical to ai_demo.
    if not stress:
        return reference(q,m1,cut)
    # Double recorded spread from an unchanged bid path, SL and TP unchanged.
    d=1 if q['side']=='BUY' else -1
    spread=2*(q['ask']-q['bid'])
    x=dict(q,ask=q['bid']+spread)
    fill=dict(q,price=(x['ask'] if d==1 else x['bid'])+d*.05)
    r=reference(x,m1,cut,fill=fill)
    if r['status']=='closed' and r['reason']!='TP':
        r['net']=round(r['net']-.03*q['volume']*100,2)
    return r

proposals=[]
orders=[]
for e in events:
    if e['event']!='entry':
        continue
    q=e['info']
    at=q['bar']
    side=q['side']
    vec=audit['vectors'][str(e['id'])]
    old,new=[m.score(vec) for m in models]
    choice=old if e['version']==gold.VERSION or q.get('reference_used') else new
    assert abs(choice-q['score'])<1e-6 and (choice>0)==q['allowed']
    if q.get('reference_score') is not None:
        assert abs(old-q['reference_score'])<1e-6 and abs(new-q['candidate_score'])<1e-6
    judge=debate.analyze('XAUUSD',[r for r in m5 if r[0]<at],at,q['bid'],q['ask'],at)
    base,stress=[simulate(q,c) for c in (False,True)]
    assert base['status']=='closed' or 'net' not in base
    row=dict(id=e['id'],at=at,utc=fmt(at),policy=q.get('policy','single'),side=side,
        setup=q['strategy'],lot=q['volume'],spread=round(q['ask']-q['bid'],4),
        old=old,new=new,approved=q['allowed'],decision=judge['choice'],aligned=side==judge['choice'],
        bb_points=judge[side.lower()]['score'],filled=at in fills,
        status=base['status'],base=base.get('net'),stress=stress.get('net'),exit=base.get('reason'))
    proposals.append(row)
    if at not in fills:
        continue
    fill=fills[at]
    ticket=fill['ticket']
    record=next(f for f in g['fills'] if f['ticket']==ticket)
    head=g['cache'][str(ticket)]
    deals=g['deals'][str(ticket)]
    assert deals[0]['magic']==202603 and deals[0]['entry']==0 and deals[-1]['entry']==1
    assert len(deals)==2 and abs(deals[0]['volume']-deals[-1]['volume'])<1e-7
    net=round(sum(x[k] for x in deals for k in ('profit','swap','commission','fee')),2)
    assert abs(net-record['net'])<.005 and abs(net-head['net'])<.005
    assert abs(deals[0]['price']-fill['price'])<.001
    actual=deals[0]['time']
    end=deals[-1]['time']
    events_t={x['event']:x['info'] for x in events if x['info'].get('ticket')==ticket}
    logs=[l for l in audit['logs'] if str(ticket) in l]
    exit_type='XGBoost' if events_t.get('close_request',{}).get('success') else (
        'SPM' if any('LOSS EXIT' in l for l in logs) else 'outro')
    hold=reference(q,m1,cut,fill=fill,after=end) if exit_type in ('XGBoost','SPM') else {}
    full=reference(q,m1,cut,fill=fill)
    peak=max([0.]+[float(v) for l in logs for v in re.findall(r'\$([0-9]+\.[0-9]+) lucro',l)])
    # Peaks on complete M1 bars strictly inside the trade, with actual entry and initial spread.
    d=1 if side=='BUY' else -1
    moves=[d*((h if d==1 else lo+fill['spread'])-fill['price'])*100*fill['volume']
           for t,(o,h,lo,c) in m1.items() if actual<=t and t+60<=end]
    orders.append(dict(id=e['id'],utc=fmt(actual),seconds=end-actual,start=actual,end=end,
        model=head['model'].split()[0]+(' antigo' if e['version']==gold.VERSION else ' candidato'),
        authorizer='antigo' if e['version']==gold.VERSION or q.get('reference_used') else 'novo',
        side=side,setup=q['strategy'],lot=fill['volume'],entry=fill['price'],exit_price=deals[-1]['price'],
        entry_spread_cost=round(fill['spread']*100*fill['volume'],2),fees=head['fees'],
        new=new,old=old,aligned=row['aligned'],net=net,risk=round(record['distance']*100*fill['volume'],2),
        exit_type=exit_type,review=events_t.get('review',{}).get('estimate'),
        spm_peak=peak,m1_peak=round(max(moves),2) if moves else None,
        be=any('BREAKEVEN' in l for l in logs),trail=any('TRAIL' in l for l in logs),
        hold=hold.get('net'),hold_reason=hold.get('reason'),fixed=full.get('net'),fixed_status=full['status']))

p=pd.DataFrame(proposals)
d=pd.DataFrame(orders).sort_values('end')
assert len(d)==len(g['fills']) and p['at'].is_unique
p.to_csv(OUT/'propostas.csv',index=False)
d.to_csv(OUT/'operacoes.csv',index=False)
v=p.dropna(subset=['base','stress'])
simulations=[]
for name,mask in [('Técnica antes da IA',v.old.notna()),('XGB antigo',v.old>0),
        ('XGB novo',v.new>0),('Qualquer XGB',(v.old>0)|(v.new>0)),
        ('Concordância XGB',(v.old>0)&(v.new>0)),('XGB novo + Bull vs Bear',(v.new>0)&v.aligned),
        ('Novo só BUY',(v.new>0)&(v.side=='BUY')),('Novo só SELL',(v.new>0)&(v.side=='SELL')),
        ('Novo + COMBINED',(v.new>0)&(v.setup=='COMBINED')),
        ('Novo + TREND_PULLBACK',(v.new>0)&(v.setup=='TREND_PULLBACK'))]:
    z=v[mask]
    simulations.append(dict(rule=name,n=len(z),wins=int((z.base>0).sum()),net=z.base.sum(),
                            stress=z.stress.sum(),avg=z.base.mean(),without_best=z.base.sum()-z.base.max()))
sim=pd.DataFrame(simulations)
sim.to_csv(OUT/'comparacao.csv',index=False)
current=[x for x in events if x['ts']>=start and x['event'] in ('entry','filtered')]
counts=Counter(x['info'].get('reason','Proposta').split(' (')[0] for x in current)
assert len(current)==len(set(x['info']['bar'] for x in current))
def stats(z):
    equity=np.r_[0,z.net.cumsum()]
    return [len(z),int((z.net>0).sum()),int((z.net<0).sum()),round(z.net.sum(),2),
            round((np.maximum.accumulate(equity)-equity).max(),2)]
if __name__=='__main__':
    print(fmt(start),fmt(cut),counts,stats(d),len(v),Counter(p.status))
    print(d[['utc','side','setup','authorizer','net','exit_type','m1_peak','spm_peak','be','trail','hold','fixed']].to_string(index=False))
    for k in ['side','setup','model','exit_type','authorizer']:
        print(k,{key:stats(z) for key,z in d.groupby(k)})
    print(sim.round(2).to_string(index=False))
    print('spread,fees',d.entry_spread_cost.sum(),d.fees.sum())
    print(p.tail(1).to_string(index=False))
