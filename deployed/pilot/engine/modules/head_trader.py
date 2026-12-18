"""Entry-only coordinator for the supervised Oracle Pro demo."""
import json
import logging
import math
from pathlib import Path
import time

from oracle_runtime import CLASSIC, FOREX_SYMBOLS, load_runtime
import risk_wall as wall

LOG = logging.getLogger('oracle_pro.execution')
VERSION = 'head-trader-v1'
MAGIC = 202603


def installed(engine):
    from modules import forex_trial, btc_demo
    models = {}
    for sym in engine.risk.forex_trial_symbols:
        models[sym] = 'CNN-GRU '+forex_trial.HEADS[sym][:12]
    if engine.btc_demo is not None:
        models['BTCUSD'] = getattr(engine.btc_demo,'model_label','Gen F '+btc_demo.ID[:12])
    gold = engine.gold_demo
    if gold is not None:
        models['XAUUSD'] = ('Candidato exclusivo ' if gold.reference is not None else 'Individual ')+gold.version
    return models


def performance(data, symbol, model, now):
    if data.get('pending')!=0 or not 0<=now-data.get('at',0)<=720:
        raise wall.Block('Histórico atrasado ou em conciliação')
    matches = [r for r in data['rows'] if r['symbol']==symbol and r['model']==model]
    if not model or len(matches)!=1:
        raise wall.Block('Versão sem histórico identificado')
    r = matches[0]
    if (r['status'] not in ('fail','watch','pass') or not math.isfinite(r['net'])
            or type(r['n']) is not int or r['n']<0):
        raise wall.Block('Avaliação inválida')
    cooling = (r['recent'] is not None and r['prior'] is not None and r['recent']<0<=r['prior'])
    weak = (r['n']>=5 and r['net']<0) or cooling
    return dict(n=r['n'],net=r['net'],grade=r['status'],weak=weak,
                minimum=6 if weak else 5,share=.75 if weak else 1.0)


def decide(view, signal, debate, now):
    if view['grade']=='fail':
        return 'Versão reprovada pelo Strategy Killer'
    if not signal or signal['bar']!=now//300*300:
        return 'Aguardando sinal do modelo'
    side = signal['side']
    if side not in ('BUY','SELL'):
        return 'Modelo sem entrada'
    if signal['model']!=view['model']:
        return 'Versão divergente'
    if signal.get('network') not in (None,side,'NEUTRAL'):
        return 'Rede em sentido contrário'
    if not debate or debate['symbol']!=view['symbol'] or debate['close']!=signal['bar']:
        return 'Bull vs Bear sem leitura válida'
    if debate['choice']!=side:
        return 'Bull vs Bear em sentido contrário' if debate['choice']!='FLAT' else debate['reason']
    if debate[side.lower()]['score']<view['minimum']:
        return 'Histórico desfavorável exige 6 pontos'
    return None


class HeadTrader:
    def __init__(self,mt,state,models,clock=time.time):
        self.mt,self.root,self.models,self.clock = mt,Path(state),models,clock
        self.path = self.root/'dashboard-feed'/'head-trader.json'
        self.history = self.root/'head-feed'/'models.json'
        self.signals,self.board,self.events = {},[],[]
        if self.path.exists():
            try:
                old=json.loads(self.path.read_bytes())
                if old['version']==VERSION:
                    self.events=old['events'][:60]
            except (ValueError,OSError,TypeError,KeyError):
                LOG.warning('Head Trader | histórico de propostas indisponível')
        self.publish()
        LOG.info('Head Trader | %s ativo na demo | %s',VERSION,sorted(models))

    def publish(self):
        data=dict(version=VERSION,at=int(self.clock()),rows=self.board,events=self.events)
        tmp=self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf8')
        tmp.chmod(0o640)
        tmp.replace(self.path)

    def observe(self,symbol,side,bar,model,source,network=None):
        if symbol in CLASSIC:
            self.signals[symbol]=dict(side=side,bar=int(bar),model=model,source=source,network=network)

    def account(self):
        a=self.mt.account_info()
        if not (a and a.trade_mode==0 and a.login==41356269 and a.currency=='USD'
                and a.server=='Deriv-Demo'):
            raise wall.Block('Conta demo não confirmada')
        wall.positive(a.equity)
        return a

    def view(self,symbol,debate,now):
        model=self.models.get(symbol)
        signal=self.signals.get(symbol)
        if signal and signal['bar']!=now//300*300:
            signal=None
        row=dict(symbol=symbol,at=now,model=model,side=signal['side'] if signal else None,
                 source=signal['source'] if signal else None,
                 debate=debate['choice'] if debate else None,group=wall.group(symbol))
        try:
            data=json.loads(self.history.read_bytes())
            row.update(performance(data,symbol,model,now))
            row['history_at']=data['at']
            row['reason']=decide(row,signal,debate,now)
        except wall.Block as exc:
            row['reason']=str(exc)
        except Exception:
            row['reason']='Histórico ou sinais indisponíveis'
        return row

    def budget(self,row,account,config,positions):
        group=row['group']
        cap=account.equity*wall.positive(config[wall.LIMITS[group]])/100
        used=sum(wall.cash_risk(self.mt,p.type,p.symbol,p.volume,p.price_current,p.sl)
                 for p in positions if wall.group(p.symbol)==group)
        limit=cap*row['share']
        row.update(budget=round(cap,2),used=round(used,2),available=round(max(0,limit-used),2))
        return limit-used

    def scan(self,symbols,debate):
        """Informational snapshot only. A proposal always gets a new risk assessment."""
        now=int(self.clock())
        self.board=[self.view(s,debate.latest.get(s),now) for s in symbols if s in CLASSIC]
        try:
            a=self.account()
            cfg=load_runtime(self.root)
            positions=self.mt.positions_get()
            if positions is None:
                raise wall.Block('Posições indisponíveis')
            for r in self.board:
                if 'share' not in r:
                    continue
                try:
                    left=self.budget(r,a,cfg,positions)
                    if r['reason'] is None:
                        side=0 if r['side']=='BUY' else 1
                        if any(wall.usd(p.symbol,p.type)==wall.usd(r['symbol'],side) for p in positions):
                            r['reason']='Exposição USD já ocupada'
                        elif left<=0:
                            r['reason']='Sem orçamento de risco'
                        else:
                            r['reason']='Alinhado · aguarda proposta e validação'
                except Exception:
                    r['reason']='Risco indisponível'
        except Exception:
            for r in self.board:
                r['reason']='Conta ou exposição indisponível'
        try:
            self.publish()
        except OSError:
            LOG.exception('Head Trader | falha ao publicar painel')

    def authorize(self,symbol,side,tick,volume,sl,debate,confirmed,magic,tp=None):
        now=int(self.clock())
        row=self.view(symbol,debate,now)
        row.update(proposed=side,allowed=False,outcome='Vetada',sl=sl,tp=tp,lot=volume)
        try:
            if not confirmed:
                raise wall.Block('Veto Bull vs Bear')
            if row['reason']:
                raise wall.Block(row['reason'])
            if side!=row['side'] or magic!=MAGIC or not -3<=now-tick.time<=15:
                raise wall.Block('Proposta ou cotação incompatível')
            if not 0<tick.bid<tick.ask:
                raise wall.Block('Cotação inválida')
            a=self.account()
            cfg=load_runtime(self.root)
            positions=self.mt.positions_get()
            if positions is None:
                raise wall.Block('Posições indisponíveis')
            remaining=self.budget(row,a,cfg,positions)
            price=tick.ask if side=='BUY' else tick.bid
            req=dict(symbol=symbol,type=0 if side=='BUY' else 1,price=price,volume=volume,sl=sl)
            risk=wall.cash_risk(self.mt,req['type'],symbol,volume,price,sl)
            row['risk']=round(risk,2)
            wall.assess(self.mt,a,cfg,req,tick,positions,now,MAGIC,{})
            if risk>remaining+1e-8:
                raise wall.Block('Risco acima do teto ajustado pelo histórico')
            if int(self.clock())//300!=now//300 or self.clock()-tick.time>15:
                raise wall.Block('Sinal ou cotação expirou na avaliação')
            row.update(allowed=True,reason='Sinal, histórico e risco compatíveis',outcome='Aguarda MT5')
        except wall.Block as exc:
            row['reason']=str(exc)
        except Exception:
            row['reason']='Falha de validação do risco'
            LOG.exception('[%s] Head Trader | veto por erro de leitura',symbol)
        self.events=[row]+self.events[:59]
        LOG.info('[%s] Head Trader | %s %s | %s | risco=%s disponível=%s',symbol,
                 'Aprovou' if row['allowed'] else 'Veto',side,row['reason'],row.get('risk'),row.get('available'))
        try:
            self.publish()
        except OSError:
            row.update(allowed=False,outcome='Vetada',reason='Registro indisponível')
            LOG.exception('[%s] Head Trader | veto por falha de registro',symbol)
        return row['allowed']

    def finish(self,outcome):
        # Never let a reporting failure mask an executed trade.
        try:
            self.events[0]['outcome']=outcome
            self.publish()
        except Exception:
            LOG.exception('Head Trader | falha ao registrar retorno do MT5')
