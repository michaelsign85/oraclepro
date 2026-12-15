"""Deriv-Demo read-only snapshot. Executed via stdin, never imports the trade engine."""
from datetime import datetime
import json
import math
import sys
from urllib.request import urlopen

READ = {'account_info','positions_get','orders_get','status','constants','history_deals_get',
        'order_calc_profit','symbol_info'}


def read(method,*args):
    if method not in READ:
        raise ValueError('Not a read operation')
    body=json.dumps(dict(method=method,args=list(args))).encode()
    with urlopen('http://127.0.0.1:18743/mt5',body,timeout=4) as r:
        return json.load(r)['result']


def amount(v):
    if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e12:
        raise ValueError('Missing amount')
    return v


def open_risk(p, magic, symbols):
    symbol, side = p['symbol'],p['type']
    px, stop, qty = (amount(p[k]) for k in ('price_current','sl','volume'))
    if side not in (0,1) or px<=0 or qty<=0:
        raise ValueError('Invalid position')
    row = dict(symbol=symbol if symbol in symbols else 'Outro',side=side,bot=p['magic']==magic,
               qty=qty,price=px,stop=stop,floating=amount(p['profit'])+amount(p['swap']),
               risk=None,gross=None,issue=None)
    if symbol not in symbols:
        return dict(row,issue='Ativo sem suporte')
    info=read('symbol_info',symbol)
    if info:
        units=qty*amount(info['trade_contract_size'])
        if info['currency_profit']=='USD':
            row['gross']=px*units
        elif info['currency_base']=='USD':
            row['gross']=units
    if stop<=0:
        row['issue']='Sem stop'
    elif (px-stop)*(1 if side==0 else -1)<=0:
        row['issue']='Stop atingido ou cotação inconsistente'
    else:
        delta=read('order_calc_profit',side,symbol,qty,px,stop)
        if delta is None or amount(delta)>=0:
            row['issue']='Cálculo do stop indisponível'
        else:
            row['risk']=-delta
    return row


def capture(runtime,settings,base):
    now=datetime.now().astimezone()
    start=int(now.replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
    if now.utcoffset().total_seconds()!=-14400:
        raise ValueError('Expected Manaus day')
    status=read('status')
    if status['server']!='Deriv-Demo' or status['connected'] is not True:
        raise ValueError('Demo offline')
    a=read('account_info')
    if a['currency']!='USD' or a['server']!='Deriv-Demo':
        raise ValueError('Unexpected account')
    c=read('constants')
    funding={c['DEAL_TYPE_'+k] for k in ('BALANCE','CREDIT','CORRECTION','BONUS')}
    deals=read('history_deals_get',start,int(now.timestamp()))
    magic=base['trading']['magic_number']
    ledger=[]
    for d in deals:
        if d['type'] in funding:
            continue
        ledger.append(dict(net=sum(amount(d[k]) for k in ('profit','swap','commission','fee')),
                           gold=d['symbol']=='XAUUSD' and d['magic']==magic))
    positions=read('positions_get')
    orders=read('orders_get')
    rows=[open_risk(p,magic,runtime.SYMBOLS) for p in positions]
    # Discard a reading spanning an execution or a settlement.
    def signature(items):
        return sorted((p['ticket'],p['volume'],p['sl']) for p in items)
    if (signature(positions)!=signature(read('positions_get')) or read('account_info')['balance']!=a['balance']
            or datetime.now().astimezone().date()!=now.date()):
        raise ValueError('Account changed during collection')
    instruments={}
    for symbol in runtime.selected_symbols(settings):
        auto=symbol=='XAUUSD' and settings['gold_mode']
        synthetic=symbol in runtime.SYNTHETIC
        group='Sintéticos' if synthetic else 'Ouro' if symbol=='XAUUSD' else 'Cripto' if symbol=='BTCUSD' else 'Forex'
        rate=settings['gold_risk' if auto else 'synthetic_risk' if synthetic else 'risk']
        instruments[symbol]=dict(group=group,rate=rate,auto=auto)
    return dict(at=int(now.timestamp()),day=start,execution=status['execution_enabled'],
                account={k:amount(a[k]) for k in ('balance','equity','profit','margin','margin_free')},
                ledger=ledger,positions=rows,pending=len(orders),instruments=instruments,
                gold_daily=base['automatic_gold']['dailyLossLimitPct'],
                limits={k:settings[k] for k in ('daily_loss','total','per_symbol')})


if __name__=='__main__':
    sys.path.insert(0,'/pilot')
    import oracle_runtime
    with open('/pilot/engine/settings-demo.json',encoding='utf8') as f:
        base=json.load(f)
    result=capture(oracle_runtime,oracle_runtime.load_runtime('/state'),base)
    print(json.dumps(result,allow_nan=False))
