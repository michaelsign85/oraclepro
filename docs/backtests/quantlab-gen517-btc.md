# QuantLab 5.17 · BTCUSD · Seis combinações de gestão e saída

[36 carteiras](quantlab-gen517-trials.csv) · [Monte Carlo](quantlab-gen517-monte.csv) · [Resultados mensais e trajetórias históricas](quantlab-gen517-btc.json) · [Gen 5.16](quantlab-gen516-btc.md)

**E liderou em lucro em 2025 e B em 2026.** Ambas melhoraram o lucro e o drawdown frente ao breakeven de 0,5R sozinho nos quatro cenários. F foi a finalista defensiva de 2025 e teve o menor drawdown no percentil 95 do Monte Carlo combinado. A demo permaneceu inalterada.

## Critérios e regras

Com os resultados de 2025 congelamos duas escolhas antes de calcular 2026. Para lucro usamos o maior dos mínimos entre os cenários de custo. Para risco, o menor dos máximos de drawdown percentual. E venceu em lucro com piso de US$ 2.071,27. F venceu em risco com pior queda de 2,877%, próxima aos 2,890% de A e D. B foi destacada depois de ver 2026. Os dois anos já foram analisados em gerações anteriores. Ainda precisamos de dados independentes para confirmar a vantagem.

Todas as carteiras usam o breakeven de 0,5R no BUY. A referência principal conserva o contador original. As duas referências adicionais conservam o mesmo contador e incluem, separadamente, o filtro de volatilidade ou a saída antecipada.

| Regra do contador | Volatilidade | Saída antecipada | Ambas |
|---|---|---|---|
| Zero neutro | A | B | C |
| Retomada com lucro | D | E | F |

- O contador original reinicia após saída não negativa. Três perdas consecutivas reduzem o risco máximo por entrada de 2% para 1% e a exposição bruta máxima de 50% para 25%. Compras e vendas compartilham saldo, contador e duas vagas.
- O zero neutro mantém qualquer sequência de perdas se o resultado líquido absoluto for inferior a US$ 0,005. A retomada com lucro só protege uma sequência que já acionou o corte. Nesse caso é preciso um lucro líquido de pelo menos US$ 0,005 para recuperar os limites.
- O modelo XGBoost de tendência H4 usa EV mínimo de US$ 0,75. Todas as compras têm prazo de até 24 h e ajuste de lote por volatilidade com intensidade de 25%. O filtro extra só permite compras quando a volatilidade de 24 retornos H1 fechados supera a mediana das 720 janelas anteriores ao bloco atual, com pelo menos 648 válidas.
- R é a distância inicial até o stop. Após fechamento M15 a favor de pelo menos 0,5R, o stop da compra cobre o preço executado e os custos conhecidos a partir da vela seguinte. Swap posterior e gaps podem gerar perdas. A saída antecipada exige duas quedas consecutivas nos fechamentos M15 desde a entrada e perda de pelo menos 0,5R. A ordem sai na abertura seguinte, respeitando stop ou alvo cruzado na abertura.
- A venda técnica de rompimento exige eficiência H1 absoluta de pelo menos 20%, prazo de 12 h e trailing de 0,25R ativado a 0,5R. Ambas as direções usam stop inicial de 2 ATR e alvo de 3 ATR. As alterações de lote afetam o resultado das vendas mesmo com as regras de sinal fixas.

## Comparação histórica

US$ 10.000 no início de cada ano. 2025 completo e 2026 até 14 de dezembro inclusive, UTC. Valores em dólares já líquidos. Δ compara com o BE sozinho. DD máximo inclui patrimônio flutuante nas marcações M15. Oscilações dentro da vela podem ser maiores. Os máximos em dólares e percentual podem ocorrer em datas diferentes. Há diferenças de arredondamento em centavos.

### 2025 · Custos · Referência

| Regra | BUY / SELL | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| BE 0,5R | 118 / 104 | 697,75 | 1.359,09 | 240,64 | 2.056,85 | 0,00 | 411,38 | 4,01 | 9 |
| BE + vol. | 35 / 102 | 786,45 | 1.395,64 | 174,56 | 2.182,08 | 125,23 | 299,42 | 2,88 | 9 |
| BE + saída | 128 / 104 | 988,53 | 1.334,90 | 234,53 | 2.323,43 | 266,58 | 339,01 | 3,28 | 9 |
| A | 35 / 102 | 786,45 | 1.395,64 | 174,56 | 2.182,08 | 125,23 | 299,42 | 2,88 | 9 |
| B | 128 / 103 | 881,87 | 1.328,18 | 228,98 | 2.210,05 | 153,20 | 298,80 | 2,92 | 10 |
| C | 35 / 104 | 741,76 | 1.364,82 | 162,91 | 2.106,58 | 49,73 | 299,42 | 2,89 | 9 |
| D | 35 / 102 | 786,45 | 1.395,64 | 174,56 | 2.182,08 | 125,23 | 299,42 | 2,88 | 9 |
| E | 128 / 104 | 1.052,44 | 1.391,18 | 234,75 | 2.443,62 | 386,77 | 298,80 | 2,89 | 10 |
| F | 35 / 102 | 822,09 | 1.424,36 | 163,62 | 2.246,45 | 189,60 | 299,42 | 2,87 | 10 |

### 2026 · Custos · Referência

| Regra | BUY / SELL | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| BE 0,5R | 87 / 104 | 405,18 | 1.936,68 | 259,63 | 2.341,87 | 0,00 | 765,12 | 7,04 | 8 |
| BE + vol. | 43 / 104 | 270,27 | 2.131,62 | 207,97 | 2.401,89 | 60,02 | 616,28 | 5,07 | 9 |
| BE + saída | 89 / 106 | 392,42 | 1.948,70 | 221,57 | 2.341,13 | -0,74 | 666,89 | 6,09 | 9 |
| A | 43 / 104 | 232,84 | 2.099,68 | 206,39 | 2.332,52 | -9,35 | 616,28 | 5,09 | 9 |
| B | 89 / 107 | 400,12 | 2.128,56 | 215,95 | 2.528,67 | 186,80 | 637,91 | 5,16 | 9 |
| C | 43 / 103 | 166,75 | 2.125,71 | 183,31 | 2.292,45 | -49,42 | 614,91 | 5,09 | 10 |
| D | 43 / 104 | 232,84 | 2.099,68 | 206,39 | 2.332,52 | -9,35 | 616,28 | 5,09 | 9 |
| E | 89 / 107 | 388,83 | 2.128,56 | 217,29 | 2.517,39 | 175,52 | 637,91 | 5,16 | 9 |
| F | 43 / 103 | 166,75 | 2.125,71 | 183,31 | 2.292,45 | -49,42 | 614,91 | 5,09 | 10 |

### 2025 · Custos · Altos

| Regra | BUY / SELL | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| BE 0,5R | 119 / 102 | 573,57 | 1.226,61 | 562,10 | 1.800,18 | 0,00 | 406,56 | 3,98 | 7 |
| BE + vol. | 35 / 102 | 729,77 | 1.252,70 | 381,19 | 1.982,47 | 182,29 | 299,67 | 2,89 | 9 |
| BE + saída | 128 / 104 | 836,83 | 1.221,63 | 573,87 | 2.058,46 | 258,28 | 347,71 | 3,38 | 7 |
| A | 35 / 102 | 729,77 | 1.252,70 | 381,19 | 1.982,47 | 182,29 | 299,67 | 2,89 | 9 |
| B | 128 / 103 | 718,13 | 1.159,27 | 550,08 | 1.877,40 | 77,22 | 314,36 | 3,05 | 8 |
| C | 35 / 103 | 648,32 | 1.184,01 | 362,26 | 1.832,33 | 32,15 | 309,80 | 2,91 | 9 |
| D | 35 / 102 | 729,77 | 1.252,70 | 381,19 | 1.982,47 | 182,29 | 299,67 | 2,89 | 9 |
| E | 128 / 106 | 885,56 | 1.185,71 | 565,01 | 2.071,27 | 271,09 | 341,34 | 3,26 | 7 |
| F | 35 / 102 | 755,25 | 1.249,54 | 369,85 | 2.004,79 | 204,61 | 299,67 | 2,88 | 9 |

### 2026 · Custos · Altos

| Regra | BUY / SELL | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|
| BE 0,5R | 87 / 102 | 168,91 | 1.564,12 | 640,32 | 1.733,03 | 0,00 | 742,49 | 6,95 | 8 |
| BE + vol. | 41 / 102 | 107,23 | 1.624,01 | 503,40 | 1.731,24 | -1,79 | 630,05 | 5,44 | 7 |
| BE + saída | 89 / 103 | 251,16 | 1.564,50 | 607,22 | 1.815,66 | 82,63 | 682,28 | 5,88 | 8 |
| A | 41 / 102 | 88,00 | 1.577,60 | 498,60 | 1.665,60 | -67,43 | 607,62 | 5,29 | 7 |
| B | 88 / 104 | 308,74 | 1.593,14 | 590,74 | 1.901,88 | 168,85 | 682,28 | 5,76 | 8 |
| C | 42 / 103 | 154,89 | 1.591,09 | 473,28 | 1.745,98 | 12,95 | 628,68 | 5,42 | 8 |
| D | 41 / 102 | 88,00 | 1.577,60 | 498,60 | 1.665,60 | -67,43 | 607,62 | 5,29 | 7 |
| E | 88 / 103 | 286,20 | 1.602,85 | 597,77 | 1.889,05 | 156,02 | 682,28 | 5,76 | 8 |
| F | 42 / 103 | 154,89 | 1.598,09 | 476,96 | 1.752,98 | 19,95 | 628,68 | 5,42 | 8 |

## Por que a liderança mudou

A e D geraram registros de operação idênticos em todos os cenários. A diferença entre os contadores não mudou a execução com esse conjunto de entradas. Não se deve interpretar o empate como duas confirmações independentes.

Em 2025 com custos de referência, E superou B em US$ 233,57. Duas compras responderam por cerca de 64% da vantagem. Nas entradas de 21/01 às 10h UTC e 21/05 às 21h UTC, E comprou 0,04 lote e B comprou 0,02. As diferenças líquidas foram US$ 80,33 e US$ 69,88.

Em 2026 com custos de referência, as duas executaram as mesmas 196 entradas. Apenas a compra de 12/07 às 13h UTC mudou de lote, 0,08 em E contra 0,04 em B. B terminou US$ 11,28 à frente. Com custos altos, a diferença foi US$ 12,83 a favor de B. Em 2026, a melhora de E sobre o BE sozinho com custos de referência veio das vendas, que ganharam US$ 191,88 adicionais, enquanto o BUY caiu US$ 16,35.

As somas abaixo são de dois anos reiniciados, sem composição entre eles. A referência de saída antecipada da Gen 5.16 continua competitiva. Com custos altos, E melhorou seu lucro em US$ 86,20 somando os dois períodos.

| Custos | Perfil | Custo total | Líquido | Δ vs BE | Pior DD anual % | Meses positivos |
|---|---|---|---|---|---|---|
| Referência | BE 0,5R | 500,27 | 4.398,72 | 0,00 | 7,04 | 17 |
| Referência | BE + vol. | 382,53 | 4.583,97 | 185,25 | 5,07 | 18 |
| Referência | BE + saída | 456,10 | 4.664,56 | 265,84 | 6,09 | 18 |
| Referência | A | 380,95 | 4.514,60 | 115,88 | 5,09 | 18 |
| Referência | B | 444,93 | 4.738,72 | 340,00 | 5,16 | 19 |
| Referência | C | 346,22 | 4.399,03 | 0,31 | 5,09 | 19 |
| Referência | D | 380,95 | 4.514,60 | 115,88 | 5,09 | 18 |
| Referência | E | 452,04 | 4.961,01 | 562,29 | 5,16 | 19 |
| Referência | F | 346,93 | 4.538,90 | 140,18 | 5,09 | 20 |
| Altos | BE 0,5R | 1.202,42 | 3.533,21 | 0,00 | 6,95 | 15 |
| Altos | BE + vol. | 884,59 | 3.713,71 | 180,50 | 5,44 | 16 |
| Altos | BE + saída | 1.181,09 | 3.874,12 | 340,91 | 5,88 | 15 |
| Altos | A | 879,79 | 3.648,07 | 114,86 | 5,29 | 16 |
| Altos | B | 1.140,82 | 3.779,28 | 246,07 | 5,76 | 16 |
| Altos | C | 835,54 | 3.578,31 | 45,10 | 5,42 | 17 |
| Altos | D | 879,79 | 3.648,07 | 114,86 | 5,29 | 16 |
| Altos | E | 1.162,78 | 3.960,32 | 427,11 | 5,76 | 15 |
| Altos | F | 846,81 | 3.757,77 | 224,56 | 5,42 | 17 |

## Monte Carlo

Por configuração, simulamos 10.000 trajetórias com os mesmos blocos de dias para as nove carteiras e ambos os custos. Cada bloco é circular e fica dentro do ano de origem. As simulações combinadas usam 365 dias e blocos de 7, 14 ou 28 dias, ponderando os dias históricos igualmente. As individuais usam blocos de 7 dias com duração original de 365 e 348 dias.

Os retornos diários líquidos são compostos sobre US$ 10.000, incluindo máximos, mínimos e drawdown interno nas marcações M15 de cada dia. Os custos são apresentados separadamente em proporção ao patrimônio no início do dia da saída, sem segundo desconto. A reamostragem não recalcula sinais, lotes, posições ou contadores nas junções. Os percentuais são frequências dentro desse histórico. P5 e P95 delimitam os 90% centrais. A última coluna indica a frequência de maior lucro e menor queda simultaneamente frente ao BE sozinho.

### Simulação anual · 14 dias por bloco · Referência

| Regra | Custos P50 | Líq. P5 | Líq. P50 | Líq. P95 | DD P50 % | DD P95 % | Prejuízo % | DD ≥ 10% | Ambos % |
|---|---|---|---|---|---|---|---|---|---|
| BE 0,5R | 261,76 | 627,31 | 2.233,34 | 4.198,64 | 5,02 | 8,17 | 0,73 | 1,18 | — |
| BE + vol. | 199,58 | 922,93 | 2.319,48 | 4.140,27 | 3,93 | 5,93 | 0,07 | 0,01 | 57,24 |
| BE + saída | 238,60 | 815,34 | 2.376,20 | 4.271,16 | 4,48 | 7,08 | 0,29 | 0,23 | 65,40 |
| A | 198,66 | 896,17 | 2.285,07 | 4.070,64 | 3,94 | 5,98 | 0,08 | 0,01 | 54,11 |
| B | 232,18 | 894,46 | 2.402,50 | 4.252,77 | 4,08 | 6,30 | 0,14 | 0,02 | 70,74 |
| C | 179,94 | 857,79 | 2.214,35 | 3.968,37 | 3,78 | 5,72 | 0,09 | 0,00 | 48,47 |
| D | 198,66 | 896,17 | 2.285,07 | 4.070,64 | 3,94 | 5,98 | 0,08 | 0,01 | 54,11 |
| E | 235,83 | 1.001,70 | 2.522,93 | 4.392,64 | 4,01 | 6,16 | 0,11 | 0,02 | 81,52 |
| F | 180,13 | 930,99 | 2.289,21 | 4.052,32 | 3,73 | 5,66 | 0,07 | 0,00 | 54,53 |

### Simulação anual · 14 dias por bloco · Altos

| Regra | Custos P50 | Líq. P5 | Líq. P50 | Líq. P95 | DD P50 % | DD P95 % | Prejuízo % | DD ≥ 10% | Ambos % |
|---|---|---|---|---|---|---|---|---|---|
| BE 0,5R | 628,98 | 263,56 | 1.797,75 | 3.669,61 | 5,50 | 9,02 | 2,56 | 2,48 | — |
| BE + vol. | 461,24 | 523,92 | 1.880,36 | 3.601,92 | 4,44 | 6,88 | 0,69 | 0,23 | 56,75 |
| BE + saída | 617,47 | 485,48 | 1.968,86 | 3.775,08 | 4,88 | 7,83 | 1,01 | 0,72 | 72,92 |
| A | 458,59 | 482,73 | 1.844,93 | 3.576,68 | 4,43 | 6,92 | 0,87 | 0,25 | 53,65 |
| B | 594,66 | 476,69 | 1.917,00 | 3.675,93 | 4,68 | 7,44 | 0,84 | 0,36 | 63,75 |
| C | 433,77 | 504,93 | 1.808,14 | 3.462,56 | 4,23 | 6,50 | 0,65 | 0,07 | 50,80 |
| D | 458,59 | 482,73 | 1.844,93 | 3.576,68 | 4,43 | 6,92 | 0,87 | 0,25 | 53,65 |
| E | 604,94 | 558,90 | 2.006,82 | 3.785,13 | 4,61 | 7,29 | 0,67 | 0,24 | 73,07 |
| F | 438,97 | 573,08 | 1.897,36 | 3.584,72 | 4,20 | 6,42 | 0,44 | 0,06 | 58,55 |

### Sensibilidade da finalista E

| Custo | Amostra | Bloco | Lucro > BE % | Lucro > B % | Lucro > saída % | Δ vs BE P5 | Δ vs BE P95 | DD P95 % | Prejuízo % |
|---|---|---|---|---|---|---|---|---|---|
| Referência | 2025 | 7 | 96,11 | 98,28 | 97,55 | 25,00 | 750,75 | 5,25 | 0,03 |
| Referência | 2026 | 7 | 70,76 | 35,26 | 88,12 | -351,26 | 674,16 | 6,99 | 0,41 |
| Referência | Ambos | 7 | 85,06 | 90,59 | 91,07 | -167,32 | 741,69 | 6,12 | 0,19 |
| Referência | Ambos | 14 | 84,49 | 92,36 | 90,71 | -184,43 | 739,14 | 6,16 | 0,11 |
| Referência | Ambos | 28 | 84,35 | 91,45 | 92,22 | -181,98 | 747,43 | 5,58 | 0,05 |
| Altos | 2025 | 7 | 90,38 | 92,45 | 55,44 | -68,34 | 602,99 | 5,83 | 0,18 |
| Altos | 2026 | 7 | 71,53 | 26,94 | 70,00 | -295,14 | 589,08 | 8,64 | 2,78 |
| Altos | Ambos | 7 | 81,00 | 80,72 | 65,16 | -186,42 | 620,12 | 7,25 | 1,04 |
| Altos | Ambos | 14 | 78,62 | 80,62 | 61,51 | -222,70 | 634,62 | 7,29 | 0,67 |
| Altos | Ambos | 28 | 78,21 | 82,89 | 61,92 | -247,33 | 664,04 | 6,63 | 0,58 |

As simulações com custos altos e dados de 2026 isolados mostram o limite da comparação. E superou B em apenas 26,94% das trajetórias e o DD P95 de E subiu a 8,64%. O intervalo P5 a P95 da vantagem anual de E sobre o BE incluiu zero nos dois cenários combinados de 14 dias. Nenhum dos seis testes teve superioridade confirmada a 5% após correção pelo máximo das seis diferenças de retorno diário centradas e padronizadas dentro de cada ano e custo. A correção não abrange as gerações anteriores.

## Custos, controles e reprodução

Na referência usamos spread da barra anterior, derrapagem a mercado de US$ 0,002 por BTC e comissão zero. Sob custos altos, spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 e comissão de US$ 6 por lote de ida e volta. Swap estimado de −17,59% ao ano dividido por 360, às 22h UTC e triplo na segunda. No recálculo sem lacunas, excluímos uma hora de entrada de 2025 em todas as variantes e nenhuma em 2026. B e E mantiveram a vantagem sobre o BE nos quatro cenários.

Os doze controles reproduziram a Gen 5.16. A auditoria reconstituiu 6.202 saídas e limites de risco, incluindo repetições entre carteiras. Passaram 135 testes do QuantLab e 1.080 combinações de seletores do painel. O painel é gerado com Python a partir do JSON agregado. O cálculo completo requer os históricos, o modelo local e uma pasta de saída nova.

```powershell
python -B gen517_report.py docs/backtests/quantlab-gen517-btc.json ../QuantLab-Gen517.html
python -B gen517.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen517-replica
python -B gen517_mc.py ../quantlab-results/gen517-replica ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_gen512.py tests/test_gen513.py tests/test_gen514.py tests/test_gen515.py tests/test_gen516.py tests/test_gen517.py tests/test_robustness.py --tb=short
```
