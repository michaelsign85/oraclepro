"""Gen 5.19. Offline comparison. Run gen519_features.py first on the same archive."""
import numpy as np
import pandas as pd
import btc_stop_compare as ref
from gen519_features import OUT


class Oracle:
    def __init__(self,name,tech,boundary,vote):
        self.name=name
        self.tech=tech
        self.boundary=boundary
        self.vote=vote
        self.checked=set()

    def position(self,start,side,atr,entry,qty):
        return Position(self,start,side,atr if self.name.startswith('D') else 0.,entry,qty)


class Position:
    """Replay BE, trail, BB, SPM, early exit and AIRA on the F bracket and time budget."""
    def __init__(self,policy,start,side,floor,entry,qty):
        self.policy=policy
        self.start=start
        self.side=side
        self.floor=floor
        self.entry=entry
        self.qty=qty
        self.touched=self.beyond=False

    def check(self,j,ts,price,minimum):
        p=self.policy
        a20,a14,c,hi,lo,upper,lower,r,r0,ema,h,h0,tech,strength,ri,ri0,h2=p.tech[j]
        a14=max(a14,self.floor)
        a20=max(a20,self.floor)
        age=ts-self.start
        s=self.side
        buy=s==1
        g=s*(price-self.entry)
        profit=g*self.qty
        lock=-np.inf
        if g>=max(.7*a20,minimum+.002):
            lock=0.
        step=max(.25*a20,minimum)
        trigger=max(a20,minimum+step)
        if g>=trigger:
            ratio=g/trigger
            step=max(minimum,step*(.5 if ratio>=2.5 else .7 if ratio>=1.5 else 1.))
            pct=min(.85,.4+(ratio-1)*.15)
            lock=max(lock,min(g-minimum,max(g-step,g*pct)))

        if age>=600 and g>=.5*a14:
            edge=upper if buy else lower
            self.touched |= (hi>=upper if buy else lo<=lower)
            self.beyond |= s*(c-edge)>0
            if self.touched and (s*(c-edge)<0 or (self.beyond and c==edge)):
                return None,'band'

        if g<=0 and age>=600 and -g>=.30*a14 and not (abs(ema)/c<.0003 and 40<=r<=60):
            adverse=(r<35 and r<r0-2) if buy else (r>65 and r>r0+2)
            signals=sum([adverse,s*h<s*h0<0,s*ema<0])
            if (-g>=.70*a14 and signals>=1) or (-g>=(.55 if age>=1200 else .60)*a14 and signals>=2):
                return None,'loss_cut'
        if .70*a14<=g<a14:
            if buy:
                reverse=(r>70 and r<r0-3) or (h<h0<0 and r>60) or (ema<0 and r<45)
            else:
                reverse=(r<30 and r>r0+3) or (h>h0>0 and r<40) or (ema>0 and r>55)
            if reverse:
                return None,'momentum'
            if g>=.80*a14:
                lock=max(lock,min(.35*g,g-minimum))

        if age>=600:
            if p.boundary[j]:
                if p.vote is not None and j not in p.checked:
                    p.checked.add(j)
                    if p.vote[j]==-s and abs(profit)>.50:
                        return None,'aira'
            else:
                if tech==-s and strength>=.45:
                    if profit>0 or (profit< -3 and strength>=.60):
                        return None,'reversal'
                elif profit>1 and ((hi>=upper and ri>=70) if buy else (lo<=lower and ri<=30)):
                    return None,'exhaustion'
                if profit>=3:
                    fading=(ri<ri0 and ri<55) if buy else (ri>ri0 and ri>45)
                    warnings=sum([fading,s*h<s*h2 and s*h<0,tech==-s and strength>=.20])
                    if warnings>=(2 if profit>=5 else 3):
                        return None,'profit_guard'
        return (None if lock==-np.inf else self.entry+s*lock),None


def fixed_entries(rows,events,t,q,tape,features,boundary,votes):
    """Same signals, volumes and balance as A. Ignore freed capacity and re-entry."""
    signals={s:(side,atr) for s,side,atr in events}
    quotes=q.tolist()
    spec=ref.NS(**tape.spec)
    modes={'A':'old','B':'new',**{k:Oracle(k,features,boundary,votes) for k in ('C','D')}}
    for r in rows.itertuples():
        side,atr=signals[r.at]
        view=ref.replace(tape,reserved=r.reserved,risk_rate=r.risk_rate,exposure_limit=r.limit)
        result=dict(year=r.year,at=pd.Timestamp(r.at,unit='s',tz='UTC'),qty=r.qty,side=side)
        for label,mode in modes.items():
            a=ref.trade(view,spec,t,q,quotes,r.at,side,atr,r.balance,
                        ref.TEST if r.year==2025 else ref.UNTIL,mode,0,r.qty)
            assert abs(a['entry']-r.entry)<1e-7
            if label=='A':
                assert abs(a['net']-r.net)<1e-7 and a['close']==r.close
            result[label]=a['net']
            result[label+'_cost']=a['cost']
            result[label+'_reason']=a['reason']
            result[label+'_gap']=a['max_gap']
        yield result


def main(paired_only=False):
    spec,h,events,ctx=ref.inputs()
    data=ref.read_ticks(sorted(ref.WORK.glob('gen519-deriv10s*.txt')))
    t=data[:,0]
    raw=data[:,2:]/1000
    tech=np.load(OUT/'technical.npy')
    net=np.load(OUT/'network.npz')
    assert np.array_equal(t,net['t']) and np.array_equal(raw[:,0],tech[:,2])
    boundary=np.zeros(len(t),bool)
    boundary[net['starts']]=True
    before=pd.read_csv(ref.OUT/'summary.csv')
    summary,books,pairs=[],[],[]
    for y in [2025,2026]:
        idx=t<ref.TEST if y==2025 else t>=ref.TEST
        features=tech[idx].tolist()
        for case,delay in [('base',0),('stress',0),('base',10)]:
            if paired_only and (delay or case!='base'):
                continue
            q=raw[idx].copy()
            if case=='stress':
                q[:,4:]=np.maximum(q[:,4:],q[:,:4]+25.)
            tape=ref.gen5.Market.make(h,spec,3600,case=='stress')
            for label in ['A','B','C','D','C0','D0']:
                if paired_only and label!='A':
                    continue
                mode={'A':'old','B':'new'}.get(label)
                if mode is None:
                    mode=Oracle(label,features,boundary[idx],None if label.endswith('0') else net['aira'][idx])
                result,book=ref.run(y,mode,case,t[idx],q,events,ctx,tape,delay)
                if label in ['A','B']:
                    old=before.query('year==@y and mode==@mode and case==@case and delay==@delay').iloc[0]
                    assert all(result[k]==old[k] for k in ['n','buy','net','cost','dd','dd_pct'])
                result['mode']=label
                book['mode']=label
                if label=='A' and case=='base' and not delay:
                    pairs.extend(fixed_entries(book,events,t[idx],q,tape,features,boundary[idx],net['aira'][idx]))
                print(y,case,delay,label,result['n'],result['net'],result['cost'],result['dd_pct'],flush=True)
                summary.append(result)
                books.append(book)
        del features,mode
    pd.DataFrame(pairs).to_csv(OUT/'paired.csv',index=False,float_format='%.8f')
    if paired_only:
        return
    trades=pd.concat(books,ignore_index=True)
    for col in ('at','close'):
        trades[col]=pd.to_datetime(trades[col],unit='s',utc=True)
    trades.to_csv(OUT/'trades.csv',index=False,float_format='%.8f')
    pd.DataFrame(summary).to_csv(OUT/'summary.csv',index=False)


if __name__=='__main__':
    import sys
    main('--paired-only' in sys.argv)
