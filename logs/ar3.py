import re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

with open(r'd:\oracle pro\logs\oracle_pro.log', 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()

recent = [l for l in lines if '2026-03-09' in l]
executed = []
for i, line in enumerate(recent):
    if 'risco' in line.lower() and ('SL=' in line or 'Size=' in line):
        sig = ''
        for j in range(max(0, i-4), i):
            if 'Sinal:' in recent[j] and ('BUY' in recent[j] or 'SELL' in recent[j]):
                sig = recent[j]
        executed.append((line[:19], line.strip(), sig.strip()))

print(f"Linhas hoje: {len(recent)}")
print(f"Ordens executadas (niveis calculados): {len(executed)}")
print("="*70)
print("TIME                | DIR  | Conf | LSTM | Tech | Regime        | R/R")
print("-"*70)
for ts, lvl, sig in executed:
    d  = re.search(r'Sinal: (\w+)', sig)
    c  = re.search(r'Conf: ([\d.]+)', sig)
    lc = re.search(r'LSTM: [\d.]+ \(([\d.]+)\)', sig)
    tc = re.search(r'cnica: \w+ \(([\d.]+)\)', sig)
    rg = re.search(r'Regime: (\S+)', sig)
    rr = re.search(r'RR=([\d.]+)', lvl)
    sl_m = re.search(r'SL=([\d.]+)', lvl)
    direction = d.group(1) if d else '?'
    conf      = c.group(1) if c else '?'
    lstm_c    = lc.group(1) if lc else '?'
    tech_s    = tc.group(1) if tc else '?'
    regime    = (rg.group(1) if rg else '?')[:13]
    rr_v      = rr.group(1) if rr else '?'
    print(f"{ts} | {direction:<4} | {conf:<4} | {lstm_c:<4} | {tech_s:<4} | {regime:<13} | {rr_v}")

print()
print("=== SINAIS BLOQUEADOS (BB + HTF) ===")
for l in recent:
    if 'REJEITADO' in l:
        print(l[10:].strip())
    elif 'BB' in l and ('bloqueado' in l.lower() or 'BLOCK' in l):
        print(l[10:].strip())

print()
print("=== GESTAO DE POSICOES ===")
for l in recent:
    if 'BREAKEVEN' in l or 'TRAILING' in l or 'EARLY' in l:
        # Limpa caracteres problematicos
        clean = l[10:].strip().encode('ascii', 'replace').decode('ascii')
        print(clean)
