"""Independent long/short evidence and veto-only policy for the Deriv Demo worker."""
import json
import logging
import math
from pathlib import Path
import time

LOG = logging.getLogger('oracle_pro.execution')
ASSETS = ('XAUUSD','EURUSD','GBPUSD','USDJPY','BTCUSD')
VERSION = 'bull-bear-v1'
MIN_SCORE = 5
MIN_EDGE = 2
MAX_SPREAD = .30


def evidence(bars, m15, atr, side):
    """Both sides see the same immutable closed candles, never each other's vote."""
    _,o,h,l,c = bars[-1]
    prior = bars[-9:-1]
    avg = sum(b[4] for b in prior)/8
    level = max(b[2] for b in prior) if side==1 else min(b[3] for b in prior)
    boundary = min(b[3] for b in prior) if side==1 else max(b[2] for b in prior)
    wick = min(o,c)-l if side==1 else h-max(o,c)
    swept = (l<boundary if side==1 else h>boundary) and side*(c-boundary)>0
    structure = all(side*(bars[-1][k]-bars[-2][k])>0 for k in (2,3))
    rules = [
        ('impulso M5',2,side*(c-bars[-4][4])>=.5*atr),
        ('média M5',1,side*(c-avg)>.1*atr),
        ('corpo M5',1,side*(c-o)>.25*atr),
        ('estrutura',1,structure),
        ('rompimento',2,side*(c-level)>0),
        ('rejeição',2,swept and wick>=.35*max(h-l,.1*atr)),
        ('direção M15',1,side*m15>=.25*atr),
    ]
    return dict(score=sum(w for _,w,ok in rules if ok),
                facts=[f'{label} +{w}' for label,w,ok in rules if ok])


def judge(buy, sell, spread_ratio):
    if spread_ratio>MAX_SPREAD:
        return 'FLAT','Spread acima de 30% do ATR'
    if max(buy,sell)<MIN_SCORE:
        return 'FLAT','Nenhum lado atingiu 5 pontos'
    if abs(buy-sell)<MIN_EDGE:
        return 'FLAT','Diferença inferior a 2 pontos'
    if min(buy,sell)>=4:
        return 'FLAT','Sinais fortes em sentidos opostos'
    return ('BUY' if buy>sell else 'SELL'),'Direção confirmada pelo filtro'


def flat(symbol,now,reason):
    return dict(symbol=symbol,at=now,close=None,choice='FLAT',reason=reason,ratio=None,
                buy=dict(score=None,facts=[]),sell=dict(score=None,facts=[]))


def analyze(symbol, rows, now, bid, ask, quote_time):
    """Rows are chronological [time,open,high,low,close,...]. Time is UTC seconds."""
    if not (math.isfinite(ask) and 0<bid<ask and -3<=now-quote_time<=15):
        return flat(symbol,now,'Cotação inválida ou atrasada')
    close = now//300*300
    bars = tuple(tuple(r[:5]) for r in rows if r[0]+300<=now)[-24:]
    if len(bars)<24 or bars[-1][0]+300!=close:
        return flat(symbol,now,'Última M5 fechada indisponível')
    for i,(t,o,h,l,c) in enumerate(bars):
        if (t%300 or not all(math.isfinite(x) for x in (o,h,l,c)) or
                not 0<l<=min(o,c)<=max(o,c)<=h or (i and t<=bars[i-1][0])):
            return flat(symbol,now,'Histórico M5 inconsistente')
    if bars[-1][0]-bars[-6][0]!=1500:
        return flat(symbol,now,'Intervalo sem cotações no M5')
    atr = sum(max(bars[i][2],bars[i-1][4])-min(bars[i][3],bars[i-1][4])
              for i in range(-14,0))/14
    if not math.isfinite(atr) or atr<=0:
        return flat(symbol,now,'Volatilidade indisponível')
    # Only the latest fully closed, clock-aligned M15 contributes.
    end = len(bars)-(close%900)//300
    m15 = bars[end-1][4]-bars[end-3][1]
    buy = evidence(bars,m15,atr,1)
    sell = evidence(bars,m15,atr,-1)
    ratio = (ask-bid)/atr
    choice,reason = judge(buy['score'],sell['score'],ratio)
    return dict(symbol=symbol,at=now,close=close,choice=choice,reason=reason,ratio=round(ratio,4),
                buy=buy,sell=sell)


class BullBear:
    def __init__(self, mt, state, clock=time.time):
        self.mt = mt
        self.clock = clock
        self.path = Path(state)/'dashboard-feed'/'bull-bear.json'
        self.latest = {}
        self.checks = []
        if self.path.is_file():
            try:
                prior = json.loads(self.path.read_bytes())
                if prior['version']==VERSION:
                    self.checks = prior['checks'][:60]
            except (ValueError,KeyError,TypeError,OSError):
                LOG.warning('Bull vs Bear | histórico de propostas indisponível')
        self.publish()
        LOG.info('Bull vs Bear | %s ativo na demo | veto de novas entradas',VERSION)

    def publish(self):
        data = dict(version=VERSION,at=int(self.clock()),rows=list(self.latest.values()),checks=self.checks)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,allow_nan=False,ensure_ascii=False),encoding='utf8')
        tmp.chmod(0o640)
        tmp.replace(self.path)

    def review(self, symbol, tick=None):
        try:
            pack = self.mt.rpc('copy_rates_from_pos',symbol,5,1,24)
            if pack['columns'][:5]!=['time','open','high','low','close']:
                raise ValueError('schema')
            tick = tick or self.mt.symbol_info_tick(symbol)
            return analyze(symbol,pack['rows'],int(self.clock()),tick.bid,tick.ask,tick.time)
        except Exception as exc:
            LOG.warning('[%s] Bull vs Bear | leitura indisponível (%s)',symbol,type(exc).__name__)
            return flat(symbol,int(self.clock()),'Falha na leitura do MT5')

    def scan(self, symbols):
        for symbol in symbols:
            if symbol not in ASSETS:
                continue
            prev = self.latest.get(symbol)
            if prev and prev['at']//300==int(self.clock())//300:
                continue
            row = self.latest[symbol] = self.review(symbol)
            LOG.info('[%s] Bull vs Bear | Sinal: %s | BUY %s SELL %s | %s',
                     symbol,row['choice'],row['buy']['score'],row['sell']['score'],row['reason'])
        try:
            self.publish()
        except OSError:
            LOG.exception('Bull vs Bear | painel indisponível')

    def permits(self, symbol, side, tick):
        if symbol not in ASSETS:
            return True
        row = self.latest[symbol] = self.review(symbol,tick)
        ok = side in ('BUY','SELL') and row['choice']==side
        why = 'Direção contrária à proposta' if not ok and row['choice']!='FLAT' else row['reason']
        event = dict(row,proposed=side,allowed=ok,reason=why)
        self.checks = [event]+self.checks[:59]
        LOG.info('[%s] Bull vs Bear | %s %s | BUY %s SELL %s | %s | %s',
                 symbol,'Filtro aprovou' if ok else 'Veto',side,
                 row['buy']['score'],row['sell']['score'],row['choice'],why)
        try:
            self.publish()
        except OSError:
            LOG.exception('[%s] Bull vs Bear | registro falhou, entrada bloqueada',symbol)
            self.checks[0].update(allowed=False,reason='Registro indisponível')
            return False
        return ok
