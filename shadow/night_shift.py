"""Night Shift: local-day review, strictly offline. No order or control API."""
from collections import defaultdict, Counter
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parent
FEED = ROOT.parent/'feed'
STORE = ROOT/'state'
PILOT = Path('/opt/oracle-mt5-wine/state')
BARS = ROOT.parent/'factory-v1'/'state'
DAY = 86400
ZONE = timezone(timedelta(hours=-4))
UNKNOWN = 'Versão não identificada'
POINTS = dict(BTCUSD=.001, XAUUSD=.01, EURUSD=.00001, GBPUSD=.00001, USDJPY=.001)
ORDER = re.compile(r'(?:\[(\w+)\] )?Ordem executada .*?Ticket: (\d+) \| (BUY|SELL) [\d.]+ lots @ ([\d.]+) \| SL: ([\d.]+)')


def read(path):
    return json.loads(path.read_bytes())


def save(path, data, public=False):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
    temp.chmod(0o644 if public else 0o600)
    temp.replace(path)


def midnight(t):
    return int(datetime.fromtimestamp(t,ZONE).replace(hour=0,minute=0,second=0,microsecond=0).timestamp())


def date(t):
    return datetime.fromtimestamp(t,ZONE).date().isoformat()


def between(rows,lo,hi):
    return [r for r in rows if lo<=r['end']<hi]


def net(rows):
    return round(math.fsum(r['net'] for r in rows),2)


def metrics(rows):
    xs = [r['net'] for r in rows]
    if any(not math.isfinite(x) for x in xs):
        raise ValueError('invalid amount')
    equity = peak = dd = streak = worst = 0
    for x in xs:
        equity += x
        peak = max(peak,equity)
        dd = max(dd,peak-equity)
        streak = streak+1 if x<0 else 0 if x>0 else streak
        worst = max(worst,streak)
    return dict(n=len(xs),wins=sum(x>0 for x in xs),losses=sum(x<0 for x in xs),
                gains=round(sum(max(x,0) for x in xs),2),lost=round(sum(min(x,0) for x in xs),2),
                net=net(rows),fees=round(sum(r['fees'] for r in rows),2),dd=round(dd,2),streak=worst)


def orders(pilot, wanted):
    found = {}
    if not wanted:
        return found
    for path in sorted(pilot.glob('oracle-engine.log*'),reverse=True):
        if path.suffix=='.gz':
            continue
        with path.open(errors='ignore') as log:
            for line in log:
                if 'Ticket:' not in line or 'Ordem executada' not in line:
                    continue
                match = ORDER.search(line)
                if match and match[2] in wanted:
                    sym,ticket,side,price,stop = match.groups()
                    found[ticket]=(sym,side,float(price),float(stop))
    return found


def excursion(row, order, bars):
    """M5 proxy in initial risk units. Never use candles across a trade boundary."""
    if not order or row['symbol'] not in POINTS:
        return None
    sym,side,price,stop = order
    if sym and sym!=row['symbol']:
        return None
    sign = 1 if side=='BUY' else -1
    risk = sign*(price-stop)
    if risk<=0 or min(price,stop)<=0:
        return None
    start = (row['start']+299)//300*300
    end = row['end']//300*300
    if start>=end or end-start>30*DAY:
        return None
    best = 0.
    for t in range(start,end,300):
        if t not in bars:
            return None
        _,o,h,l,c,spread = bars[t]
        if not 0<l<=min(o,c)<=max(o,c)<=h or spread<0:
            return None
        px = h if sign==1 else l+max(1,spread)*POINTS[row['symbol']]
        best = max(best,sign*(px-price)/risk)
    return best


def losses(rows,pilot,bar_root):
    negative = [r for r in rows if r['net']<0]
    indexed = orders(pilot,{r['ticket'] for r in negative})
    details = []
    for symbol in sorted({r['symbol'] for r in negative}):
        bars = {}
        if symbol in POINTS:
            try:
                bars = {b[0]:b for b in read(bar_root/(symbol+'.bars'))}
            except (OSError,ValueError,TypeError,IndexError):
                pass
        for r in negative:
            if r['symbol']!=symbol:
                continue
            order = indexed.get(r['ticket'])
            if order and order[0] and order[0]!=symbol:
                order = None
            try:
                mfe = excursion(r,order,bars)
            except (TypeError,ValueError,IndexError):
                mfe = None
            details.append(dict(symbol=symbol,model=r.get('model') or UNKNOWN,side=order[1] if order else None,
                           end=r['end'],seconds=r['end']-r['start'],net=r['net'],fees=r['fees'],
                           mfe=round(mfe,3) if mfe is not None else None,
                           gave_back=mfe is not None and mfe>=.5))
    return sorted(details,key=lambda r:r['net'])


def summarize(cache,cut,pilot,bar_root):
    start = cut-DAY
    rows = sorted((dict(r,ticket=k) for k,r in cache.items() if r['end']<cut),
                  key=lambda r:(r['end'],r['seq']))
    today = between(rows,start,cut)
    prior = between(rows,start-DAY,start)
    groups = defaultdict(list)
    for r in rows:
        groups[r['symbol'],r.get('model') or UNKNOWN].append(r)
    result = []
    for (symbol,model),rs in groups.items():
        daily = between(rs,start,cut)
        if not daily:
            continue
        previous = between(rs,start-DAY,start)
        enough = len(rs)>=10 and model!=UNKNOWN
        last = net(rs[-5:]) if enough else None
        earlier = net(rs[-10:-5]) if enough else None
        result.append(dict(metrics(daily),symbol=symbol,model=model,
                      prev=net(previous) if previous else None,prev_n=len(previous),
                      recent=last,earlier=earlier,weak=enough and last<0<=earlier,
                      without=round(net(daily)-max(0,max(r['net'] for r in daily)),2)))
    result.sort(key=lambda r:(r['net'],r['symbol']))
    bad = losses(today,pilot,bar_root)
    known = sum(r['mfe'] is not None for r in bad)
    returned = [r for r in bad if r['gave_back']]
    hints = []
    if not today:
        hints.append('Sem fechamentos recuperados. Confira os sinais do motor e a disponibilidade do mercado antes de alterar filtros.')
    for r in result:
        label = r['symbol']+' · '+r['model']
        if r['weak']:
            hints.append(label+' · As últimas cinco passaram a prejuízo. Compare a direção e o horário das entradas com o bloco anterior.')
        if r['n']>=5 and r['net']>0 and r['without']<=0:
            hints.append(label+' · O lucro depende da melhor operação. Verifique a consistência em outro período.')
    if result and result[0]['net']<0:
        r=result[0]
        hints.append(r['symbol']+' · '+r['model']+' teve o pior saldo diário. Revise as perdas desta versão antes de ajustar a estratégia.')
    if returned:
        hints.append('Teste a proteção de lucro a partir de 0,5R em dados mais finos e compare com os stops originais, incluindo custos e ganhos interrompidos.')
    if not hints:
        hints.append('Sem alerta pelos critérios atuais. Continue coletando operações antes de alterar as regras.')
    return dict(day=date(start),start=start,end=cut,total=metrics(today),prior=metrics(prior),
                models=result,losses=bad,measured=known,returned=len(returned),
                returned_net=net(returned),hints=hints,
                partial_history=not rows or rows[0]['end']>start-DAY)


def laboratory(feed,now):
    labs, warnings = [], []
    for name,label in [('factory','Backtest Factory'),('alpha','Alpha Hunter')]:
        try:
            data = read(feed/(name+'.json'))
            if data['version']!=1 or not 0<=now-data['at']<=26*3600 or not data['assets']:
                raise ValueError()
            if data['errors']:
                warnings.append(label+' teve falhas parciais. Consulte os ativos na aba correspondente.')
            finalists = Counter(r['status'] for a in data['assets'] for r in a['rows'])
            labs.append(dict(name=label,at=data['at'],trials=sum(len(a['trials']) for a in data['assets']),
                             passed=finalists['pass'],watch=finalists['watch'],failed=finalists['fail']))
        except (OSError,KeyError,TypeError,ValueError):
            warnings.append(label+' sem resultado atualizado.')
    return labs,warnings


def build(now,feed=FEED,pilot=PILOT,bar_root=BARS):
    cut = midnight(now)
    audit = read(feed/'killer.json')
    if (audit['scope']!=sha256(b'41356269').hexdigest() or audit['pending']!=0
            or not cut<=audit['at']<=now or now-audit['at']>720
            or not isinstance(audit['cache'],dict) or not audit['cache']):
        raise ValueError('Auditoria da demo ausente, incompatível, incompleta ou atrasada')
    cache = audit['cache']
    result = summarize(cache,cut,pilot,bar_root)
    partial = sorted(between(cache.values(),cut,audit['at']+1),key=lambda r:(r['end'],r['seq']))
    labs,warnings = laboratory(feed,now)
    if result['partial_history']:
        warnings.append('Histórico curto. A comparação com a véspera pode estar incompleta.')
    if any(r['model']==UNKNOWN for r in result['models']):
        warnings.append('Há operações sem identificação de versão. Elas não geram alertas de deterioração.')
    return dict(version=1,at=now,audit_at=audit['at'],report=result,today=metrics(partial),
                labs=labs,warnings=warnings)


def publish(now,feed=FEED,store=STORE,pilot=PILOT,bar_root=BARS):
    data = build(now,feed,pilot,bar_root)
    day = data['report']['day']
    save(store/(day+'.json'),data)
    save(feed/'night.json',data,public=True)
    print('Night Shift',day,data['report']['total'])


if __name__=='__main__':
    publish(int(time.time()))
