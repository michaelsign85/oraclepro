# QuantLab 5.10 · BTCUSD · Eficiência H1 e gestão após perdas

**O filtro de 20% teve a melhor relação entre lucro e queda em 2025 nas três gestões. Em 2026, aplicá-lo a compras e vendas reduziu o lucro das duas gestões adaptativas.** O diagnóstico posterior de filtrar somente as vendas, preservando as compras, melhorou o resultado do corte após três perdas em ambos os anos e custos. A ideia surgiu após observar 2026 e precisa de novas datas. A demo ficou inalterada.

[Estudo anterior](quantlab-gen59-moderada.md) · [Registro de 120 testes](quantlab-gen510-trials.csv) · [Métricas e curvas](quantlab-gen510-h1.json)

## Desenho

- Capital de US$ 10.000 reiniciado a cada ano. 2025 completo e 2026 até 14 de dezembro, inclusive, em UTC. Sinais em H1 fechado e execução M15. Mesmos arquivos de cotações da Deriv, compras XGBoost congeladas de até 24 horas e vendas técnicas de até 12 horas. Stop de 2 ATR, alvo de 3 ATR e trailing nas vendas a partir de 0,50R com distância de 0,25R. Até duas posições simultâneas.
- Eficiência H1 é o valor absoluto da variação líquida em 24h dividido pela soma dos valores absolutos das 24 variações horárias. O filtro exige eficiência igual ou superior ao limiar, com histórico completo. Mede a persistência do movimento e aceita ambas as direções. 20% não significa uma variação de preço de 20%. Sem filtro, os sinais originais continuam elegíveis mesmo quando o indicador está indisponível.
- Gestão fixa usa risco máximo de 2% por entrada e limite de exposição bruta de 50%. A gradual reduz para 1% e 25% após duas perdas. A primeira vitória leva a 1,5% e 37,5%, a segunda a 2% e 50%. Perder durante a recuperação retorna ao piso. O corte após três reduz para 1% e 25% até a próxima saída não negativa. Apenas operações encerradas em velas anteriores afetam o orçamento. Saídas simultâneas usam a ordem de entrada. Cada cenário recalcula a carteira inteira.
- No cenário de referência usamos o spread da barra anterior, derrapagem a mercado de US$ 0,002 por BTC e comissão zero. Sob custos altos usamos spread mínimo de US$ 25 por BTC, derrapagem a mercado de US$ 2 por BTC e comissão total de US$ 6 por lote. Swap estimado em −17,59% ao ano, divisor 360, às 22h UTC, triplo na segunda. Os custos afetam lotes e operações futuras.
- O teste principal compara sete intensidades mais o controle sem filtro, três gestões, dois anos e dois custos, totalizando 96 simulações. Antes de calcular 2026, o programa gravou o nível de cada gestão que maximizou a menor razão entre lucro líquido e DD em dólares nos dois custos de 2025. Exigimos 80 operações em cada custo e priorizamos o menor limiar em empates. O critério de 80 é uma escolha desta pesquisa. Ambos os anos já haviam sido usados em outras gerações.
- O diagnóstico adicional rodou 24 simulações com o mesmo nível de 20% aplicado apenas às compras ou apenas às vendas. O lado sem filtro continua operando. A seleção original não mudou. Os 96 resultados iniciais, incluindo o teste sem lacunas, coincidiram exatamente na execução ampliada.

## O que mudou

1. **Corte após três perdas.** Em 2025, aplicar 20% a ambos os lados reduziu o DD de 7,96% para 3,58% e aumentou o líquido de US$ 1.611,35 para US$ 1.744,49. Em 2026 o DD passou de 6,86% para 5,67%, com queda de US$ 236,33 no lucro. Filtrando só as vendas, os ganhos sobre o controle sem filtro foram de US$ 138,99 e US$ 415,30 na base e de US$ 160,92 e US$ 244,56 com custos altos. A vantagem de lucro persistiu ao excluir os horários com lacunas.
2. **Retomada gradual.** Em 2026 na base, aplicar 20% a ambos os lados levou o resultado das compras de +US$ 295,95 a −US$ 151,15 e o das vendas de +US$ 1.608,08 a +US$ 1.900,31. Filtrar somente vendas rendeu US$ 2.404,41 no total. Em 2025 essa variante perdeu US$ 36,45 contra a gradual sem filtro na base e US$ 164,17 sob estresse. Uma alteração nas vendas também muda as compras por causa do saldo, das vagas e da gestão compartilhada.
3. **Recuperação.** Na gradual com H1 de 20% em ambos os lados, a maior queda percentual de 2026 se recuperou em 13,70 dias na base. Outra queda manteve a carteira abaixo do pico por 162,26 dias. Menor queda não implica menor duração.
4. **Sensibilidade.** Em 2025 a razão lucro/DD melhorou perto de 20%, mas apertar para 25% já reduziu o lucro nos dois métodos adaptativos. Sob 40% várias quedas de 2026 continuaram abertas. Não há motivo para usar o maior limiar só porque reduz os custos.

## Resultados da grade e dos testes direcionais

Valores em US$ após custos, com as despesas também mostradas por separado. A queda máxima (DD) usa o patrimônio, incluindo posições abertas nas marcações M15. Os extremos intrabar podem ser maiores. O maior DD em dólares e em percentual pode ocorrer em episódios diferentes. Os dias do pico e do fundo contam até a recuperação do maior DD percentual. A espera máxima considera todos os episódios. ≥ identifica um intervalo ainda aberto no fim da amostra. O Δ compara com a mesma gestão sem filtro. BUY e SELL identificam o lado filtrado.

### 2025 · Custos de referência

| Gestão | H1 | Operações | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Fixa | Sem | 217 | 253,23 | 1.447,28 | 0,00 | 959,63 | 9,23 | 283,31 | 83,80 | 283,31 |
| Fixa | 10% | 185 | 198,50 | 1.473,49 | 26,21 | 726,72 | 7,07 | 267,88 | 228,15 | 267,88 |
| Fixa | 15% | 162 | 181,22 | 1.616,65 | 169,37 | 596,73 | 5,79 | 249,68 | 64,50 | 249,68 |
| Fixa | 20% | 142 | 169,96 | 1.741,80 | 294,52 | 441,75 | 4,26 | 249,68 | 228,15 | 249,68 |
| Fixa | 25% | 112 | 121,46 | 1.374,84 | -72,44 | 478,06 | 4,62 | 249,68 | 58,47 | 249,68 |
| Fixa | 30% | 96 | 100,71 | 1.141,26 | -306,02 | 663,89 | 6,43 | 268,98 | 75,53 | 268,98 |
| Fixa | 35% | 84 | 78,15 | 1.056,86 | -390,42 | 671,61 | 6,52 | 273,03 | 70,25 | 273,03 |
| Fixa | 40% | 63 | 48,91 | 1.032,10 | -415,18 | 588,31 | 5,68 | 209,97 | 70,27 | 209,97 |
| Fixa | 20% BUY | 159 | 176,38 | 1.478,40 | 31,12 | 742,96 | 7,12 | 268,98 | 38,02 | 268,98 |
| Fixa | 20% SELL | 202 | 242,50 | 1.631,00 | 183,72 | 843,93 | 8,16 | 264,19 | 196,03 | 264,19 |
| Gradual | Sem | 217 | 208,17 | 1.554,28 | 0,00 | 835,71 | 8,03 | 280,37 | 80,85 | 280,37 |
| Gradual | 10% | 184 | 166,08 | 1.578,72 | 24,44 | 557,99 | 5,43 | 267,88 | 213,96 | 267,88 |
| Gradual | 15% | 161 | 149,99 | 1.583,93 | 29,65 | 559,50 | 5,45 | 267,88 | 213,97 | 267,88 |
| Gradual | 20% | 143 | 133,20 | 1.560,54 | 6,26 | 398,65 | 3,89 | 267,88 | 18,72 | 267,88 |
| Gradual | 25% | 112 | 106,94 | 1.222,56 | -331,72 | 538,38 | 5,20 | 265,85 | 63,07 | 265,85 |
| Gradual | 30% | 96 | 86,99 | 1.085,35 | -468,93 | 669,69 | 6,49 | 268,98 | 38,02 | 268,98 |
| Gradual | 35% | 83 | 66,31 | 1.012,49 | -541,79 | 672,41 | 6,53 | 273,44 | 42,48 | 273,44 |
| Gradual | 40% | 63 | 42,79 | 998,16 | -556,12 | 578,22 | 5,59 | 273,44 | 70,66 | 273,44 |
| Gradual | 20% BUY | 159 | 137,97 | 1.457,94 | -96,34 | 624,08 | 6,05 | 284,22 | 35,05 | 284,22 |
| Gradual | 20% SELL | 201 | 198,55 | 1.517,83 | -36,45 | 781,65 | 7,56 | 280,34 | 80,83 | 280,34 |
| Corte após 3 | Sem | 217 | 243,24 | 1.611,35 | 0,00 | 827,71 | 7,96 | 269,88 | 70,38 | 269,88 |
| Corte após 3 | 10% | 186 | 193,43 | 1.632,03 | 20,68 | 673,31 | 6,55 | 267,88 | 228,13 | 267,88 |
| Corte após 3 | 15% | 161 | 173,69 | 1.587,01 | -24,34 | 590,08 | 5,75 | 267,88 | 213,97 | 267,88 |
| Corte após 3 | 20% | 142 | 164,52 | 1.744,49 | 133,14 | 371,44 | 3,58 | 249,68 | 64,50 | 249,68 |
| Corte após 3 | 25% | 112 | 118,02 | 1.302,71 | -308,64 | 533,13 | 5,15 | 249,84 | 56,40 | 249,84 |
| Corte após 3 | 30% | 96 | 99,07 | 1.053,47 | -557,88 | 748,49 | 7,25 | 273,15 | 70,36 | 273,15 |
| Corte após 3 | 35% | 84 | 76,92 | 1.025,90 | -585,45 | 702,57 | 6,82 | 273,44 | 70,66 | 273,44 |
| Corte após 3 | 40% | 63 | 48,69 | 1.018,95 | -592,40 | 597,11 | 5,77 | 273,44 | 70,66 | 273,44 |
| Corte após 3 | 20% BUY | 160 | 172,58 | 1.526,27 | -85,08 | 654,20 | 6,27 | 266,08 | 35,12 | 266,08 |
| Corte após 3 | 20% SELL | 202 | 233,83 | 1.750,34 | 138,99 | 672,55 | 6,50 | 264,01 | 195,85 | 264,01 |

### 2025 · Custos altos

| Gestão | H1 | Operações | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Fixa | Sem | 218 | 582,40 | 1.296,50 | 0,00 | 1.063,20 | 10,24 | 288,81 | 89,30 | 288,81 |
| Fixa | 10% | 187 | 476,65 | 1.357,28 | 60,78 | 749,34 | 7,30 | 284,01 | 244,27 | 284,01 |
| Fixa | 15% | 162 | 429,61 | 1.508,90 | 212,40 | 692,33 | 6,73 | 266,06 | 80,89 | 266,06 |
| Fixa | 20% | 143 | 386,70 | 1.644,69 | 348,19 | 484,26 | 4,68 | 249,73 | 64,55 | 249,73 |
| Fixa | 25% | 113 | 286,83 | 1.201,26 | -95,24 | 579,39 | 5,61 | 265,84 | 74,64 | 265,84 |
| Fixa | 30% | 96 | 241,44 | 1.041,87 | -254,63 | 708,85 | 6,88 | 268,98 | 66,20 | 268,98 |
| Fixa | 35% | 83 | 199,52 | 963,21 | -333,29 | 707,51 | 6,88 | 273,44 | 70,66 | 273,44 |
| Fixa | 40% | 63 | 144,53 | 978,22 | -318,28 | 603,94 | 5,84 | 280,19 | 70,66 | 280,19 |
| Fixa | 20% BUY | 160 | 426,08 | 1.291,39 | -5,11 | 890,95 | 8,56 | 274,46 | 43,50 | 274,46 |
| Fixa | 20% SELL | 204 | 545,79 | 1.483,31 | 186,81 | 889,72 | 8,61 | 283,31 | 83,80 | 283,31 |
| Gradual | Sem | 219 | 470,75 | 1.466,62 | 0,00 | 906,09 | 8,72 | 283,62 | 84,11 | 283,62 |
| Gradual | 10% | 185 | 390,48 | 1.519,03 | 52,41 | 597,97 | 5,82 | 267,94 | 214,02 | 267,94 |
| Gradual | 15% | 162 | 349,75 | 1.526,86 | 60,24 | 572,12 | 5,58 | 268,05 | 214,13 | 268,05 |
| Gradual | 20% | 143 | 310,57 | 1.488,81 | 22,19 | 467,35 | 4,56 | 268,05 | 18,89 | 268,05 |
| Gradual | 25% | 113 | 248,31 | 1.068,50 | -398,12 | 638,11 | 6,18 | 268,98 | 38,02 | 268,98 |
| Gradual | 30% | 96 | 210,89 | 1.000,02 | -466,60 | 709,03 | 6,88 | 273,15 | 42,19 | 273,15 |
| Gradual | 35% | 83 | 172,22 | 928,20 | -538,42 | 704,19 | 6,84 | 273,44 | 42,48 | 273,44 |
| Gradual | 40% | 64 | 127,81 | 940,60 | -526,02 | 601,91 | 5,82 | 280,19 | 70,66 | 280,19 |
| Gradual | 20% BUY | 161 | 334,96 | 1.391,85 | -74,77 | 714,90 | 6,94 | 287,19 | 38,02 | 287,19 |
| Gradual | 20% SELL | 202 | 439,88 | 1.302,45 | -164,17 | 917,21 | 8,88 | 283,70 | 84,19 | 283,70 |
| Corte após 3 | Sem | 218 | 554,65 | 1.476,61 | 0,00 | 934,56 | 9,00 | 283,31 | 83,80 | 283,31 |
| Corte após 3 | 10% | 185 | 457,59 | 1.528,46 | 51,85 | 691,43 | 6,73 | 267,88 | 228,15 | 267,88 |
| Corte após 3 | 15% | 162 | 407,16 | 1.505,98 | 29,37 | 659,04 | 6,43 | 283,40 | 80,01 | 283,40 |
| Corte após 3 | 20% | 143 | 369,58 | 1.631,68 | 155,07 | 465,40 | 4,50 | 249,73 | 64,55 | 249,73 |
| Corte após 3 | 25% | 113 | 279,27 | 1.138,28 | -338,33 | 633,78 | 6,14 | 268,78 | 66,00 | 268,78 |
| Corte após 3 | 30% | 96 | 233,55 | 950,76 | -525,85 | 791,91 | 7,68 | 273,44 | 70,66 | 273,44 |
| Corte após 3 | 35% | 83 | 196,01 | 934,53 | -542,08 | 736,19 | 7,16 | 273,44 | 70,66 | 273,44 |
| Corte após 3 | 40% | 63 | 141,38 | 967,52 | -509,09 | 614,64 | 5,94 | 280,19 | 70,66 | 280,19 |
| Corte após 3 | 20% BUY | 161 | 406,16 | 1.403,53 | -73,08 | 773,93 | 7,43 | 269,31 | 38,35 | 269,31 |
| Corte após 3 | 20% SELL | 203 | 518,43 | 1.637,53 | 160,92 | 744,84 | 7,21 | 264,19 | 64,68 | 264,19 |

### 2026 · Custos de referência

| Gestão | H1 | Operações | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Fixa | Sem | 196 | 279,29 | 1.750,64 | 0,00 | 964,33 | 8,88 | 113,79 | 83,45 | 113,79 |
| Fixa | 10% | 171 | 232,39 | 1.395,63 | -355,01 | 829,16 | 7,62 | 115,27 | 81,76 | 117,90 |
| Fixa | 15% | 157 | 216,24 | 1.659,26 | -91,38 | 757,68 | 6,42 | ≥ 23,74 | ≥ 10,43 | 116,59 |
| Fixa | 20% | 142 | 189,98 | 1.732,79 | -17,85 | 680,96 | 5,77 | 13,75 | 0,44 | 116,65 |
| Fixa | 25% | 118 | 150,17 | 1.607,71 | -142,93 | 599,79 | 5,15 | 13,75 | 0,44 | 104,32 |
| Fixa | 30% | 99 | 133,02 | 1.556,44 | -194,20 | 479,30 | 4,18 | 116,04 | 7,58 | 116,04 |
| Fixa | 35% | 82 | 94,37 | 1.221,00 | -529,64 | 698,68 | 6,19 | 163,27 | 21,44 | 163,27 |
| Fixa | 40% | 66 | 72,12 | 554,01 | -1.196,63 | 555,40 | 5,03 | ≥ 194,31 | ≥ 38,69 | ≥ 194,31 |
| Fixa | 20% BUY | 159 | 212,93 | 1.367,18 | -383,46 | 730,92 | 6,74 | 118,07 | 56,02 | 123,38 |
| Fixa | 20% SELL | 182 | 262,49 | 2.310,45 | 559,81 | 863,14 | 7,89 | 113,36 | 83,02 | 113,36 |
| Gradual | Sem | 197 | 234,48 | 1.904,02 | 0,00 | 653,78 | 5,60 | 113,38 | 83,03 | 113,38 |
| Gradual | 10% | 170 | 196,91 | 1.418,84 | -485,18 | 648,15 | 5,66 | 13,75 | 0,44 | 117,69 |
| Gradual | 15% | 156 | 182,88 | 1.665,32 | -238,70 | 659,29 | 5,63 | 13,75 | 0,44 | 116,62 |
| Gradual | 20% | 140 | 165,25 | 1.749,16 | -154,86 | 625,20 | 5,32 | 13,70 | 0,39 | 162,26 |
| Gradual | 25% | 119 | 128,26 | 1.509,06 | -394,96 | 600,33 | 5,19 | 13,75 | 0,44 | 104,31 |
| Gradual | 30% | 100 | 120,07 | 1.467,75 | -436,27 | 471,58 | 4,05 | ≥ 23,74 | ≥ 10,12 | 143,33 |
| Gradual | 35% | 82 | 85,48 | 1.386,40 | -517,62 | 471,00 | 4,18 | 149,42 | 7,58 | 149,42 |
| Gradual | 40% | 65 | 67,23 | 553,22 | -1.350,80 | 446,38 | 4,07 | ≥ 194,31 | ≥ 31,43 | ≥ 194,31 |
| Gradual | 20% BUY | 158 | 177,42 | 1.446,33 | -457,69 | 614,05 | 5,37 | 13,70 | 0,39 | 117,96 |
| Gradual | 20% SELL | 181 | 229,35 | 2.404,41 | 500,39 | 672,40 | 5,46 | 13,75 | 0,44 | 83,32 |
| Corte após 3 | Sem | 199 | 273,77 | 1.890,38 | 0,00 | 741,48 | 6,86 | 113,43 | 83,08 | 113,43 |
| Corte após 3 | 10% | 171 | 228,08 | 1.442,71 | -447,67 | 675,18 | 5,87 | 13,75 | 0,44 | 123,42 |
| Corte após 3 | 15% | 155 | 213,19 | 1.654,06 | -236,32 | 697,53 | 5,94 | 13,77 | 0,46 | 116,54 |
| Corte após 3 | 20% | 142 | 185,68 | 1.654,05 | -236,33 | 663,44 | 5,67 | 13,75 | 0,44 | 116,65 |
| Corte após 3 | 25% | 118 | 145,28 | 1.541,43 | -348,95 | 627,36 | 5,40 | 13,75 | 0,44 | 105,23 |
| Corte após 3 | 30% | 98 | 129,96 | 1.527,99 | -362,39 | 439,87 | 3,86 | 149,05 | 7,22 | 149,05 |
| Corte após 3 | 35% | 81 | 87,81 | 1.360,61 | -529,77 | 577,26 | 5,10 | 149,42 | 7,58 | 149,42 |
| Corte após 3 | 40% | 66 | 67,98 | 556,08 | -1.334,30 | 521,39 | 4,73 | ≥ 194,31 | ≥ 31,43 | ≥ 194,31 |
| Corte após 3 | 20% BUY | 158 | 208,29 | 1.404,50 | -485,88 | 664,69 | 5,95 | 123,44 | 7,23 | 123,44 |
| Corte após 3 | 20% SELL | 182 | 256,39 | 2.305,68 | 415,30 | 731,50 | 6,72 | 85,34 | 55,00 | 85,34 |

### 2026 · Custos altos

| Gestão | H1 | Operações | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Fixa | Sem | 197 | 703,60 | 1.186,31 | 0,00 | 949,61 | 8,90 | 114,92 | 84,57 | 115,68 |
| Fixa | 10% | 170 | 591,64 | 792,90 | -393,41 | 819,26 | 7,67 | 284,62 | 251,12 | 284,62 |
| Fixa | 15% | 154 | 546,48 | 1.139,21 | -47,10 | 729,93 | 6,46 | ≥ 23,74 | ≥ 10,43 | 117,14 |
| Fixa | 20% | 140 | 502,45 | 1.300,62 | 114,31 | 656,74 | 5,77 | 13,77 | 0,46 | 168,35 |
| Fixa | 25% | 117 | 414,25 | 1.193,53 | 7,22 | 625,30 | 5,59 | 91,03 | 7,60 | 105,25 |
| Fixa | 30% | 97 | 354,36 | 1.245,79 | 59,48 | 662,41 | 5,85 | 149,50 | 7,67 | 149,50 |
| Fixa | 35% | 82 | 272,91 | 1.008,24 | -178,07 | 772,81 | 6,93 | 163,30 | 21,47 | 163,30 |
| Fixa | 40% | 65 | 215,51 | 363,35 | -822,96 | 658,78 | 5,99 | ≥ 194,31 | ≥ 9,26 | ≥ 194,31 |
| Fixa | 20% BUY | 156 | 556,74 | 946,15 | -240,16 | 723,17 | 6,69 | 119,78 | 57,73 | 123,79 |
| Fixa | 20% SELL | 179 | 657,26 | 1.579,08 | 392,77 | 856,84 | 7,96 | 113,48 | 83,14 | 113,48 |
| Gradual | Sem | 195 | 584,63 | 1.372,67 | 0,00 | 643,20 | 5,67 | 13,75 | 0,44 | 115,67 |
| Gradual | 10% | 170 | 481,35 | 877,42 | -495,25 | 611,57 | 5,59 | 13,75 | 0,44 | 167,96 |
| Gradual | 15% | 152 | 455,27 | 1.275,65 | -97,02 | 643,20 | 5,67 | 13,75 | 0,44 | 162,12 |
| Gradual | 20% | 140 | 416,61 | 1.292,96 | -79,71 | 608,78 | 5,38 | 13,75 | 0,44 | 167,59 |
| Gradual | 25% | 118 | 332,76 | 1.259,42 | -113,25 | 540,41 | 4,85 | 168,35 | 7,58 | 168,35 |
| Gradual | 30% | 97 | 291,42 | 1.279,35 | -93,32 | 465,95 | 4,07 | ≥ 23,74 | ≥ 10,12 | 115,68 |
| Gradual | 35% | 83 | 230,90 | 1.139,15 | -233,52 | 507,98 | 4,57 | 149,42 | 7,58 | 149,42 |
| Gradual | 40% | 65 | 177,51 | 342,81 | -1.029,86 | 569,53 | 5,23 | ≥ 194,31 | ≥ 9,26 | ≥ 194,31 |
| Gradual | 20% BUY | 156 | 443,08 | 1.091,58 | -281,09 | 635,55 | 5,84 | 168,35 | 7,58 | 168,35 |
| Gradual | 20% SELL | 180 | 555,59 | 1.722,24 | 349,57 | 668,39 | 5,71 | 13,75 | 0,44 | 85,34 |
| Corte após 3 | Sem | 197 | 669,09 | 1.361,15 | 0,00 | 746,72 | 7,03 | 113,79 | 83,45 | 116,04 |
| Corte após 3 | 10% | 170 | 564,47 | 900,30 | -460,85 | 650,86 | 5,91 | 13,78 | 0,47 | 168,35 |
| Corte após 3 | 15% | 154 | 510,14 | 1.214,86 | -146,29 | 677,84 | 6,13 | 116,04 | 7,58 | 116,65 |
| Corte após 3 | 20% | 142 | 471,95 | 1.239,65 | -121,50 | 675,18 | 6,11 | 167,96 | 7,58 | 167,96 |
| Corte após 3 | 25% | 119 | 388,18 | 1.225,91 | -135,24 | 592,57 | 5,32 | 91,02 | 7,59 | 105,60 |
| Corte após 3 | 30% | 98 | 337,37 | 1.293,05 | -68,10 | 532,45 | 4,73 | 149,42 | 7,58 | 149,42 |
| Corte após 3 | 35% | 81 | 257,24 | 1.157,12 | -204,03 | 677,28 | 6,05 | 163,22 | 21,39 | 163,22 |
| Corte após 3 | 40% | 65 | 209,42 | 401,82 | -959,33 | 620,82 | 5,64 | ≥ 194,31 | ≥ 31,43 | ≥ 194,31 |
| Corte após 3 | 20% BUY | 155 | 529,16 | 948,33 | -412,82 | 787,73 | 7,21 | 123,81 | 7,60 | 123,81 |
| Corte após 3 | 20% SELL | 180 | 627,54 | 1.605,71 | 244,56 | 727,91 | 6,79 | 113,43 | 83,08 | 113,43 |

## O que aproveitamos do artigo

O [artigo de Roan](https://x.com/RohOnChain/status/2131731044215013816) propõe que a IA pesquise hipóteses, o código valide e execute as regras e o operador decida qualquer promoção. O [experimento anterior do QuantLab com Astra](quantlab-btc-astra-survey.md) já separava escolha e avaliação. Nesta geração não houve chamada de IA externa nem treinamento. O modelo de compra continua sendo o XGBoost.

- **Registro dos testes.** O CSV inclui todas as variantes desta geração, inclusive resultados negativos em relação ao controle. São 30 configurações em quatro condições, não 120 estratégias independentes. O arquivo registra o filtro, a gestão, os custos, as quedas, prazos e os resultados dos diagnósticos. A seleção de 2025 e as entradas têm hashes locais.
- **Triagem inspirada no artigo.** Para cada cenário calculamos a média dos retornos diários do patrimônio dividida pelo desvio padrão amostral e multiplicada pela raiz do número de dias. A curva diária está arredondada em centavos. Usamos operações encerradas, em vez de contar cada mudança de posição como uma nova operação. Nenhum cenário alcançou t maior que 3 e pelo menos 100 operações. O maior t foi 2,25. O [estudo de Harvey, Liu e Zhu](https://www.nber.org/papers/w20592) examina múltiplos testes de fatores. Usamos o corte como diagnóstico adicional, sem tratá-lo como uma regra universal para BTC ou como comprovação de rentabilidade.
- **Tentativas múltiplas.** Por ano e custo comparamos 27 diferenças de retorno diário contra a mesma gestão sem filtro. Usamos 10 mil reamostragens circulares de blocos de 7 e 28 dias, sorteios comuns entre estratégias e máximo das diferenças centradas e padronizadas pelo desvio das somas reamostradas. O CSV traz os valores p unilaterais ajustados. Só a gestão fixa com filtro nas vendas em 2026 na base ficou abaixo de 5% com blocos de 28 dias (0,0225), mas não com 7 dias (0,05669). Não há confirmação consistente. O ajuste não corrige a pesquisa de gerações passadas nem a escolha exploratória após ver os dados. Os intervalos monetários no painel usam o resultado realizado por dia e não são ajustados por comparações múltiplas.
- **Próxima hipótese.** Congelar o controle sem H1 e o corte após três perdas com 20% só nas vendas. Comparar com dados posteriores a 14/12/2026, observando também períodos de alta. A ideia de reduzir exposição durante picos de volatilidade pode ser estudada depois, em separado. O exemplo de desequilíbrio de ofertas exige atualizações de preço e quantidade no livro, ausentes das velas do teste. A [pesquisa de Cont, Kukanov e Stoikov](https://arxiv.org/abs/1011.6402) estudou ações da NYSE e não valida esse sinal no CFD de BTCUSD da Deriv.

## Reprodução e verificações

As 120 simulações totalizam 16.732 posições, contando repetições. O controle sem filtro e o filtro fixo de 25% nos respectivos perfis de referência coincidiram com a Gen 5.9. A auditoria reconstituiu os saldos, exposição, orçamentos, custos e quedas. O diagnóstico de lacunas retirou de todas as variantes três horários de entrada em 2025 e um em 2026. A suíte passou em 85 testes e foram verificadas 216 combinações do painel.

O primeiro comando cria o painel usando apenas o JSON. Os demais usam o ambiente do QuantLab, as cotações e o modelo locais e uma pasta nova de saída.

```powershell
python -B gen510_report.py docs/backtests/quantlab-gen510-h1.json ../QuantLab-Gen510.html
python -B gen510.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen510-replica
python -B gen510_check.py ../quantlab-results/gen510-replica
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_robustness.py --tb=short
```
