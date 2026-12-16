"""Independent CNN-GRU decision heads and XAUUSD regressors, offline only."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS

import numpy as np
import pandas as pd
if __package__:
    from .market_nn import encode, sigmoid
else:
    from market_nn import encode, sigmoid

HERE=Path(__file__).parent
DAY=86400
FX=('EURUSD','GBPUSD','USDJPY')
GOLD='XAUUSD'
TASKS=('entry','exit')
SPLIT=1796083200  # 2026-12-01 UTC


def forex_features(pack):
    # Same indicator code as the frozen engine, with no gateway available.
    sys.modules.setdefault('MetaTrader5',NS(**{'TIMEFRAME_'+k:i for i,k in enumerate(
        'M1 M5 M15 M30 H1 H4 D1 W1 MN1'.split())}))
    sys.modules.setdefault('config.config',NS(Settings=NS))
    from data_collector import DataPipeline
    frame=pd.DataFrame(pack['rows'],columns=pack['columns']).set_index('time')
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError('Time order')
    frame=frame.rename(columns={'real_volume':'volume'})
    pipe=DataPipeline.__new__(DataPipeline)
    pipe._cfg=NS()
    df=pipe.add_indicators(frame)
    cols='close high low volume atr rsi macd macd_hist bb_position stoch_k momentum'.split()
    values=df[cols].astype('float32')
    low=values.rolling(481).min().to_numpy(dtype=np.float32)
    span=values.rolling(481).max().to_numpy(dtype=np.float32)-low
    windows=np.lib.stride_tricks.sliding_window_view(values.to_numpy(),60,axis=0).transpose(0,2,1)
    return df,low,span,windows


def forex_rows(symbol,pack,old):
    df,low,span,windows=forex_features(pack)
    times=df.index.to_numpy()
    prices=df[['open','close','spread']].to_numpy()
    known={r[0] for r in old}
    # Input ends at t-300. The spread is also shifted by a full candle.
    idx=[i for i in range(480,len(times)-1) if times[i+1]-times[i]==300 and
         times[i+1] not in known and prices[i,2]>0 and times[i+1]%DAY!=22*3600-300]
    if not idx:
        return old
    rows=list(old)
    with np.load(HERE/'encoder.npz',allow_pickle=False) as f:
        weights=dict(f)
    for start in range(0,len(idx),64):
        ix=np.asarray(idx[start:start+64])
        block=windows[ix-59]-low[ix,None,:]
        scale=span[ix,None,:]
        x=np.divide(block,scale,out=np.zeros_like(block),where=scale!=0)
        hidden,pred=encode(x,weights)
        if not np.isfinite(hidden).all() or not np.isfinite(pred).all():
            raise ValueError('Invalid embedding')
        for i,h,p in zip(ix,hidden,pred):
            o,c,_=prices[i+1]
            point=.001 if symbol=='USDJPY' else .00001
            conversion=1000/(c if symbol=='USDJPY' else 1.)
            spread=prices[i,2]
            base=(spread+6)*point*conversion
            stress=(1.5*(spread+6)+4)*point*conversion+.06
            rows.append([int(times[i+1]),h.tolist(),float(p),float((c-o)*conversion),base,stress])
    return sorted(rows,key=lambda r:r[0])[-18000:]


def fit_head(rows):
    h=np.array([r[1] for r in rows])
    x=np.column_stack([h,np.ones(len(h))])
    y=np.array([r[3]>0 for r in rows],float)
    mask=np.array([r[3]!=0 for r in rows])
    if mask.sum()<2000 or min(y.sum(),mask.sum()-y.sum())<500:
        raise ValueError('Insufficient history')
    weights=np.exp2(np.linspace(-2,0,len(y)))*mask
    for label in (0,1):
        weights[y==label]*=.5/weights[y==label].sum()
    beta=np.zeros(x.shape[1])
    penalty=np.diag([.001]*h.shape[1]+[.00001])
    for _ in range(14):
        p=sigmoid(x@beta)
        grad=x.T@(weights*(p-y))+penalty@beta
        hess=x.T@((weights*p*(1-p))[:,None]*x)+penalty
        step=np.linalg.solve(hess,grad)
        beta-=step
        if np.linalg.norm(step)<1e-7:
            break
    if not np.isfinite(beta).all():
        raise ValueError('Invalid weights')
    return beta.tolist()


def forex_eval(rows,model):
    results=[]
    for t,h,p,delta,base,stress in rows:
        candidate=float(sigmoid(np.dot(h,model[:-1])+model[-1]))
        def direction(prob):
            return 1 if prob>.53 else -1 if prob<.47 else 0
        a,b=direction(p),direction(candidate)
        results.append((t,a,b,delta,base,stress))
    out={}
    for name,k in [('base',4),('stress',5)]:
        out[name]=compare([(r[0],r[1],r[2],r[1]*r[3]-abs(r[1])*r[k],
                             r[2]*r[3]-abs(r[2])*r[k]) for r in results])
    return out


def compare(rows):
    result={'cases':len(rows),'changed':sum(r[1]!=r[2] for r in rows)}
    for i,name in [(1,'control'),(2,'candidate')]:
        pnl=np.cumsum([0.]+[r[i+2] for r in rows])
        dd=(np.maximum.accumulate(pnl)-pnl).max()
        result[name]=dict(n=sum(bool(r[i]) for r in rows),net=round(float(pnl[-1]),4),dd=round(float(dd),4))
    return result


def live_gold(records,bars,now,old):
    from ai_demo import reference
    pos={int(r[0]):tuple(r[1:5]) for r in bars['rows']}
    rows=list(old)
    seen={(r[0],r[2]) for r in rows}
    fills={}
    for stamp,event,detail in records:
        if event=='fill':
            fills[detail['ticket']]=detail
            continue
        if event not in ('entry','review'):
            continue
        task='entry' if event=='entry' else 'exit'
        if task=='entry':
            at=detail['bar']
            start=at
            args=detail
            extra={}
            volume=detail['volume']
        else:
            fill=fills.get(detail['ticket'])
            if not fill:
                continue
            start=fill['bar']
            at=start+detail['age']
            volume=fill['volume']
            args=dict(bar=start,side='BUY' if detail['features'][36]==1 else 'SELL',
                      bid=0,ask=fill['spread'])
            extra=dict(fill=fill,after=at)
        if (at,task) in seen or start+3600>now or not at<=stamp<at+60:
            continue
        ref=reference(args,pos,now,**extra)
        if ref['status']!='closed':
            continue
        x=detail['features']
        if len(x)!=43 or not np.isfinite(x).all():
            raise ValueError('Gold feature mismatch')
        risk=float(np.exp(x[39])*volume*100)
        net=ref['net']
        target=net if task=='entry' else detail['estimate']-net
        # Stress is an extra friction charge on the same simulated price path.
        surcharge=volume*(100*(.5*(args['ask']-args['bid'])+.06)+6)
        for name,fee in [('base',0),('stress',surcharge)]:
            label=(target-fee if task=='entry' else target)/risk
            rows.append([at,start+3600,task,name,x,label,risk,net-fee,detail.get('allowed')])
        seen.add((at,task))
    return sorted(rows,key=lambda r:r[0])


def gold_fit(rows,task):
    import xgboost as xgb
    pool=[r for r in rows if r[2]==task and r[3]=='stress']
    if len(pool)<150:
        raise ValueError('Insufficient gold data')
    x=np.asarray([r[4] for r in pool],np.float32)
    y=np.asarray([r[5] for r in pool])
    age=(pool[-1][0]-np.asarray([r[0] for r in pool]))/DAY
    w=np.exp2(-age/60)
    matrix=xgb.DMatrix(x,label=y,weight=w/w.mean(),nthread=1)
    model=xgb.train(dict(objective='reg:squarederror',tree_method='hist',max_depth=2,
                         min_child_weight=20,eta=.04,seed=731,nthread=1),matrix,60)
    return bytes(model.save_raw(raw_format='json')).decode()


def gold_eval(rows,task,raw):
    import xgboost as xgb
    scores=[]
    for payload in [(HERE/(task+'.json')).read_bytes(),raw.encode()]:
        model=xgb.Booster({'nthread':1})
        model.load_model(bytearray(payload))
        scores.append(model)
    out={}
    for scenario in ('base','stress'):
        samples=[r for r in rows if r[2]==task and r[3]==scenario]
        values=[]
        if samples:
            x=np.array([r[4] for r in samples],dtype=np.float32)
            decisions=[model.inplace_predict(x)>0 for model in scores]
            for r,a,b in zip(samples,*decisions):
                def pnl(yes):
                    if task=='entry':
                        return r[7] if yes else 0.
                    return r[7]+r[5]*r[6] if yes else r[7]
                values.append((r[0],bool(a),bool(b),pnl(a),pnl(b)))
        out[scenario]=compare(values)
    return out


def basic(rows,task,model):
    return forex_eval(rows,model) if task=='direction' else gold_eval(rows,task,model)


def check(metrics,completed,task):
    if not completed:
        return 'collecting'
    if set(metrics)!={'base','stress'}:
        return 'insufficient'
    minimum=500 if task=='direction' else 20
    for pair in metrics.values():
        if pair['cases']<minimum or pair['changed']<3 or pair['candidate']['n']<5:
            return 'insufficient'
    for pair in metrics.values():
        a,b=pair['control'],pair['candidate']
        if not np.isfinite([a['net'],a['dd'],b['net'],b['dd']]).all():
            return 'insufficient'
        if b['net']<=max(0,a['net']) or b['dd']>a['dd']:
            return 'rejected'
    return 'review'


def cause(rows,task,last,now):
    if task=='direction':
        current=[(t,p,delta,fee) for t,h,p,delta,fee,_ in rows[-1000:] if p>.53 or p<.47]
        net=[(t,(1 if p>.53 else -1)*delta-fee) for t,p,delta,fee in current]
    else:
        net=[(r[0],r[7]) for r in rows if r[2]=='entry' and r[3]=='base' and r[8]]
    recent=[n for t,n in net if t>=last]
    if now-last>=3*DAY and len(recent)>=15 and np.mean(recent[-5:])<min(0,np.mean(recent[-15:-5])):
        return 'decline'
    if now-last>=3*DAY and len(recent)>=3 and max(recent[-3:])<0:
        return 'losses'
    if now-last>=7*DAY and any(r[0]>=last for r in rows):
        return 'weekly'
    return None


def run(data):
    symbol=data['symbol']
    now=data['now']
    state=data['state']
    if state['symbol']!=symbol or symbol not in (*FX,GOLD):
        raise ValueError('Wrong symbol')
    is_gold=symbol==GOLD
    previous=state['rows']
    if is_gold:
        live=live_gold(data['audit'],data['pack'],now,previous)
        archive=json.loads((HERE/'gold.json').read_bytes())
        # Checkpoint is trained on all mature examples, including December.
        rows=sorted(archive+live,key=lambda r:r[0])
        tasks=TASKS
    else:
        live=forex_rows(symbol,data['pack'],previous)
        rows=live
        tasks=('direction',)
    if not is_gold and previous and live[-1][0]<previous[-1][0]:
        raise ValueError('Stale data')
    if state['models'] and data['pack']['rows'][0][0]+(3600 if is_gold else 500*300)>state['at']:
        for item in state['models']:
            if not item.get('done'):
                item['gap']=True
    state['rows']=live
    models=state['models']
    last=models[-1]['created'] if models else 0
    reason=cause(live,tasks[0],last,now) if models else 'initial'
    if reason:
        if not is_gold and len(rows)<4000:
            raise ValueError('Short Forex series')
        weights,counts={},{}
        pilot={}
        for task in tasks:
            if is_gold:
                train=[r for r in rows if r[1]<SPLIT]
                hold=[r for r in rows if r[0]>=SPLIT and r[0]<1797292800]
                weights[task]=gold_fit(rows,task)
                counts[task]=sum(r[2]==task and r[3]=='stress' for r in rows)
                if not models:
                    pilot[task]=gold_eval(hold,task,gold_fit(train,task))
            else:
                weights[task]=fit_head(rows[-8000:])
                counts[task]=sum(r[3]!=0 for r in rows[-8000:])
                if not models:
                    split=int(.8*len(rows))
                    pilot[task]=forex_eval(rows[split:],fit_head(rows[:split-510]))
        if pilot:
            state['pilot']=pilot
        models.append(dict(symbol=symbol,created=now,reason=reason,weights=weights,counts=counts))
    # The supervisor stamps new artifacts after the training process has exited.
    for item in models:
        if 'first' not in item or item.get('done'):
            continue
        if item['symbol']!=symbol or signature(item)!=item['id']:
            raise ValueError('Candidate mismatch')
        first=item['first']
        end=first+14*DAY
        test=[r for r in live if first<=r[0]<end]
        item['done']=now>=end+3600
        item['results']={}
        for task in tasks:
            metrics=basic(test,task,item['weights'][task])
            status=check(metrics,item['done'],task)
            if item.get('gap'):
                status='gap'
            item['results'][task]=dict(metrics=metrics,status=status)
    return state


def signature(item):
    fields={k:item[k] for k in ('symbol','created','weights','first')}
    return sha256(json.dumps(fields,sort_keys=True,allow_nan=False).encode()).hexdigest()


if __name__=='__main__':
    print(json.dumps(run(json.load(sys.stdin)),allow_nan=False,separators=(',',':')))
