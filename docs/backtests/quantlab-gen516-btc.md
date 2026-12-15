# QuantLab 5.16 · BTCUSD · Breakeven e contador de perdas

[28 simulações em CSV](quantlab-gen516-trials.csv) · [Risco por operação](quantlab-gen516-risk.csv) · [Curvas e métricas](quantlab-gen516-btc.json) · [Gen 5.15](quantlab-gen515-btc.md)

**Manter o contador neutro nas saídas de zero reduziu o drawdown nos quatro cenários frente ao BE 0,5R.** O lucro caiu nos dois de 2025 e subiu nos dois de 2026. O filtro de volatilidade obteve a menor queda máxima nos quatro cenários. A saída antecipada teve a maior soma de lucros dos dois anos em cada cenário de custo. Nenhum ajuste aumentou o lucro em todos os cenários contra o BE sozinho. A demo permaneceu intacta.

## Protocolo

Usamos os mesmos sinais, modelo XGBoost congelado e históricos das gerações 5.14 e 5.15. Capital de US$ 10.000 reiniciado em janeiro, 2025 completo e 2026 até 14 de dezembro inclusive, UTC. Duração máxima de 24 h nas compras e 12 h nas vendas. Entradas BUY de tendência H4 com EV mínimo de US$ 0,75 e ajuste de volatilidade de 25%. Vendas técnicas de rompimento com eficiência H1 absoluta ≥ 20% e trailing de 0,25R após 0,5R. Stop de 2 ATR e alvo de 3 ATR. Duas vagas compartilhadas, risco de até 2% por entrada e exposição bruta de até 50%. Três perdas consecutivas cortam ambos os limites pela metade antes do ajuste por volatilidade.

**Controles.** A Gen 5.14 mantém a saída original. A referência principal BE 0,5R move o stop da compra após um fechamento M15 avançar metade da distância inicial ao stop. A mudança só vale na barra seguinte. Inclui custos já conhecidos. Gaps e swap posterior podem resultar em perda. No contador original uma saída não negativa encerra a sequência de perdas.

**Cinco testes isolados.** Todos partem de BE 0,5R e conservam as demais regras, inclusive a gestão original nos testes de volatilidade e saída antecipada.

- **Zero neutro.** Valor absoluto líquido inferior a US$ 0,005 preserva o contador antes ou depois do corte. Os únicos casos nesse intervalo foram saídas pelo breakeven. O saldo mantém a precisão original.
- **Retomada com lucro.** Até a terceira perda, vale o contador original. Depois do corte, só lucro líquido de pelo menos US$ 0,005 restaura os limites. A tolerância de meio centavo nas duas variantes evita tratar frações de centavo como uma vitória. Uma execução de BE com prejuízo efetivo continua sendo perda.
- **Contadores separados.** BUY e SELL têm sequências de perdas independentes. O zero continua reiniciando a sequência da própria direção. Vagas e capital seguem compartilhados.
- **Volatilidade alta.** Só compra com desvio padrão dos 24 retornos logarítmicos horários acima da mediana das 720 janelas anteriores ao bloco atual, com no mínimo 648 observações válidas. Mantém o ajuste de lote de 25%.
- **Saída antecipada.** Após três fechamentos M15 decrescentes desde a entrada e perda de pelo menos 0,5R, sai na próxima abertura disponível, respeitando stop ou alvo já ultrapassados na abertura. O BE continua disponível para proteger o avanço.

## Resultados anuais

Valores em US$ após custos. Δ compara o líquido da carteira com BE 0,5R sozinho. DD é a queda máxima do patrimônio considerando marcações M15, com posições abertas. As quedas máximas em dólares e percentual podem ocorrer em datas diferentes. Os valores arredondados podem divergir em um centavo.

### 2025 · Custos · Referência

| Regra | N | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| 5.14 sem BE | 217 | 500,31 | 1.273,59 | 238,32 | 1.773,90 | -282,95 | 601,37 | 5,85 | 9 |
| BE 0,5R | 222 | 697,75 | 1.359,09 | 240,64 | 2.056,85 | 0,00 | 411,38 | 4,01 | 9 |
| Zero neutro | 220 | 641,89 | 1.349,32 | 236,36 | 1.991,21 | -65,64 | 311,13 | 3,04 | 8 |
| Retomada com lucro | 222 | 711,77 | 1.388,20 | 238,90 | 2.099,97 | 43,12 | 311,13 | 3,04 | 9 |
| Contadores separados | 221 | 671,62 | 1.357,47 | 237,79 | 2.029,09 | -27,76 | 439,75 | 4,29 | 9 |
| Vol. alta | 137 | 786,45 | 1.395,64 | 174,56 | 2.182,08 | 125,23 | 299,42 | 2,88 | 9 |
| Saída antecipada | 232 | 988,53 | 1.334,90 | 234,53 | 2.323,43 | 266,58 | 339,01 | 3,28 | 9 |

### 2026 · Custos · Referência

| Regra | N | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| 5.14 sem BE | 189 | 310,77 | 2.132,44 | 260,84 | 2.443,21 | 101,34 | 653,07 | 5,56 | 8 |
| BE 0,5R | 191 | 405,18 | 1.936,68 | 259,63 | 2.341,87 | 0,00 | 765,12 | 7,04 | 8 |
| Zero neutro | 192 | 415,46 | 2.052,13 | 259,23 | 2.467,59 | 125,72 | 727,09 | 5,84 | 8 |
| Retomada com lucro | 192 | 421,20 | 2.057,84 | 259,84 | 2.479,04 | 137,17 | 727,09 | 5,84 | 8 |
| Contadores separados | 191 | 388,72 | 2.031,53 | 253,31 | 2.420,25 | 78,38 | 765,12 | 7,04 | 9 |
| Vol. alta | 147 | 270,27 | 2.131,62 | 207,97 | 2.401,89 | 60,02 | 616,28 | 5,07 | 9 |
| Saída antecipada | 195 | 392,42 | 1.948,70 | 221,57 | 2.341,13 | -0,74 | 666,89 | 6,09 | 9 |

### 2025 · Custos · Altos

| Regra | N | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| 5.14 sem BE | 219 | 439,69 | 1.239,22 | 532,56 | 1.678,91 | -121,27 | 678,57 | 6,61 | 8 |
| BE 0,5R | 221 | 573,57 | 1.226,61 | 562,10 | 1.800,18 | 0,00 | 406,56 | 3,98 | 7 |
| Zero neutro | 221 | 496,47 | 1.243,22 | 547,03 | 1.739,69 | -60,49 | 406,10 | 3,97 | 6 |
| Retomada com lucro | 220 | 589,68 | 1.244,54 | 551,16 | 1.834,22 | 34,04 | 393,13 | 3,82 | 7 |
| Contadores separados | 223 | 493,10 | 1.247,72 | 550,90 | 1.740,82 | -59,36 | 448,12 | 4,38 | 7 |
| Vol. alta | 137 | 729,77 | 1.252,70 | 381,19 | 1.982,47 | 182,29 | 299,67 | 2,89 | 9 |
| Saída antecipada | 232 | 836,83 | 1.221,63 | 573,87 | 2.058,46 | 258,28 | 347,71 | 3,38 | 7 |

### 2026 · Custos · Altos

| Regra | N | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| 5.14 sem BE | 185 | -44,57 | 1.676,49 | 638,30 | 1.631,91 | -101,12 | 700,86 | 6,02 | 8 |
| BE 0,5R | 189 | 168,91 | 1.564,12 | 640,32 | 1.733,03 | 0,00 | 742,49 | 6,95 | 8 |
| Zero neutro | 191 | 266,86 | 1.643,79 | 633,51 | 1.910,66 | 177,63 | 695,68 | 5,84 | 10 |
| Retomada com lucro | 188 | 176,17 | 1.553,74 | 630,13 | 1.729,91 | -3,12 | 700,86 | 5,96 | 8 |
| Contadores separados | 192 | 121,17 | 1.594,67 | 634,93 | 1.715,83 | -17,20 | 742,49 | 6,95 | 9 |
| Vol. alta | 143 | 107,23 | 1.624,01 | 503,40 | 1.731,24 | -1,79 | 630,05 | 5,44 | 7 |
| Saída antecipada | 192 | 251,16 | 1.564,50 | 607,22 | 1.815,66 | 82,63 | 682,28 | 5,88 | 8 |

## O que mudou com o contador neutro

Na carteira de referência de 2025, 35 das 37 compras encerradas pelo BE ficaram no zero ao centavo. Duas perderam mais de US$ 2. Em 2026, todas as 27 saídas de BE com custos de referência ficaram no zero. Os contadores usam apenas saídas já concluídas, ordenadas por barra de saída e, no empate, por horário de entrada. Os horários abaixo identificam a entrada em UTC.

- Em 10/02/2026 às 21h, a compra de 0,07 lote perdeu US$ 110,27 com ou sem neutralidade. Havia duas perdas anteriores. A saída no zero de 09/02 não contava como uma terceira perda.
- Já em 16/02 a compra das 02h zerou com o corte de risco ativo. Na venda de 18/02 às 20h, o limite anterior voltou a 2% e o neutro permaneceu em 1%. O lote passou de 0,07 para 0,03 e a perda caiu de US$ 82,87 para US$ 35,52. A retomada com lucro também preservou o corte.
- Manter uma sequência parcial pode reduzir o tamanho de uma vencedora. Em 21/05/2025 às 21h, a compra do neutro rendeu US$ 69,88 com 0,02 lote. A retomada com lucro entrou com 0,04 e rendeu US$ 139,76.
- Com custos altos em 2026, o neutro reduziu a perda de duas operações em 23 e 26 de fevereiro em cerca de US$ 97 frente à retomada com lucro. A ordem em que as operações ocorrem afeta os resultados.

O CSV de risco usa 1 para BUY e −1 para SELL. A coluna loss_state limita o contador a 3, indicando corte ativo a partir desse valor. O teto registrado inclui o ajuste adicional de volatilidade.

| Ano | Custos | Regra | BUY reduzido | SELL reduzido | Δ BUY | Δ SELL | Δ patrimônio líquido | Δ DD (p.p.) |
|---|---|---|---|---|---|---|---|---|
| 2025 | Referência | BE 0,5R | 5 | 4 | 0,00 | 0,00 | 0,00 | 0,00 |
| 2025 | Referência | Zero neutro | 10 | 7 | -55,86 | -9,77 | -65,64 | -0,98 |
| 2025 | Referência | Retomada com lucro | 9 | 6 | 14,02 | 29,11 | 43,12 | -0,98 |
| 2025 | Referência | Contadores separados | 5 | 3 | -26,13 | -1,62 | -27,76 | 0,28 |
| 2025 | Altos | BE 0,5R | 6 | 5 | 0,00 | 0,00 | 0,00 | 0,00 |
| 2025 | Altos | Zero neutro | 10 | 8 | -77,10 | 16,61 | -60,49 | -0,01 |
| 2025 | Altos | Retomada com lucro | 9 | 7 | 16,11 | 17,93 | 34,04 | -0,16 |
| 2025 | Altos | Contadores separados | 8 | 3 | -80,47 | 21,11 | -59,36 | 0,41 |
| 2026 | Referência | BE 0,5R | 5 | 6 | 0,00 | 0,00 | 0,00 | 0,00 |
| 2026 | Referência | Zero neutro | 12 | 9 | 10,28 | 115,45 | 125,72 | -1,20 |
| 2026 | Referência | Retomada com lucro | 11 | 9 | 16,02 | 121,16 | 137,17 | -1,21 |
| 2026 | Referência | Contadores separados | 8 | 2 | -16,46 | 94,85 | 78,38 | 0,00 |
| 2026 | Altos | BE 0,5R | 5 | 7 | 0,00 | 0,00 | 0,00 | 0,00 |
| 2026 | Altos | Zero neutro | 14 | 9 | 97,95 | 79,67 | 177,63 | -1,11 |
| 2026 | Altos | Retomada com lucro | 12 | 9 | 7,26 | -10,38 | -3,12 | -0,98 |
| 2026 | Altos | Contadores separados | 8 | 3 | -47,74 | 30,55 | -17,20 | 0,00 |

## Estabilidade mensal e sensibilidade

Meses acima, iguais e abaixo do BE sozinho pelo mês de encerramento. Lucros e custos são somas de carteiras anuais independentes, sem capitalização entre anos. O pior DD é o maior percentual entre os dois anos.

| Custos | Regra | Acima | Iguais | Abaixo | Custos US$ | Líquido | Δ | Pior DD % |
|---|---|---|---|---|---|---|---|---|
| Referência | 5.14 sem BE | 11 | 0 | 13 | 499,16 | 4.217,11 | -181,61 | 5,85 |
| Referência | BE 0,5R | 0 | 24 | 0 | 500,27 | 4.398,72 | 0,00 | 7,04 |
| Referência | Zero neutro | 8 | 8 | 8 | 495,59 | 4.458,80 | 60,08 | 5,84 |
| Referência | Retomada com lucro | 10 | 9 | 5 | 498,74 | 4.579,01 | 180,29 | 5,84 |
| Referência | Contadores separados | 7 | 10 | 7 | 491,10 | 4.449,34 | 50,62 | 7,04 |
| Referência | Vol. alta | 12 | 0 | 12 | 382,53 | 4.583,97 | 185,25 | 5,07 |
| Referência | Saída antecipada | 13 | 1 | 10 | 456,10 | 4.664,56 | 265,84 | 6,09 |
| Altos | 5.14 sem BE | 12 | 0 | 12 | 1.170,86 | 3.310,82 | -222,39 | 6,61 |
| Altos | BE 0,5R | 0 | 24 | 0 | 1.202,42 | 3.533,21 | 0,00 | 6,95 |
| Altos | Zero neutro | 10 | 9 | 5 | 1.180,54 | 3.650,35 | 117,14 | 5,84 |
| Altos | Retomada com lucro | 7 | 13 | 4 | 1.181,29 | 3.564,13 | 30,92 | 5,96 |
| Altos | Contadores separados | 5 | 10 | 9 | 1.185,83 | 3.456,65 | -76,56 | 6,95 |
| Altos | Vol. alta | 13 | 1 | 10 | 884,59 | 3.713,71 | 180,50 | 5,44 |
| Altos | Saída antecipada | 17 | 0 | 7 | 1.181,09 | 3.874,12 | 340,91 | 5,88 |

As faixas abaixo são os percentis 5 e 95 da diferença de lucro em 10.000 reamostragens pareadas de blocos circulares de dias de resultado realizado. O recálculo sem lacunas exclui três horários de entrada em 2025 e um em 2026, comuns a todas as variantes. Os intervalos do contador neutro incluem zero.

| Ano | Custos | Δ neutro | P5 7d | P95 7d | P5 28d | P95 28d | Δ sem lacunas | Δ DD sem lacunas (p.p.) |
|---|---|---|---|---|---|---|---|---|
| 2025 | Referência | -65,64 | -267,10 | 136,10 | -282,31 | 144,63 | -44,82 | -0,98 |
| 2025 | Altos | -60,49 | -258,92 | 127,36 | -266,34 | 135,48 | -63,86 | -0,01 |
| 2026 | Referência | 125,72 | -91,16 | 368,00 | -100,49 | 427,04 | 125,72 | -1,20 |
| 2026 | Altos | 177,63 | -46,36 | 430,62 | -26,15 | 422,28 | 177,63 | -1,11 |

O teste unilateral de máximo das cinco diferenças de retornos diários centradas e padronizadas por período e custo não apontou melhoria significativa a 5%. A correção não inclui a pesquisa das gerações anteriores. Estes períodos já participaram da escolha dos parâmetros. A queda máxima dentro de uma vela pode ser maior que a registrada.

## Custos e reprodução

Na referência usamos o spread da barra anterior, derrapagem a mercado de US$ 0,002 por BTC e comissão zero. No cenário alto usamos spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 e comissão de US$ 6 por lote de ida e volta. Swap estimado de −17,59% ao ano dividido por 360, às 22h UTC e triplo na segunda-feira.

Os oito controles reproduziram a Gen 5.15. Uma auditoria separada recalculou os estados de risco, limites e saídas de 5.521 posições contando repetições. Duas execuções reproduziram os registros, o JSON e o CSV de resultados byte por byte. Passaram 125 testes e 20 combinações do painel. A geração do painel só requer o JSON e Python. A reprodução completa requer o ambiente QuantLab, históricos, modelo e pasta de saída nova.

```powershell
python -B gen516_report.py docs/backtests/quantlab-gen516-btc.json ../QuantLab-Gen516.html
python -B gen516.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen516-replica
python -B gen516_audit.py ../quantlab-results/gen516-replica ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_gen512.py tests/test_gen513.py tests/test_gen514.py tests/test_gen515.py tests/test_gen516.py tests/test_robustness.py --tb=short
```
