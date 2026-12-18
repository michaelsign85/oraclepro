"""EURUSD 1.0. Read-only offline audit from the redacted EURUSD snapshot."""
from pathlib import Path
import json,gzip,re
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'quantlab-results'/'eurusd-10'
OUT.mkdir(exist_ok=True)
j=json.load(gzip.open(ROOT/'oracle-backtest-data'/'eurusd-10'/'snapshot.gz'))
def epoch(s):
    return int(pd.Timestamp(s,tz='America/Manaus').timestamp())
def clock(t):
    return pd.Timestamp(t,unit='s',tz='UTC').tz_convert('America/Manaus').strftime('%Y-%m-%d %H:%M:%S')
def frame(key):
    b=pd.DataFrame(j['bars'][str(key)],columns=['t','o','h','l','c','v','s']).set_index('t')
    assert b.index.is_unique and b.index.is_monotonic_increasing
    return b
m,f,q,h=map(frame,[1,5,15,16385])
logs=j['logs']
def activation(token):
    return epoch(next(x[:19] for x in logs if token in x))
veto=activation('veto por voto oposto')
head=activation('Head Trader | head-trader-v1 ativo')
bull=activation('Bull vs Bear | bull-bear-v1 ativo')
pattern=r'\[EURUSD\|forex\] Sinal: (\w+) \| Rede: (\w+) \(escore ([.\d]+)\) \| Técnica: (\w+) \(([.\d]+)\) \| Regime: (\w+) \| Força combinada: ([.\d]+) \| Candidato Forex 137cf7639253'
def outcome(messages):
    if 'Ordem executada' in messages:return 'executada'
    for token,code in [('Veto Head Trader','Head Trader'),('MACD histogram','MACD'),('contra tendência superior','qualidade'),('R/R insuficiente','RR'),('contra voto','rede'),('flip-flop','inversao'),('ADD BLOQUEADO','exposição')]:
        if token in messages:return code
    return 'outro'
def trend(frame,t,step,k,fast,slow,partial):
    x=frame.loc[frame.index+step<=t].c.tail(k)
    assert len(x)==k
    if partial:x=pd.concat([x,pd.Series([m.at[t,'o']])]).tail(k)
    a=x.ewm(span=fast,adjust=False).mean()
    gap=(a.iloc[-1]-x.ewm(span=slow,adjust=False).mean().iloc[-1])/x.iloc[-1]
    slope=a.iloc[-1]-a.iloc[-3]
    return 1 if gap>.00015 and slope>0 else -1 if gap<-.00015 and slope<0 else 0
def quality(d,t,partial):
    a=trend(h,t,3600,100,20,50,partial)*d
    b=trend(q,t,900,60,8,21,partial)*d
    price=f.loc[f.index+300<=t].c.tail(20)
    assert price.index[-1]+300==t
    if d*(price.iloc[-1]-price.mean())>1.4*price.std():return 'BB'
    diff=price.diff().tail(7)
    rs=diff.clip(lower=0).mean()/max(-diff.clip(upper=0).mean(),np.finfo(float).eps)
    rsi=100-100/(1+rs)
    if a<0 and b<0:return 'H1+M15'
    if a<0 or (a==0 and b<0):
        if d*(rsi-50)<=-15:return 'reversao'
        return 'H1' if a<0 else 'M15'
    return 'alinhado'
def accept(r):return r in ('alinhado','reversao')
rows=[]
for i,line in enumerate(logs):
    match=re.search(pattern,line)
    if not match:continue
    side,ai,score,tech,strength,regime,conf=match.groups()
    stamp=epoch(line[:19])
    t=stamp//300*300
    messages='\n'.join(x for x in logs[i+1:i+18] if x.startswith(line[:16]) and '[EURUSD]' in x)
    stage='Head Trader' if stamp>=head else 'Bull vs Bear' if stamp>=bull else 'Veto rede' if stamp>=veto else 'Inicial'
    label=outcome(messages) if side!='NEUTRAL' else 'neutro'
    r=dict(t=t,local=line[:19],stage=stage,side=side,ai=ai,score=float(score),tech=tech,strength=float(strength),
           regime=regime,conf=float(conf),label=label)
    if 'Níveis de risco' in messages:r['rr']=float(re.search(r'RR=([.\d]+)',messages)[1])
    if label in ('qualidade','executada','RR','Head Trader'):
        d=1 if side=='BUY' else -1
        r['partial']=quality(d,t,True)
        r['closed']=quality(d,t,False)
        r['approved']=label!='qualidade'
        r['changed']=accept(r['closed'])!=r['approved']
        r['match']=accept(r['partial'])==r['approved']
    if side!='NEUTRAL':
        r['aligned']=ai==tech==side
    rows.append(r)
s=pd.DataFrame(rows)
assert len(s)==len([x for x in logs if 'Candidato Forex 137cf7639253' in x and 'Sinal:' in x])
print('duplicated',s.t.duplicated().sum(),len(s),s.local.iloc[0],s.local.iloc[-1],clock(j['at']))
s=s.drop_duplicates('t',keep='first').set_index('t')
cooldown={x[:16] for x in logs if 'Intervalo entre operações' in x}
reviews=s[s.local.str[:16].isin(cooldown)]
assert reviews.label.isin(['neutro','outro']).all()
s=s.drop(reviews.index)
assert not (s.label=='outro').any()
s['on_time']=[epoch(r.local)-t<60 for t,r in s.iterrows()]
print('reviews',len(reviews),'late',s.loc[~s.on_time,'local'].tolist())
print('quality',sum('contra H1' in x and 'insuficiente' in x for x in logs))
print(pd.crosstab(s.stage,s.label).to_string())
signals=s[s.side!='NEUTRAL']
print(pd.crosstab(signals.label,signals.side))
print(pd.crosstab(signals.label,signals.regime))
print(pd.crosstab(signals.label,signals.aligned))
print(pd.crosstab(s.partial,s.closed))
print(s[s.changed==True][['local','side','label','partial','closed','match']].to_string(index=False))
print('agreement',s.match.value_counts().to_dict())
print('RR by regime',s.groupby('regime').rr.agg(['min','max','count']))
print('other',signals[signals.label=='outro'].local.tolist())
assert s.index.is_unique
deals=[]
submits={a['attempt']:a for a in j['audit'] if a['event']=='submit'}
fills={a['deal']:submits[a['attempt']] for a in j['audit'] if a['event']=='result' and a.get('deal')}
for group in j['deals']:
    assert len(group)==2 and all(a['symbol']=='EURUSD' for a in group)
    a,b=group
    assert a['magic']==202603 and a['entry']==0 and b['entry']==1 and a['volume']==b['volume']==.1
    t=a['time']//300*300
    signal=s.loc[t]
    assert signal.label=='executada' and signal.side==('SELL' if a['type'] else 'BUY')
    d=1-2*a['type']
    net=sum(x[k] for x in group for k in ('profit','swap','commission','fee'))
    assert abs(net-d*(b['price']-a['price'])*10000)<.001
    submit=fills[a['ticket']]
    msg=next(x for x in logs if 'Ticket: '+str(a['position_id']) in x)
    stop,tp=map(float,re.search(r'SL: ([\d.]+) \| TP: ([\d.]+)',msg).groups())
    bars=m[(m.index>a['time'])&(m.index+60<=b['time'])].copy()
    ask=bars.s*.00001 if d<0 else 0
    fav=(bars.h if d>0 else bars.l)+ask
    adv=(bars.l if d>0 else bars.h)+ask
    deals.append(dict(opened=clock(a['time']),closed=clock(b['time']),side=signal.side,ai=signal.ai,tech=signal.tech,
      phase=signal.stage,regime=signal.regime,seconds=b['time']-a['time'],net=net,spread_pips=(submit['ask']-submit['bid'])*10000,
      planned_risk=abs(a['price']-stop)*10000,target=abs(tp-a['price'])*10000,
      best_m1=max(0,(d*(fav-a['price'])).max()*10000),worst_m1=min(0,(d*(adv-a['price'])).min()*10000)))
z=pd.DataFrame(deals).sort_values('opened').round(4)
assert len(z)==(s.label=='executada').sum()
z['cum_net']=z.net.cumsum()
z['dd']=z.cum_net.cummax().clip(lower=0)-z.cum_net
print(z.to_string(index=False))
print('net,dd,spread avg',z.net.sum(),z.dd.max(),z.spread_pips.mean())
print('AI + tech',pd.crosstab(s.ai,s.tech))
def returns(t,side,n,stress=False):
    # First M1 open strictly AFTER decision; spread proxy from last completed M1.
    a,b=t+60,t+60+n*60
    if b not in m.index or len(m.loc[t:b])!=n+2:return np.nan
    d=1 if side=='BUY' else -1
    gross=d*(m.at[b,'o']-m.at[a,'o'])*10000
    cost=max(.8,.1*m.at[t if d==1 else b-60,'s'])
    return gross-(1.5*cost+.4 if stress else cost)
for n in (5,15,30):
    for stress in (False,True):
        s[('alto' if stress else 'pips')+str(n)]=[returns(t,x.side,n,stress) if x.side!='NEUTRAL' and x.on_time else np.nan for t,x in s.iterrows()]
print(s.groupby('label')[['pips5','pips15','pips30']].agg(['count','mean']).round(3).to_string())
print('macro rejected',s[(s.label=='qualidade')].groupby(['closed','side'])[['pips5','pips15','pips30']].agg(['count','mean']).round(3).to_string())
s['next5']=[np.sign(f.at[t,'c']-f.at[t,'o']) if t in f.index else np.nan for t in s.index]
for name in ['ai','tech','side']:
    p=s[(s[name]!='NEUTRAL')&s.next5.isin([-1,1])&s.on_time]
    hits=(p[name].map({'BUY':1,'SELL':-1})==p.next5)
    print(name,len(p),hits.sum(),round(hits.mean(),4),p.groupby(name).size().to_dict())
print('final',pd.crosstab(s[s.stage=='Head Trader'].label,s.side))
print(s[s.stage=='Head Trader'].groupby('label')[['pips5','pips15','pips30','alto15']].mean())
print(s.groupby('label')[['alto15','pips15']].agg(['mean','median']))
print(s.query("label=='RR'")[['local','side','rr','pips15','alto15']])
print(s[s.side!='NEUTRAL'].groupby(['regime','side']).pips15.agg(['mean','size']))
print('votes',pd.crosstab(s.ai,s.tech))
for name,v in [('operacoes',z),('sinais',s.reset_index())]:
    v.to_csv(OUT/(name+'.csv'),encoding='utf-8-sig',float_format='%.5f',index=False)
