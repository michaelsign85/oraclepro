"""Pinned M5 strategy for XAUUSD on the authorized demo only."""
from datetime import datetime
import math
import time
import pandas as pd
import numpy as np
from modules.gold_xgb import GoldDemo, Trees, LOG

VERSION='Gen1.14-F30-075'
WEIGHTS={
    'original-entry':'f43d39f4a5de21688fa1db8574ba0715ca92ec8ce6376b526f401722c7950bbb',
    'original-exit':'e1cbd7543fb428de0cb29db0325243675edecca84aa2ad467e2b891762c6ab89',
    'breakout-entry':'1bb02ffba5070cd91ffe6ffc3ed92b5816ba185ef1db26dbb966aa0498c6bf98',
    'breakout-exit':'a2113a00b0cb63e370d777f32d22e906e15bde678e7ce66b3eeb568e1e00fe33',
}
profile=dict(bb_block_buy_pct=.82,bb_block_sell_pct=.18,trend_threshold=.12,ranging_confidence=.42)

def ema(x,n,w):
    # Last EMA calculated over a finite window of w bars, adjust=False.
    a=2/(n+1)
    c=x.ewm(span=n,adjust=False).mean()
    return c+(1-a)**(w-1)*(x-c).shift(w-1)

def trend(b):
    c=b.c
    a=c.ewm(span=21,adjust=False).mean().iloc[-1]
    z=c.ewm(span=55,adjust=False).mean().iloc[-1]
    return 1 if c.iloc[-1]>a>z else -1 if c.iloc[-1]<a<z else 0

def adx(b):
    def smooth(x):
        return x.ewm(alpha=1/14,adjust=False,min_periods=14).mean()
    up=b.h.diff()
    down=-b.l.diff()
    p=smooth(up.where((up>down)&(up>0),0.))
    n=smooth(down.where((down>up)&(down>0),0.))
    return smooth(100*(p-n).abs()/(p+n))

def signal(f,q,h,select):
    # All indexes are UTC bar opens in seconds, excluding the forming bar.
    t=int(f.index[-1])+300
    if t%86400<600 or t%86400>85800 or 20<=t//3600%24<23:
        return None,'Fora da janela UTC'
    for frame,step in ((f,300),(q,900),(h,3600)):
        if (len(frame)<250 or not frame.index.is_monotonic_increasing or not frame.index.is_unique
                or frame.index[-1]+step!=t//step*step or (frame.index%step!=0).any()
                or not np.isfinite(frame[['o','h','l','c']]).all().all()):
            return None,'Histórico incompleto ou fora de sincronia'
    if t-f.index[-13]!=3900:
        return None,'Lacuna nas M5'
    direction=trend(h)
    if direction==1:
        a=adx(h).iloc[-1]
        if not math.isfinite(a) or 20<=a<25:
            return None,f'BUY bloqueado pelo ADX H1 {a:.1f}'
        top=f.h.iloc[-22:-2].max()
        if t-f.index[-22]!=22*300 or f.c.iloc[-2:].min()<=top:
            return None,'H1 em alta, sem rompimento confirmado'
        if not (f.v.iloc[-2]>f.v.iloc[-22:-2].mean() and adx(f).diff().iloc[-2]>0):
            return None,'Rompimento sem volume ou ADX crescente'
        width=(np.maximum(f.h,f.c.shift())-np.minimum(f.l,f.c.shift())).tail(14).mean()
        return ('BUY','BREAK_F',round(2*width,2),round(3*width,2)),f'Rompimento F · ADX H1 {a:.1f}'
    if direction!=-1 or trend(q)!=-1:
        return None,'Sem alta H1 ou baixa conjunta M15/H1'
    c=f.c
    u,b,l=[ema(c,n,200) for n in (8,21,55)]
    slow=100*(b-l)/l
    fast=100*(u-b)/b
    slope=u-u.shift(3)
    dc=c.diff()
    gain=dc.clip(lower=0).rolling(7).mean()
    loss=(-dc).clip(lower=0).rolling(7).mean()
    rsi=100-100/(1+gain/loss.replace(0,np.finfo(float).eps))
    mid=c.rolling(20).mean()
    bb=(.5+(c-mid)/(4*c.rolling(20).std().replace(0,np.nan))).fillna(.5)
    lo=f.l.rolling(14).min()
    k=((c-lo)*100/(f.h.rolling(14).max()-lo).replace(0,np.nan)).rolling(3).mean().fillna(50)
    macd=u-b
    hist=macd-macd.ewm(span=5,adjust=False).mean()
    step=hist.diff()
    mom=(c-c.shift(10))*100/c.shift(10)
    def vote(sign):
        r=rsi if sign>0 else 100-rsi
        return (np.select([(sign*fast>.008)&(sign*slope>0),sign*fast>0],[.30,.15])
            +.15*(sign*slow>.003)+np.select([r<25,r<35],[.2,.1])
            +np.select([(hist*sign>0)&(step*sign>0),hist*sign>0],[.2,.08])
            +.1*((k<20) if sign>0 else (k>80))+.05*(sign*mom>.05)+.1*((bb<.2) if sign>0 else (bb>.8)))
    net=vote(1)-vote(-1)
    valid=((net>.1)&(bb<=profile['bb_block_buy_pct']))|((net<-.1)&(bb>=profile['bb_block_sell_pct']))
    conf=abs(net)*.8
    ranging=(ema(c,8,50)-ema(c,21,50)).abs()<=c.rolling(50).std()*profile['trend_threshold']
    conf=conf.mask(ranging&(abs(net)>=.25)&(conf<profile['ranging_confidence']),profile['ranging_confidence'])
    atr=(np.maximum(f.h,c.shift())-np.minimum(f.l,c.shift())).rolling(14).mean()
    hr=h.h-h.l
    a,z=ema(h.c,21,100),ema(h.c,55,100)
    strong=abs(a-z)/h.c>.0005
    regime=pd.Series(np.select([hr.rolling(14).mean()>2*hr.rolling(50).mean(),
        (h.c>a)&(a>z)&strong,(h.c<a)&(a<z)&strong],['HIGH_VOLATILITY','TREND_UP','TREND_DOWN'],'RANGE'),index=h.index)
    regime.iloc[:99]=None
    ind=pd.DataFrame(dict(price=c,ema8=u,ema21=b,ema55=l,rsi=rsi.mask((gain+loss)==0,50),atr=atr,
                         macd_hist=hist,macd_hist_prev=hist.shift(),bb_position=bb))

    distance=(c.iloc[-1]-f.l.tail(30).min())/atr.iloc[-1]
    if not np.isfinite(distance) or distance<=.75:
        return None,f'SELL a {distance:.2f} ATR da mínima de 30 M5'
    if not valid.iloc[-1] or conf.iloc[-1]<.20:
        return None,'SELL sem força técnica'
    side=('BUY' if net.iloc[-1]>0 else 'SELL') if conf.iloc[-1]>=.40 else None
    reg=regime.iloc[-1]
    strategy,action,_=select(reg,ind.iloc[-1].to_dict(),side)
    if action!='SELL':
        return None,'Sem configuração de venda'
    stop=2*atr.iloc[-1]*(1.2 if reg=='HIGH_VOLATILITY' else 1)*(.8 if strategy=='RANGE_BOUNCE' else 1)
    tp=3*atr.iloc[-1]*(.7 if strategy=='RANGE_BOUNCE' else 1)
    return ('SELL',strategy,round(stop,2),round(tp,2)),f'Baixa M15/H1 · mínima a {distance:.2f} ATR'

def compact(df):
    b=df.rename(columns=dict(open='o',high='h',low='l',close='c',tick_volume='v'))[['o','h','l','c','v']].copy()
    b.index=pd.Index([int(i.value//10**9) for i in b.index])
    return b

class Gold114(GoldDemo):
    def __init__(self,root,state,broker,magic):
        self.broker,self.magic=broker,magic
        self.demo()
        self.version=VERSION
        self.reference=self.reference_exit=None
        self.weights={k:Trees(root/(k+'.json'),k,pins=WEIGHTS) for k in WEIGHTS}
        self.storage(state,False)
        LOG.info('[XAUUSD] Gen 1.14 ativa | 1.5 F | SELL 30 M5 > 0,75 ATR | somente demo')

    def decide(self,engine,df):
        from modules.automatic_gold import AutomaticGoldDecision as Decision
        self.demo()
        now=int(time.time())
        t=now//300*300
        def outside(reason):
            return Decision(False,blockReason=reason)
        if now-t>45 or not 1790812800<=t<1798761600:
            return outside('Fora da janela de decisão ou de validade dos modelos')
        if engine._rollover_block() or engine._check_cooldown() or engine._check_spread_filter():
            return outside('Rollover, intervalo ou spread')
        event=engine._calendar_block(datetime.utcnow())
        if event:
            return outside(event)
        if self.db.execute('SELECT 1 FROM fills WHERE start>? OR (version=? AND net IS NULL) LIMIT 1',(t-900,VERSION)).fetchone():
            return outside('Intervalo ou posição em conciliação')
        def read(tf):
            return compact(engine.dc.fetch_ohlcv('XAUUSD',tf,bars=500,closed_only=True))
        plan,why=signal(compact(df),read('M15'),read('H1'),engine._select_strategy)
        if not plan:
            return outside(why)
        side,name,st,tp=plan
        tick=self.broker.symbol_info_tick('XAUUSD')
        if not tick or st<=tick.ask-tick.bid or not 0<tick.ask-tick.bid<=.4500001:
            return outside('Spread ou stop inválido')
        quote=tick.ask if side=='BUY' else tick.bid
        sg=1 if side=='BUY' else -1
        self.risk_pct=min(.50,engine.ag_cfg.riskPerTradePct)
        lot=self.lots(st,engine.ag_cfg.maxLot)
        if lot<max(.01,engine.ag_cfg.minLot):
            return outside('Risco insuficiente para o lote mínimo')
        LOG.info('[XAUUSD] Gen 1.14 | Sinal: %s | %s | lote %.2f',side,why,lot)
        return Decision(True,selectedStrategy=name,direction=side,entryReason=why,recommendedLot=lot,
                        stopLoss=round(quote-sg*st,2),takeProfit=round(quote+sg*tp,2))

    def lots(self,width,cap):
        a=self.broker.account_info()
        budget=min(a.equity,a.balance)*self.risk_pct/100
        return math.floor(min(budget/(width+.04),100,cap*100))/100

    def proposal(self,frame,decision,tick):
        self.demo()
        info=self.broker.symbol_info('XAUUSD')
        width=abs((tick.ask if decision.direction=='BUY' else tick.bid)-decision.stopLoss)
        now=int(time.time())
        positions=self.broker.positions_get(symbol='XAUUSD')
        if (positions is None or len(positions) or not info or info.volume_step!=.01 or info.volume_min!=.01
                or now%300>45 or not 0<tick.ask-tick.bid<=.4500001
                or decision.recommendedLot>self.lots(width,1)):
            LOG.warning('[XAUUSD] Gen 1.14 | veto antes do envio por risco, exposição, contrato ou cotação')
            return None
        family='breakout' if decision.direction=='BUY' else 'original'
        self.entry=self.weights[family+'-entry']
        return super().proposal(frame,decision,tick)

    def managed(self,p):
        return (p.symbol=='XAUUSD' and p.magic==self.magic and
                self.db.execute('SELECT 1 FROM fills WHERE ticket=? AND version=? AND net IS NULL',
                                (getattr(p,'identifier',p.ticket),VERSION)).fetchone() is not None)

    def monitor(self,collector,executor):
        minute=int(time.time())//60*60
        if minute==self.last_minute:
            return
        self.demo()
        if not self.db.execute('SELECT 1 FROM fills WHERE version=? AND net IS NULL LIMIT 1',(VERSION,)).fetchone():
            self.last_minute=minute
            return
        positions=self.broker.positions_get(symbol='XAUUSD')
        if positions is None:
            return
        for p in positions:
            if not self.managed(p):
                continue
            ticket=getattr(p,'identifier',p.ticket)
            row=self.db.execute('SELECT * FROM fills WHERE ticket=?',(ticket,)).fetchone()
            if p.type!=(0 if row['sign']==1 else 1) or p.volume<=0:
                raise ValueError('Posição incompatível')
            self.exit=self.weights['breakout-exit' if p.type==0 else 'original-exit']
            age=minute-row['start']
            if age>=3600:
                result=executor.close_position(p.ticket,'XAUUSD')
                LOG.info('[XAUUSD] Gen 1.14 | saída por tempo #%s | MT5 %s',ticket,result.retcode)
                self.record('close_request',ticket=ticket,success=result.success,retcode=result.retcode)
                return
            if p.type==1 and age>=60:
                tick=self.broker.symbol_info_tick('XAUUSD')
                level=round(p.price_open-.02,2)
                if (tick and -2<=time.time()-tick.time<=15 and p.price_open-tick.ask>=.75*row['distance']
                        and tick.ask<level and p.sl>level):
                    ok=executor.modify_position(p.ticket,level,p.tp)
                    self.record('breakeven',ticket=ticket,sl=level,success=bool(ok))
                    LOG.info('[XAUUSD] Gen 1.14 | breakeven #%s | SL %.2f | confirmado=%s',ticket,level,ok)
        super().monitor(collector,executor)
