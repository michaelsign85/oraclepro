# QuantLab 5.8 · BTCUSD na Deriv

**O conservador teve a menor queda e a menor frequência de prejuízo simulado. O agressivo teve o maior lucro histórico.** Todos passaram por oito perdas consecutivas nos dois anos. Aumentar a exposição ampliou o resultado em dólares dessas sequências. Nenhuma regra da demo foi alterada.

As três candidatas da [Gen 5.7](quantlab-gen57-combinacoes.md) permitem até duas posições, inclusive opostas, e dividem um teto de exposição bruta. A letra C indica o conservador (risco máximo por entrada de 1,5% e exposição de 25% do saldo), M o moderado (2% e 50%) e A o agressivo (2% e 75%). O limite de exposição e o passo de 0,01 lote podem reduzir o risco efetivo. A carteira reinicia com US$ 10.000 em janeiro de cada ano. Valores monetários em dólares americanos, horários em UTC. **2026 vai até 14 de dezembro, inclusive.**

## Concentração do resultado

- Na base, março foi o pior mês de 2025 nas três carteiras. Outubro e novembro juntos renderam US$ 794,51 em C, US$ 1.710,53 em M e US$ 2.611,00 em A. A soma dos outros dez meses ficou negativa em US$ 53,49, US$ 263,25 e US$ 459,41, respectivamente, por diferença dos valores exibidos. Esta conta mede concentração e mantém os tamanhos originais das posições.
- Em 2026, junho foi o melhor mês nas três. Agosto, setembro e outubro foram negativos em sequência. Os ganhos de novembro e dos primeiros 14 dias de dezembro superaram esse recuo em todos os perfis.
- No cenário base, a série de oito perdas ocorreu de 16 a 22 de março de 2025, com sete compras e uma venda, e de 17 de fevereiro a 10 de março de 2026, com três compras e cinco vendas. O lado dominante mudou entre os períodos. As séries não demonstram por si só uma falha sistemática de compra ou venda.
- Uma avaliação posterior precisaria de novas datas, com parâmetros congelados. Os dois períodos já influenciaram a pesquisa e a seleção de perfis.

## Custos de referência

| Ano | Perfil | Saídas | Meses positivos | Custos | Líquido | DD máx. US$ | DD máx. % | Abaixo do pico no fim US$ |
|---|---|---|---|---|---|---|---|---|
| 2025 | C | 217 | 7 | 115,58 | 741,02 | 378,18 | 3,72 | 91,29 |
| 2025 | M | 217 | 6 | 253,23 | 1.447,28 | 959,63 | 9,23 | 193,37 |
| 2025 | A | 221 | 6 | 391,43 | 2.151,59 | 1.489,04 | 14,02 | 332,34 |
| 2026 | C | 193 | 8 | 129,26 | 831,07 | 410,45 | 3,96 | 38,58 |
| 2026 | M | 196 | 8 | 279,29 | 1.750,64 | 964,33 | 8,88 | 96,75 |
| 2026 | A | 199 | 8 | 440,08 | 2.592,75 | 1.490,27 | 13,41 | 146,19 |

### Mês a mês

Cada grupo traz líquido realizado, custos já descontados e DD máximo do mês em US$. Atribuímos a operação ao mês de saída pela vela M15. O DD mensal parte do patrimônio na virada, inclui posições abertas e reinicia o pico mensal. O DD anual mantém o pico entre meses. O painel também mostra a variação do patrimônio, que pode diferir do realizado. Os centavos são arredondados após a soma.

| Mês | C líquido | C custos | C DD | M líquido | M custos | M DD | A líquido | A custos | A DD |
|---|---|---|---|---|---|---|---|---|---|
| 2025-01 | 71,47 | 11,98 | 146,34 | 226,87 | 27,21 | 292,68 | 390,38 | 42,44 | 387,37 |
| 2025-02 | -80,03 | 4,66 | 218,33 | -237,12 | 12,04 | 545,82 | -270,55 | 17,32 | 760,64 |
| 2025-03 | -150,49 | 8,60 | 190,66 | -399,61 | 19,57 | 487,89 | -795,47 | 31,24 | 895,71 |
| 2025-04 | 39,52 | 13,91 | 98,61 | 28,49 | 34,56 | 229,07 | 113,55 | 52,23 | 320,70 |
| 2025-05 | -17,65 | 13,12 | 101,27 | -22,29 | 27,33 | 207,77 | -49,58 | 41,97 | 313,85 |
| 2025-06 | -7,03 | 7,98 | 109,06 | -14,06 | 15,97 | 218,13 | -51,86 | 24,98 | 343,02 |
| 2025-07 | -49,33 | 8,67 | 106,90 | -98,65 | 17,34 | 213,80 | -135,16 | 23,56 | 296,12 |
| 2025-08 | 82,40 | 8,70 | 47,93 | 148,62 | 17,38 | 95,87 | 193,81 | 24,77 | 142,95 |
| 2025-09 | 55,89 | 5,15 | 99,08 | 111,79 | 10,29 | 198,15 | 167,68 | 15,44 | 297,23 |
| 2025-10 | 350,71 | 6,39 | 47,66 | 701,42 | 12,78 | 95,32 | 1.077,64 | 19,72 | 166,81 |
| 2025-11 | 443,80 | 15,58 | 78,33 | 1.009,11 | 36,10 | 156,65 | 1.533,36 | 60,45 | 261,09 |
| 2025-12 | 1,75 | 10,85 | 166,87 | -7,28 | 22,66 | 344,53 | -22,19 | 37,30 | 584,28 |
| 2026-01 | 87,61 | 8,36 | 83,93 | 203,18 | 20,22 | 191,14 | 318,75 | 32,07 | 298,34 |
| 2026-02 | -22,96 | 9,57 | 312,64 | -82,89 | 21,17 | 736,12 | -362,31 | 31,98 | 1.152,97 |
| 2026-03 | 52,05 | 8,22 | 97,81 | 134,59 | 18,79 | 228,21 | 176,20 | 27,87 | 337,29 |
| 2026-04 | 80,82 | 13,08 | 113,82 | 147,79 | 27,73 | 265,59 | 249,67 | 43,56 | 401,65 |
| 2026-05 | 43,92 | 16,04 | 95,64 | 90,95 | 32,15 | 199,24 | 123,04 | 51,78 | 316,95 |
| 2026-06 | 304,37 | 19,47 | 138,56 | 697,33 | 43,72 | 289,49 | 1.096,51 | 67,00 | 410,76 |
| 2026-07 | 103,99 | 15,35 | 110,85 | 196,88 | 31,99 | 229,32 | 333,39 | 51,54 | 367,89 |
| 2026-08 | -49,28 | 10,10 | 66,95 | -111,68 | 21,01 | 156,22 | -159,48 | 33,73 | 245,48 |
| 2026-09 | -9,35 | 4,17 | 62,02 | -13,63 | 8,37 | 124,04 | -26,10 | 13,93 | 206,73 |
| 2026-10 | -104,33 | 7,14 | 145,74 | -224,04 | 14,30 | 291,47 | -363,14 | 23,82 | 485,79 |
| 2026-11 | 166,81 | 11,91 | 174,62 | 340,09 | 27,18 | 417,93 | 548,25 | 44,08 | 662,90 |
| 2026-12 até 14/12 | 177,42 | 5,83 | 201,94 | 372,08 | 12,66 | 390,55 | 657,98 | 18,72 | 399,94 |

### Perdas consecutivas

Uma saída com resultado zero ou positivo interrompe a série. Dias sem operações preservam a contagem. As colunas ≥3 e ≥5 contam séries distintas, sem subdividi-las. As saídas na mesma vela seguem a ordem de entrada. A faixa do máximo considera todas as ordenações possíveis dessas saídas. Os valores de perda aparecem em módulo.

| Ano | Perfil | ≥3 | ≥5 | Velas com empate | Máximo | Maior série | BUY/SELL | Perda da série | Pior série em US$ |
|---|---|---|---|---|---|---|---|---|---|
| 2025 | C | 10 | 2 | 0 | 8–8 | 16/03 a 22/03 | 7/1 | 160,20 | 160,20 |
| 2025 | M | 10 | 2 | 0 | 8–8 | 16/03 a 22/03 | 7/1 | 386,35 | 386,35 |
| 2025 | A | 10 | 2 | 1 | 8–8 | 16/03 a 22/03 | 7/1 | 603,07 | 603,07 |
| 2026 | C | 10 | 2 | 0 | 8–8 | 17/02 a 10/03 | 3/5 | 274,29 | 274,29 |
| 2026 | M | 10 | 2 | 2 | 8–8 | 17/02 a 10/03 | 3/5 | 646,63 | 646,63 |
| 2026 | A | 10 | 2 | 3 | 8–8 | 17/02 a 10/03 | 3/5 | 996,03 | 996,03 |

### Recuperação do maior DD percentual

O prazo total começa no último pico antes da queda e termina quando o patrimônio volta a atingir esse valor. O prazo desde o fundo mede apenas a recuperação. A última coluna mostra há quantos dias o patrimônio estava abaixo de um novo pico no encerramento do ano ou do período parcial.

| Ano | Perfil | Pico | Fundo | Recuperação | Dias desde pico | Dias desde fundo | Maior duração em dias | Dias em aberto no fim |
|---|---|---|---|---|---|---|---|---|
| 2025 | C | 19/01 | 07/08 | 11/10 | 264,19 | 64,68 | 264,19 | 30,34 |
| 2025 | M | 19/01 | 07/08 | 30/10 | 283,31 | 83,80 | 283,31 | 30,34 |
| 2025 | A | 03/02 | 07/08 | 30/10 | 269,30 | 84,12 | 269,30 | 30,34 |
| 2026 | C | 09/02 | 11/03 | 02/06 | 113,65 | 83,30 | 113,65 | 1,12 |
| 2026 | M | 09/02 | 11/03 | 02/06 | 113,79 | 83,45 | 113,79 | 1,12 |
| 2026 | A | 09/02 | 11/03 | 03/06 | 113,98 | 83,64 | 113,98 | 1,12 |

## Custos altos

| Ano | Perfil | Saídas | Meses positivos | Custos | Líquido | DD máx. US$ | DD máx. % | Abaixo do pico no fim US$ |
|---|---|---|---|---|---|---|---|---|
| 2025 | C | 219 | 7 | 268,01 | 665,52 | 447,43 | 4,41 | 90,66 |
| 2025 | M | 218 | 6 | 582,40 | 1.296,50 | 1.063,20 | 10,24 | 207,86 |
| 2025 | A | 222 | 6 | 875,30 | 1.913,17 | 1.644,44 | 15,54 | 348,02 |
| 2026 | C | 195 | 8 | 331,10 | 556,94 | 414,11 | 4,03 | 42,84 |
| 2026 | M | 197 | 8 | 703,60 | 1.186,31 | 949,61 | 8,90 | 95,14 |
| 2026 | A | 198 | 8 | 1.067,15 | 1.594,60 | 1.455,56 | 13,52 | 152,84 |

### Mês a mês

Cada grupo traz líquido realizado, custos já descontados e DD máximo do mês em US$. Atribuímos a operação ao mês de saída pela vela M15. O DD mensal parte do patrimônio na virada, inclui posições abertas e reinicia o pico mensal. O DD anual mantém o pico entre meses. O painel também mostra a variação do patrimônio, que pode diferir do realizado. Os centavos são arredondados após a soma.

| Mês | C líquido | C custos | C DD | M líquido | M custos | M DD | A líquido | A custos | A DD |
|---|---|---|---|---|---|---|---|---|---|
| 2025-01 | 63,45 | 27,37 | 146,66 | 207,93 | 63,11 | 293,32 | 361,16 | 96,97 | 388,25 |
| 2025-02 | -80,13 | 20,73 | 222,55 | -217,39 | 50,94 | 556,36 | -273,71 | 74,98 | 778,20 |
| 2025-03 | -158,34 | 21,86 | 194,02 | -407,81 | 49,95 | 494,45 | -846,77 | 77,15 | 945,32 |
| 2025-04 | 32,73 | 25,13 | 99,83 | 13,23 | 59,89 | 231,90 | 103,67 | 88,02 | 324,66 |
| 2025-05 | -19,85 | 27,34 | 110,86 | -26,90 | 57,21 | 236,46 | -52,52 | 85,37 | 353,11 |
| 2025-06 | -12,50 | 18,86 | 111,50 | -25,00 | 37,72 | 223,00 | -53,41 | 57,41 | 350,41 |
| 2025-07 | -91,71 | 20,73 | 120,49 | -173,58 | 41,12 | 231,14 | -240,72 | 55,64 | 314,37 |
| 2025-08 | 74,79 | 20,88 | 49,28 | 126,17 | 40,75 | 98,55 | 182,31 | 56,29 | 141,20 |
| 2025-09 | 51,89 | 14,07 | 101,02 | 103,78 | 28,13 | 202,04 | 175,44 | 39,90 | 270,20 |
| 2025-10 | 334,64 | 16,53 | 47,86 | 654,87 | 31,79 | 95,72 | 1.005,06 | 48,96 | 167,51 |
| 2025-11 | 470,06 | 31,57 | 78,72 | 1.066,75 | 72,02 | 157,43 | 1.596,83 | 113,56 | 236,15 |
| 2025-12 | 0,49 | 22,95 | 165,82 | -25,55 | 49,78 | 358,18 | -44,18 | 81,04 | 583,53 |
| 2026-01 | 6,71 | 17,11 | 82,60 | 31,30 | 42,25 | 206,51 | 39,29 | 66,25 | 347,01 |
| 2026-02 | -36,99 | 25,10 | 314,90 | -97,99 | 57,02 | 734,53 | -395,94 | 84,63 | 1.124,89 |
| 2026-03 | 55,91 | 20,73 | 99,20 | 136,28 | 45,94 | 215,07 | 192,10 | 69,41 | 330,67 |
| 2026-04 | 39,46 | 26,35 | 114,30 | 62,04 | 54,09 | 250,62 | 103,26 | 82,88 | 381,01 |
| 2026-05 | 34,36 | 31,49 | 100,51 | 68,72 | 62,99 | 201,02 | 112,36 | 95,86 | 302,95 |
| 2026-06 | 287,18 | 54,41 | 141,49 | 624,91 | 118,71 | 282,98 | 959,72 | 175,24 | 391,30 |
| 2026-07 | 71,74 | 37,28 | 113,36 | 143,49 | 74,56 | 226,71 | 226,58 | 117,52 | 358,79 |
| 2026-08 | -55,98 | 28,99 | 69,11 | -120,34 | 58,69 | 146,60 | -184,77 | 91,42 | 227,72 |
| 2026-09 | -54,50 | 10,04 | 71,13 | -117,58 | 20,42 | 152,92 | -172,08 | 30,46 | 224,05 |
| 2026-10 | -94,53 | 21,92 | 135,34 | -189,06 | 43,84 | 270,68 | -293,67 | 67,20 | 419,29 |
| 2026-11 | 127,40 | 32,87 | 175,34 | 286,43 | 73,09 | 415,08 | 452,70 | 114,12 | 621,53 |
| 2026-12 até 14/12 | 176,18 | 24,80 | 176,82 | 358,12 | 52,00 | 358,22 | 555,06 | 72,17 | 362,94 |

### Perdas consecutivas

Uma saída com resultado zero ou positivo interrompe a série. Dias sem operações preservam a contagem. As colunas ≥3 e ≥5 contam séries distintas, sem subdividi-las. As saídas na mesma vela seguem a ordem de entrada. A faixa do máximo considera todas as ordenações possíveis dessas saídas. Os valores de perda aparecem em módulo.

| Ano | Perfil | ≥3 | ≥5 | Velas com empate | Máximo | Maior série | BUY/SELL | Perda da série | Pior série em US$ |
|---|---|---|---|---|---|---|---|---|---|
| 2025 | C | 11 | 2 | 1 | 8–8 | 16/03 a 22/03 | 7/1 | 163,28 | 163,28 |
| 2025 | M | 11 | 2 | 0 | 8–8 | 16/03 a 22/03 | 7/1 | 383,81 | 383,81 |
| 2025 | A | 12 | 2 | 0 | 8–8 | 16/03 a 22/03 | 7/1 | 614,09 | 614,09 |
| 2026 | C | 12 | 2 | 2 | 8–8 | 17/02 a 10/03 | 3/5 | 276,95 | 276,95 |
| 2026 | M | 12 | 2 | 3 | 8–8 | 17/02 a 10/03 | 3/5 | 629,81 | 629,81 |
| 2026 | A | 12 | 2 | 3 | 8–8 | 17/02 a 10/03 | 3/5 | 958,33 | 958,33 |

### Recuperação do maior DD percentual

O prazo total começa no último pico antes da queda e termina quando o patrimônio volta a atingir esse valor. O prazo desde o fundo mede apenas a recuperação. A última coluna mostra há quantos dias o patrimônio estava abaixo de um novo pico no encerramento do ano ou do período parcial.

| Ano | Perfil | Pico | Fundo | Recuperação | Dias desde pico | Dias desde fundo | Maior duração em dias | Dias em aberto no fim |
|---|---|---|---|---|---|---|---|---|
| 2025 | C | 19/01 | 07/08 | 30/10 | 283,31 | 83,80 | 283,31 | 30,34 |
| 2025 | M | 19/01 | 07/08 | 04/11 | 288,81 | 89,30 | 288,81 | 30,34 |
| 2025 | A | 03/02 | 07/08 | 04/11 | 274,48 | 89,30 | 274,48 | 30,34 |
| 2026 | C | 06/02 | 11/03 | 04/06 | 118,05 | 84,55 | 118,05 | 9,96 |
| 2026 | M | 09/02 | 11/03 | 04/06 | 114,92 | 84,57 | 115,68 | 1,21 |
| 2026 | A | 09/02 | 11/03 | 04/06 | 114,92 | 84,57 | 115,68 | 1,21 |

## Monte Carlo

Para cada combinação de perfil, custo e fonte, simulamos 10.000 trajetórias. A comparação principal reúne os dois anos e sorteia blocos de sete dias para formar 365 dias. P5, mediana e P95 são os percentis 5, 50 e 95. Por exemplo, aproximadamente 5% dos caminhos tiveram DD acima do P95. A coluna de prejuízo mede a fração com saldo final inferior a US$ 10.000. Espera conta a maior sequência de fechamentos diários abaixo do pico observado até então, incluindo sequências ainda abertas. Essa métrica difere dos intervalos históricos intradiários.

### Referência

| Fonte e bloco | Perfil | Dias | Líquido P5 | Mediana | Líquido P95 | Prejuízo % | DD mediano % | DD P95 % | DD ≥20% (freq. %) | Perdas seguidas P95 | Espera P95 (dias) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ambos · 7d | C | 365 | 20,02 | 789,75 | 1.717,65 | 4,54 | 3,09 | 5,35 | 0,00 | 11 | 338 |
| Ambos · 7d | M | 365 | -112,22 | 1.601,01 | 3.829,38 | 6,36 | 6,70 | 11,65 | 0,02 | 11 | 350 |
| Ambos · 7d | A | 365 | -247,84 | 2.367,53 | 6.039,92 | 7,18 | 9,96 | 17,47 | 1,93 | 11 | 351 |
| Ambos · 14d | C | 365 | -25,29 | 747,01 | 1.661,97 | 5,57 | 3,20 | 5,56 | 0,00 | 10 | 349 |
| Ambos · 14d | M | 365 | -209,02 | 1.498,63 | 3.705,44 | 7,62 | 7,03 | 12,21 | 0,04 | 10 | 357 |
| Ambos · 14d | A | 365 | -426,81 | 2.203,58 | 5.858,51 | 8,95 | 10,51 | 18,56 | 3,19 | 10 | 359 |
| Ambos · 28d | C | 365 | -54,21 | 741,81 | 1.687,30 | 6,59 | 3,19 | 5,56 | 0,00 | 9 | 353 |
| Ambos · 28d | M | 365 | -310,00 | 1.474,48 | 3.745,70 | 9,38 | 7,12 | 12,68 | 0,13 | 9 | 359 |
| Ambos · 28d | A | 365 | -669,03 | 2.138,86 | 6.035,59 | 11,38 | 10,99 | 19,81 | 4,76 | 9 | 361 |
| 2025 · 7d | C | 365 | 4,78 | 724,46 | 1.542,11 | 4,88 | 2,74 | 4,93 | 0,00 | 11 | 338 |
| 2025 · 7d | M | 365 | -196,00 | 1.408,17 | 3.345,67 | 7,51 | 6,19 | 11,21 | 0,01 | 11 | 352 |
| 2025 · 7d | A | 365 | -417,19 | 2.111,89 | 5.348,48 | 8,73 | 9,42 | 17,20 | 2,16 | 11 | 355 |
| 2026 · 7d | C | 348 | 12,93 | 834,99 | 1.829,63 | 4,75 | 3,29 | 5,63 | 0,00 | 9 | 329 |
| 2026 · 7d | M | 348 | -71,54 | 1.760,06 | 4.188,21 | 5,81 | 6,96 | 11,94 | 0,08 | 9 | 336 |
| 2026 · 7d | A | 348 | -191,40 | 2.603,85 | 6.490,07 | 6,46 | 10,18 | 17,60 | 2,09 | 9 | 335 |

### Custos altos

| Fonte e bloco | Perfil | Dias | Líquido P5 | Mediana | Líquido P95 | Prejuízo % | DD mediano % | DD P95 % | DD ≥20% (freq. %) | Perdas seguidas P95 | Espera P95 (dias) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ambos · 7d | C | 365 | -139,54 | 608,65 | 1.516,06 | 9,38 | 3,42 | 6,02 | 0,00 | 11 | 359 |
| Ambos · 7d | M | 365 | -408,51 | 1.228,73 | 3.392,64 | 11,41 | 7,32 | 12,92 | 0,10 | 11 | 361 |
| Ambos · 7d | A | 365 | -712,33 | 1.732,68 | 5.176,01 | 13,26 | 10,87 | 19,29 | 3,96 | 11 | 362 |
| Ambos · 14d | C | 365 | -186,49 | 564,08 | 1.455,12 | 10,87 | 3,52 | 6,22 | 0,00 | 10 | 362 |
| Ambos · 14d | M | 365 | -517,62 | 1.124,46 | 3.254,53 | 13,23 | 7,62 | 13,42 | 0,20 | 10 | 363 |
| Ambos · 14d | A | 365 | -923,28 | 1.570,33 | 5.042,84 | 15,77 | 11,40 | 20,36 | 5,62 | 10 | 363 |
| Ambos · 28d | C | 365 | -213,37 | 564,85 | 1.510,43 | 12,66 | 3,45 | 6,17 | 0,00 | 9 | 363 |
| Ambos · 28d | M | 365 | -575,25 | 1.121,78 | 3.365,29 | 15,19 | 7,63 | 13,69 | 0,24 | 9 | 363 |
| Ambos · 28d | A | 365 | -1.064,72 | 1.556,65 | 5.334,74 | 18,14 | 11,82 | 21,44 | 7,43 | 9 | 364 |
| 2025 · 7d | C | 365 | -80,03 | 650,85 | 1.478,31 | 7,26 | 2,93 | 5,32 | 0,00 | 12 | 350 |
| 2025 · 7d | M | 365 | -323,44 | 1.271,51 | 3.191,10 | 10,08 | 6,54 | 11,82 | 0,05 | 12 | 358 |
| 2025 · 7d | A | 365 | -636,29 | 1.862,57 | 5.070,87 | 11,50 | 9,96 | 18,41 | 3,05 | 12 | 359 |
| 2026 · 7d | C | 348 | -226,26 | 560,80 | 1.494,63 | 12,58 | 3,77 | 6,60 | 0,00 | 9 | 346 |
| 2026 · 7d | M | 348 | -536,08 | 1.187,45 | 3.473,23 | 13,63 | 7,84 | 13,81 | 0,25 | 9 | 346 |
| 2026 · 7d | A | 348 | -895,49 | 1.593,62 | 5.014,80 | 15,85 | 11,44 | 20,06 | 5,08 | 9 | 346 |

Com custos altos, o agressivo passou de 13,26% de trajetórias negativas com blocos de sete dias para 18,14% com 28 dias. O DD P95 subiu de 19,29% para 21,44%. O resultado depende da ordem e duração das fases de mercado. Blocos maiores também reduzem a variedade de sequências possíveis.

## Premissas e limites

- Os extratos preservam o BUY XGBoost de até 24h e o SELL de rompimento técnico de até 12h, com sinal em H1 fechado. O trailing das vendas ativa em 0,50R e acompanha a 0,25R a partir da próxima vela M15. Não houve novo treino.
- A base usa spread da vela anterior, comissão zero e derrapagem de US$ 0,002 por BTC a mercado. Sob estresse, o piso de spread é US$ 25 por BTC, a derrapagem é US$ 2 por BTC e a comissão de ida e volta é US$ 6 por lote. Ambos incluem swap estimado de −17,59% ao ano, divisor 360, às 22h UTC, triplo na segunda. O cenário de custos pode mudar o lote e a execução.
- A auditoria reconstrói o patrimônio incluindo posições em aberto na abertura e no fechamento M15, antes e depois das saídas por tempo. Os extremos entre observações podem produzir quedas maiores. A data da saída usa o início da vela. Os tempos de recuperação têm resolução aproximada de 15 minutos. Mantivemos as lacunas da simulação principal da Gen 5.7. O estudo anterior detalha o teste de exclusão.
- O sorteio com reposição usa inícios de blocos contíguos uniformes entre os válidos, sem atravessar anos. Isso dá menos peso às pontas de cada período. O último bloco é truncado. Os sorteios são compartilhados pelos três perfis e pelos dois custos de cada cenário. São 300.000 trajetórias avaliadas, com 50.000 sequências de datas. Sementes de 580015 a 580019, registradas por cenário.
- A simulação compõe retornos diários do patrimônio, preservando os extremos, o DD interno e a ordem das perdas de cada dia. Pode separar partes de uma operação nas fronteiras dos blocos. Não recalcula sinais, margem ou lotes em um novo histórico. As frequências são condicionais a esta amostra curta e não preveem o resultado futuro.
- Validamos os hashes de cotações e extratos. Os 12 cenários históricos reconciliaram custos, operações, líquido e DD com a Gen 5.7. A reprodução em ordem cronológica confirmou retorno, DD percentual e maior sequência de perdas. Uma nova execução produziu o mesmo JSON. Passaram 69 testes automatizados e 240 combinações de seletores do painel.

## Reprodução

O primeiro comando gera o painel com o [JSON agregado](quantlab-gen58-monte-carlo.json). Para refazer os cálculos, use o ambiente QuantLab com os extratos locais da Gen 5.7, as cotações e um novo diretório de saída.

```powershell
python -B gen58_report.py docs/backtests/quantlab-gen58-monte-carlo.json ../QuantLab-Gen58.html
python -B gen58.py ../quantlab-results/gen57-btc ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen58-replica
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_robustness.py --tb=short
```
