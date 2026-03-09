import re
from datetime import datetime

with open(r'd:\oracle pro\logs\oracle_pro.log', 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()

print(f"Total de linhas: {len(lines)}")

# Pegar apenas linhas das últimas 2 horas (após 23:30 de 2026-03-09)
recent = []
for line in lines:
    if '2026-03-09' in line:
        recent.append(line)

print(f"Linhas de hoje (2026-03-09): {len(recent)}")
print("="*80)

# Separar sinais executados (Níveis de risco = ordem enviada) dos bloqueados
executed_orders = []
for i, line in enumerate(recent):
    if 'Níveis de risco' in line:
        # Pegar contexto: linha do sinal antes
        signal_line = ""
        for j in range(max(0, i-3), i):
            if 'Sinal:' in recent[j] and ('BUY' in recent[j] or 'SELL' in recent[j]):
                signal_line = recent[j].strip()
        executed_orders.append({
            'time': line[:19],
            'levels': line.strip(),
            'signal': signal_line
        })

print(f"\n=== ORDENS EXECUTADAS HOJE: {len(executed_orders)} ===")
for o in executed_orders:
    print(f"\n{o['time']}")
    if o['signal']:
        # Extrair info do sinal
        s = o['signal']
        print(f"  SINAL:  {s[s.find('Sinal:'):s.find('|')+50][:120]}")
    print(f"  NÍVEIS: {o['levels'][o['levels'].find('Níveis'):o['levels'].find('RR')+10]}")

# Mostrar rejeitados por BB/HTF
print("\n\n=== SINAIS REJEITADOS ===")
rejected = [l.strip() for l in recent if 'REJEITADO' in l or 'BLOCK' in l.upper() or 'bloqueado' in l]
for r in rejected[-30:]:
    print(r)

# Mostrar breakeven/trailing/early exit
print("\n\n=== GESTÃO DE POSIÇÕES ===")
mgmt = [l.strip() for l in recent if any(k in l for k in ['BREAKEVEN', 'TRAILING', 'EARLY EXIT', 'SCALP BUY bloqueado', 'SCALP SELL bloqueado'])]
for m in mgmt[-20:]:
    print(m)
