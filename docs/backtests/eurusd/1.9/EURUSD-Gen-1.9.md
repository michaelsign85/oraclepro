# EURUSD · Gen 1.9 · BD SELL

A variante E foi a única positiva em todos os anos, com US$ 1.184,24 líquidos e 3,08% de drawdown anual máximo. Ela aumentou o risco em 20 das 97 operações. A BD original produziu US$ 967,77 e 2,59%. Sem o melhor ano, E ainda somou US$ 416,11.
A variante A liderou entre os testes com risco máximo de 0,50%. Adiar o breakeven só nos sinais de B acrescentou US$ 119,73 na base e US$ 21,34 sob estresse. Duas entradas explicaram US$ 158,76 de vantagem na base. Sem essas diferenças, o restante da vantagem seria negativo.
O trailing após 1R reduziu o lucro em US$ 235,70 na base. A variante F aumentou o risco em apenas três coincidências. Duas acabaram no breakeven e uma produziu todo o ganho adicional. As seis variantes foram simuladas separadamente no mesmo histórico já estudado.

## Total · Base

| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 97 | 266,47 | 128,16 | 839,60 | 967,77 | 2,59% | 4/5 | 13/20 |
| A · BE 0,75R em B | 96 | 265,65 | 128,16 | 959,34 | 1.087,50 | 2,87% | 4/5 | 14/20 |
| B · BE 0,75R em todas | 96 | 265,42 | 128,16 | 911,37 | 1.039,54 | 2,87% | 4/5 | 13/20 |
| C · BE 1R em B | 95 | 262,22 | 108,20 | 885,84 | 994,04 | 3,06% | 4/5 | 14/20 |
| D · Trailing após 1R | 98 | 272,50 | 142,82 | 589,25 | 732,07 | 2,74% | 4/5 | 11/20 |
| E · Risco 0,75% em D | 97 | 291,05 | 232,66 | 951,58 | 1.184,24 | 3,08% | 5/5 | 13/20 |
| F · Risco 0,75% no acordo | 97 | 270,64 | 128,16 | 867,79 | 995,96 | 2,65% | 4/5 | 13/20 |

### Variação frente ao controle · diferenças de percentuais em pontos percentuais

| Regra | Controle | Δ N | Δ custos | Δ líquido | Δ DD anual | Δ frequência negativa | Δ DD P95 |
|---|---|---:|---:|---:|---:|---:|---:|
| A | BD | -1 | -0,82 | 119,73 | 0,28 | -1,88 | -0,33 |
| B | BD | -1 | -1,05 | 71,77 | 0,28 | -1,50 | -0,27 |
| C | BD | -2 | -4,25 | 26,27 | 0,47 | -0,39 | 0,39 |
| D | BD | 1 | 6,03 | -235,70 | 0,15 | 2,52 | 0,19 |
| E | BD | 0 | 24,58 | 216,47 | 0,49 | -1,01 | 0,58 |
| F | BD | 0 | 4,17 | 28,19 | 0,06 | -0,11 | 0,05 |

### Comparação pareada com BD · 10 mil reamostragens de 124 sinais

| Variante | Vezes acima de BD | Δ US$ P5 | Δ mediano | Δ US$ P95 |
|---|---:|---:|---:|---:|
| A | 83,00% | -75,19 | 114,20 | 342,68 |
| B | 69,64% | -137,57 | 66,84 | 305,47 |
| C | 54,31% | -268,54 | 21,66 | 340,95 |
| D | 7,98% | -520,96 | -232,09 | 38,93 |
| E | 94,37% | -7,75 | 212,64 | 453,16 |
| F | 64,75% | 0,00 | 28,19 | 84,57 |

### Eficiência do risco · comparação de totais

| Ajuste | Soma de riscos US$ | Líquido por US$ 100 arriscados | Pior resultado US$ | Stops móveis executados |
|---|---:|---:|---:|---:|
| A | 4.730,03 | 22,99 | -50,74 | 0 |
| B | 4.727,06 | 21,99 | -50,40 | 0 |
| BD | 4.773,90 | 20,27 | -50,74 | 0 |
| C | 4.685,82 | 21,21 | -50,80 | 0 |
| D | 4.819,85 | 15,19 | -50,74 | 27 |
| E | 5.282,44 | 22,42 | -75,67 | 0 |
| F | 4.850,72 | 20,53 | -50,74 | 0 |

### Dependência dos melhores resultados

| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 1.001,50 | 834,00 | 667,74 | 255,97 | 667,74 | 30,45% | 14 | 2026 | 404,87 |
| B | 953,54 | 786,04 | 619,78 | 208,01 | 619,78 | 30,46% | 13 | 2026 | 356,90 |
| BD | 881,77 | 714,27 | 548,01 | 136,26 | 548,01 | 32,62% | 12 | 2026 | 315,66 |
| C | 908,04 | 740,54 | 574,28 | 161,63 | 574,28 | 29,29% | 12 | 2026 | 349,25 |
| D | 648,77 | 483,71 | 321,06 | -77,59 | 321,06 | 34,98% | 9 | 2026 | 280,39 |
| E | 1.056,96 | 811,15 | 569,54 | 106,86 | 569,54 | 37,14% | 12 | 2026 | 416,11 |
| F | 909,96 | 742,46 | 576,20 | 163,49 | 576,20 | 32,30% | 13 | 2026 | 315,66 |

## Base · 2022

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 12 | 22,66 | 1,43 | -19,25 | 218,31 | 2,15 | 1/4 | -235,05 |
| A · BE 0,75R em B | 12 | 22,66 | 1,43 | -19,25 | 218,31 | 2,15 | 1/4 | -235,05 |
| B · BE 0,75R em todas | 12 | 22,66 | 1,43 | -19,25 | 218,31 | 2,15 | 1/4 | -235,05 |
| C · BE 1R em B | 12 | 22,66 | 1,43 | -117,67 | 311,36 | 3,06 | 1/4 | -333,47 |
| D · Trailing após 1R | 12 | 22,18 | 0,95 | -36,23 | 218,31 | 2,15 | 1/4 | -235,05 |
| E · Risco 0,75% em D | 12 | 26,82 | 1,69 | 37,07 | 236,23 | 2,31 | 1/4 | -252,47 |
| F · Risco 0,75% no acordo | 12 | 22,66 | 1,43 | -19,25 | 218,31 | 2,15 | 1/4 | -235,05 |

## Base · 2023

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 17 | 43,02 | 2,56 | 147,41 | 241,91 | 2,38 | 3/4 | -96,85 |
| A · BE 0,75R em B | 17 | 43,02 | 2,56 | 147,41 | 241,91 | 2,38 | 3/4 | -96,85 |
| B · BE 0,75R em todas | 17 | 43,02 | 2,56 | 147,41 | 241,91 | 2,38 | 3/4 | -96,85 |
| C · BE 1R em B | 17 | 42,89 | 2,56 | 225,87 | 245,95 | 2,40 | 3/4 | -19,93 |
| D · Trailing após 1R | 18 | 45,65 | 2,03 | 179,05 | 204,60 | 2,02 | 3/4 | -38,45 |
| E · Risco 0,75% em D | 17 | 48,59 | 2,77 | 195,59 | 294,46 | 2,89 | 3/4 | -130,32 |
| F · Risco 0,75% no acordo | 17 | 44,32 | 2,56 | 147,41 | 269,60 | 2,65 | 3/4 | -96,85 |

## Base · 2024

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 30 | 94,05 | 2,06 | 121,55 | 262,15 | 2,59 | 3/4 | -127,30 |
| A · BE 0,75R em B | 30 | 94,48 | 2,69 | 112,21 | 290,92 | 2,87 | 3/4 | -136,64 |
| B · BE 0,75R em todas | 30 | 94,26 | 2,67 | 64,24 | 290,92 | 2,87 | 2/4 | -184,61 |
| C · BE 1R em B | 30 | 94,58 | 2,69 | 63,41 | 290,13 | 2,87 | 3/4 | -185,44 |
| D · Trailing após 1R | 30 | 95,85 | 2,06 | 55,76 | 277,11 | 2,74 | 2/4 | -189,57 |
| E · Risco 0,75% em D | 30 | 100,09 | 2,40 | 97,39 | 311,32 | 3,08 | 3/4 | -151,46 |
| F · Risco 0,75% no acordo | 30 | 94,05 | 2,06 | 121,55 | 262,15 | 2,59 | 3/4 | -127,30 |

## Base · 2025

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 14 | 32,66 | 1,45 | 65,95 | 166,73 | 1,67 | 2/4 | -169,39 |
| A · BE 0,75R em B | 13 | 31,79 | 1,50 | 164,50 | 113,58 | 1,13 | 3/4 | -76,28 |
| B · BE 0,75R em todas | 13 | 31,79 | 1,50 | 164,50 | 113,58 | 1,13 | 3/4 | -76,28 |
| C · BE 1R em B | 13 | 31,79 | 1,50 | 177,64 | 113,58 | 1,13 | 3/4 | -63,14 |
| D · Trailing após 1R | 14 | 32,87 | 1,45 | 81,81 | 166,73 | 1,67 | 2/4 | -132,20 |
| E · Risco 0,75% em D | 14 | 37,23 | 1,69 | 86,06 | 172,05 | 1,72 | 2/4 | -190,30 |
| F · Risco 0,75% no acordo | 14 | 33,76 | 1,45 | 65,95 | 166,73 | 1,67 | 2/4 | -169,39 |

## Base · 2026

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 24 | 74,09 | 4,44 | 652,10 | 105,99 | 1,05 | 4/4 | 398,66 |
| A · BE 0,75R em B | 24 | 73,70 | 4,44 | 682,63 | 123,39 | 1,20 | 4/4 | 429,19 |
| B · BE 0,75R em todas | 24 | 73,70 | 4,44 | 682,63 | 123,39 | 1,20 | 4/4 | 429,19 |
| C · BE 1R em B | 23 | 70,30 | 4,44 | 644,79 | 139,01 | 1,36 | 4/4 | 391,35 |
| D · Trailing após 1R | 24 | 75,95 | 4,36 | 451,68 | 121,06 | 1,21 | 3/4 | 230,78 |
| E · Risco 0,75% em D | 24 | 78,32 | 4,83 | 768,13 | 105,99 | 1,05 | 4/4 | 434,05 |
| F · Risco 0,75% no acordo | 24 | 75,85 | 4,80 | 680,30 | 105,99 | 1,05 | 4/4 | 426,86 |

## Base · Monte Carlo · cinco anos em sequência

| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 96 | 2,15 | 195,02 | 1.121,63 | 2.202,79 | 5,50 | 7,02 | 7 |
| B | 96 | 2,53 | 152,53 | 1.066,08 | 2.136,44 | 5,56 | 7,15 | 7 |
| BD | 97 | 4,03 | 56,44 | 983,38 | 2.063,74 | 5,83 | 7,42 | 6 |
| C | 95 | 3,64 | 74,47 | 1.012,66 | 2.123,55 | 6,21 | 7,90 | 8 |
| D | 98 | 6,55 | -66,05 | 750,52 | 1.638,28 | 6,01 | 7,65 | 6 |
| E | 97 | 3,02 | 123,32 | 1.213,60 | 2.527,61 | 6,41 | 8,04 | 6 |
| F | 97 | 3,92 | 67,06 | 1.010,67 | 2.133,68 | 5,87 | 7,44 | 6 |

## Total · Custos altos

| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 98 | 471,00 | 92,45 | 880,22 | 972,67 | 2,57% | 4/5 | 14/20 |
| A · BE 0,75R em B | 96 | 466,02 | 92,45 | 901,57 | 994,02 | 2,57% | 4/5 | 15/20 |
| B · BE 0,75R em todas | 96 | 465,54 | 92,45 | 849,46 | 941,91 | 2,57% | 4/5 | 14/20 |
| C · BE 1R em B | 95 | 456,79 | 72,90 | 821,78 | 894,68 | 2,99% | 4/5 | 14/20 |
| D · Trailing após 1R | 99 | 492,37 | 115,01 | 553,85 | 668,87 | 2,76% | 4/5 | 12/20 |
| E · Risco 0,75% em D | 98 | 514,04 | 188,63 | 987,99 | 1.176,62 | 3,08% | 5/5 | 13/20 |
| F · Risco 0,75% no acordo | 98 | 478,39 | 92,45 | 907,11 | 999,56 | 2,64% | 4/5 | 14/20 |

### Variação frente ao controle · diferenças de percentuais em pontos percentuais

| Regra | Controle | Δ N | Δ custos | Δ líquido | Δ DD anual | Δ frequência negativa | Δ DD P95 |
|---|---|---:|---:|---:|---:|---:|---:|
| A | BD | -2 | -4,97 | 21,34 | 0,00 | -0,34 | -0,11 |
| B | BD | -2 | -5,45 | -30,77 | 0,00 | 0,17 | -0,03 |
| C | BD | -3 | -14,20 | -78,00 | 0,42 | 1,70 | 0,61 |
| D | BD | 1 | 21,38 | -303,81 | 0,19 | 4,95 | 0,36 |
| E | BD | 0 | 43,05 | 203,94 | 0,51 | -0,47 | 0,58 |
| F | BD | 0 | 7,39 | 26,89 | 0,07 | -0,07 | 0,03 |

### Comparação pareada com BD · 10 mil reamostragens de 124 sinais

| Variante | Vezes acima de BD | Δ US$ P5 | Δ mediano | Δ US$ P95 |
|---|---:|---:|---:|---:|
| A | 66,84% | -76,98 | 25,24 | 112,11 |
| B | 35,07% | -154,73 | -25,85 | 78,83 |
| C | 31,26% | -333,53 | -77,96 | 178,93 |
| D | 2,03% | -558,67 | -300,93 | -58,68 |
| E | 93,41% | -16,68 | 200,53 | 438,01 |
| F | 64,75% | 0,00 | 26,89 | 80,66 |

### Eficiência do risco · comparação de totais

| Ajuste | Soma de riscos US$ | Líquido por US$ 100 arriscados | Pior resultado US$ | Stops móveis executados |
|---|---:|---:|---:|---:|
| A | 4.732,34 | 21,00 | -51,12 | 0 |
| B | 4.728,35 | 19,92 | -50,66 | 0 |
| BD | 4.831,06 | 20,13 | -51,12 | 0 |
| C | 4.678,87 | 19,12 | -50,66 | 0 |
| D | 4.869,48 | 13,74 | -50,66 | 24 |
| E | 5.346,32 | 22,01 | -75,25 | 0 |
| F | 4.908,41 | 20,36 | -51,12 | 0 |

### Dependência dos melhores resultados

| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 909,74 | 743,48 | 578,09 | 171,35 | 578,09 | 30,39% | 13 | 2026 | 385,03 |
| B | 857,63 | 691,37 | 526,91 | 122,47 | 526,91 | 30,32% | 12 | 2026 | 332,92 |
| BD | 888,39 | 722,13 | 557,67 | 152,19 | 557,67 | 30,95% | 12 | 2026 | 340,98 |
| C | 810,40 | 644,14 | 479,68 | 75,24 | 479,68 | 29,58% | 11 | 2026 | 276,33 |
| D | 585,71 | 423,25 | 264,15 | -128,18 | 264,15 | 34,01% | 9 | 2026 | 212,82 |
| E | 1.049,34 | 803,53 | 565,62 | 115,26 | 565,62 | 35,47% | 12 | 2026 | 428,27 |
| F | 915,28 | 749,02 | 584,56 | 179,08 | 584,56 | 30,64% | 13 | 2026 | 340,98 |

## Custos altos · 2022

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 12 | 39,25 | 2,02 | -22,11 | 216,54 | 2,13 | 1/4 | -236,24 |
| A · BE 0,75R em B | 12 | 39,25 | 2,02 | -22,11 | 216,54 | 2,13 | 1/4 | -236,24 |
| B · BE 0,75R em todas | 12 | 39,25 | 2,02 | -22,11 | 216,54 | 2,13 | 1/4 | -236,24 |
| C · BE 1R em B | 12 | 39,07 | 2,02 | -117,08 | 303,99 | 2,99 | 1/4 | -331,21 |
| D · Trailing após 1R | 12 | 38,36 | 1,31 | -36,54 | 214,04 | 2,11 | 1/4 | -233,74 |
| E · Risco 0,75% em D | 12 | 46,80 | 2,49 | 29,86 | 236,08 | 2,31 | 1/4 | -254,04 |
| F · Risco 0,75% no acordo | 12 | 39,25 | 2,02 | -22,11 | 216,54 | 2,13 | 1/4 | -236,24 |

## Custos altos · 2023

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 17 | 82,34 | 3,84 | 114,56 | 249,90 | 2,46 | 3/4 | -125,69 |
| A · BE 0,75R em B | 17 | 82,34 | 3,84 | 114,56 | 249,90 | 2,46 | 3/4 | -125,69 |
| B · BE 0,75R em todas | 17 | 82,34 | 3,84 | 114,56 | 249,90 | 2,46 | 3/4 | -125,69 |
| C · BE 1R em B | 17 | 82,10 | 3,84 | 189,98 | 244,35 | 2,39 | 3/4 | -51,84 |
| D · Trailing após 1R | 18 | 88,06 | 3,05 | 151,55 | 206,42 | 2,03 | 3/4 | -60,65 |
| E · Risco 0,75% em D | 17 | 91,98 | 4,12 | 158,77 | 302,38 | 2,98 | 3/4 | -162,40 |
| F · Risco 0,75% no acordo | 17 | 84,86 | 3,84 | 114,56 | 268,72 | 2,64 | 3/4 | -125,69 |

## Custos altos · 2024

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 31 | 169,94 | 5,03 | 130,90 | 260,75 | 2,57 | 4/4 | -112,69 |
| A · BE 0,75R em B | 31 | 170,09 | 5,03 | 149,01 | 260,75 | 2,57 | 4/4 | -96,45 |
| B · BE 0,75R em todas | 31 | 169,61 | 5,03 | 96,90 | 260,75 | 2,57 | 3/4 | -145,41 |
| C · BE 1R em B | 30 | 161,28 | 3,84 | 47,44 | 295,60 | 2,92 | 3/4 | -194,87 |
| D · Trailing após 1R | 31 | 180,68 | 5,03 | 11,56 | 279,62 | 2,76 | 2/4 | -224,94 |
| E · Risco 0,75% em D | 31 | 180,96 | 5,58 | 102,20 | 312,56 | 3,08 | 3/4 | -140,11 |
| F · Risco 0,75% no acordo | 31 | 169,94 | 5,03 | 130,90 | 260,75 | 2,57 | 4/4 | -112,69 |

## Custos altos · 2025

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 14 | 56,87 | 2,18 | 117,63 | 113,34 | 1,13 | 2/4 | -117,71 |
| A · BE 0,75R em B | 13 | 54,89 | 2,22 | 143,57 | 113,34 | 1,13 | 3/4 | -91,77 |
| B · BE 0,75R em todas | 13 | 54,89 | 2,22 | 143,57 | 113,34 | 1,13 | 3/4 | -91,77 |
| C · BE 1R em B | 13 | 54,89 | 2,22 | 155,99 | 113,34 | 1,13 | 3/4 | -79,35 |
| D · Trailing após 1R | 14 | 57,35 | 2,18 | 86,24 | 113,34 | 1,13 | 2/4 | -142,14 |
| E · Risco 0,75% em D | 14 | 64,57 | 2,53 | 137,45 | 113,34 | 1,13 | 2/4 | -138,91 |
| F · Risco 0,75% no acordo | 14 | 58,67 | 2,18 | 117,63 | 113,34 | 1,13 | 2/4 | -117,71 |

## Custos altos · 2026

| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BD · Gen 1.8 · BD | 24 | 122,60 | 4,16 | 631,69 | 143,13 | 1,40 | 4/4 | 381,15 |
| A · BE 0,75R em B | 23 | 119,45 | 6,53 | 608,99 | 145,53 | 1,43 | 4/4 | 358,45 |
| B · BE 0,75R em todas | 23 | 119,45 | 6,53 | 608,99 | 145,53 | 1,43 | 4/4 | 358,45 |
| C · BE 1R em B | 23 | 119,45 | 6,53 | 618,35 | 138,18 | 1,35 | 4/4 | 367,81 |
| D · Trailing após 1R | 24 | 127,93 | 4,12 | 456,05 | 155,06 | 1,52 | 4/4 | 214,80 |
| E · Risco 0,75% em D | 24 | 129,72 | 4,71 | 748,35 | 143,13 | 1,40 | 4/4 | 417,28 |
| F · Risco 0,75% no acordo | 24 | 125,67 | 4,71 | 658,58 | 143,13 | 1,40 | 4/4 | 408,04 |

## Custos altos · Monte Carlo · cinco anos em sequência

| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 96 | 3,14 | 118,83 | 1.021,95 | 2.102,54 | 5,63 | 6,91 | 7 |
| B | 96 | 3,65 | 76,41 | 969,85 | 2.040,11 | 5,71 | 7,08 | 7 |
| BD | 98 | 3,48 | 81,99 | 991,15 | 2.074,34 | 5,74 | 7,27 | 7 |
| C | 95 | 5,18 | -8,14 | 906,44 | 1.979,33 | 6,35 | 8,08 | 8 |
| D | 99 | 8,43 | -108,79 | 675,26 | 1.573,71 | 6,10 | 7,77 | 7 |
| E | 98 | 3,01 | 143,81 | 1.210,97 | 2.514,49 | 6,32 | 8,02 | 7 |
| F | 98 | 3,41 | 89,24 | 1.016,55 | 2.135,68 | 5,77 | 7,31 | 7 |

## Referência e período

A referência BD da Gen 1.8 vende EURUSD em H1 com confirmação H4, limite de oito horas e breakeven acionado quando o lucro de liquidação no fechamento de uma M1 alcança 0,50R. O stop só muda no minuto seguinte, com distância mínima de 22 pontos e provisão de deslizamento e swap já pago. Saltos e swap posterior ainda podem gerar perdas. R inclui risco até o stop inicial, deslizamento projetado de saída e eventual reserva de swap.

Os testes usam 403 candidatos técnicos de 01/01/2022 até 18/12/2026 às 17h UTC. Dados M1 da Deriv Demo a partir de maio de 2021 servem para aquecimento e treino inicial. Os 20 trimestres avançam em ordem e o último é parcial. Compras e outros ativos ficaram de fora. Mantivemos os dados de preço e o método de dimensionamento da Gen 1.8. Há uma posição por vez, com entradas das 02h às 19h UTC. Desde a entrada aguardamos no mínimo 15 minutos, 30 após perda e 60 após a terceira perda seguida. Pausa diária ao perder 3% no saldo.

## BD e os seis ajustes independentes

Dos 403 sinais técnicos, BD aceita 124. A origem B exige ADX14 H1 em alta frente a três horas antes e XGBoost com probabilidade mínima de 50% de atingir 0,50R líquido. D exige uma retomada de baixa M15 com ATR14 H1 entre 75% e 125% da mediana das 480 leituras anteriores. Usamos os mesmos sinais e previsões walk-forward trimestrais da Gen 1.8 para isolar o efeito das saídas e dos lotes. O alvo de treino continua sendo alcançar 0,50R mesmo nas saídas tardias. Nenhum modelo foi retreinado.

Há 95 sinais exclusivos de B, 26 de D e 3 coincidências. A origem BD no arquivo de operações indica a coincidência, com apenas uma posição e sem soma de risco. Uma regra aplicada a B inclui as coincidências. O mesmo vale para D. Cada teste parte da referência, sem acumular os demais ajustes. As letras A a F identificam experimentos da Gen 1.9, e não as origens dos sinais.

A. Adiar o breakeven para 0,75R nos sinais de B, mantendo 0,50R nas entradas exclusivas de D.
B. Adiar para 0,75R nas duas origens.
C. Adiar para 1R nos sinais de B, mantendo 0,50R nas entradas exclusivas de D.
D. Preservar o breakeven em 0,50R e adicionar trailing adaptativo a partir do primeiro fechamento M1 com lucro de pelo menos 1R. Como a distância ficou em aberto, usamos três ATR14 de Wilder do M1, limitados entre 0,25R e 0,75R, abaixo do maior lucro líquido de fechamento. O stop só aperta quando a distância mínima permite e vale a partir do próximo minuto.
E. Aumentar o risco para 0,75% nas entradas de D, mantendo 0,50% nas exclusivas de B.
F. Aumentar o risco para 0,75% apenas quando B e D coincidirem.

## Comparabilidade

Cada carteira anual começa com US$ 10.000. O saldo passa entre trimestres. A comparação principal soma os resultados anuais sem capitalização e mostra o pior DD anual. O consolidado também encadeia os retornos percentuais sem redimensionar operações, como aproximação de uma carteira contínua. O histórico já foi examinado em estudos anteriores. Os resultados são retrospectivos e a escolha entre filtros está sujeita a viés de seleção.

O arquivo efeitos.csv descreve as diferenças em relação à BD. Uma mudança no horário de saída pode impedir uma nova posição. O efeito sobre entradas comuns também inclui ajustes no lote por variação do saldo. O arquivo sensibilidade.csv mantém as operações, os lotes e o bruto da base e aplica custos maiores sem arredondar spreads, para separar a despesa adicional da mudança de trajetória.

## Custos, execução e risco

O lote é arredondado para baixo em passos de 0,01. O risco planejado até o stop é de até 0,50% do saldo, exceto nos casos de 0,75% indicados em E e F. Reserva para o swap quando o prazo pode chegar à virada, com cobrança apenas se mantida a posição. Spread do M1 anterior com piso de 0,8 pip, deslizamento a mercado de 0,1 pip por execução, sem comissão separada. Custos altos usam 1,5 vez o spread e o swap, e 0,3 pip por execução a mercado. Alvo executado no preço contratado. Custos descontados uma vez. Cada cenário simula novamente preços de entrada, lotes e saídas. Isso pode produzir lucro maior no cenário caro se algumas trajetórias mudarem. Não há bid/ask tick a tick.

Usamos o snapshot do MT5 da Deriv Demo com swap SELL estimado de US$ 2,64 por lote por virada, triplo às quartas, e virada às 17h de Nova York. A taxa histórica exata pode variar. Fechamento preventivo às sextas-feiras, 24/12 e 31/12 dez minutos antes da virada e liquidação nos cortes trimestrais. Se faltar a cotação de vencimento, usamos a próxima abertura. Em empate após a abertura, o stop tem prioridade. O DD considera o preço de liquidação no fechamento de cada M1 e a saída final. Extremos intraminuto podem ser maiores.

A eficiência divide o lucro líquido pela soma do risco financeiro inicial das posições executadas e multiplica por 100. Trata-se do ganho por US$ 100 de risco acumulado em operações sucessivas. O valor não representa o retorno percentual da conta. O arquivo mudancas.csv detalha entrada por entrada as diferenças da variante frente à BD.

## Dependência dos ganhos

Retiramos os maiores ganhos líquidos positivos, em ordem decrescente, mantendo os lotes e as demais operações. O corte proporcional usa 5% do total de negócios, arredondado para cima e limitado às vitórias. A concentração mede o peso dos dez maiores ganhos sobre a soma dos resultados positivos. O campo apaga indica quantas vitórias bastam para zerar ou inverter o lucro. Zero indica saldo já não positivo. A exclusão do melhor ano é outra simulação independente. Esses testes medem concentração e não simulam um filtro capaz de antecipar os resultados.

## Monte Carlo

Para cada regra, cenário e ano, reamostramos blocos circulares de cinco negócios consecutivos com reposição, mantendo o tamanho da amostra. Para os cinco anos em conjunto, também avaliamos blocos de um e dez. Cada simulação começa com US$ 10.000. No horizonte combinado, os retornos percentuais são compostos em sequência, sem reinício anual. São 10 mil trajetórias por combinação, com sementes fixas. O resultado de cada negócio já inclui os custos simulados. O DD aproveita o mínimo, o máximo e o DD interno do negócio na ordem dos blocos.

A frequência negativa mede quantas trajetórias terminam abaixo do capital inicial. O DD P95 é o nível de queda máxima que 95% das trajetórias não excederam. A simulação condiciona os resultados às operações já observadas. Não recria sinais, liquidez, lotes mínimos, pausas, crises inéditas ou a incerteza de selecionar a melhor regra. Intervalos com poucos negócios tornam os percentis instáveis.

O teste pareado usa 10 mil reamostragens circulares de blocos de cinco sinais, comuns à BD e à variante, incluindo zeros para oportunidades sem entrada. A soma das diferenças em dólares preserva os lotes originais. A fração estritamente acima de zero mede quantas vezes a variante superou BD nessas reamostragens. Esse diagnóstico difere do Monte Carlo de risco, que encadeia retornos por operação executada.

## Reprodução

No repositório local, execute eur19.py, eur19_mc.py e eur19_report.py na ordem, com a raiz, docs/backtests e deployed/pilot/engine no PYTHONPATH. Os scripts requerem os históricos locais, o cache data.pkl da Gen 1.4 e os CSV de controle anteriores, o snapshot de especificações, os módulos e as dependências do projeto. Os arquivos de fontes contêm os hashes do histórico. O pacote inclui código e resultados derivados, sem credenciais.
