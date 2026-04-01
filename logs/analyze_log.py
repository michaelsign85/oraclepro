with open(r'd:\oracle pro\logs\oracle_pro.log', 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()

# Analyze signal statistics
buy_signals = 0
sell_signals = 0
neutral_signals = 0
rejected = 0
executed = 0
lstm_confidences = []
tech_strengths = []
final_confs = []

for line in lines:
    if 'Sinal: BUY' in line and 'LSTM:' in line:
        buy_signals += 1
        try:
            import re
            conf = re.search(r'Conf: ([\d.]+)', line)
            if conf:
                final_confs.append(float(conf.group(1)))
            lstm = re.search(r'LSTM: [\d.]+ \(([\d.]+)\)', line)
            if lstm:
                lstm_confidences.append(float(lstm.group(1)))
            tech = re.search(r'Técnica: \w+ \(([\d.]+)\)', line)
            if tech:
                tech_strengths.append(float(tech.group(1)))
        except:
            pass
    elif 'Sinal: SELL' in line and 'LSTM:' in line:
        sell_signals += 1
        try:
            import re
            conf = re.search(r'Conf: ([\d.]+)', line)
            if conf:
                final_confs.append(float(conf.group(1)))
        except:
            pass
    elif 'Sinal: NEUTRAL' in line and 'LSTM:' in line:
        neutral_signals += 1
    
    if 'REJEITADO' in line:
        rejected += 1
    if 'Níveis de risco' in line:
        executed += 1

total = buy_signals + sell_signals + neutral_signals
print(f"=== ANÁLISE DE SINAIS (Total: {total} sinais) ===")
print(f"BUY:     {buy_signals} ({buy_signals/total*100:.1f}%)")
print(f"SELL:    {sell_signals} ({sell_signals/total*100:.1f}%)")
print(f"NEUTRAL: {neutral_signals} ({neutral_signals/total*100:.1f}%)")
print()
print(f"=== EXECUÇÕES ===")
print(f"Ordens enviadas: {executed}")
print(f"Sinais rejeitados (HTF): {rejected}")
print()

# LSTM confidence distribution
if lstm_confidences:
    import statistics
    print(f"=== CONFIANÇA LSTM (em sinais BUY) ===")
    print(f"Média: {statistics.mean(lstm_confidences):.3f}")
    print(f"Máx:   {max(lstm_confidences):.3f}")
    print(f"Mín:   {min(lstm_confidences):.3f}")
    very_low = [c for c in lstm_confidences if c < 0.1]
    low = [c for c in lstm_confidences if 0.1 <= c < 0.2]
    ok = [c for c in lstm_confidences if c >= 0.2]
    print(f"< 0.10: {len(very_low)} sinais | 0.10-0.20: {len(low)} | >0.20: {len(ok)}")
    print()

if final_confs:
    print(f"=== CONFIANÇA FINAL (BUY/SELL) ===")
    print(f"Média: {statistics.mean(final_confs):.3f}")
    lt025 = [c for c in final_confs if c < 0.25]
    lt035 = [c for c in final_confs if 0.25 <= c < 0.35]
    gt035 = [c for c in final_confs if c >= 0.35]
    print(f"< 0.25: {len(lt025)} | 0.25-0.35: {len(lt035)} | >0.35: {len(gt035)}")

# Check for breakeven/trailing issues
be_errors = sum(1 for l in lines if 'Falha ao modificar' in l)
be_ok = sum(1 for l in lines if 'BREAKEVEN' in l and 'Falha' not in l)
trailing_ok = sum(1 for l in lines if 'TRAILING' in l and 'Falha' not in l)
print()
print(f"=== BREAKEVEN/TRAILING ===")
print(f"BREAKEVEN ativado: {be_ok}")
print(f"TRAILING ativado: {trailing_ok}")
print(f"Erros 'No changes' (modify loop): {be_errors}")
print()
print("=== PROBLEMAS DETECTADOS ===")
print(f"1. Breakeven gerando erros 'No changes' em loop: {be_errors} vezes")
print(f"2. LSTM confidence muito baixa (media: {statistics.mean(lstm_confidences):.3f})" if lstm_confidences else "")
print(f"3. {rejected} sinais rej. por HTF — muitos bons trades bloqueados?")
