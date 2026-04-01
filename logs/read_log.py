import sys

with open(r'd:\oracle pro\logs\oracle_pro.log', 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()

keywords = ['LOSS', 'ERROR', 'WARN', 'Sinal:', 'BLOCK', 'TRAILING', 'BREAKEVEN', 
            'EARLY', 'R/R', 'Regime', 'Conf:', 'REJEITADO', 'flip-flop', 'SL=', 
            'TP=', 'Niveis', 'encerr', 'Posicao', 'ordem', 'ticket', 'daily', 
            'diario', 'LIMITE', 'insuficiente', 'descartada', 'ignorado']

filtered = [l for l in lines if any(k in l for k in keywords)]

with open(r'd:\oracle pro\logs\filtered_out.txt', 'w', encoding='utf-8') as out:
    out.write(f'Total lines: {len(lines)}, Filtered: {len(filtered)}\n')
    out.write('='*80 + '\n')
    for line in filtered[-200:]:
        out.write(line.rstrip() + '\n')

print(f'Done. Total: {len(lines)}, Filtered written: {min(200, len(filtered))}')
