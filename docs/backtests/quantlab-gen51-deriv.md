# QuantLab 5.1 — BTCUSD da Deriv, modelos por direção e saídas mais curtas

**Decisão de 2025 mantida em 2026 — CASH.** Nenhuma alternativa passou nos critérios de seleção. O estudo rodou localmente, sem ordens, chamadas a modelos externos ou modificações na conta demo. As comparações de 2026 são retrospectivas.

## O que mudou

- A calibração da Gen 5 atribuía a mesma previsão a todos os sinais. Na Gen 5.1, 13 dos 16 ajustes tiveram inclinação positiva. As exceções foram os dois modelos de venda com 4 h e o XGBoost de venda com 48 h. Alteramos também a ponderação por sobreposição dentro de cada direção. A diferença não pode ser atribuída exclusivamente à separação de BUY e SELL.
- Nas vendas por rompimento, a técnica pura com até 12 h ganhou US$ 237,77 e teve DD de US$ 218,19 em 2026. Com até 48 h ganhou US$ 4,32 e teve DD de US$ 446,91. Das 95 entradas comuns, a diferença de líquido foi +US$ 239,38, dos quais US$ 15,35 de economia de swap. Considerando todas as entradas, o ganho adicional foi US$ 233,45, dos quais US$ 14,13 de swap. A maior parte da diferença veio dos preços de saída e da trajetória das posições. A duração média estimada caiu de 14,61 h para 8,24 h. Os filtros de IA não liberaram vendas de rompimento a 12 h.
- Encurtar para 4 h reduziu as vendas com cobrança de swap de 48 para 17 em relação ao controle de 48 h. A carteira de 4 h perdeu US$ 33,73 com custos altos. A de 12 h ganhou US$ 129,46 no mesmo cenário, após ganhar US$ 272,53 no estresse de 2025. Ainda assim, seu percentil 5 sob estresse em 2026 foi −US$ 247,41.
- Nas compras de tendência H4 com prazo de 24 h, XGBoost acertou 39 de 76, com lucro de US$ 194,23. Sob custos altos ganhou US$ 62,88, após US$ 176,33 em 2025. Uma operação de 2026 cruzou lacuna. Em 2025 o percentil 5 da diferença para a técnica pura sob estresse foi −US$ 255,60. Em 2026 o percentil 5 do próprio líquido sob estresse foi −US$ 262,17. A vantagem continua incerta.
- Gradient Boosting em compras de tendência de 12 h ganhou US$ 169,30 sob estresse em 2026, mas teve somente 29 operações e uma sobre lacuna. Em 2025 havia perdido US$ 70,27 sob estresse. As alternativas não devem ser somadas como uma carteira conjunta.
- O diagnóstico de ranking do XGBoost em rompimento com ambas as direções e até 48 h ganhou US$ 304,99 sob estresse em 2026, mas perdeu US$ 89,77 em 2025. Não substitui a decisão anterior de ficar fora.

## Resultados de 1º de janeiro a 14 de dezembro de 2026

Cada linha mostra uma carteira independente. DD, custos, swap e líquido estão em dólares. O custo total já inclui o swap. N é a quantidade de operações. Traço representa ausência de operações, não risco zero. Os quadros detalhados incluem todas as variantes principais, sem selecionar apenas resultados positivos.


### Somente vendas

| Regra | Direção | Máx. | Modelo | N | Swap pago | Custo | Líquido | DD | N alto | Custo alto | Líquido alto | DD alto |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rompimento | Vendas | 4 h | Técnica | 112 | 18,18 | 24,64 | 108,83 | 162,57 | 112 | 106,74 | −33,73 | 208,60 |
| Rompimento | Vendas | 4 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Vendas | 4 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Vendas | 12 h | Técnica | 96 | 53,62 | 59,11 | 237,77 | 218,19 | 96 | 130,78 | 129,46 | 228,87 |
| Rompimento | Vendas | 12 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Vendas | 12 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Vendas | 24 h | Técnica | 95 | 58,53 | 63,87 | 186,21 | 328,66 | 94 | 130,76 | 65,14 | 354,77 |
| Rompimento | Vendas | 24 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Vendas | 24 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Vendas | 48 h | Técnica | 95 | 67,75 | 72,97 | 4,32 | 446,91 | 93 | 138,20 | −135,19 | 582,58 |
| Rompimento | Vendas | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Vendas | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Vendas | 4 h | Técnica | 174 | 35,07 | 45,70 | 23,32 | 197,06 | 175 | 186,15 | −138,60 | 236,04 |
| Reversão | Vendas | 4 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Vendas | 4 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Vendas | 12 h | Técnica | 163 | 73,09 | 82,78 | −163,43 | 381,67 | 166 | 209,64 | −291,70 | 481,10 |
| Reversão | Vendas | 12 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Vendas | 12 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Vendas | 24 h | Técnica | 161 | 90,56 | 100,02 | −203,96 | 479,47 | 164 | 220,68 | −407,38 | 618,09 |
| Reversão | Vendas | 24 h | Gradient Boosting | 2 | 1,28 | 1,37 | 32,37 | 22,61 | 2 | 2,62 | 31,87 | 23,55 |
| Reversão | Vendas | 24 h | XGBoost | 3 | 3,14 | 3,29 | 35,57 | 35,40 | 3 | 5,18 | 34,41 | 36,03 |
| Reversão | Vendas | 48 h | Técnica | 152 | 100,22 | 109,10 | −243,43 | 457,32 | 153 | 220,58 | −385,95 | 540,41 |
| Reversão | Vendas | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Vendas | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Vendas | 4 h | Técnica | 312 | 26,33 | 45,19 | −163,69 | 468,17 | 310 | 292,31 | −382,09 | 579,56 |
| Tendência H4 | Vendas | 4 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Vendas | 4 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Vendas | 12 h | Técnica | 230 | 62,29 | 75,98 | −410,19 | 667,91 | 232 | 254,72 | −668,44 | 840,19 |
| Tendência H4 | Vendas | 12 h | Gradient Boosting | 2 | 0,00 | 0,10 | −43,54 | 43,54 | 2 | 1,40 | −43,86 | 43,86 |
| Tendência H4 | Vendas | 12 h | XGBoost | 2 | 0,00 | 0,10 | −43,54 | 43,54 | 2 | 1,40 | −43,86 | 43,86 |
| Tendência H4 | Vendas | 24 h | Técnica | 198 | 75,78 | 87,58 | −358,57 | 735,01 | 203 | 243,20 | −578,19 | 916,86 |
| Tendência H4 | Vendas | 24 h | Gradient Boosting | 1 | 0,00 | 0,02 | −15,09 | 18,18 | 1 | 0,35 | −15,17 | 17,96 |
| Tendência H4 | Vendas | 24 h | XGBoost | 1 | 0,00 | 0,02 | −15,09 | 18,18 | 1 | 0,35 | −15,17 | 17,96 |
| Tendência H4 | Vendas | 48 h | Técnica | 175 | 76,43 | 86,63 | −527,37 | 820,12 | 177 | 216,17 | −727,02 | 993,81 |
| Tendência H4 | Vendas | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Vendas | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |

### Somente compras

| Regra | Direção | Máx. | Modelo | N | Swap pago | Custo | Líquido | DD | N alto | Custo alto | Líquido alto | DD alto |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rompimento | Compras | 4 h | Técnica | 90 | 13,12 | 18,12 | −355,61 | 424,18 | 90 | 84,69 | −419,19 | 483,62 |
| Rompimento | Compras | 4 h | Gradient Boosting | 10 | 0,67 | 1,18 | −26,31 | 61,64 | 10 | 8,02 | −31,43 | 63,95 |
| Rompimento | Compras | 4 h | XGBoost | 14 | 0,67 | 1,35 | −25,59 | 51,85 | 14 | 10,47 | −32,99 | 54,81 |
| Rompimento | Compras | 12 h | Técnica | 79 | 38,67 | 43,04 | −187,38 | 274,41 | 79 | 99,66 | −210,09 | 291,51 |
| Rompimento | Compras | 12 h | Gradient Boosting | 32 | 14,82 | 16,50 | −57,22 | 125,65 | 32 | 38,73 | −70,85 | 131,56 |
| Rompimento | Compras | 12 h | XGBoost | 27 | 10,83 | 12,19 | −18,16 | 82,43 | 27 | 30,25 | −29,34 | 83,11 |
| Rompimento | Compras | 24 h | Técnica | 77 | 49,09 | 53,41 | −118,56 | 280,31 | 77 | 108,65 | −114,27 | 275,99 |
| Rompimento | Compras | 24 h | Gradient Boosting | 44 | 24,99 | 27,24 | −18,70 | 159,94 | 44 | 56,90 | −29,43 | 164,31 |
| Rompimento | Compras | 24 h | XGBoost | 44 | 23,06 | 25,24 | −124,66 | 181,54 | 44 | 54,04 | −135,27 | 189,10 |
| Rompimento | Compras | 48 h | Técnica | 76 | 57,71 | 61,91 | −190,95 | 283,00 | 76 | 114,34 | −200,02 | 289,44 |
| Rompimento | Compras | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Compras | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Compras | 4 h | Técnica | 178 | 36,02 | 46,36 | −80,11 | 176,72 | 178 | 183,71 | −205,33 | 227,79 |
| Reversão | Compras | 4 h | Gradient Boosting | 1 | 0,00 | 0,05 | −4,77 | 10,24 | 1 | 0,70 | −5,43 | 10,24 |
| Reversão | Compras | 4 h | XGBoost | 1 | 0,00 | 0,05 | −4,77 | 10,24 | 1 | 0,70 | −5,43 | 10,24 |
| Reversão | Compras | 12 h | Técnica | 170 | 65,56 | 75,39 | −197,01 | 308,85 | 170 | 204,86 | −293,40 | 339,10 |
| Reversão | Compras | 12 h | Gradient Boosting | 37 | 13,81 | 15,73 | −5,10 | 78,80 | 37 | 40,83 | −12,67 | 78,97 |
| Reversão | Compras | 12 h | XGBoost | 54 | 19,51 | 22,45 | 13,01 | 109,75 | 54 | 60,62 | 8,99 | 101,34 |
| Reversão | Compras | 24 h | Técnica | 166 | 78,77 | 88,16 | −445,33 | 477,47 | 166 | 207,36 | −659,78 | 669,86 |
| Reversão | Compras | 24 h | Gradient Boosting | 72 | 32,66 | 36,55 | −25,98 | 180,61 | 72 | 87,52 | −46,98 | 186,95 |
| Reversão | Compras | 24 h | XGBoost | 67 | 32,82 | 36,43 | −97,02 | 224,45 | 67 | 83,97 | −116,78 | 233,09 |
| Reversão | Compras | 48 h | Técnica | 160 | 96,05 | 105,15 | −474,61 | 484,57 | 161 | 218,25 | −642,72 | 652,06 |
| Reversão | Compras | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Compras | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Compras | 4 h | Técnica | 234 | 19,02 | 33,17 | −185,62 | 315,97 | 234 | 217,85 | −412,29 | 464,23 |
| Tendência H4 | Compras | 4 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Compras | 4 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Compras | 12 h | Técnica | 172 | 57,78 | 68,12 | −421,85 | 513,63 | 173 | 202,39 | −587,06 | 650,69 |
| Tendência H4 | Compras | 12 h | Gradient Boosting | 29 | 11,86 | 13,55 | 183,45 | 123,84 | 29 | 35,82 | 169,30 | 125,38 |
| Tendência H4 | Compras | 12 h | XGBoost | 36 | 11,87 | 13,94 | 14,76 | 156,93 | 36 | 41,12 | −0,39 | 158,47 |
| Tendência H4 | Compras | 24 h | Técnica | 144 | 66,49 | 74,94 | −527,24 | 658,32 | 147 | 182,85 | −757,43 | 874,96 |
| Tendência H4 | Compras | 24 h | Gradient Boosting | 79 | 45,48 | 50,16 | 103,06 | 185,69 | 80 | 107,61 | −22,49 | 223,30 |
| Tendência H4 | Compras | 24 h | XGBoost | 76 | 43,68 | 48,27 | 194,23 | 162,98 | 77 | 103,40 | 62,88 | 168,15 |
| Tendência H4 | Compras | 48 h | Técnica | 128 | 73,62 | 81,02 | −538,82 | 690,06 | 130 | 174,32 | −718,60 | 845,86 |
| Tendência H4 | Compras | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Compras | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |

### Ambas as direções

| Regra | Direção | Máx. | Modelo | N | Swap pago | Custo | Líquido | DD | N alto | Custo alto | Líquido alto | DD alto |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rompimento | Ambos | 4 h | Técnica | 202 | 30,39 | 41,53 | −258,23 | 417,62 | 202 | 189,33 | −424,43 | 570,45 |
| Rompimento | Ambos | 4 h | Gradient Boosting | 10 | 0,67 | 1,18 | −26,31 | 61,64 | 10 | 8,02 | −31,43 | 63,95 |
| Rompimento | Ambos | 4 h | XGBoost | 14 | 0,67 | 1,35 | −25,59 | 51,85 | 14 | 10,47 | −32,99 | 54,81 |
| Rompimento | Ambos | 12 h | Técnica | 175 | 92,13 | 101,94 | 24,60 | 304,66 | 175 | 225,31 | −122,52 | 322,24 |
| Rompimento | Ambos | 12 h | Gradient Boosting | 32 | 14,82 | 16,50 | −57,22 | 125,65 | 32 | 38,73 | −70,85 | 131,56 |
| Rompimento | Ambos | 12 h | XGBoost | 27 | 10,83 | 12,19 | −18,16 | 82,43 | 27 | 30,25 | −29,34 | 83,11 |
| Rompimento | Ambos | 24 h | Técnica | 172 | 106,03 | 115,59 | 64,62 | 466,97 | 171 | 234,32 | −70,47 | 468,07 |
| Rompimento | Ambos | 24 h | Gradient Boosting | 44 | 24,99 | 27,24 | −18,70 | 159,94 | 44 | 56,90 | −29,43 | 164,31 |
| Rompimento | Ambos | 24 h | XGBoost | 44 | 23,06 | 25,24 | −124,66 | 181,54 | 44 | 54,04 | −135,27 | 189,10 |
| Rompimento | Ambos | 48 h | Técnica | 171 | 123,35 | 132,67 | −151,80 | 526,67 | 169 | 251,49 | −307,97 | 658,72 |
| Rompimento | Ambos | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Rompimento | Ambos | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Ambos | 4 h | Técnica | 352 | 71,08 | 91,94 | −42,16 | 230,97 | 353 | 364,23 | −359,35 | 419,05 |
| Reversão | Ambos | 4 h | Gradient Boosting | 1 | 0,00 | 0,05 | −4,77 | 10,24 | 1 | 0,70 | −5,43 | 10,24 |
| Reversão | Ambos | 4 h | XGBoost | 1 | 0,00 | 0,05 | −4,77 | 10,24 | 1 | 0,70 | −5,43 | 10,24 |
| Reversão | Ambos | 12 h | Técnica | 328 | 134,72 | 153,51 | −384,52 | 567,10 | 330 | 391,20 | −678,03 | 743,60 |
| Reversão | Ambos | 12 h | Gradient Boosting | 37 | 13,81 | 15,73 | −5,10 | 78,80 | 37 | 40,83 | −12,67 | 78,97 |
| Reversão | Ambos | 12 h | XGBoost | 54 | 19,51 | 22,45 | 13,01 | 109,75 | 54 | 60,62 | 8,99 | 101,34 |
| Reversão | Ambos | 24 h | Técnica | 315 | 151,95 | 169,42 | −643,28 | 734,11 | 317 | 391,29 | −826,04 | 944,44 |
| Reversão | Ambos | 24 h | Gradient Boosting | 74 | 33,94 | 37,94 | 18,16 | 174,13 | 74 | 90,47 | −3,40 | 180,12 |
| Reversão | Ambos | 24 h | XGBoost | 70 | 35,96 | 39,75 | −49,67 | 213,00 | 70 | 89,15 | −82,37 | 220,97 |
| Reversão | Ambos | 48 h | Técnica | 283 | 173,55 | 189,45 | −670,86 | 686,51 | 286 | 391,31 | −885,33 | 901,11 |
| Reversão | Ambos | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Reversão | Ambos | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Ambos | 4 h | Técnica | 542 | 43,96 | 76,27 | −366,84 | 581,74 | 541 | 496,38 | −793,31 | 883,09 |
| Tendência H4 | Ambos | 4 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Ambos | 4 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Ambos | 12 h | Técnica | 392 | 114,70 | 137,40 | −892,83 | 1.036,48 | 397 | 428,68 | −1.284,91 | 1.345,86 |
| Tendência H4 | Ambos | 12 h | Gradient Boosting | 31 | 11,86 | 13,63 | 138,75 | 150,51 | 31 | 36,87 | 124,60 | 152,29 |
| Tendência H4 | Ambos | 12 h | XGBoost | 38 | 11,87 | 14,04 | −28,79 | 183,60 | 38 | 42,52 | −44,25 | 185,37 |
| Tendência H4 | Ambos | 24 h | Técnica | 330 | 130,39 | 149,01 | −1.029,45 | 1.243,08 | 339 | 392,48 | −1.428,47 | 1.563,54 |
| Tendência H4 | Ambos | 24 h | Gradient Boosting | 80 | 45,48 | 50,21 | 72,87 | 185,69 | 81 | 107,96 | −37,66 | 223,30 |
| Tendência H4 | Ambos | 24 h | XGBoost | 77 | 43,37 | 47,93 | 154,40 | 165,11 | 78 | 103,75 | 47,71 | 168,15 |
| Tendência H4 | Ambos | 48 h | Técnica | 289 | 137,35 | 153,47 | −1.138,48 | 1.295,71 | 293 | 354,04 | −1.511,95 | 1.594,62 |
| Tendência H4 | Ambos | 48 h | Gradient Boosting | 0 | — | — | — | — | 0 | — | — | — |
| Tendência H4 | Ambos | 48 h | XGBoost | 0 | — | — | — | — | 0 | — | — | — |

## Método

- Mesma exportação e mesmo simulador da [Gen 5](quantlab-gen5-deriv.md). O programa confere o SHA-256 dos dados e exige que os 18 controles técnicos de 48 horas reproduzam quantidade, acertos, líquido, custos, swap e DD da referência em cada ano.
- Três estratégias H1, com sinais de velas fechadas e uma hora de espera. O primeiro evento entre stop em 2 ATR, alvo em 3 ATR, limite de 4, 12, 24 ou 48 horas e fim do período encerra a posição. A saída por tempo usa o fechamento da última barra do prazo. O limite de quatro horas não impede cruzar o horário do swap. É uma saída mais curta para sinais horários. Não se testou scalping M1.
- Cada carteira inicia com US$ 10.000. Risco planejado até 0,3% do saldo e exposição até 25%. No máximo uma posição por carteira. Os cenários de compras, vendas e ambas as direções são independentes. Somar linhas duplicaria operações. O drawdown mede a maior queda em dólares desde um pico, incluindo marcações na abertura e nos fechamentos das barras e o valor de saída. Pode haver oscilações maiores dentro das velas.
- Base com spread positivo anterior, US$ 0,002 por BTC de derrapagem a mercado, sem comissão separada. Estresse com spread mínimo de US$ 25 por BTC, US$ 2 de derrapagem por BTC a mercado e US$ 6 por lote de ida e volta. Swap estimado pela taxa exportada de −17,59% ao ano sobre 360 dias, às 22h UTC, triplo na segunda-feira como na Gen 5. A exportação não contém a série de taxas nem os multiplicadores diários históricos. A estimativa pode divergir de uma cobrança da corretora. O líquido já desconta os custos. O custo atribuído ao spread usa metade do spread por ponta. Custos diferentes podem alterar também quais sinais viram operações.
- Dezesseis ajustes independentes por direção, horizonte e algoritmo. Dentro de cada ajuste as três famílias compartilham o modelo, com indicadores da regra e atributos de preço e volume de ticks. Nenhum dado de compra entra no treino de venda ou vice-versa. A técnica pura mantém todas as entradas elegíveis.
- Treino em 2022–2023 e calibração em 2024 usando H1 e líquido sob estresse de cada oportunidade com capital de referência. Amostras sobre lacunas ou sem o horizonte completo são excluídas da rotulagem. Os pesos reduzem a influência de sinais sobrepostos na mesma direção. As árvores usam profundidade 2, 80 estágios, taxa de aprendizagem 0,04 e semente 604. Gradient Boosting usa mínimo de 45 amostras por folha. XGBoost usa peso mínimo 45 por folha com pesos de treino normalizados para média um. As implementações não são idênticas.
- A calibração usa uma reta com inclinação restrita ao intervalo de zero a um. Para aprovação exige-se previsão de pelo menos US$ 1 líquido por oportunidade. O diagnóstico de ranking usa, separadamente, nota bruta estritamente superior ao percentil 80 de 2024 por família, lado, horizonte e algoritmo. Essas notas podem corresponder a expectativas negativas. Ranking não participa da seleção.
- Seleção em 2025, anterior ao cálculo de 2026. Em ambos os custos exigem-se ao menos 30 operações, nenhuma sobre lacuna, DD até US$ 500, líquido positivo superior à técnica equivalente e percentis 5 positivos do resultado e da diferença pareada contra o controle. Usam-se 10 mil reamostragens de blocos circulares de dois dias. Em 2026 as saídas usam M15 até 14 de dezembro inclusive. A decisão foi gravada antes da avaliação. O histórico já foi estudado na Gen 5 e não há correção para múltiplas comparações. Um vencedor retrospectivo isolado não justifica implantação.

## Reprodução

Na raiz do Oracle Pro, com Python 3.11 e as versões listadas no [JSON agregado](quantlab-gen51-deriv.json), usar uma pasta nova na simulação. O histórico, as árvores e os extratos ficam fora do Git. O último comando permite gerar o painel só com os resultados agregados.

```powershell
python -B gen51.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-replica
python -B gen51_audit.py ../quantlab-results/gen51-replica
python -B gen51_report.py ../quantlab-results/gen51-replica
python -B -m pytest -q tests/test_gen51.py tests/test_gen5.py
python -B gen51_report.py docs/backtests/quantlab-gen51-deriv.json ../QuantLab-Gen51.html
```
