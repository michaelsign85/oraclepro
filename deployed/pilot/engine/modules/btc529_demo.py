"""Sell-only BTCUSD on Deriv Demo. Replay the pinned 529 rules in private state."""
import json
import logging
import math
import sqlite3
import sys
import time
from pathlib import Path

from .btc_demo import BitcoinDemo, SYM, HOUR

VERSION = 'c0d11baf4ce803a95beabfa5186ea8dd70b829122002d1fd6d7aaa29e02c5fae'
LABEL = 'Gen 5.29 ' + VERSION[:12]
TAG = 'Oracle_529_' + VERSION[:12]
LOG = logging.getLogger('oracle_pro.btc_demo')


def valid_quote(tick, at, sl, tp, qty, balance, ceiling, min_rr, now):
    risk = sl - tick.bid
    return (at <= now < at + 300 and -3 <= now-tick.time <= 15
            and 0 < tp < tick.bid < tick.ask < sl and 0.01 <= qty <= .10
            and risk >= 1.5*(tick.ask-tick.bid)
            and tick.bid-tp >= min_rr*risk
            and qty*(risk+.002) <= balance*min(.0075, ceiling)
            and qty*tick.ask <= balance*.50)


def candidate(state, at):
    if state['done'] or at >= state['until'] or state['stamp'] != at:
        return None
    view = state['views']['529']
    event, decision = state['hours'][-1], view['decisions'][-1]
    if event['at'] != at or decision['at'] != at or decision['decision'] != 'enter':
        return None
    pos = view['active']
    if not pos or pos['at'] != at or pos['side'] != -1:
        return None
    source = 'sell' if event['core'] else 'break_sell'
    if source == 'break_sell' and not (decision['enabled'] and decision['run'] <= -2):
        return None
    atr = event['core'] or event['br']
    if decision['source'] != source or not math.isfinite(atr) or atr <= 0:
        return None
    return source, atr, pos['qty']


class Demo529(BitcoinDemo):
    model_label = LABEL

    def __init__(self, broker, state, root):
        self.mt = broker
        lab = root/'gen529'
        sys.path.insert(0, str(lab))
        import study
        if (Path(study.__file__).resolve()!=lab.resolve()/'study.py'
                or Path(study.f.__file__).resolve()!=lab.resolve()/'frozen.py'
                or Path(study.f.gen5.__file__).resolve()!=lab.resolve()/'gen5.py'
                or study.identity()!=VERSION):
            raise ValueError('Código BTC 5.29 divergente')
        self.study = study
        self.path = state/'btc529-reference.json'
        self.db = sqlite3.connect(state/'btc-f-demo.sqlite3',timeout=1)
        self.db.row_factory = sqlite3.Row
        self.db.execute('CREATE TABLE IF NOT EXISTS stops529(ticket INTEGER PRIMARY KEY, bar INTEGER, best REAL)')
        self.account()
        if self.pending() and any(r['version']!=VERSION for r in self.pending()):
            raise RuntimeError('Conciliar BTC anterior antes da troca')
        snap = json.loads(self.path.read_bytes())
        if snap['version']!=VERSION or snap['done']:
            raise RuntimeError('Referência 529 inválida')
        self.last_hour = None
        LOG.info('[BTCUSD] %s ativa | SELL H1 | 0,75%% máx. | BE 0,35R e trailing 0,75R M15',LABEL)

    def managed(self, p):
        return (p.symbol==SYM and p.magic==202603 and p.comment==TAG and p.type==1
                and any(r['ticket']==getattr(p,'identifier',p.ticket) and r['version']==VERSION
                        for r in self.pending()))

    def frame(self):
        return self.mt.rpc('copy_rates_from_pos',SYM,16385,0,800)

    def advance(self, at):
        old = json.loads(self.path.read_bytes())
        if at >= old['until'] or old['version']!=VERSION or old['stamp']>int(time.time())//900*900:
            raise ValueError('Revalidar referência BTC 5.29')
        spec = self.mt.rpc('symbol_info',SYM)
        h = self.frame()
        m = self.mt.rpc('copy_rates_from_pos',SYM,15,0,160)
        tick = self.quote()
        now = int(time.time())
        if now//HOUR*HOUR!=at:
            raise ValueError('Virada de hora')
        data = dict(spec={k:spec[k] for k in old['spec']},h=h,m=m,
                    tick=dict(time=tick.time,bid=tick.bid,ask=tick.ask),now=now)
        current = self.study.advance(old,data,VERSION)
        self.study.write(self.path,current)
        return current, h, spec

    def enter(self, settings, executor):
        now = int(time.time())
        at = now//HOUR*HOUR
        if self.last_hour==at:
            return False
        self.account()
        if settings.trading.magic_number!=202603 or settings.trading.timeframe!='M5':
            raise ValueError('Perfil incompatível')
        if self.db.execute('SELECT 1 FROM signals WHERE at=?',(at,)).fetchone():
            self.last_hour=at
            LOG.info('[BTCUSD] Gen 5.29 | H1 já avaliada, aguardando próxima hora')
            return False
        state,h,spec = self.advance(at)
        event=state['views']['529']['decisions'][-1]
        choice=candidate(state,at) if now-at<300 else None
        reason=event['decision'] if now-at<300 else 'fora da janela H1'
        with self.db:
            self.db.execute('INSERT INTO signals(at,version,event,outcome) VALUES(?,?,?,?)',
                            (at,VERSION,json.dumps(event,allow_nan=False),reason))
        self.last_hour=at
        LOG.info('[BTCUSD] Gen 5.29 | %s | decisão=%s | origem=%s | sequência 5.24=%s',
                 'SELL' if choice else 'NEUTRAL',reason,event.get('source'),event.get('run'))
        if not choice:
            return False
        source,atr,cap=choice
        head=getattr(executor,'head_trader',None)
        if not head or not getattr(executor,'bull_bear',None):
            raise RuntimeError('Controles centrais ausentes')
        head.observe(SYM,'SELL',at,LABEL,'SELL H1' if source=='sell' else 'Rompimento complementar 5.29')
        if self.mt.positions_get(symbol=SYM) not in ([],()) or self.pending():
            LOG.info('[BTCUSD] 5.29 bloqueada por posição ou conciliação')
            return False
        account=self.account()
        balance=min(account.equity,account.balance)
        if not 0 < balance < 1e9:
            raise ValueError('Capital inválido')
        f=self.study.f
        tape=f.gen5.Market.make(f.gen5.read_frame(h,HOUR),spec,HOUR,False)
        closed=self.db.execute('SELECT closed,at,net FROM signals WHERE version=? AND closed<? ORDER BY closed,at',(VERSION,at)).fetchall()
        budget=f.Counter('RECOVER',({at:-1},{}))(at,closed)
        tape.risk_rate=min(.0075,budget.risk,settings.risk.max_risk_per_trade_pct/100)
        tape.exposure_limit=min(.50,budget.limit)
        q=self.quote()
        bracket=tape.bracket(q.bid,-1,q.ask-q.bid,atr,balance)
        if not bracket:
            LOG.info('[BTCUSD] 5.29 sem lote elegível')
            return False
        _,sl,tp,size,_=bracket
        qty=math.floor(min(size,cap,.10,settings.trading.lot_size)*100+1e-8)/100
        def gate(tick):
            return valid_quote(tick,at,sl,tp,qty,balance,tape.risk_rate,
                               settings.ai.signal_thresholds.min_rr,time.time())
        if not gate(q):
            LOG.info('[BTCUSD] 5.29 bloqueada por risco, spread, lote ou validade')
            return False
        order=executor.open_position('SELL',volume=qty,sl=sl,tp=tp,comment=TAG,symbol=SYM,entry_gate=gate)
        if not order.success:
            LOG.warning('[BTCUSD] 5.29 sem execução confirmada | código=%s',order.retcode)
            return False
        with self.db:
            self.db.execute('UPDATE signals SET ticket=?,distance=?,outcome=? WHERE at=?',
                            (order.ticket,abs(order.price-sl),'SELL',at))
        LOG.info('[BTCUSD] 5.29 SELL #%d | %.2f lote',order.ticket,qty)
        return True

    def review(self,executor):
        rows=self.pending()
        if not rows:
            return
        self.account()
        positions=self.mt.positions_get(symbol=SYM)
        if positions is None:
            return
        if not positions:
            # The parent only reconciles closed tickets in this case.
            return super().review(executor)
        if len(rows)!=1 or len(positions)!=1 or not self.managed(positions[0]):
            raise RuntimeError('Conciliação 529 divergente')
        p,row=positions[0],rows[0]
        now=int(time.time())
        bar=now//900*900
        if now>=row['at']+12*HOUR:
            ok=executor.close_position(p.ticket,SYM).success
            LOG.info('[BTCUSD] Gen 5.29 prazo 12h #%d | confirmado=%s',p.ticket,ok)
            return
        old=self.db.execute('SELECT bar,best FROM stops529 WHERE ticket=?',(row['ticket'],)).fetchone()
        if bar<=row['at'] or (old and old['bar']>=bar):
            return
        f=self.study.f
        h=f.gen5.read_frame(self.frame(),HOUR)
        if int(h.index[-1].timestamp())!=bar//HOUR*HOUR:
            raise RuntimeError('H1 indisponível')
        h.iloc[-1]=float('nan')
        width=float(f.widths(h)[bar//HOUR])
        info=self.mt.symbol_info(SYM)
        q=self.quote()
        if (q.time<bar or info.trade_contract_size!=1 or not math.isfinite(width) or width<=0
                or p.sl<=0 or row['distance']<=0):
            raise RuntimeError('Proteção 529 indisponível')
        minimum=max(info.trade_freeze_level,info.trade_stops_level)*info.point
        best=max(old['best'] if old else 0.,p.price_open-q.ask)
        guard=f.Stop(f.Policy('35',.35,.75,{bar//HOUR:width}),-1,p.price_open,p.volume,
                     best>=.35*row['distance'],best>=.75*row['distance'],best,p.price_open-p.sl)
        level=guard.check_stop(bar,q.ask,minimum,row['distance'],p.swap,.002,0.)
        if level is not None and q.ask < round(level,3) < p.sl:
            ok=executor.modify_position(p.ticket,round(level,3),p.tp)
            LOG.info('[BTCUSD] Gen 5.29 #%d | SL %.3f → %.3f | confirmado=%s',p.ticket,p.sl,level,ok)
            if not ok:
                return
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO stops529 VALUES(?,?,?)',(row['ticket'],bar,best))
