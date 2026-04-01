
import re
from datetime import datetime
from collections import defaultdict

log_file = r'd:\oracle pro\logs\oracle_pro.log'

with open(log_file, 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()

print(f'Total linhas no log: {len(lines)}')

# Find dates range in log
dates_found = set()
for line in lines:
    m = re.match(r'(\d{4}-\d{2}-\d{2})', line)
    if m:
        dates_found.add(m.group(1))

dates_sorted = sorted(dates_found)
print(f'Datas cobertas: {dates_sorted[0]} ate {dates_sorted[-1]}')
print(f'Total de datas unicas: {len(dates_sorted)}')
print(f'Todas datas: {dates_sorted}')

# Count key events
executed = 0
rejected = 0
closed = 0
sl_hits = 0
tp_hits = 0
breakeven = 0
trailing = 0
errors = 0
invalid_stops = 0

# Per day stats
day_stats = defaultdict(lambda: {
    'exec': 0, 'closed': 0, 'sl': 0, 'tp': 0, 'be': 0,
    'rejected': 0, 'errors': 0
})

# Account balance tracking
balances = []

# Executed trades details
trades = []

for line in lines:
    m = re.match(r'(\d{4}-\d{2}-\d{2})', line)
    day = m.group(1) if m else None

    if 'Ordem executada' in line or 'Ordem executada' in line:
        executed += 1
        if day:
            day_stats[day]['exec'] += 1
        # Extract ticket, symbol, direction, lot
        tm = re.search(r'Ticket: (\d+).*?(BUY|SELL)\s+([\d.]+)\s+lots\s+@\s+([\d.]+)', line)
        if tm:
            trades.append({
                'day': day,
                'ticket': tm.group(1),
                'dir': tm.group(2),
                'lots': float(tm.group(3)),
                'price': float(tm.group(4))
            })

    if 'REJEITADO' in line:
        rejected += 1
        if day:
            day_stats[day]['rejected'] += 1

    if 'fechada com sucesso' in line or 'fechada com suce' in line:
        closed += 1
        if day:
            day_stats[day]['closed'] += 1

    if 'STOP LOSS' in line or 'stop_loss' in line.lower():
        sl_hits += 1
        if day:
            day_stats[day]['sl'] += 1

    if 'TAKE PROFIT' in line or 'take_profit' in line.lower():
        tp_hits += 1
        if day:
            day_stats[day]['tp'] += 1

    if 'BREAKEVEN' in line or 'Breakeven' in line:
        breakeven += 1
        if day:
            day_stats[day]['be'] += 1

    if 'trailing' in line.lower():
        trailing += 1

    if '| ERROR' in line:
        errors += 1
        if day:
            day_stats[day]['errors'] += 1

    if 'Invalid stops' in line:
        invalid_stops += 1

    # Balance
    bm = re.search(r'Saldo:\s*([\d.]+)', line)
    if bm:
        balances.append((day, float(bm.group(1))))

print('\n=== RESUMO GERAL ===')
print(f'Ordens executadas:    {executed}')
print(f'Sinais REJEITADOS:    {rejected}')
print(f'Posicoes fechadas:    {closed}')
print(f'Stop Loss atingido:   {sl_hits}')
print(f'Take Profit atingido: {tp_hits}')
print(f'Breakeven ativado:    {breakeven}')
print(f'Trailing stop:        {trailing}')
print(f'Erros totais:         {errors}')
print(f'Invalid stops:        {invalid_stops}')

print('\n=== STATS POR DIA ===')
for d in sorted(day_stats.keys()):
    s = day_stats[d]
    print(f"{d}: exec={s['exec']:4d}  fechadas={s['closed']:4d}  SL={s['sl']:3d}  TP={s['tp']:3d}  BE={s['be']:3d}  rejeitados={s['rejected']:4d}  erros={s['errors']:3d}")

print('\n=== SALDOS REGISTRADOS ===')
for b in balances:
    print(f"  {b[0]}: $ {b[1]:.2f}")

if balances:
    print(f'\nSaldo inicial: $ {balances[0][1]:.2f}')
    print(f'Saldo final:   $ {balances[-1][1]:.2f}')
    print(f'Variacao:      $ {balances[-1][1] - balances[0][1]:.2f}')

print('\n=== PERIODO MAIS RECENTE (Mar 11-13) ===')
recent_trades = [t for t in trades if t['day'] and t['day'] >= '2026-03-11']
buys = [t for t in recent_trades if t['dir'] == 'BUY']
sells = [t for t in recent_trades if t['dir'] == 'SELL']
print(f'Operacoes Mar 11-13: {len(recent_trades)} total')
print(f'  BUY:  {len(buys)}')
print(f'  SELL: {len(sells)}')

# Symbols breakdown
syms = defaultdict(int)
for t in recent_trades:
    syms[t['day']] += 1
print('\nPor dia (11-13):')
for d in sorted(syms.keys()):
    print(f'  {d}: {syms[d]} operacoes')
