"""Pinned XGBoost regressors for the XAUUSD Deriv demo pilot only."""
import hashlib
import json
import logging
from pathlib import Path
import sqlite3
import time

import numpy as np

LOG = logging.getLogger("oracle_pro.gold_xgb")
DIGEST = {
    'entry': '42d7322ea496c2b46a05a98c97a6d6a7ace5a97f72c6907a1d47246c65134a1d',
    'exit': '36a55a39749bd98322f642689490ca400026be8b2c55df62b6e5051e375f34e9',
}
VERSION = '-'.join(h[:8] for h in DIGEST.values())
TRIAL_ID = 'd2b24e3d265c5036bad50717ac5ac86322d52a94726acf9c46a1743ae41e1773'
TRIAL_DIGEST = {
    'entry': '5d039be7e869b89f2c92d6afe445dd09045193b25706d01f899d9d96abf1f6eb',
    'exit': 'faa61b7e29a86cfa8f4b544d1c3b4d85dc4782870d41d6c2dd02d0b0b566b6ff',
}
TRIAL_VERSION = '-'.join(h[:8] for h in TRIAL_DIGEST.values())


class Trees:
    """CPU inference for these two numeric gbtree JSON files, using float32 as in XGBoost."""
    def __init__(self, path, task, *, trial=False, pins=None):
        data = Path(path).read_bytes()
        expected = pins if pins is not None else (TRIAL_DIGEST if trial else DIGEST)
        if hashlib.sha256(data).hexdigest() != expected[task]:
            raise ValueError('Modelo XGBoost divergente')
        learner = json.loads(data)['learner']
        self.base = np.float32(json.loads(learner['learner_model_param']['base_score'])[0])
        self.trees = [(t['left_children'],t['right_children'],t['split_indices'],
                       np.asarray(t['split_conditions'],dtype=np.float32))
                      for t in learner['gradient_booster']['model']['trees']]

    def score(self, values):
        x = np.asarray(values,dtype=np.float32)
        if x.shape != (43,) or not np.isfinite(x).all():
            raise ValueError('Entrada XGBoost inválida')
        result = self.base
        for left,right,feature,threshold in self.trees:
            i = 0
            while left[i] != -1:
                i = left[i] if x[feature[i]] < threshold[i] else right[i]
            result += threshold[i]
        return float(result)


def vector(frame, at, period, sign, distance, spread, age=0, pnl=0):
    """Same 12 closed OHLC changes and 7 context fields used for training."""
    bars = frame.tail(13)
    if (len(bars) != 13 or int(bars.index[-1].value // 10**9) + period != at
            or not bars.index.is_monotonic_increasing or not bars.index.is_unique
            or sign not in (-1,1) or distance <= 0 or spread <= 0):
        raise ValueError('Janela XGBoost ou preço inválido')
    prices = bars.close.to_numpy()
    seq = np.column_stack((sign*np.diff(prices)/distance,
                           (bars.high-bars.low).to_numpy()[1:]/distance,
                           sign*(prices[1:]-bars.open.to_numpy()[1:])/distance))
    angle = 2*np.pi*(at % 86400)/86400
    return np.r_[seq.ravel(),sign,np.sin(angle),np.cos(angle),np.log(distance),spread/distance,age/600,pnl]


class GoldDemo:
    def __init__(self, root, state, broker, magic):
        self.broker, self.magic = broker, magic
        # Only a manually pinned pair on the read-only pilot mount can be tried.
        marker = root/'demo-trial'
        trial = marker.exists()
        self.version = VERSION
        self.reference = None
        self.reference_exit = None
        if trial:
            if marker.read_text(encoding='ascii').strip() != TRIAL_ID:
                raise ValueError('Candidato de ouro desconhecido')
            self.demo()
            self.version = TRIAL_VERSION
            self.reference = Trees(root/'entry.json','entry')
            self.reference_exit = Trees(root/'exit.json','exit')
            LOG.info('[XAUUSD] Ouro v2 | somente candidato %s na demo | referência %s em simulação',
                     TRIAL_VERSION,VERSION)
            root = root/TRIAL_ID
        self.entry = Trees(root/'entry.json','entry',trial=trial)
        self.exit = Trees(root/'exit.json','exit',trial=trial)
        self.storage(state,trial)

    def storage(self,state,trial):
        self.db = sqlite3.connect(state/'gold-xgb.sqlite3',timeout=1)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS audit(
              id INTEGER PRIMARY KEY, ts INTEGER, version TEXT, event TEXT, detail TEXT);
            CREATE TABLE IF NOT EXISTS fills(
              ticket INTEGER PRIMARY KEY, version TEXT, start INTEGER, sign INTEGER,
              distance REAL, spread REAL, reviewed INTEGER DEFAULT 0, net REAL);
        """)
        self.last_minute = 0
        self.record('ready',policy='candidate-only-v2' if trial else 'single')
        LOG.info('[XAUUSD] XGBoost %s ativo na demo | entrada M5 e saída M1',self.version)

    def record(self, event, **details):
        with self.db:
            self.db.execute('INSERT INTO audit(ts,version,event,detail) VALUES(?,?,?,?)',
                            (int(time.time()),self.version,event,json.dumps(details,allow_nan=False)))

    def demo(self):
        a = self.broker.account_info()
        if not (a and a.trade_mode == 0 and a.server == 'Deriv-Demo' and a.currency == 'USD'
                and a.login == 41356269 and self.magic == 202603):
            raise RuntimeError('XGBoost restrito à Deriv Demo autorizada')

    def proposal(self, frame, decision, tick):
        self.demo()
        now = int(time.time())
        at = now//300*300
        side = decision.direction
        sign = 1 if side == 'BUY' else -1
        stop = decision.stopLoss
        spread = tick.ask-tick.bid
        info = self.broker.symbol_info('XAUUSD')
        existing = self.broker.positions_get(symbol='XAUUSD')
        if (decision.symbol != 'XAUUSD' or side not in ('BUY','SELL') or not info
                or info.trade_contract_size != 100 or info.point != .01
                or not -2 <= now-tick.time <= 15 or existing is None
                or any(p.type != (0 if sign == 1 else 1) for p in existing)):
            raise ValueError('Conta, exposição ou cotação incompatível com XGBoost')
        # Match base replay slippage at entry. Use actual fill for the exit model.
        price = (tick.ask if sign == 1 else tick.bid) + sign*.02
        x = vector(frame,at,300,sign,abs(price-stop),spread)
        primary = self.entry.score(x)
        reference = self.reference.score(x) if self.reference is not None else None
        if not np.isfinite(primary) or (reference is not None and not np.isfinite(reference)):
            raise ValueError('Escore XGBoost inválido')
        # The paired reference is observational, including when no position is open.
        allowed = primary > 0
        if reference is not None:
            LOG.info('[XAUUSD] Sinal: %s | XGBoost candidato %+.4f R (%s) | referência simulada %+.4f R (%s)',
                     side,primary,'aprova' if allowed else 'veta',reference,'aprova' if reference>0 else 'veta')
        self.record('entry',bar=at,side=side,score=primary,allowed=allowed,strategy=decision.selectedStrategy,
                    candidate_score=primary,reference_score=reference,reference_used=False,
                    reference_version=VERSION if self.reference is not None else None,
                    policy='candidate-only-v2' if self.reference is not None else 'single',
                    bid=tick.bid,ask=tick.ask,sl=stop,tp=decision.takeProfit,volume=decision.recommendedLot,
                    features=x.tolist())
        LOG.info('[XAUUSD] XGBoost %s %s | entrada estimada %+.4f R | spread %.2f',
                 'autorizou' if allowed else 'vetou',side,primary,spread)
        return (sign,spread,at) if allowed else None

    def filled(self, order, proposal):
        sign,spread,at = proposal
        distance = abs(order.price-order.sl)
        with self.db:
            self.db.execute('INSERT INTO fills(ticket,version,start,sign,distance,spread) VALUES(?,?,?,?,?,?)',
                            (order.ticket,self.version,at,sign,distance,spread))
        self.record('fill',ticket=order.ticket,bar=at,price=order.price,volume=order.volume,
                    sl=order.sl,tp=order.tp,spread=spread)

    def settle(self, ticket):
        deals = self.broker.history_deals_get(position=ticket)
        if not deals or not any(d.entry in (1,2,3) for d in deals):
            return
        if any(d.symbol != 'XAUUSD' or d.position_id != ticket for d in deals):
            return
        net = sum(d.profit+d.commission+d.swap+d.fee for d in deals)
        with self.db:
            self.db.execute('UPDATE fills SET net=? WHERE ticket=?',(net,ticket))
        self.record('settled',ticket=ticket,net=net,closed=max(d.time for d in deals))
        LOG.info('[XAUUSD] XGBoost #%d encerrada | líquido US$ %+.2f',ticket,net)

    def monitor(self, collector, executor):
        """One inference at first losing M1 close in minutes 3–9, only for confirmed pilot fills."""
        minute = int(time.time())//60*60
        if minute == self.last_minute:
            return
        pending = self.db.execute('SELECT * FROM fills WHERE net IS NULL AND version=?',(self.version,)).fetchall()
        if not pending:
            self.last_minute = minute
            return
        self.demo()
        positions = self.broker.positions_get(symbol='XAUUSD')
        if positions is None:
            return
        live = {getattr(p,'identifier',p.ticket):p for p in positions}
        for row in pending:
            ticket = row['ticket']
            p = live.get(ticket)
            if p is None:
                self.settle(ticket)
                continue
            age = minute-row['start']
            if age == 180 and time.time()-p.time < 180:
                # The fill can lag the candle boundary by a few seconds.
                return
            if (row['reviewed'] or p.magic != self.magic or p.symbol != 'XAUUSD'
                    or (1 if p.type == 0 else -1) != row['sign'] or p.volume <= 0
                    or not 180 <= age < 600 or time.time()-p.time < 180 or time.time()-p.time >= 600):
                continue
            net = p.profit + p.swap - .02*p.volume*100
            if net >= 0 or p.profit >= 0:
                continue
            frame = collector.fetch_ohlcv('XAUUSD','M1',bars=13,closed_only=True)
            risk = row['distance']*p.volume*100
            x = vector(frame,minute,60,row['sign'],row['distance'],row['spread'],age,net/risk)
            score = self.exit.score(x)
            reference = self.reference_exit.score(x) if self.reference_exit is not None else None
            self.record('review',ticket=ticket,age=age,score=score,estimate=net,features=x.tolist(),
                        reference_score=reference)
            with self.db:
                if not self.db.execute('UPDATE fills SET reviewed=1 WHERE ticket=? AND reviewed=0',
                                       (ticket,)).rowcount:
                    continue
            LOG.info('[XAUUSD] XGBoost #%d | vantagem estimada de sair %+.4f R | %s',
                     ticket,score,'avaliar fechamento' if score > 0 else 'manter')
            if score > 0:
                current = self.broker.positions_get(ticket=p.ticket)
                if not current:
                    continue
                fresh = current[0]
                if (fresh.magic != self.magic or fresh.symbol != 'XAUUSD' or fresh.profit >= 0
                        or getattr(fresh,'identifier',fresh.ticket) != ticket or fresh.type != p.type
                        or fresh.volume != p.volume or int(time.time())//60*60 != minute):
                    continue
                result = executor.close_position(p.ticket,'XAUUSD')
                self.record('close_request',ticket=ticket,success=result.success,retcode=result.retcode)
                LOG.info('[XAUUSD] XGBoost saída #%d | MT5 %s',ticket,result.retcode)
        self.last_minute = minute
