# EURUSD · Gen 1.10 · BD SELL

C liderou na base com US$ 1.504,70 líquidos. Usou 1% de risco em 20 das 96 operações e 0,50% nas demais. Essas 20 vendas somaram US$ 823,80. O pior ano, 2024, rendeu US$ 57,52. O drawdown anual máximo foi de 3,86% e o P95 simulado de 7,03%.
A combinou as duas referências com risco máximo de 0,75%. Rendeu US$ 1.301,72, com drawdown anual máximo de 3,37% e P95 de 6,16%. Sem as cinco maiores vitórias de cada regra, A reteve US$ 683,79 e C, US$ 679,79. As duas tiveram as mesmas entradas e saídas. A diferença de resultado veio do lote.
D liderou sob custos altos com US$ 1.483,49, mas apresentou o maior drawdown P95 da base, 8,73%. E reduziu o lote em 21 vendas na base. O corte após duas perdas reduziu o lucro em US$ 267,39 frente a A. F rendeu US$ 1.194,43 com o mesmo pior drawdown anual de A na base.
O histórico termina em 18/12/2026 e já foi usado para escolher as regras. Os resultados precisam de validação em dados novos.

## Total · Base

| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 96 | 265,65 | 128,16 | 959,34 | 1.087,50 | 2,87% | 4/5 | 14/20 |
| 19E · Gen 1.9 E · lote seletivo | 97 | 291,05 | 232,66 | 951,58 | 1.184,24 | 3,08% | 5/5 | 13/20 |
| A · BE seletivo + D a 0,75% | 96 | 291,05 | 232,66 | 1.069,06 | 1.301,72 | 3,37% | 5/5 | 14/20 |
| B · BE seletivo + D a 0,65% | 96 | 281,05 | 188,40 | 1.027,17 | 1.215,57 | 3,16% | 5/5 | 14/20 |
| C · BE seletivo + D a 1% | 96 | 316,04 | 330,48 | 1.174,22 | 1.504,70 | 3,86% | 5/5 | 14/20 |
| D · Risco uniforme de 0,75% | 97 | 403,06 | 186,73 | 1.277,54 | 1.464,27 | 3,89% | 4/5 | 13/20 |
| E · A com corte após 2 perdas | 96 | 260,64 | 149,29 | 885,05 | 1.034,33 | 3,32% | 4/5 | 14/20 |
| F · A com ajuste por ATR | 96 | 284,14 | 235,74 | 958,69 | 1.194,43 | 3,37% | 5/5 | 14/20 |

### Variação frente ao controle · diferenças de percentuais em pontos percentuais

| Regra | Controle | Δ N | Δ custos | Δ líquido | Δ DD anual | Δ frequência negativa | Δ DD P95 |
|---|---|---:|---:|---:|---:|---:|---:|
| A | 19A | 0 | 25,40 | 214,22 | 0,50 | -0,30 | 0,66 |
| B | 19A | 0 | 15,40 | 128,07 | 0,29 | -0,28 | 0,39 |
| C | 19A | 0 | 50,39 | 417,20 | 0,98 | -0,35 | 1,53 |
| D | 19A | 1 | 137,41 | 376,77 | 1,02 | 2,04 | 3,24 |
| E | 19A | 0 | -5,01 | -53,17 | 0,44 | 2,31 | 0,84 |
| F | 19A | 0 | 18,49 | 106,93 | 0,50 | -0,23 | 0,52 |
| A | 19E | -1 | -0,00 | 117,49 | 0,30 | -1,17 | -0,25 |
| B | 19E | -1 | -10,01 | 31,33 | 0,08 | -1,15 | -0,52 |
| C | 19E | -1 | 24,99 | 320,46 | 0,78 | -1,22 | 0,62 |
| D | 19E | 0 | 112,01 | 280,04 | 0,82 | 1,17 | 2,32 |
| E | 19E | -1 | -30,41 | -149,90 | 0,24 | 1,44 | -0,07 |
| F | 19E | -1 | -6,92 | 10,19 | 0,30 | -1,10 | -0,39 |

### Comparação pareada com 19A e 19E · 10 mil reamostragens de 124 sinais

| Variante | Vezes acima do controle | Δ US$ P5 | Δ mediano | Δ US$ P95 |
|---|---:|---:|---:|---:|
| A vs 19A | 93,72% | -14,73 | 209,55 | 458,32 |
| B vs 19A | 94,01% | -6,59 | 125,61 | 271,62 |
| C vs 19A | 93,62% | -32,01 | 409,35 | 894,47 |
| D vs 19A | 86,81% | -172,72 | 363,63 | 940,99 |
| E vs 19A | 35,98% | -306,50 | -56,82 | 214,31 |
| F vs 19A | 81,78% | -80,75 | 105,44 | 307,17 |
| A vs 19E | 82,67% | -76,23 | 111,29 | 339,97 |
| B vs 19E | 57,73% | -182,25 | 27,32 | 266,58 |
| C vs 19E | 95,70% | 12,66 | 319,01 | 644,19 |
| D vs 19E | 88,47% | -105,26 | 272,95 | 672,20 |
| E vs 19E | 16,98% | -410,31 | -148,51 | 114,83 |
| F vs 19E | 52,77% | -242,43 | 10,36 | 267,09 |

### Eficiência do risco · comparação de totais

| Ajuste | Soma de riscos US$ | Líquido por US$ 100 arriscados | Pior resultado US$ | Risco acima de 0,50% |
|---|---:|---:|---:|---:|
| 19A | 4.730,03 | 22,99 | -50,74 | 0 |
| 19E | 5.282,44 | 22,42 | -75,67 | 20 |
| A | 5.242,02 | 24,83 | -75,67 | 20 |
| B | 5.039,69 | 24,12 | -66,01 | 20 |
| C | 5.741,72 | 26,21 | -101,43 | 20 |
| D | 7.226,44 | 20,26 | -77,00 | 97 |
| E | 4.672,17 | 22,14 | -75,67 | 18 |
| F | 5.094,46 | 23,45 | -75,67 | 20 |

### Monte Carlo adicional com recálculo dos lotes · DD só nos fechamentos

| Modelo | Fim negativo | Mediana US$ | DD P95 |
|---|---:|---:|---:|
| 19A | 2,25% | 1.118,07 | 5,12% |
| 19E | 3,04% | 1.213,12 | 5,98% |
| A | 1,81% | 1.348,83 | 5,69% |
| B | 1,92% | 1.253,93 | 5,45% |
| C | 1,76% | 1.581,54 | 6,42% |
| D | 4,14% | 1.512,16 | 8,13% |
| E | 3,55% | 1.119,38 | 5,49% |
| F | 1,95% | 1.248,23 | 5,58% |

### Dependência dos melhores resultados

| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A | 1.001,50 | 834,00 | 667,74 | 255,97 | 667,74 | 30,45% | 14 | 2026 | 404,87 |
| 19E | 1.056,96 | 811,15 | 569,54 | 106,86 | 569,54 | 37,14% | 12 | 2026 | 416,11 |
| A | 1.174,44 | 928,63 | 683,79 | 217,91 | 683,79 | 35,15% | 13 | 2026 | 495,21 |
| B | 1.105,49 | 891,80 | 680,32 | 240,19 | 680,32 | 33,14% | 13 | 2026 | 462,12 |
| C | 1.332,70 | 1.000,39 | 679,79 | 107,15 | 679,79 | 40,82% | 12 | 2026 | 587,99 |
| D | 1.331,83 | 1.071,75 | 818,33 | 195,16 | 818,33 | 32,87% | 12 | 2026 | 467,40 |
| E | 907,05 | 661,46 | 425,86 | 4,75 | 425,86 | 38,80% | 11 | 2026 | 321,18 |
| F | 1.071,47 | 831,42 | 604,14 | 169,67 | 604,14 | 34,76% | 13 | 2026 | 491,81 |

## Base · 2022

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 12 | 22,66 | 1,43 | -19,25 | 218,31 | 2,15 | 1/4 | -235,05 |
| 19E · Gen 1.9 E · lote seletivo | 12 | 26,82 | 1,69 | 37,07 | 236,23 | 2,31 | 1/4 | -252,47 |
| A · BE seletivo + D a 0,75% | 12 | 26,82 | 1,69 | 37,07 | 236,23 | 2,31 | 1/4 | -252,47 |
| B · BE seletivo + D a 0,65% | 12 | 25,15 | 1,58 | 12,54 | 231,07 | 2,27 | 1/4 | -247,51 |
| C · BE seletivo + D a 1% | 12 | 30,76 | 1,93 | 90,58 | 253,82 | 2,48 | 1/4 | -269,56 |
| D · Risco uniforme de 0,75% | 12 | 34,50 | 2,16 | -29,12 | 330,31 | 3,22 | 1/4 | -358,09 |
| E · A com corte após 2 perdas | 12 | 24,47 | 1,69 | -1,73 | 217,52 | 2,13 | 1/4 | -227,67 |
| F · A com ajuste por ATR | 12 | 26,27 | 1,64 | 42,41 | 224,62 | 2,20 | 1/4 | -240,86 |

## Base · 2023

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 17 | 43,02 | 2,56 | 147,41 | 241,91 | 2,38 | 3/4 | -96,85 |
| 19E · Gen 1.9 E · lote seletivo | 17 | 48,59 | 2,77 | 195,59 | 294,46 | 2,89 | 3/4 | -130,32 |
| A · BE seletivo + D a 0,75% | 17 | 48,59 | 2,77 | 195,59 | 294,46 | 2,89 | 3/4 | -130,32 |
| B · BE seletivo + D a 0,65% | 17 | 46,31 | 2,69 | 175,87 | 272,51 | 2,68 | 3/4 | -115,79 |
| C · BE seletivo + D a 1% | 17 | 54,20 | 3,01 | 239,90 | 375,41 | 3,68 | 3/4 | -166,07 |
| D · Risco uniforme de 0,75% | 17 | 65,05 | 3,91 | 215,85 | 367,13 | 3,59 | 3/4 | -152,13 |
| E · A com corte após 2 perdas | 17 | 42,13 | 2,24 | 151,02 | 330,53 | 3,25 | 3/4 | -170,15 |
| F · A com ajuste por ATR | 17 | 46,93 | 2,53 | 193,33 | 289,26 | 2,84 | 3/4 | -121,48 |

## Base · 2024

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 30 | 94,48 | 2,69 | 112,21 | 290,92 | 2,87 | 3/4 | -136,64 |
| 19E · Gen 1.9 E · lote seletivo | 30 | 100,09 | 2,40 | 97,39 | 311,32 | 3,08 | 3/4 | -151,46 |
| A · BE seletivo + D a 0,75% | 30 | 100,36 | 3,04 | 80,31 | 341,42 | 3,37 | 3/4 | -165,15 |
| B · BE seletivo + D a 0,65% | 30 | 98,10 | 2,90 | 94,61 | 319,90 | 3,16 | 3/4 | -154,24 |
| C · BE seletivo + D a 1% | 30 | 106,30 | 3,38 | 57,52 | 390,24 | 3,86 | 3/4 | -204,84 |
| D · Risco uniforme de 0,75% | 30 | 142,06 | 3,09 | 177,52 | 396,61 | 3,89 | 3/4 | -196,91 |
| E · A com corte após 2 perdas | 30 | 82,97 | 2,16 | 30,47 | 335,73 | 3,32 | 3/4 | -214,96 |
| F · A com ajuste por ATR | 30 | 99,37 | 2,85 | 79,22 | 341,42 | 3,37 | 3/4 | -166,24 |

## Base · 2025

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 13 | 31,79 | 1,50 | 164,50 | 113,58 | 1,13 | 3/4 | -76,28 |
| 19E · Gen 1.9 E · lote seletivo | 14 | 37,23 | 1,69 | 86,06 | 172,05 | 1,72 | 2/4 | -190,30 |
| A · BE seletivo + D a 0,75% | 13 | 37,17 | 2,06 | 182,24 | 113,58 | 1,13 | 3/4 | -97,83 |
| B · BE seletivo + D a 0,65% | 13 | 35,20 | 1,85 | 179,11 | 113,58 | 1,13 | 3/4 | -89,24 |
| C · BE seletivo + D a 1% | 13 | 42,55 | 2,61 | 199,99 | 135,93 | 1,32 | 3/4 | -121,10 |
| D · Risco uniforme de 0,75% | 14 | 49,17 | 2,16 | 103,16 | 249,89 | 2,49 | 2/4 | -253,01 |
| E · A com corte após 2 perdas | 13 | 36,06 | 2,03 | 141,43 | 134,95 | 1,35 | 3/4 | -138,64 |
| F · A com ajuste por ATR | 13 | 36,61 | 2,03 | 176,86 | 113,58 | 1,13 | 3/4 | -99,50 |

## Base · 2026

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 24 | 73,70 | 4,44 | 682,63 | 123,39 | 1,20 | 4/4 | 429,19 |
| 19E · Gen 1.9 E · lote seletivo | 24 | 78,32 | 4,83 | 768,13 | 105,99 | 1,05 | 4/4 | 434,05 |
| A · BE seletivo + D a 0,75% | 24 | 78,11 | 4,83 | 806,51 | 123,39 | 1,20 | 4/4 | 468,71 |
| B · BE seletivo + D a 0,65% | 24 | 76,27 | 4,67 | 753,45 | 123,39 | 1,20 | 4/4 | 450,91 |
| C · BE seletivo + D a 1% | 24 | 82,23 | 5,20 | 916,71 | 125,18 | 1,21 | 4/4 | 470,45 |
| D · Risco uniforme de 0,75% | 24 | 112,27 | 6,73 | 996,87 | 160,10 | 1,57 | 4/4 | 604,35 |
| E · A com corte após 2 perdas | 24 | 75,00 | 4,80 | 713,16 | 117,10 | 1,14 | 4/4 | 378,86 |
| F · A com ajuste por ATR | 24 | 74,96 | 4,57 | 702,61 | 123,39 | 1,20 | 4/4 | 398,85 |

## Base · Monte Carlo · cinco anos em sequência

| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A | 96 | 2,15 | 195,02 | 1.121,63 | 2.202,79 | 5,50 | 7,02 | 7 |
| 19E | 97 | 3,02 | 123,32 | 1.213,60 | 2.527,61 | 6,41 | 8,04 | 6 |
| A | 96 | 1,85 | 257,09 | 1.353,67 | 2.664,47 | 6,16 | 7,84 | 7 |
| B | 96 | 1,87 | 240,07 | 1.257,68 | 2.472,91 | 5,88 | 7,51 | 7 |
| C | 96 | 1,80 | 298,47 | 1.574,56 | 3.143,68 | 7,03 | 8,89 | 7 |
| D | 97 | 4,19 | 70,68 | 1.505,61 | 3.265,55 | 8,73 | 11,08 | 6 |
| E | 96 | 4,46 | 27,23 | 1.052,11 | 2.320,69 | 6,34 | 8,00 | 7 |
| F | 96 | 1,92 | 233,22 | 1.240,77 | 2.415,08 | 6,02 | 7,65 | 7 |

## Total · Custos altos

| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 96 | 466,02 | 92,45 | 901,57 | 994,02 | 2,57% | 4/5 | 15/20 |
| 19E · Gen 1.9 E · lote seletivo | 98 | 514,04 | 188,63 | 987,99 | 1.176,62 | 3,08% | 5/5 | 13/20 |
| A · BE seletivo + D a 0,75% | 96 | 510,15 | 188,63 | 998,51 | 1.187,14 | 3,08% | 5/5 | 13/20 |
| B · BE seletivo + D a 0,65% | 96 | 492,57 | 149,98 | 959,90 | 1.109,88 | 2,87% | 5/5 | 14/20 |
| C · BE seletivo + D a 1% | 96 | 553,18 | 290,69 | 1.104,74 | 1.395,43 | 3,76% | 5/5 | 14/20 |
| D · Risco uniforme de 0,75% | 98 | 711,95 | 127,28 | 1.356,21 | 1.483,49 | 3,85% | 4/5 | 14/20 |
| E · A com corte após 2 perdas | 96 | 453,84 | 112,71 | 839,91 | 952,62 | 3,35% | 4/5 | 13/20 |
| F · A com ajuste por ATR | 96 | 498,06 | 196,44 | 902,49 | 1.098,93 | 3,06% | 5/5 | 14/20 |

### Variação frente ao controle · diferenças de percentuais em pontos percentuais

| Regra | Controle | Δ N | Δ custos | Δ líquido | Δ DD anual | Δ frequência negativa | Δ DD P95 |
|---|---|---:|---:|---:|---:|---:|---:|
| A | 19A | 0 | 44,13 | 193,12 | 0,51 | -0,41 | 0,65 |
| B | 19A | 0 | 26,54 | 115,87 | 0,30 | -0,33 | 0,37 |
| C | 19A | 0 | 87,16 | 401,41 | 1,19 | -0,41 | 1,48 |
| D | 19A | 2 | 245,93 | 489,47 | 1,28 | 0,37 | 2,94 |
| E | 19A | 0 | -12,18 | -41,40 | 0,78 | 2,87 | 0,88 |
| F | 19A | 0 | 32,04 | 104,91 | 0,49 | -0,26 | 0,54 |
| A | 19E | -2 | -3,89 | 10,52 | 0,00 | -0,28 | -0,04 |
| B | 19E | -2 | -21,48 | -66,73 | -0,21 | -0,20 | -0,32 |
| C | 19E | -2 | 39,14 | 218,81 | 0,68 | -0,28 | 0,78 |
| D | 19E | 0 | 197,90 | 306,88 | 0,77 | 0,50 | 2,25 |
| E | 19E | -2 | -60,20 | -224,00 | 0,27 | 3,00 | 0,19 |
| F | 19E | -2 | -15,98 | -77,68 | -0,02 | -0,13 | -0,15 |

### Comparação pareada com 19A e 19E · 10 mil reamostragens de 124 sinais

| Variante | Vezes acima do controle | Δ US$ P5 | Δ mediano | Δ US$ P95 |
|---|---:|---:|---:|---:|
| A vs 19A | 92,22% | -27,00 | 189,17 | 427,17 |
| B vs 19A | 91,91% | -17,31 | 113,32 | 258,30 |
| C vs 19A | 93,30% | -35,84 | 393,33 | 866,33 |
| D vs 19A | 94,88% | -3,45 | 476,35 | 1.000,91 |
| E vs 19A | 38,73% | -289,65 | -45,16 | 223,21 |
| F vs 19A | 80,86% | -83,23 | 103,07 | 307,18 |
| A vs 19E | 60,05% | -88,24 | 14,39 | 100,20 |
| B vs 19E | 19,81% | -195,00 | -63,28 | 52,21 |
| C vs 19E | 92,61% | -28,80 | 217,20 | 481,06 |
| D vs 19E | 90,75% | -79,13 | 301,91 | 690,52 |
| E vs 19E | 3,94% | -447,54 | -217,73 | -12,28 |
| F vs 19E | 23,61% | -253,08 | -67,10 | 71,81 |

### Eficiência do risco · comparação de totais

| Ajuste | Soma de riscos US$ | Líquido por US$ 100 arriscados | Pior resultado US$ | Risco acima de 0,50% |
|---|---:|---:|---:|---:|
| 19A | 4.732,34 | 21,00 | -51,12 | 0 |
| 19E | 5.346,32 | 22,01 | -75,25 | 20 |
| A | 5.245,82 | 22,63 | -76,61 | 20 |
| B | 5.042,11 | 22,01 | -65,20 | 20 |
| C | 5.749,01 | 24,27 | -102,69 | 20 |
| D | 7.310,91 | 20,29 | -76,80 | 98 |
| E | 4.650,75 | 20,48 | -75,25 | 18 |
| F | 5.103,25 | 21,53 | -76,61 | 20 |

### Monte Carlo adicional com recálculo dos lotes · DD só nos fechamentos

| Modelo | Fim negativo | Mediana US$ | DD P95 |
|---|---:|---:|---:|
| 19A | 3,06% | 1.028,63 | 5,26% |
| 19E | 2,92% | 1.222,42 | 5,89% |
| A | 2,63% | 1.246,32 | 5,84% |
| B | 2,67% | 1.162,13 | 5,58% |
| C | 2,68% | 1.463,69 | 6,59% |
| D | 3,48% | 1.540,70 | 8,00% |
| E | 4,82% | 1.039,49 | 5,73% |
| F | 2,80% | 1.154,20 | 5,73% |

### Dependência dos melhores resultados

| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A | 909,74 | 743,48 | 578,09 | 171,35 | 578,09 | 30,39% | 13 | 2026 | 385,03 |
| 19E | 1.049,34 | 803,53 | 565,62 | 115,26 | 565,62 | 35,47% | 12 | 2026 | 428,27 |
| A | 1.059,86 | 814,05 | 576,14 | 126,30 | 576,14 | 34,87% | 12 | 2026 | 464,55 |
| B | 999,80 | 786,70 | 579,74 | 147,98 | 579,74 | 33,07% | 12 | 2026 | 432,18 |
| C | 1.226,87 | 897,71 | 580,34 | 28,54 | 580,34 | 40,36% | 11 | 2026 | 562,86 |
| D | 1.354,06 | 1.097,28 | 847,01 | 233,76 | 847,01 | 31,06% | 12 | 2026 | 508,71 |
| E | 825,34 | 582,98 | 347,38 | -66,50 | 347,38 | 38,66% | 10 | 2026 | 310,57 |
| F | 975,97 | 735,92 | 511,87 | 84,59 | 511,87 | 34,64% | 12 | 2026 | 472,49 |

## Custos altos · 2022

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 12 | 39,25 | 2,02 | -22,11 | 216,54 | 2,13 | 1/4 | -236,24 |
| 19E · Gen 1.9 E · lote seletivo | 12 | 46,80 | 2,49 | 29,86 | 236,08 | 2,31 | 1/4 | -254,04 |
| A · BE seletivo + D a 0,75% | 12 | 46,80 | 2,49 | 29,86 | 236,08 | 2,31 | 1/4 | -254,04 |
| B · BE seletivo + D a 0,65% | 12 | 44,11 | 2,38 | 9,13 | 230,20 | 2,26 | 1/4 | -248,68 |
| C · BE seletivo + D a 1% | 12 | 53,92 | 2,89 | 84,71 | 255,33 | 2,50 | 1/4 | -271,99 |
| D · Risco uniforme de 0,75% | 12 | 60,09 | 3,09 | -38,04 | 333,45 | 3,25 | 1/4 | -361,35 |
| E · A com corte após 2 perdas | 12 | 42,46 | 2,38 | -7,83 | 214,55 | 2,10 | 1/4 | -228,12 |
| F · A com ajuste por ATR | 12 | 46,05 | 2,46 | 33,52 | 229,37 | 2,25 | 1/4 | -247,33 |

## Custos altos · 2023

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 17 | 82,34 | 3,84 | 114,56 | 249,90 | 2,46 | 3/4 | -125,69 |
| 19E · Gen 1.9 E · lote seletivo | 17 | 91,98 | 4,12 | 158,77 | 302,38 | 2,98 | 3/4 | -162,40 |
| A · BE seletivo + D a 0,75% | 17 | 91,98 | 4,12 | 158,77 | 302,38 | 2,98 | 3/4 | -162,40 |
| B · BE seletivo + D a 0,65% | 17 | 88,35 | 4,00 | 140,85 | 274,43 | 2,70 | 3/4 | -149,77 |
| C · BE seletivo + D a 1% | 17 | 101,66 | 4,44 | 205,98 | 383,49 | 3,76 | 3/4 | -196,84 |
| D · Risco uniforme de 0,75% | 17 | 124,23 | 5,70 | 165,32 | 380,72 | 3,73 | 3/4 | -196,32 |
| E · A com corte após 2 perdas | 17 | 81,05 | 3,33 | 120,53 | 340,62 | 3,35 | 2/4 | -200,64 |
| F · A com ajuste por ATR | 17 | 89,02 | 3,76 | 162,92 | 290,56 | 2,86 | 3/4 | -150,85 |

## Custos altos · 2024

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 31 | 170,09 | 5,03 | 149,01 | 260,75 | 2,57 | 4/4 | -96,45 |
| 19E · Gen 1.9 E · lote seletivo | 31 | 180,96 | 5,58 | 102,20 | 312,56 | 3,08 | 3/4 | -140,11 |
| A · BE seletivo + D a 0,75% | 31 | 180,96 | 5,58 | 117,80 | 312,56 | 3,08 | 3/4 | -124,51 |
| B · BE seletivo + D a 0,65% | 31 | 176,56 | 5,35 | 130,02 | 291,41 | 2,87 | 3/4 | -113,57 |
| C · BE seletivo + D a 1% | 31 | 191,02 | 6,10 | 94,39 | 361,65 | 3,56 | 3/4 | -158,78 |
| D · Risco uniforme de 0,75% | 31 | 256,48 | 7,60 | 199,75 | 393,32 | 3,85 | 4/4 | -168,28 |
| E · A com corte após 2 perdas | 31 | 150,39 | 4,32 | 74,87 | 306,83 | 3,02 | 3/4 | -166,31 |
| F · A com ajuste por ATR | 31 | 178,67 | 5,27 | 117,25 | 310,94 | 3,06 | 3/4 | -125,06 |

## Custos altos · 2025

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 13 | 54,89 | 2,22 | 143,57 | 113,34 | 1,13 | 3/4 | -91,77 |
| 19E · Gen 1.9 E · lote seletivo | 14 | 64,57 | 2,53 | 137,45 | 113,34 | 1,13 | 2/4 | -138,91 |
| A · BE seletivo + D a 0,75% | 13 | 63,98 | 3,01 | 158,13 | 113,34 | 1,13 | 2/4 | -118,23 |
| B · BE seletivo + D a 0,65% | 13 | 59,94 | 2,65 | 152,17 | 113,34 | 1,13 | 3/4 | -106,61 |
| C · BE seletivo + D a 1% | 13 | 73,33 | 3,80 | 177,78 | 133,99 | 1,30 | 3/4 | -143,31 |
| D · Risco uniforme de 0,75% | 14 | 85,18 | 3,25 | 181,68 | 169,19 | 1,69 | 2/4 | -174,49 |
| E · A com corte após 2 perdas | 13 | 62,01 | 2,97 | 122,99 | 124,48 | 1,24 | 3/4 | -153,37 |
| F · A com ajuste por ATR | 13 | 62,86 | 2,93 | 158,79 | 113,34 | 1,13 | 3/4 | -117,57 |

## Custos altos · 2026

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A · Gen 1.9 A · BE seletivo | 23 | 119,45 | 6,53 | 608,99 | 145,53 | 1,43 | 4/4 | 358,45 |
| 19E · Gen 1.9 E · lote seletivo | 24 | 129,72 | 4,71 | 748,35 | 143,13 | 1,40 | 4/4 | 417,28 |
| A · BE seletivo + D a 0,75% | 23 | 126,43 | 7,09 | 722,58 | 142,78 | 1,40 | 4/4 | 391,51 |
| B · BE seletivo + D a 0,65% | 23 | 123,61 | 6,85 | 677,71 | 142,78 | 1,40 | 4/4 | 379,99 |
| C · BE seletivo + D a 1% | 23 | 133,25 | 7,64 | 832,57 | 142,78 | 1,40 | 4/4 | 400,12 |
| D · Risco uniforme de 0,75% | 24 | 185,97 | 6,30 | 974,78 | 216,06 | 2,10 | 4/4 | 588,57 |
| E · A com corte após 2 perdas | 23 | 117,94 | 5,50 | 642,05 | 142,79 | 1,41 | 4/4 | 310,98 |
| F · A com ajuste por ATR | 23 | 121,47 | 6,69 | 626,45 | 142,78 | 1,40 | 4/4 | 329,36 |

## Custos altos · Monte Carlo · cinco anos em sequência

| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 19A | 96 | 3,14 | 118,83 | 1.021,95 | 2.102,54 | 5,63 | 6,91 | 7 |
| 19E | 98 | 3,01 | 143,81 | 1.210,97 | 2.514,49 | 6,32 | 8,02 | 7 |
| A | 96 | 2,73 | 166,51 | 1.233,24 | 2.518,59 | 6,28 | 7,80 | 7 |
| B | 96 | 2,81 | 148,83 | 1.148,32 | 2.354,79 | 6,00 | 7,47 | 7 |
| C | 96 | 2,73 | 198,63 | 1.455,76 | 3.000,15 | 7,10 | 8,93 | 7 |
| D | 98 | 3,51 | 117,02 | 1.532,54 | 3.285,07 | 8,57 | 10,78 | 7 |
| E | 96 | 6,01 | -43,77 | 972,70 | 2.244,61 | 6,51 | 8,29 | 7 |
| F | 96 | 2,88 | 146,78 | 1.144,78 | 2.311,70 | 6,17 | 7,59 | 7 |

## Referência e período

A BD da Gen 1.8, origem das duas referências, vende EURUSD em H1 com confirmação H4, limite de oito horas e breakeven acionado quando o lucro de liquidação no fechamento de uma M1 alcança 0,50R. O stop só muda no minuto seguinte, com distância mínima de 22 pontos e provisão de deslizamento e swap já pago. Saltos e swap posterior ainda podem gerar perdas. R inclui risco até o stop inicial, deslizamento projetado de saída e eventual reserva de swap.

Os testes usam 403 candidatos técnicos de 01/01/2022 até 18/12/2026 às 17h UTC. Dados M1 da Deriv Demo a partir de maio de 2021 servem para aquecimento e treino inicial. Os 20 trimestres avançam em ordem e o último é parcial. Compras e outros ativos ficaram de fora. Mantivemos os preços e o dimensionamento da Gen 1.9. Há uma posição por vez, com entradas das 02h às 19h UTC. Desde a entrada aguardamos no mínimo 15 minutos, 30 após perda e 60 após a terceira perda seguida. Pausa diária ao perder 3% no saldo.

## BD e os seis ajustes independentes

Dos 403 sinais técnicos, BD aceita 124. A origem B exige ADX14 H1 em alta frente a três horas antes e XGBoost com probabilidade mínima de 50% de atingir 0,50R líquido. D exige uma retomada de baixa M15 com ATR14 H1 entre 75% e 125% da mediana das 480 leituras anteriores. Usamos os mesmos sinais e previsões walk-forward trimestrais da Gen 1.8 para isolar o efeito das saídas e dos lotes. O alvo de treino continua sendo alcançar 0,50R mesmo nas saídas tardias. Nenhum modelo foi retreinado.

Há 95 sinais exclusivos de B, 26 de D e 3 coincidências. A origem BD no arquivo de operações indica a coincidência, com apenas uma posição e sem soma de risco. Uma regra aplicada a B inclui as coincidências. O mesmo vale para D. Cada teste parte da referência, sem acumular os demais ajustes. As letras de A a F identificam os experimentos da Gen 1.10. As origens B e D designam os sinais técnicos. R é o risco financeiro inicial da posição.

19A · Gen 1.9 A. Risco de 0,50% em todos os sinais. Breakeven em 0,75R quando há B e em 0,50R se só houver D. Chamamos essa regra de breakeven seletivo.
19E · Gen 1.9 E. Risco de 0,75% quando há D e 0,50% quando só há B. Breakeven em 0,50R para todos os sinais.

A. Combinar o breakeven seletivo de 19A com os lotes de 19E.
B. Igual a A com risco de 0,65% quando há D.
C. Igual a A com risco de 1% quando há D.
D. Risco de 0,75% em todas as entradas, mantendo o breakeven original da BD em 0,50R para isolar a alteração do lote frente a 19E.
E. Igual a A com redução de 50% no risco após duas perdas consecutivas. O primeiro ganho líquido restaura o risco para a operação seguinte. Uma operação em zero interrompe a contagem de perdas, mas mantém uma redução já ativada. O estado reinicia a cada ano.
F. Igual a A com risco dividido pela razão entre o ATR14 H1 fechado e a mediana das últimas 480 leituras anteriores. Limitamos o divisor ao intervalo de 1 a 2. O ajuste só reduz risco e corta no máximo metade. Esta fórmula e a intensidade do corte em E foram escolhas do teste.

## Comparabilidade

Cada carteira anual começa com US$ 10.000. O saldo passa entre trimestres. A comparação principal soma os resultados anuais sem capitalização e mostra o pior DD anual. O consolidado também encadeia os retornos percentuais sem redimensionar operações, como aproximação de uma carteira contínua. O histórico já foi examinado em estudos anteriores. Os resultados são retrospectivos e a escolha entre filtros está sujeita a viés de seleção.

O arquivo efeitos.csv descreve as diferenças em relação a cada referência. Uma mudança no horário de saída pode impedir uma nova posição. O efeito sobre entradas comuns também inclui ajustes no lote por variação do saldo. O arquivo sensibilidade.csv mantém as operações, os lotes e o bruto da base e aplica custos maiores sem arredondar spreads, para separar a despesa adicional da mudança de trajetória.

## Custos, execução e risco

O lote é arredondado para baixo em passos de 0,01. O risco planejado até o stop varia de acordo com a regra e fica limitado a 1% do saldo. Reserva para o swap quando o prazo pode chegar à virada, com cobrança apenas se mantida a posição. Spread do M1 anterior com piso de 0,8 pip, deslizamento a mercado de 0,1 pip por execução, sem comissão separada. Custos altos usam 1,5 vez o spread e o swap, e 0,3 pip por execução a mercado. Alvo executado no preço contratado. Custos descontados uma vez. Cada cenário simula novamente preços de entrada, lotes e saídas. Isso pode produzir lucro maior no cenário caro se algumas trajetórias mudarem. Não há bid/ask tick a tick.

Usamos o snapshot do MT5 da Deriv Demo com swap SELL estimado de US$ 2,64 por lote por virada, triplo às quartas, e virada às 17h de Nova York. A taxa histórica exata pode variar. Fechamento preventivo às sextas-feiras, 24/12 e 31/12 dez minutos antes da virada e liquidação nos cortes trimestrais. Se faltar a cotação de vencimento, usamos a próxima abertura. Em empate após a abertura, o stop tem prioridade. O DD considera o preço de liquidação no fechamento de cada M1 e a saída final. Extremos intraminuto podem ser maiores.

## Dependência dos ganhos

Retiramos os maiores ganhos líquidos positivos, em ordem decrescente, mantendo os lotes e as demais operações. O corte proporcional usa 5% do total de negócios, arredondado para cima e limitado às vitórias. A concentração mede o peso dos dez maiores ganhos sobre a soma dos resultados positivos. O campo apaga indica quantas vitórias bastam para zerar ou inverter o lucro. Zero indica saldo já não positivo. A exclusão do melhor ano é outra simulação independente. Esses testes medem concentração e não simulam um filtro capaz de antecipar os resultados.

## Monte Carlo

Para cada regra, cenário e ano, reamostramos blocos circulares de cinco negócios consecutivos com reposição, mantendo o tamanho da amostra. Para os cinco anos em conjunto, também avaliamos blocos de um e dez. Cada simulação começa com US$ 10.000. No horizonte combinado, os retornos percentuais são compostos em sequência, sem reinício anual. São 10 mil trajetórias por combinação, com sementes fixas. O resultado de cada negócio já inclui os custos simulados. O DD aproveita o mínimo, o máximo e o DD interno do negócio na ordem dos blocos.

A frequência negativa mede quantas trajetórias terminam abaixo do capital inicial. O DD P95 é o nível de queda máxima que 95% das trajetórias não excederam. A simulação condiciona os resultados às operações já observadas. Não recria sinais, liquidez, lotes mínimos, pausas, crises inéditas ou a incerteza de selecionar a melhor regra. Intervalos com poucos negócios tornam os percentis instáveis.

O teste pareado usa 10 mil reamostragens circulares de blocos de cinco sinais, comuns à referência e à variante, incluindo zeros para oportunidades sem entrada. A soma das diferenças em dólares preserva os lotes originais. A fração estritamente acima de zero mede quantas vezes a variante superou a referência nessas reamostragens. Esse diagnóstico difere do Monte Carlo de risco, que encadeia retornos por operação executada.

No Monte Carlo principal, cada negócio leva o retorno calculado na série histórica. O arquivo mc_lotes.csv oferece uma verificação adicional, com outros 10 mil caminhos em blocos de cinco operações e recálculo de saldo, lotes, sequência de perdas e redução da variante E a cada passo. A simulação adicional mede o drawdown apenas sobre operações encerradas. A ordem sorteada não reconstitui as pausas de negociação nem cria novos sinais.

## Reprodução

No repositório local, execute eur110.py, eur110_mc.py, eur110_lots.py e eur110_report.py na ordem, com a raiz, docs/backtests e deployed/pilot/engine no PYTHONPATH. Os scripts requerem os históricos locais, o cache data.pkl da Gen 1.4 e os CSV de controle anteriores, o snapshot de especificações, os módulos e as dependências do projeto. Os arquivos de fontes contêm os hashes do histórico. O pacote inclui código e resultados derivados, sem credenciais.
