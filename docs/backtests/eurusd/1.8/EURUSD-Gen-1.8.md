# EURUSD · Gen 1.8 · C50 SELL

BD liderou com US$ 967,77 líquidos em 97 vendas. Dos ganhos líquidos, US$ 652,10 vieram de 2026. Sem o melhor ano sobraram US$ 315,66 e, em um teste separado sem as cinco melhores operações, US$ 548,01. Em 2022 perdeu US$ 19,25.
D teve o menor drawdown anual, empatada com DV. Foram apenas 26 vendas. Na base, a frequência negativa de D sobe de 0% com blocos de cinco para 0,67% ao sortear uma operação por vez. Com custos altos e operações avulsas chega a 2,63%.
B75 melhorou o líquido de B em US$ 118,75 na base e US$ 18,83 sob estresse. D5, D30 e DV reduziram o lucro de D. BN perdeu US$ 301,07 frente a B sob estresse. O erro de previsão do regressor foi 0,935R contra 0,916R da média histórica.
O risco planejado ficou dentro de 0,50%. Houve uma perda de 0,54% na C50 sob estresse em 29/10/2024. Nenhuma das duas candidatas ou dos seis ajustes excedeu 0,50% de perda por operação neste histórico.
Com custos altos, BD fez 98 vendas e ganhou US$ 972,67. Houve 37 mudanças de horário ou motivo de saída em 97 entradas comuns. Ao manter os lotes, as operações e o bruto da base e encarecer somente os custos, o lucro estimado cai para US$ 767,69.

## Total · Base

| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 276 | 703,41 | 248,83 | 445,91 | 694,74 | 4,28% | 3/5 | 14/20 |
| B · ADX + XGBoost | 80 | 227,16 | -75,30 | 682,49 | 607,19 | 2,49% | 4/5 | 12/20 |
| D · M15 + volatilidade | 26 | 61,95 | 273,66 | 401,08 | 674,74 | 1,69% | 4/5 | 10/20 |
| BD · B ou D, uma posição | 97 | 266,47 | 128,16 | 839,60 | 967,77 | 2,59% | 4/5 | 13/20 |
| D5 · D · retomada M5 | 33 | 83,08 | 253,70 | -88,97 | 164,72 | 2,31% | 3/5 | 7/20 |
| D30 · D · retomada M30 | 26 | 61,63 | 191,70 | 45,61 | 237,30 | 1,95% | 4/5 | 8/20 |
| DV · D · volatilidade 0,65–1,35 | 32 | 77,06 | 257,30 | 330,45 | 587,75 | 1,69% | 4/5 | 10/20 |
| BN · B · XGBoost líquido | 113 | 288,60 | -129,39 | 822,31 | 692,92 | 2,70% | 3/5 | 14/20 |
| B75 · B · breakeven 0,75R | 79 | 226,63 | -75,30 | 801,24 | 725,94 | 2,49% | 4/5 | 12/20 |

### Variação frente ao controle · diferenças de percentuais em pontos percentuais

| Regra | Controle | Δ N | Δ custos | Δ líquido | Δ DD anual | Δ frequência negativa | Δ DD P95 |
|---|---|---:|---:|---:|---:|---:|---:|
| BD | B | 17 | 39,31 | 360,58 | 0,09 | -6,76 | -0,35 |
| BD | D | 71 | 204,52 | 293,03 | 0,90 | 4,03 | 3,69 |
| D5 | D | 7 | 21,12 | -510,01 | 0,62 | 29,10 | 2,37 |
| D30 | D | 0 | -0,33 | -437,43 | 0,26 | 14,54 | 1,42 |
| DV | D | 6 | 15,11 | -86,99 | 0,00 | 0,50 | 0,38 |
| BN | B | 33 | 61,44 | 85,73 | 0,20 | -2,56 | -0,05 |
| B75 | B | -1 | -0,53 | 118,75 | 0,00 | -4,00 | -0,47 |

### Efeito dos filtros sobre as entradas da C50

| Regra | Perdas vetadas | Ganhos vetados | Perdas evitadas | Ganhos descartados | Efeito direto | Variação total |
|---|---:|---:|---:|---:|---:|---:|
| B | 88 | 74 | 3.083,04 | 3.189,16 | -106,12 | -87,55 |
| B75 | 88 | 74 | 3.083,04 | 3.189,16 | -106,12 | 31,21 |
| BD | 82 | 68 | 2.817,28 | 2.838,00 | -20,72 | 273,03 |
| BN | 79 | 61 | 2.810,00 | 2.953,13 | -143,12 | -1,82 |
| D | 112 | 96 | 4.088,14 | 4.641,10 | -552,96 | -20,00 |
| D30 | 112 | 99 | 4.088,39 | 4.852,97 | -764,58 | -457,43 |
| D5 | 108 | 96 | 4.030,40 | 4.663,58 | -633,18 | -530,01 |
| DV | 109 | 95 | 3.944,28 | 4.561,30 | -617,02 | -106,99 |

### Dependência dos melhores resultados

| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B | 522,91 | 356,39 | 190,13 | -218,49 | 273,23 | 42,81% | 8 | 2026 | 124,89 |
| B75 | 641,66 | 475,14 | 308,88 | -101,65 | 391,98 | 39,19% | 9 | 2026 | 210,06 |
| BD | 881,77 | 714,27 | 548,01 | 136,26 | 548,01 | 32,62% | 12 | 2026 | 315,66 |
| BN | 607,05 | 439,47 | 273,15 | -138,46 | 190,32 | 36,01% | 9 | 2026 | 189,61 |
| C50 | 608,55 | 436,47 | 268,19 | -146,92 | -477,76 | 16,67% | 9 | 2026 | 177,22 |
| D | 592,18 | 428,24 | 265,46 | -136,41 | 510,14 | 81,29% | 9 | 2026 | 378,18 |
| D30 | 152,50 | -8,66 | -167,58 | -418,64 | 71,32 | 98,70% | 3 | 2023 | 101,20 |
| D5 | 83,54 | -76,90 | -234,55 | -488,23 | 3,20 | 95,97% | 3 | 2023 | 28,17 |
| DV | 505,19 | 341,89 | 179,33 | -221,16 | 423,29 | 75,47% | 8 | 2026 | 291,19 |

## Base · 2022

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 49 | 83,25 | 3,99 | -265,25 | 433,10 | 4,28 | 2/4 | -506,55 |
| B · ADX + XGBoost | 8 | 14,97 | 0,95 | -124,42 | 252,47 | 2,49 | 1/4 | -203,26 |
| D · M15 + volatilidade | 4 | 7,69 | 0,48 | 105,17 | 73,06 | 0,72 | 2/2 | -50,19 |
| BD · B ou D, uma posição | 12 | 22,66 | 1,43 | -19,25 | 218,31 | 2,15 | 1/4 | -235,05 |
| D5 · D · retomada M5 | 4 | 7,63 | 0,82 | 117,14 | 59,37 | 0,59 | 2/3 | -46,95 |
| D30 · D · retomada M30 | 5 | 7,96 | 0,48 | 55,59 | 82,54 | 0,82 | 2/4 | -95,89 |
| DV · D · volatilidade 0,65–1,35 | 7 | 14,99 | 0,48 | 88,81 | 80,16 | 0,79 | 2/3 | -127,95 |
| BN · B · XGBoost líquido | 17 | 25,97 | 1,72 | -61,00 | 271,06 | 2,70 | 2/3 | -227,18 |
| B75 · B · breakeven 0,75R | 8 | 14,97 | 0,95 | -124,42 | 252,47 | 2,49 | 1/4 | -203,26 |

## Base · 2023

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 52 | 152,44 | 9,11 | 514,07 | 311,37 | 2,99 | 3/4 | 261,08 |
| B · ADX + XGBoost | 13 | 34,58 | 2,14 | 49,12 | 194,12 | 1,91 | 2/4 | -173,63 |
| D · M15 + volatilidade | 7 | 15,62 | 0,92 | 168,49 | 171,78 | 1,69 | 2/4 | -75,99 |
| BD · B ou D, uma posição | 17 | 43,02 | 2,56 | 147,41 | 241,91 | 2,38 | 3/4 | -96,85 |
| D5 · D · retomada M5 | 8 | 19,27 | 0,92 | 136,56 | 155,00 | 1,52 | 2/3 | -66,27 |
| D30 · D · retomada M30 | 6 | 14,81 | 2,51 | 136,10 | 97,53 | 0,97 | 2/3 | -75,49 |
| DV · D · volatilidade 0,65–1,35 | 7 | 15,62 | 0,92 | 168,49 | 171,78 | 1,69 | 2/4 | -75,99 |
| BN · B · XGBoost líquido | 17 | 44,93 | 3,17 | -68,40 | 247,69 | 2,44 | 2/4 | -247,69 |
| B75 · B · breakeven 0,75R | 13 | 34,58 | 2,14 | 49,12 | 194,12 | 1,91 | 2/4 | -173,63 |

## Base · 2024

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 61 | 172,52 | 12,09 | -80,67 | 324,02 | 3,19 | 2/4 | -329,52 |
| B · ADX + XGBoost | 26 | 82,32 | 1,35 | 172,38 | 204,20 | 1,98 | 4/4 | -76,97 |
| D · M15 + volatilidade | 4 | 12,21 | 0,71 | -48,67 | 105,05 | 1,05 | 1/3 | -97,64 |
| BD · B ou D, uma posição | 30 | 94,05 | 2,06 | 121,55 | 262,15 | 2,59 | 3/4 | -127,30 |
| D5 · D · retomada M5 | 10 | 30,45 | 2,51 | -43,86 | 231,95 | 2,31 | 1/3 | -175,25 |
| D30 · D · retomada M30 | 4 | 11,11 | 0,71 | -48,35 | 126,92 | 1,26 | 1/3 | -97,32 |
| DV · D · volatilidade 0,65–1,35 | 6 | 17,71 | 0,71 | -95,92 | 155,06 | 1,55 | 1/4 | -144,89 |
| BN · B · XGBoost líquido | 29 | 84,34 | 4,88 | 268,18 | 204,18 | 1,96 | 4/4 | 18,89 |
| B75 · B · breakeven 0,75R | 26 | 82,95 | 1,98 | 160,23 | 204,20 | 1,99 | 4/4 | -89,12 |

## Base · 2025

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 33 | 72,30 | 5,78 | 9,07 | 203,91 | 2,03 | 3/4 | -230,65 |
| B · ADX + XGBoost | 11 | 25,90 | 0,95 | 27,81 | 192,90 | 1,93 | 1/4 | -151,97 |
| D · M15 + volatilidade | 7 | 15,55 | 0,98 | 153,19 | 97,33 | 0,96 | 2/3 | -90,73 |
| BD · B ou D, uma posição | 14 | 32,66 | 1,45 | 65,95 | 166,73 | 1,67 | 2/4 | -169,39 |
| D5 · D · retomada M5 | 5 | 9,93 | 0,48 | 30,66 | 85,54 | 0,85 | 1/3 | -49,44 |
| D30 · D · retomada M30 | 4 | 7,89 | 0,95 | 82,26 | 43,40 | 0,43 | 2/3 | -11,16 |
| DV · D · volatilidade 0,65–1,35 | 8 | 17,86 | 0,98 | 129,81 | 97,33 | 0,96 | 2/4 | -108,25 |
| BN · B · XGBoost líquido | 15 | 35,02 | 2,48 | 50,83 | 114,57 | 1,14 | 2/4 | -132,20 |
| B75 · B · breakeven 0,75R | 10 | 24,93 | 1,00 | 125,13 | 113,58 | 1,13 | 1/4 | -111,94 |

## Base · 2026

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 81 | 222,91 | 11,62 | 517,51 | 264,40 | 2,46 | 4/4 | 261,15 |
| B · ADX + XGBoost | 22 | 69,40 | 4,44 | 482,29 | 137,87 | 1,36 | 4/4 | 231,75 |
| D · M15 + volatilidade | 4 | 10,88 | 0,71 | 296,56 | 59,75 | 0,59 | 3/3 | 54,37 |
| BD · B ou D, uma posição | 24 | 74,09 | 4,44 | 652,10 | 105,99 | 1,05 | 4/4 | 398,66 |
| D5 · D · retomada M5 | 6 | 15,80 | 0,00 | -75,78 | 104,24 | 1,04 | 1/4 | -145,28 |
| D30 · D · retomada M30 | 7 | 19,86 | 0,00 | 11,70 | 195,93 | 1,95 | 1/3 | -147,40 |
| DV · D · volatilidade 0,65–1,35 | 4 | 10,88 | 0,71 | 296,56 | 59,75 | 0,59 | 3/3 | 54,37 |
| BN · B · XGBoost líquido | 35 | 98,34 | 7,76 | 503,31 | 148,44 | 1,48 | 4/4 | 250,00 |
| B75 · B · breakeven 0,75R | 22 | 69,20 | 4,44 | 515,88 | 183,48 | 1,79 | 4/4 | 265,34 |

## Base · Monte Carlo · cinco anos em sequência

| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B | 80 | 10,79 | -193,32 | 598,94 | 1.540,53 | 6,18 | 7,94 | 6 |
| B75 | 79 | 6,79 | -69,68 | 726,20 | 1.659,09 | 5,71 | 7,39 | 6 |
| BD | 97 | 4,03 | 56,44 | 983,38 | 2.063,74 | 5,83 | 7,42 | 6 |
| BN | 113 | 8,23 | -118,18 | 693,28 | 1.612,41 | 6,13 | 7,77 | 5 |
| C50 | 276 | 16,20 | -430,84 | 697,10 | 1.934,45 | 10,48 | 13,28 | 8 |
| D | 26 | 0,00 | 362,05 | 682,94 | 1.093,19 | 2,13 | 2,44 | 4 |
| D30 | 26 | 14,54 | -138,99 | 245,28 | 613,38 | 3,55 | 4,47 | 5 |
| D5 | 33 | 29,10 | -284,66 | 153,91 | 645,56 | 4,50 | 5,65 | 6 |
| DV | 32 | 0,50 | 179,62 | 588,06 | 1.097,04 | 2,52 | 2,98 | 5 |

## Total · Custos altos

| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 280 | 1.250,95 | 10,54 | 186,15 | 196,70 | 4,49% | 3/5 | 10/20 |
| B · ADX + XGBoost | 81 | 402,88 | -104,56 | 738,14 | 633,57 | 2,44% | 4/5 | 11/20 |
| D · M15 + volatilidade | 26 | 106,60 | 265,29 | 257,04 | 522,33 | 1,69% | 4/5 | 9/20 |
| BD · B ou D, uma posição | 98 | 471,00 | 92,45 | 880,22 | 972,67 | 2,57% | 4/5 | 14/20 |
| D5 · D · retomada M5 | 34 | 158,44 | 187,51 | -40,78 | 146,72 | 1,94% | 4/5 | 7/20 |
| D30 · D · retomada M30 | 26 | 107,14 | 179,61 | 33,06 | 212,67 | 1,95% | 4/5 | 8/20 |
| DV · D · volatilidade 0,65–1,35 | 32 | 133,24 | 251,25 | 187,62 | 438,87 | 1,69% | 4/5 | 9/20 |
| BN · B · XGBoost líquido | 114 | 547,78 | -179,83 | 512,33 | 332,50 | 2,78% | 3/5 | 11/20 |
| B75 · B · breakeven 0,75R | 79 | 397,75 | -104,56 | 756,97 | 652,41 | 2,44% | 4/5 | 11/20 |

### Variação frente ao controle · diferenças de percentuais em pontos percentuais

| Regra | Controle | Δ N | Δ custos | Δ líquido | Δ DD anual | Δ frequência negativa | Δ DD P95 |
|---|---|---:|---:|---:|---:|---:|---:|
| BD | B | 17 | 68,12 | 339,10 | 0,13 | -6,08 | -0,31 |
| BD | D | 72 | 364,39 | 450,35 | 0,88 | 3,48 | 3,60 |
| D5 | D | 8 | 51,83 | -375,60 | 0,25 | 29,57 | 2,10 |
| D30 | D | 0 | 0,54 | -309,66 | 0,26 | 17,07 | 1,48 |
| DV | D | 6 | 26,64 | -83,46 | 0,00 | 1,08 | 0,42 |
| BN | B | 33 | 144,90 | -301,07 | 0,34 | 17,23 | 2,32 |
| B75 | B | -2 | -5,12 | 18,83 | 0,00 | -1,15 | -0,24 |

### Efeito dos filtros sobre as entradas da C50

| Regra | Perdas vetadas | Ganhos vetados | Perdas evitadas | Ganhos descartados | Efeito direto | Variação total |
|---|---:|---:|---:|---:|---:|---:|
| B | 99 | 70 | 3.449,41 | 3.041,24 | 408,17 | 436,88 |
| B75 | 99 | 70 | 3.449,41 | 3.041,24 | 408,17 | 455,71 |
| BD | 93 | 64 | 3.185,19 | 2.696,57 | 488,62 | 775,98 |
| BN | 88 | 59 | 3.088,66 | 3.016,71 | 71,95 | 135,80 |
| D | 126 | 92 | 4.547,31 | 4.611,70 | -64,39 | 325,63 |
| D30 | 126 | 95 | 4.547,58 | 4.819,04 | -271,46 | 15,97 |
| D5 | 121 | 91 | 4.431,54 | 4.574,24 | -142,70 | -49,97 |
| DV | 123 | 91 | 4.403,49 | 4.531,90 | -128,41 | 242,17 |

### Dependência dos melhores resultados

| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B | 550,35 | 384,09 | 219,66 | -184,16 | 219,66 | 39,94% | 8 | 2026 | 167,74 |
| B75 | 569,19 | 402,93 | 238,50 | -165,32 | 320,10 | 38,93% | 8 | 2026 | 209,28 |
| BD | 888,39 | 722,13 | 557,67 | 152,19 | 557,67 | 30,95% | 12 | 2026 | 340,98 |
| BN | 249,20 | 83,21 | -81,70 | -485,31 | -162,97 | 38,58% | 5 | 2024 | 44,64 |
| C50 | 113,31 | -52,53 | -217,74 | -624,80 | -948,95 | 16,40% | 3 | 2023 | -132,81 |
| D | 439,77 | 276,49 | 114,75 | -251,88 | 357,87 | 86,71% | 7 | 2026 | 357,76 |
| D30 | 131,49 | -28,29 | -186,91 | -427,70 | 51,51 | 98,94% | 3 | 2023 | 85,09 |
| D5 | 65,54 | -90,46 | -240,31 | -518,06 | -14,56 | 92,21% | 2 | 2022 | 39,99 |
| DV | 356,31 | 193,03 | 31,29 | -360,41 | 274,41 | 82,18% | 6 | 2026 | 274,30 |

## Custos altos · 2022

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 49 | 145,17 | 5,94 | -318,96 | 455,09 | 4,49 | 1/4 | -558,16 |
| B · ADX + XGBoost | 8 | 25,79 | 1,31 | -123,82 | 247,09 | 2,44 | 1/4 | -202,66 |
| D · M15 + volatilidade | 4 | 13,28 | 0,71 | 104,21 | 72,59 | 0,72 | 2/2 | -48,20 |
| BD · B ou D, uma posição | 12 | 39,25 | 2,02 | -22,11 | 216,54 | 2,13 | 1/4 | -236,24 |
| D5 · D · retomada M5 | 4 | 12,87 | 1,23 | 106,73 | 60,58 | 0,60 | 2/3 | -47,25 |
| D30 · D · retomada M30 | 5 | 14,03 | 0,71 | 52,04 | 83,88 | 0,83 | 2/4 | -96,49 |
| DV · D · volatilidade 0,65–1,35 | 7 | 25,70 | 0,71 | 90,17 | 75,20 | 0,74 | 2/3 | -124,92 |
| BN · B · XGBoost líquido | 17 | 45,24 | 2,46 | -103,77 | 279,47 | 2,78 | 2/3 | -262,60 |
| B75 · B · breakeven 0,75R | 8 | 25,79 | 1,31 | -123,82 | 247,09 | 2,44 | 1/4 | -202,66 |

## Custos altos · 2023

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 51 | 266,14 | 13,27 | 329,50 | 316,48 | 3,07 | 3/4 | 82,63 |
| B · ADX + XGBoost | 13 | 68,36 | 3,21 | 19,25 | 202,02 | 1,99 | 2/4 | -199,11 |
| D · M15 + volatilidade | 7 | 26,68 | 1,39 | 161,08 | 171,22 | 1,69 | 2/4 | -79,70 |
| BD · B ou D, uma posição | 17 | 82,34 | 3,84 | 114,56 | 249,90 | 2,46 | 3/4 | -125,69 |
| D5 · D · retomada M5 | 8 | 41,49 | 1,39 | 80,77 | 166,10 | 1,64 | 2/3 | -116,21 |
| D30 · D · retomada M30 | 6 | 25,00 | 3,64 | 127,58 | 100,69 | 1,00 | 2/3 | -79,22 |
| DV · D · volatilidade 0,65–1,35 | 7 | 26,68 | 1,39 | 161,08 | 171,22 | 1,69 | 2/4 | -79,70 |
| BN · B · XGBoost líquido | 17 | 85,21 | 4,55 | -76,06 | 249,31 | 2,46 | 2/4 | -251,09 |
| B75 · B · breakeven 0,75R | 13 | 68,36 | 3,21 | 19,25 | 202,02 | 1,99 | 2/4 | -199,11 |

## Custos altos · 2024

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 63 | 320,82 | 20,71 | -154,42 | 387,11 | 3,82 | 2/4 | -398,01 |
| B · ADX + XGBoost | 27 | 149,02 | 4,00 | 190,42 | 206,82 | 2,01 | 4/4 | -57,23 |
| D · M15 + volatilidade | 4 | 21,37 | 1,03 | -51,88 | 103,97 | 1,04 | 1/3 | -96,61 |
| BD · B ou D, uma posição | 31 | 169,94 | 5,03 | 130,90 | 260,75 | 2,57 | 4/4 | -112,69 |
| D5 · D · retomada M5 | 11 | 58,64 | 4,79 | 12,27 | 195,40 | 1,94 | 1/3 | -179,04 |
| D30 · D · retomada M30 | 4 | 19,61 | 1,07 | -51,67 | 124,04 | 1,23 | 1/3 | -98,12 |
| DV · D · volatilidade 0,65–1,35 | 6 | 31,27 | 1,03 | -101,86 | 155,97 | 1,56 | 1/4 | -146,59 |
| BN · B · XGBoost líquido | 30 | 151,41 | 9,15 | 287,86 | 207,19 | 1,99 | 3/4 | 38,93 |
| B75 · B · breakeven 0,75R | 27 | 149,02 | 4,00 | 206,02 | 206,82 | 2,00 | 4/4 | -41,63 |

## Custos altos · 2025

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 33 | 126,05 | 8,63 | 52,50 | 186,37 | 1,82 | 1/4 | -187,22 |
| B · ADX + XGBoost | 11 | 45,02 | 1,43 | 81,88 | 122,80 | 1,23 | 1/4 | -148,23 |
| D · M15 + volatilidade | 7 | 26,61 | 1,47 | 144,34 | 96,85 | 0,96 | 2/3 | -93,72 |
| BD · B ou D, uma posição | 14 | 56,87 | 2,18 | 117,63 | 113,34 | 1,13 | 2/4 | -117,71 |
| D5 · D · retomada M5 | 5 | 17,18 | 0,71 | 30,07 | 84,61 | 0,84 | 1/3 | -50,03 |
| D30 · D · retomada M30 | 4 | 13,58 | 1,43 | 73,60 | 52,72 | 0,52 | 2/3 | -12,74 |
| DV · D · volatilidade 0,65–1,35 | 8 | 30,93 | 1,47 | 124,90 | 96,85 | 0,96 | 2/4 | -113,16 |
| BN · B · XGBoost líquido | 15 | 60,99 | 3,72 | 34,02 | 122,10 | 1,22 | 2/4 | -143,86 |
| B75 · B · breakeven 0,75R | 10 | 43,04 | 1,47 | 107,82 | 113,34 | 1,13 | 1/4 | -122,29 |

## Custos altos · 2026

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C50 · Referência SELL | 84 | 392,77 | 16,39 | 288,08 | 291,70 | 2,86 | 3/4 | 38,97 |
| B · ADX + XGBoost | 22 | 114,70 | 4,12 | 465,83 | 204,26 | 2,00 | 3/4 | 218,30 |
| D · M15 + volatilidade | 4 | 18,67 | 1,03 | 164,57 | 62,96 | 0,62 | 2/3 | -45,44 |
| BD · B ou D, uma posição | 24 | 122,60 | 4,16 | 631,69 | 143,13 | 1,40 | 4/4 | 381,15 |
| D5 · D · retomada M5 | 6 | 28,26 | 0,00 | -83,12 | 107,22 | 1,07 | 1/4 | -150,62 |
| D30 · D · retomada M30 | 7 | 34,92 | 0,00 | 11,12 | 196,03 | 1,95 | 1/3 | -147,98 |
| DV · D · volatilidade 0,65–1,35 | 4 | 18,67 | 1,03 | 164,57 | 62,96 | 0,62 | 2/3 | -45,44 |
| BN · B · XGBoost líquido | 35 | 204,93 | 8,91 | 190,45 | 232,83 | 2,33 | 2/4 | -54,31 |
| B75 · B · breakeven 0,75R | 21 | 111,55 | 6,49 | 443,13 | 221,11 | 2,17 | 3/4 | 195,60 |

## Custos altos · Monte Carlo · cinco anos em sequência

| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B | 81 | 9,56 | -161,74 | 629,73 | 1.554,78 | 6,05 | 7,76 | 6 |
| B75 | 79 | 8,41 | -111,99 | 650,00 | 1.543,71 | 5,81 | 7,45 | 6 |
| BD | 98 | 3,48 | 81,99 | 991,15 | 2.074,34 | 5,74 | 7,27 | 7 |
| BN | 114 | 26,79 | -493,72 | 324,52 | 1.236,81 | 8,37 | 10,33 | 5 |
| C50 | 280 | 39,44 | -894,18 | 186,91 | 1.406,95 | 13,02 | 15,99 | 8 |
| D | 26 | 0,00 | 305,34 | 536,55 | 768,29 | 2,14 | 2,47 | 4 |
| D30 | 26 | 17,07 | -158,84 | 219,13 | 588,36 | 3,62 | 4,56 | 5 |
| D5 | 34 | 29,57 | -259,38 | 136,79 | 576,68 | 4,24 | 5,23 | 6 |
| DV | 32 | 1,08 | 124,76 | 445,10 | 783,10 | 2,56 | 3,00 | 5 |

## Referência e período

A C50 SELL vende EURUSD em H1 com confirmação H4, limite de oito horas e breakeven acionado quando o lucro de liquidação no fechamento de uma M1 alcança 0,50R. O stop só muda no minuto seguinte, com distância mínima de 22 pontos e provisão de deslizamento e swap já pago. Saltos e swap posterior ainda podem gerar perdas. R inclui risco até o stop inicial, deslizamento projetado de saída e eventual reserva de swap.

Os testes usam 403 candidatos técnicos de 01/01/2022 até 18/12/2026 às 17h UTC. Dados M1 da Deriv Demo a partir de maio de 2021 servem para aquecimento e treino inicial. Os 20 trimestres avançam em ordem e o último é parcial. Compras e outros ativos ficaram de fora. Mantivemos os preços e o dimensionamento da Gen 1.7. Há uma posição por vez, com entradas das 02h às 19h UTC. Desde a entrada aguardamos no mínimo 15 minutos, 30 após perda e 60 após a terceira perda seguida. Pausa diária ao perder 3% no saldo.

## Controles e seis ajustes isolados

B exige ADX14 H1 acima do valor de três horas atrás e probabilidade XGBoost de pelo menos 50% de atingir 0,50R líquido até a saída. D exige ATR14 H1 entre 75% e 125% da mediana das 480 leituras anteriores e uma retomada M15. A retomada exige pelo menos uma vela de alta nas duas velas anteriores, seguida de uma vela de baixa com fechamento abaixo da mínima anterior. Os filtros só consultam velas encerradas. Reproduzimos as operações individuais de B, D e C50 da Gen 1.7 em ambos os cenários de custo.

1. BD aceita B ou D. Unimos os horários antes de aplicar risco, ocupação e pausas. Três sinais coincidentes entraram uma vez na fila. O resultado não é a soma das carteiras.
2. D5 troca M15 por M5 na retomada, avaliada nos mesmos horários H1.
3. D30 troca M15 por M30, mantendo os horários H1.
4. DV mantém a retomada M15 e amplia a faixa do ATR relativo para 65% a 135%.
5. BN mantém o ADX de B e substitui o classificador pelo XGBoost de regressão. Aceita previsão estritamente positiva de resultado líquido final em R, com custos base.
6. B75 preserva os sinais de B e adia o gatilho do breakeven de 0,50R para 0,75R. O risco permanece em 0,50% do saldo.

## Validação do XGBoost

Usamos as probabilidades trimestrais congeladas da Gen 1.7 para B, B75 e BD. O classificador estima a chance de tocar o nível de proteção. Uma operação pode alcançá-lo e terminar em perda. Para BN, recalculamos os alvos pelo resultado líquido dividido pelo risco inicial de cada oportunidade isolada na C50. A carteira só permite uma posição por vez. No treino, os intervalos dos rótulos podem se sobrepor.

Para cada trimestre, usamos janela expansiva, excluindo entradas das oito horas anteriores ao início e operações ainda sem desfecho conhecido. Cada modelo tem 48 árvores de profundidade até dois, parâmetros fixos e semente 1601. Os atributos incluem indicadores H1/H4, custo/ATR, horário, ADX, inclinação das médias, distância da mínima, retomada M15 e volatilidade. Mantivemos as previsões no cenário de estresse. O arquivo avaliacao_ia.csv compara a raiz do erro quadrático médio de BN com a previsão constante da média do treino, antes do filtro ADX.

## Comparabilidade

Cada carteira anual começa com US$ 10.000. O saldo passa entre trimestres. A comparação principal soma os resultados anuais sem capitalização e mostra o pior DD anual. O consolidado também encadeia os retornos percentuais sem redimensionar operações, como aproximação de uma carteira contínua. O histórico já foi examinado em estudos anteriores. Os resultados são retrospectivos e a escolha entre filtros está sujeita a viés de seleção.

Em vetos.csv, perdas evitadas e ganhos descartados correspondem às entradas efetivas da C50 rejeitadas pelo filtro. A diferença é o efeito direto mantendo os lotes originais. Ao repetir a execução, também podem surgir novas entradas, deslocamento de posições e mudanças no lote e, na B75, saídas diferentes. Por isso o efeito direto pode divergir da variação final. As métricas sem as melhores operações apenas retiram seus resultados e mantêm os lotes seguintes.

## Custos, execução e risco

O lote é arredondado para baixo em passos de 0,01. O risco planejado até o stop é no máximo 0,50% do saldo. Reserva para o swap quando o prazo pode chegar à virada, com cobrança apenas se mantida a posição. Spread do M1 anterior com piso de 0,8 pip, deslizamento a mercado de 0,1 pip por execução, sem comissão separada. Custos altos usam 1,5 vez o spread e o swap, e 0,3 pip por execução a mercado. Alvo executado no preço contratado. Custos descontados uma vez. Cada cenário simula novamente preços de entrada, lotes e saídas. Isso pode produzir lucro maior no cenário caro se algumas trajetórias mudarem. Não há bid/ask tick a tick.

Usamos o snapshot do MT5 da Deriv Demo com swap SELL estimado de US$ 2,64 por lote por virada, triplo às quartas, e virada às 17h de Nova York. A taxa histórica exata pode variar. Fechamento preventivo às sextas-feiras, 24/12 e 31/12 dez minutos antes da virada e liquidação nos cortes trimestrais. Se faltar a cotação de vencimento, usamos a próxima abertura. Em empate após a abertura, o stop tem prioridade. O DD considera o preço de liquidação no fechamento de cada M1 e a saída final. Extremos intraminuto podem ser maiores.

O arquivo sensibilidade.csv também isola o impacto contábil dos custos. Mantém lucro bruto, negócios e lotes da base, encarece spread e swap em 50% e triplica o deslizamento, sem arredondar cada spread para cima em pontos. A decomposição do cenário completo compara entradas iguais pelas datas, horários e motivos de saída, e separa as entradas exclusivas.

## Dependência dos ganhos

Retiramos os maiores ganhos líquidos positivos, em ordem decrescente, mantendo os lotes e as demais operações. O corte proporcional usa 5% do total de negócios, arredondado para cima e limitado às vitórias. A concentração mede o peso dos dez maiores ganhos sobre a soma dos resultados positivos. O campo apaga indica quantas vitórias bastam para zerar ou inverter o lucro. Zero indica saldo já não positivo. A exclusão do melhor ano é outra simulação independente. Esses testes medem concentração e não simulam um filtro capaz de antecipar os resultados.

## Monte Carlo

Para cada regra, cenário e ano, reamostramos blocos circulares de cinco negócios consecutivos com reposição, mantendo o tamanho da amostra. Para os cinco anos em conjunto, também avaliamos blocos de um e dez. Cada simulação começa com US$ 10.000. No horizonte combinado, os retornos percentuais são compostos em sequência, sem reinício anual. São 10 mil trajetórias por combinação, com sementes fixas. O resultado de cada negócio já inclui os custos simulados. O DD aproveita o mínimo, o máximo e o DD interno do negócio na ordem dos blocos.

A frequência negativa mede quantas trajetórias terminam abaixo do capital inicial. O DD P95 é o nível de queda máxima que 95% das trajetórias não excederam. A simulação condiciona os resultados às operações já observadas. Não recria sinais, liquidez, lotes mínimos, pausas, crises inéditas ou a incerteza de selecionar a melhor regra. Intervalos com poucos negócios tornam os percentis instáveis.

## Reprodução

No repositório local, execute eur18.py, eur18_mc.py e eur18_report.py na ordem, com a raiz, docs/backtests e deployed/pilot/engine no PYTHONPATH. Os scripts requerem os históricos locais, o cache data.pkl da Gen 1.4 e os CSV de controle anteriores, o snapshot de especificações, os módulos e as dependências do projeto. Os arquivos de fontes contêm os hashes do histórico. O pacote inclui código e resultados derivados, sem credenciais.
