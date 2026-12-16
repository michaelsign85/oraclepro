"""Deriv Demo BTCUSD trial. Independent copy of the frozen QuantLab F signal code."""
from hashlib import sha256
import json
import logging
import math
from pathlib import Path
import sqlite3
import sys
import time

LOG = logging.getLogger("oracle_pro.btc_demo")
ID = 'cc4b124e5d9accab7dc8c71e81869b5828fb9e4fa05d45137d3fc6923f812150'
SOURCES = '8879965515b349dd1fd64eb7f380ef4c649270eca6510a4189a0a339c338bca2'
TAG = 'Oracle_F_' + ID[:12]
SYM = 'BTCUSD'
HOUR = 3600


def owns(p):
    return p.symbol == SYM and getattr(p, 'magic', None) == 202603 and getattr(p, 'comment', '') == TAG


def load(root):
    lab = root / 'lab'
    manifest = (root / 'sources.sha').read_bytes()
    if sha256(manifest).hexdigest() != SOURCES:
        raise ValueError('Versão QuantLab divergente')
    for line in manifest.decode().splitlines():
        key, name = line.split('  ')
        if sha256((lab/name).read_bytes()).hexdigest() != key:
            raise ValueError('Código de cálculo divergente')
    model = (root / 'model.json').read_bytes()
    if sha256(model).hexdigest() != ID:
        raise ValueError('Candidato BTC divergente')
    pair = json.loads(model)
    # A calibrated upper bound below the threshold makes BUY impossible.
    learner = json.loads(pair['raw'])['learner']
    ceiling = json.loads(learner['learner_model_param']['base_score'])[0]
    for tree in learner['gradient_booster']['model']['trees']:
        ceiling += max(v for v,child in zip(tree['split_conditions'],tree['left_children']) if child < 0)
    params = pair['params']
    if params['slope'] < 0 or not params['offset'] + params['slope']*ceiling >= .75:
        raise ValueError('Filtro de compra inalcançável')
    sys.path.insert(0, str(lab))
    import btc_shadow as b
    from gen513 import scaled
    if Path(b.__file__).resolve() != (lab/'btc_shadow.py').resolve():
        raise ValueError('Biblioteca QuantLab incompatível')
    return b, scaled, b.Trees(pair['raw'].encode(), pair['params'])


def vote(event):
    side, er, scale = event['side'], event['er'], event['scale']
    if side == 0:
        return None, event['reason']
    if not math.isfinite(event['atr']) or event['atr'] <= 0:
        raise ValueError('ATR inválido')
    if side == 1 and event['reason'] == 'TREND_4H':
        ev = event['ev']['F']
        if not math.isfinite(ev) or ev < .75:
            return None, 'EV abaixo de 0,75'
        if not 0 < scale < 1:
            return None, 'volatilidade insuficiente'
        return 'BUY', 'tendência H4 e EV'
    if side == -1 and event['reason'] == 'BREAKOUT':
        if er is None or not .20 <= abs(er) <= 1.000001:
            return None, 'eficiência H1 abaixo de 20%'
        return 'SELL', 'rompimento H1'
    raise ValueError('Sinal BTC desconhecido')


def manage(p, at, distance, closes, spread, now):
    """Use completed M15 data only. Broker SL and TP remain active throughout."""
    sign = 1 if p.type == 0 else -1
    if now >= at + (24 if sign == 1 else 12)*HOUR:
        return 'prazo', None
    if now < at + 900 or not closes:
        return None, None
    price = p.price_open
    current = closes[-1] + (spread if sign < 0 else 0.)
    if sign == 1 and now >= at+2700 and len(closes)==3 and (
            current <= price-.5*distance and current < closes[-2] < closes[-3]):
        return 'deterioração', None
    if sign*(current-price) < .5*distance and not (sign == -1 and p.sl < price):
        return None, None
    if sign == 1:
        level = price + math.ceil((.002 - p.swap/p.volume)*1000-1e-8)/1000
    else:
        level = current + .25*distance
    level = round(level,3)
    if sign*(level-p.sl) <= 0:
        return None, None
    return 'breakeven' if sign == 1 else 'trailing', level


class BitcoinDemo:
    def __init__(self, broker, state, root):
        self.mt = broker
        self.b, self.scale, self.model = load(root)
        self.db = sqlite3.connect(state/'btc-f-demo.sqlite3',timeout=1)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS signals(
            at INTEGER PRIMARY KEY, version TEXT, event TEXT, outcome TEXT, ticket INTEGER UNIQUE,
            distance REAL, net REAL, closed INTEGER)""")
        self.last_bar = None
        self.last_hour = None
        LOG.info('[BTCUSD] QuantLab F %s | XGBoost BUY e rompimento SELL | sinal H1, gestão M15', ID[:12])

    def account(self):
        a = self.mt.account_info()
        if not (a and a.login == 41356269 and a.server == 'Deriv-Demo' and a.trade_mode == 0
                and a.currency == 'USD' and a.trade_allowed and a.trade_expert):
            raise RuntimeError('Conta Deriv Demo indisponível')
        return a

    def pending(self):
        return self.db.execute('SELECT * FROM signals WHERE ticket IS NOT NULL AND net IS NULL').fetchall()

    def managed(self, position):
        return owns(position) and any(r['ticket']==getattr(position,'identifier',position.ticket)
                                     for r in self.pending())

    def quote(self):
        q = self.mt.symbol_info_tick(SYM)
        if not q or not (0 < q.bid < q.ask and -3 <= time.time()-q.time <= 15):
            raise ValueError('Cotação BTC indisponível')
        return q

    def review(self, executor):
        now = int(time.time())//900*900
        if self.last_bar == now:
            return
        rows = self.pending()
        if not rows:
            self.last_bar = now
            return
        self.account()
        positions = self.mt.positions_get(symbol=SYM)
        if positions is None:
            return
        active = {getattr(p,'identifier',p.ticket):p for p in positions}
        for row in rows:
            ticket = row['ticket']
            p = active.get(ticket)
            if p is None:
                deals = self.mt.history_deals_get(position=ticket)
                if not deals or not any(d.entry in (1,2,3) for d in deals):
                    continue
                if any(d.position_id!=ticket or d.symbol!=SYM for d in deals):
                    raise ValueError('Histórico divergente')
                net = sum(d.profit+d.swap+d.commission+d.fee for d in deals)
                with self.db:
                    self.db.execute('UPDATE signals SET net=?,closed=? WHERE ticket=?',
                                    (net,max(d.time for d in deals),ticket))
                LOG.info('[BTCUSD] F #%d encerrada | líquido US$ %.2f',ticket,net)
                continue
            if not owns(p) or row['version']!=ID or now<=row['at']:
                continue
            bars = self.mt.copy_rates_from_pos(SYM,15,1,3)
            closes = []
            if bars is not None and list(bars['time']) == [now-2700,now-1800,now-900]:
                closes = list(bars['close'])
            q = self.quote()
            reason, sl = manage(p,row['at'],row['distance'],closes,q.ask-q.bid,now)
            if reason is None:
                continue
            if sl is None:
                ok = executor.close_position(p.ticket,SYM).success
            else:
                ok = executor.modify_position(p.ticket,sl,p.tp)
            LOG.info('[BTCUSD] F #%d %s | confirmado=%s',p.ticket,reason,ok)
        self.last_bar = now

    def signal(self):
        now = int(time.time())
        at = now//HOUR*HOUR
        if self.last_hour==at or self.db.execute('SELECT 1 FROM signals WHERE at=?',(at,)).fetchone():
            self.last_hour=at
            LOG.info('[BTCUSD] QuantLab F %s | aguardando próxima H1 fechada',ID[:12])
            return None
        self.account()
        pack = self.mt.rpc('copy_rates_from_pos',SYM,16385,0,800)
        event = self.b.decide(pack,{'F':self.model},at)
        direction, why = vote(event)
        if time.time()-at >= 300:
            direction,why = None, why + ' | fora dos primeiros 5 minutos da H1 | leitura sem entrada'
        LOG.info('[BTCUSD] Sinal: %s | QuantLab F %s | %s | regra=%s EV=%s ER=%s escala=%.4f',
                 direction or 'NEUTRAL',ID[:12],why,event['reason'],event['ev'].get('F'),event['er'],event['scale'])
        # Reserve the hour before any submission. A crash or timeout cannot trigger a retry.
        with self.db:
            self.db.execute('INSERT INTO signals(at,version,event,outcome) VALUES(?,?,?,?)',
                            (at,ID,json.dumps(event,allow_nan=False),why))
        self.last_hour = at
        if direction:
            return event,direction,pack
        return None

    def enter(self, settings, executor):
        if settings.trading.magic_number!=202603 or settings.trading.timeframe!='M5':
            raise ValueError('Configuração incompatível com a demo')
        result = self.signal()
        if not result:
            return False
        event,direction,pack = result
        at,side = event['at_s'],event['side']
        positions = self.mt.positions_get(symbol=SYM)
        if positions is None or len(positions)>=2 or any(
                not owns(p) or p.profit<0 or p.type!=(0 if side==1 else 1) for p in positions):
            LOG.info('[BTCUSD] Sinal bloqueado | posição existente ou sem vaga')
            return False
        if {r['ticket'] for r in self.pending()}!={getattr(p,'identifier',p.ticket) for p in positions}:
            LOG.warning('[BTCUSD] Sinal bloqueado | aguardando conciliação MT5')
            return False
        spec = self.mt.rpc('symbol_info',SYM)
        tape = self.b.gen5.Market.make(self.b.gen5.read_frame(pack,HOUR),spec,HOUR,False)
        q = self.quote()
        spread = q.ask-q.bid
        k = self.scale(float(event['scale']),25) if side==1 else 1.
        settled = self.db.execute('SELECT closed,at,net FROM signals WHERE closed<=? ORDER BY closed,at',(at,)).fetchall()
        budget = self.b.Counter('RECOVER',({at:side},{at:k}))(at,settled)
        account = self.account()
        balance = min(account.balance,account.equity)
        if not 0 < balance < 1e9:
            raise ValueError('Capital inválido')
        tape.risk_rate = min(budget.risk, settings.risk.max_risk_per_trade_pct/100)
        tape.exposure_limit = budget.limit
        tape.reserved = sum(p.volume*q.ask for p in positions)
        bracket = tape.bracket(q.bid,side,spread,event['atr'],balance)
        if not bracket:
            LOG.info('[BTCUSD] Sinal bloqueado | exposição, lote ou distância de stop')
            return False
        _,sl,tp,size,_ = bracket
        qty = min(size,math.floor(settings.trading.lot_size*100+1e-9)/100)
        if qty < .01:
            return False
        def gate(tick):
            price = tick.ask if side==1 else tick.bid
            risk = side*(price-sl)
            return (at <= time.time() < at+300 and -3 <= time.time()-tick.time <= 15
                    and 0 < tick.bid < tick.ask and risk >= 1.5*(tick.ask-tick.bid)
                    and side*(tp-price) >= settings.ai.signal_thresholds.min_rr*risk
                    and qty*(risk+.002) <= balance*tape.risk_rate
                    and tape.reserved+qty*tick.ask <= balance*tape.exposure_limit)
        if not gate(q):
            LOG.info('[BTCUSD] Sinal bloqueado | risco, spread, exposição ou validade')
            return False
        order = executor.open_position(direction,volume=qty,sl=sl,tp=tp,comment=TAG,symbol=SYM,entry_gate=gate)
        if not order.success:
            LOG.warning('[BTCUSD] Ordem rejeitada | MT5 %s',order.retcode)
            return False
        with self.db:
            self.db.execute('UPDATE signals SET ticket=?,distance=?,outcome=? WHERE at=?',
                            (order.ticket,abs(order.price-sl),direction,at))
        LOG.info('[BTCUSD] F %s confirmou %s #%d | volume=%.2f',ID[:12],direction,order.ticket,qty)
        return True
