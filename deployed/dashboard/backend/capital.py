"""Capital budgets in integer USD cents. No broker calls, persistence or execution."""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
import json
import os
from pathlib import Path
import time

from flask import jsonify, request
import lab_monitor

SOURCE = Path('/run/oracle-capital/capital.json')


def value(n):
    if type(n) not in (int,float) or not -1e12<=n<=1e12:
        raise ValueError('Invalid monetary amount')
    return Decimal(str(n))


def cents(amount, mode=ROUND_HALF_UP):
    return int((amount*100).to_integral_value(rounding=mode))


def cap(balance,pct):
    if not 0<value(pct)<=100:
        raise ValueError('Invalid limit')
    return max(0,int(balance*value(pct)/100))


def available(limit,pnl,reserved):
    # Positive P&L never raises the original daily budget.
    return max(0,limit+min(0,pnl)-reserved)


def allocate(data,counts=None,buffer=0):
    """One joint scenario across selected symbols. Reprice the whole batch each time."""
    acct,limits=data['account'],data['limits']
    balance,equity,profit,margin,free=(cents(value(acct[k])) for k in
                                      ('balance','equity','profit','margin','margin_free'))
    if (type(buffer) is not int or not 0<=buffer<=10**10 or not data['instruments']
            or type(data['pending']) is not int or data['pending']<0
            or type(limits['per_symbol']) is not int or type(limits['total']) is not int
            or not 1<=limits['per_symbol']<=limits['total']<=50):
        raise ValueError('Invalid plan')
    realized=cents(sum((value(d['net']) for d in data['ledger']),Decimal(0)))
    pnl=realized+profit
    reference=balance-realized
    if reference<=0:
        raise ValueError('Invalid start balance')
    limit=cap(reference,limits['daily_loss'])
    issues=[]
    positions=[]
    risk=gross=gold_risk=0
    gold_pnl=cents(sum((value(d['net']) for d in data['ledger'] if d['gold']),Decimal(0)))
    missing=unknown_gross=False
    for p in data['positions']:
        loss=None if p['risk'] is None else cents(value(p['risk']),ROUND_CEILING)
        nominal=None if p['gross'] is None else cents(value(p['gross']))
        if loss is None or loss<=0:
            missing=True
        else:
            risk+=loss
        if nominal is None or nominal<=0:
            unknown_gross=True
        else:
            gross+=nominal
        if p['bot'] and p['symbol']=='XAUUSD':
            gold_pnl+=cents(value(p['floating']))
            gold_risk+=loss or 0
        positions.append(dict(symbol=p['symbol'],bot=p['bot'],side=p['side'],qty=p['qty'],
                              stop=p['stop'],issue=p['issue'],risk=loss,gross=nominal,
                              floating=cents(value(p['floating']))))
    if missing:
        issues.append('Há posição sem stop válido ou sem risco calculável.')
    if data['pending']:
        issues.append('Há ordens pendentes com risco ainda não reservado.')
    if min(balance,equity,free)<=0:
        issues.append('Saldo, patrimônio ou margem livre insuficiente.')
    slots=max(0,limits['total']-len(positions))
    if not slots:
        issues.append('Limite total de posições atingido.')
    if pnl<=-limit:
        issues.append('Limite diário atingido.')
    elif not available(limit,pnl,risk+buffer):
        issues.append('Orçamento diário consumido pelos stops e pela reserva.')
    budget=0 if issues else available(limit,pnl,risk+buffer)
    gold_left=available(cap(reference,data['gold_daily']),gold_pnl,gold_risk)
    rows=[]
    requested=0
    room=slots
    for symbol,setting in data['instruments'].items():
        used=sum(p['symbol']==symbol for p in positions)
        vacancies=max(0,limits['per_symbol']-used)
        n=min(room,vacancies) if counts is None else counts.get(symbol,0)
        if type(n) is not int or not 0<=n<=50:
            raise ValueError('Invalid count')
        if n>vacancies:
            issues.append('Limite por ativo excedido em '+symbol+'.')
        room-=n
        unit=cap(balance,setting['rate'])
        maximum=unit*n
        if setting['auto']:
            maximum=min(maximum,gold_left)
        requested+=unit*n
        rows.append(dict(symbol=symbol,group=setting['group'],rate=setting['rate'],open=used,
                         count=n,slots=vacancies,unit=unit,maximum=maximum,
                         gold_left=gold_left if setting['auto'] else None))
    if counts is not None and not counts.keys()<=data['instruments'].keys():
        raise ValueError('Unexpected symbol')
    if room<0:
        issues.append('Cenário acima do número total de vagas.')
    total=sum(row['maximum'] for row in rows)
    allocated=0
    for row in rows:
        # Cap each allocation, apportion scarce funds proportionally and round down.
        size=row['maximum']*min(budget,total)//total if total and not issues else 0
        row['per_entry']=size//row['count'] if row['count'] else 0
        row['assigned']=row['per_entry']*row['count']
        allocated+=row['assigned']
    if allocated>budget or (allocated and risk+buffer+allocated>limit+min(0,pnl)):
        raise ArithmeticError('Budget exceeded')
    return dict(at=data['at'],day=data['day'],execution=data['execution'],balance=balance,equity=equity,
                margin=margin,free=free,realized=realized,floating=profit,pnl=pnl,reference=reference,
                limit=limit,limit_pct=limits['daily_loss'],positions=positions,pending=data['pending'],
                gross=None if unknown_gross else gross,risk=None if missing else risk,slots=slots,
                total_slots=limits['total'],buffer=buffer,budget=budget,requested=requested,
                allocated=allocated,remaining=budget-allocated,rows=rows,issues=issues)


def read_snapshot(params):
    with SOURCE.open('rb') as f:
        raw=f.read(1024*1024+1)
    if len(raw)>1024*1024:
        raise ValueError('Oversized snapshot')
    data=json.loads(raw)
    now=int(time.time())
    if not (0<=now-data['at']<=75 and data['day']<=data['at']<=now<data['day']+86400):
        raise ValueError('Expired snapshot')
    counts={k[2:]:int(v) for k,v in params.items() if k.startswith('n.')}
    return allocate(data,counts or None,int(params.get('buffer','0')))


def paper():
    """Independent principal and initial risk of currently open virtual trades."""
    try:
        pulse=lab_monitor.read('pulse.json',1024)
        data=lab_monitor.read('study.json',4*1024*1024)
        if (pulse['revision']!=data['revision'] or pulse['phase'] not in ('ok','done')
                or (pulse['phase']=='ok' and time.time()-pulse['collector']>1500)):
            return None
        result={}
        for arm in ('F','SELL','E'):
            a=data['study']['arms'][arm]
            initial=sum((value(t['risk']) for t in a['trades'] if 'close_at' not in t),Decimal(0))
            result[arm]=dict(equity=1000000+cents(value(a['realized'])+value(a['floating'])),
                             risk=cents(initial,ROUND_CEILING),opened=a['opened'])
        return result
    except (OSError,TypeError,KeyError,ValueError,ArithmeticError,AttributeError,RecursionError):
        return None


def serve(user):
    owner=os.environ.get('ORACLE_MT5_DEMO_OWNER_ID')
    if not user:
        payload,status=dict(error='Sessão inválida'),401
    elif not owner or str(user.id)!=owner:
        payload,status=dict(error='Acesso restrito ao titular'),403
    else:
        try:
            payload,status=read_snapshot(request.args),200
            payload['paper']=paper()
        except (OSError,TypeError,KeyError,ValueError,ArithmeticError,AttributeError,RecursionError):
            payload,status=dict(error='Dados incompletos ou vencidos. Simulação indisponível.'),503
    return jsonify(payload),status,{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}
