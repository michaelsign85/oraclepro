"""Rebuild BTC strategy alerts from the confirmed, read-only QuantLab ledger."""
import math
from itertools import groupby

ARMS = ('F', 'SELL', 'E')
BAR = 900
INITIAL = 10000
MINIMUM = 15
FAILURES = (KeyError, ValueError, TypeError, IndexError, ArithmeticError, AttributeError)


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('Invalid amount')
    return value


def exits(study, arm):
    book = study['arms'][arm]
    seen, results = {}, []
    for trade in book['trades']:
        at = number(trade['at'])
        risk = number(trade['risk'])
        if not study['start'] <= at < study['until'] or at in seen or risk <= 0:
            raise ValueError('Invalid entry')
        seen[at] = trade
        if 'close_at' not in trade:
            continue
        end = number(trade['close_at']) + BAR
        if not at+BAR <= end <= study['stamp']:
            raise ValueError('Unconfirmed exit')
        results.append((end, at, number(trade['net']), risk))
    validate(results, book['closed'], book['realized'])
    return seen, results


def validate(results, count, net):
    if len(results) != count or abs(sum(t[2] for t in results)-number(net)) > .005001:
        raise ValueError('Inconsistent ledger')


def selected(study, selector, books):
    if selector['stamp'] != study['stamp'] or selector['start'] != study['start']:
        raise ValueError('Unexpected study')
    results = []
    last = None
    for row in selector['log']:
        at = number(row['at'])
        if last is not None and at <= last:
            raise ValueError('Invalid sequence')
        last = at
        if row['arm'] is None:
            if 'net' in row:
                raise ValueError('Result without selection')
            continue
        trade = books[row['arm']][at]
        fraction = number(row['weight']) / 100
        if not 0 < fraction <= 1 or ('close_at' in trade) != ('net' in row):
            raise ValueError('Inconsistent selection')
        if 'net' in row:
            net = number(row['net'])
            if row['end'] != trade['close_at']+BAR or abs(net-trade['net']*fraction) > .000001:
                raise ValueError('Unexpected outcome')
            results.append((row['end'], at, net, trade['risk']*fraction))
    validate(results, selector['closed'], selector['net'])
    return results


def summarize(arm, trades):
    # One transition per rule at the close of each M15, even on simultaneous exits.
    equity = peak = INITIAL
    returns, events, active = [], [], {}
    metrics = dict(closed=0, recent=None, prior=None, streak=0, dd=0, last=None)
    for end, group in groupby(sorted(trades), key=lambda t: t[0]):
        for _, _, net, risk in group:
            equity += net
            returns.append(number(net/risk))
            metrics['streak'] = metrics['streak']+1 if net < -1e-7 else 0
        peak = max(peak, equity)
        n = len(returns)
        dd = 100*(peak-equity)/peak
        current = sum(returns[-5:])/5 if n >= 5 else None
        prior = sum(returns[-15:-5])/10 if n >= MINIMUM else None
        metrics.update(closed=n, last=end, dd=dd, recent=current, prior=prior)
        levels = {}
        if prior is not None and current < 0 and prior-current >= .25-1e-10:
            levels['decline'] = 2 if prior-current >= .50-1e-10 else 1
        if metrics['streak'] >= 3:
            levels['streak'] = 2 if metrics['streak'] >= 5 else 1
        if dd >= 2-1e-10:
            levels['drawdown'] = 2 if dd >= 5-1e-10 else 1
        for key in ('decline', 'streak', 'drawdown'):
            previous = active.get(key)
            level = levels.get(key, 0)
            if not level:
                if previous:
                    previous['resolved'] = end
                    del active[key]
                continue
            if previous is None:
                previous = dict(arm=arm, rule=key, start=end, resolved=None, maximum=level)
                events.append(previous)
                active[key] = previous
            previous.update(level=level, maximum=max(previous['maximum'], level), **metrics)
    return dict(arm=arm, level=max((a['level'] for a in active.values()), default=0), **metrics), events


def report(data):
    now = data['now']
    study = data.get('study')
    out = dict(now=now, stamp=None, issues=[], rows=[], alerts=[], history=[], pending=False,
               done=data['phase']=='done', minimum=MINIMUM)
    if not study or data['phase'] not in ('ok','done'):
        out['issues'].append('Coleta indisponível ou atrasada. Avaliação suspensa.')
        return out
    stamp = study['stamp']
    if not out['done'] and not 0 <= now-stamp <= 1800:
        out['issues'].append('Último M15 fora do prazo. Avaliação suspensa.')
        return out
    out['stamp'] = stamp
    if study['missed']:
        out['issues'].append(f"{study['missed']} hora(s) sem avaliação H1 no estudo.")
    if not out['done'] and data['tick'] is None:
        out['issues'].append('Cotação ao vivo indisponível. Resultados encerrados preservados.')
    books = {}
    for arm in (*ARMS, 'Orquestrador'):
        try:
            if arm in ARMS:
                books[arm], trades = exits(study, arm)
            elif data.get('selector') is None:
                if 0 <= now-study['seen'] <= 180:
                    out['pending'] = True
                else:
                    out['issues'].append('Orquestrador sem relatório para esta leitura M15.')
                continue
            else:
                trades = selected(study, data['selector'], books)
            row, events = summarize(arm, trades)
            out['rows'].append(row)
            for event in events:
                out['alerts' if event['resolved'] is None else 'history'].append(event)
        except FAILURES:
            out['issues'].append(arm+' · histórico inconsistente. Avaliação suspensa.')
    out['alerts'].sort(key=lambda a:(a['level'], a['start']), reverse=True)
    out['history'].sort(key=lambda a:a['resolved'], reverse=True)
    return out
