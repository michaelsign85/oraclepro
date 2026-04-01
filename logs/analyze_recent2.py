import re

with open(r'd:\oracle pro\logs\oracle_pro.log', 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()

# Pegar apenas linhas de hoje 2026-03-09
recent = [l for l in lines if '2026-03-09' in l]
print(f"Linhas hoje: {len(recent)}")
print("="*80)

# === ORDENS EXECUTADAS ===
executed_orders = []
for i, line in enumerate(recent):
    if 'Niveis de risco' in line or 'N\xedveis de risco' in line or 'veis de risco' in line:
        signal_line = ""
        for j in range(max(0, i-4), i):
            if 'Sinal:' in recent[j] and ('BUY' in recent[j] or 'SELL' in recent[j]):
                signal_line = recent[j].strip()
        executed_orders.append((line[:19], line.strip(), signal_line))

print(f"\n=== ORDENS EXECUTADAS: {len(executed_orders)} ===")
for ts, lvl, sig in executed_orders:
    # Extrair direcao e conf do sinal
    dir_match = re.search(r'Sinal: (\w+)', sig)
    conf_match = re.search(r'Conf: ([\d.]+)', sig)
    lstm_match = re.search(r'LSTM: [\d.]+ \(([\d.]+)\)', sig)
    tech_match = re.search(r'cnica: \w+ \(([\d.]+)\)', sig)
    regime_match = re.search(r'Regime: (\w+)', sig)
    rr_match = re.search(r'RR=([\d.]+)', lvl)
    
    direction = dir_match.group(1) if dir_match else '?'
    conf = conf_match.group(1) if conf_match else '?'
    lstm_c = lstm_match.group(1) if lstm_match else '?'
    tech_s = tech_match.group(1) if tech_match else '?'
    regime = regime_match.group(1) if regime_match else '?'
    rr = rr_match.group(1) if rr_match else '?'
    
    print(f"{ts} | {direction} | Conf={conf} | LSTM={lstm_c} | Tech={tech_s} | {regime} | R/R={rr}")

# === SINAIS BLOQUEADOS ===
print(f"\n=== SINAIS BLOQUEADOS/REJEITADOS ===")
blocks = [l.strip() for l in recent if 'REJEITADO' in l or 'bloqueado' in l.lower() or 'BLOCK' in l]
for b in blocks:
    print(b[10:])  # Remove timestamp redundante

# === GESTÃO ===
print(f"\n=== BREAKEVEN / TRAILING / EARLY EXIT ===")
mgmt_kw = ['BREAKEVEN', 'TRAILING', 'EARLY', 'bloqueado \xe2\x80\x94 pre']
mgmt = [l.strip() for l in recent if any(k in l for k in mgmt_kw)]
for m in mgmt[-15:]:
    print(m[10:])
