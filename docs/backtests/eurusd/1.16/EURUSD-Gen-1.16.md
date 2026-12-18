# EURUSD · Gen 1.16 · Rompimento de Londres

Deriv 2022–26 · Melhor ajuste por resultado líquido foi B (Espera 1 min + amplitude + trailing). US$ 1.274,80 em 364 compras, com drawdown total de 8,60%. Diferença de US$ 2.026,36 contra B4.
F bloqueou 0 das 229 entradas da 1.15 A. Os custos altos e extremos elevam o spread mínimo acima do teto. Sem entradas, F não tem Monte Carlo nesses cenários.
Tickmill 2020–21 · Melhor ajuste por resultado líquido foi D (Confirmação + trailing 1,25R). US$ -230,90 em 92 compras, com drawdown total de 6,63%. Diferença de US$ 497,84 contra B4.
F bloqueou 0 das 92 entradas da 1.15 A. Os custos altos e extremos elevam o spread mínimo acima do teto. Sem entradas, F não tem Monte Carlo nesses cenários.
Lucro líquido em ambas as janelas principais com custo base · nenhuma combinação.
Os períodos têm durações diferentes. A comparação mistura diferenças de cotações e de datas. Não some os saldos. O quarto trimestre de 2021 da Deriv é uma análise extra.
MC negativo é a frequência de saldo final abaixo do inicial nas simulações. Δ vs B4 usa a original no cenário selecionado. O atraso selecionado se soma à espera de cada regra. Com N igual a zero, saldo e DD ficam inalterados e não há evidência de desempenho.
B · Entre as posições ainda abertas aos 15 minutos de 2021 a 2023, 67 de 109 terminaram em perda após voltar à faixa. Sem volta à faixa, foram 60 de 126. Os valores finais incluem todo o movimento até a saída original. O teste não simulou encerrar no minuto 15.
D · Entre as posições ainda abertas aos 15 minutos de 2021 a 2023, 39 de 47 terminaram em perda após voltar à faixa. Sem volta à faixa, foram 43 de 87. Os valores finais incluem todo o movimento até a saída original. O teste não simulou encerrar no minuto 15.

Valores em US$. Dias de recuperação desde o pico da maior queda encadeada. MC em blocos de cinco, omitido para amostras de até cinco operações.

## Diagnóstico de perdas de 2021 a 2023 · cenário base

15A é a referência da Gen 1.15. O retorno à faixa nos primeiros 15 minutos é uma medida posterior à entrada. Cada grupo classifica as mesmas operações. O T4 de 2021 da Deriv aparece à parte.

### 15A

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 12 | 9 | 7 | 2 | -439,02 | -224,94 | 39,73 | -264,67 |
| 2021 Tickmill | total | todas | 44 | 26 | 19 | 7 | -1.231,39 | -275,72 | 143,56 | -419,28 |
| 2022 Deriv | total | todas | 42 | 25 | 18 | 1 | -1.114,67 | -199,60 | 88,56 | -288,16 |
| 2023 Deriv | total | todas | 49 | 26 | 18 | 0 | -1.245,73 | 88,80 | 142,53 | -53,73 |
| 2021 T4 Deriv | motivo | SL | 9 | 9 | 7 | 2 | -439,02 | -407,92 | 31,10 | -439,02 |
| 2021 T4 Deriv | motivo | TP | 1 | 0 | 0 | 0 | 0,00 | 82,62 | 2,43 | 80,19 |
| 2021 T4 Deriv | motivo | TRAIL | 2 | 0 | 0 | 0 | 0,00 | 100,36 | 6,20 | 94,16 |
| 2021 Tickmill | motivo | SL | 25 | 25 | 19 | 7 | -1.222,43 | -1.135,13 | 87,30 | -1.222,43 |
| 2021 Tickmill | motivo | TP | 4 | 0 | 0 | 0 | 0,00 | 334,01 | 12,06 | 321,95 |
| 2021 Tickmill | motivo | TRAIL | 8 | 0 | 0 | 0 | 0,00 | 323,72 | 24,90 | 298,82 |
| 2021 Tickmill | motivo | prazo | 7 | 1 | 0 | 0 | -8,96 | 201,68 | 19,30 | 182,38 |
| 2022 Deriv | motivo | SL | 23 | 23 | 16 | 1 | -1.107,38 | -1.054,88 | 52,50 | -1.107,38 |
| 2022 Deriv | motivo | TP | 4 | 0 | 0 | 0 | 0,00 | 326,81 | 9,36 | 317,45 |
| 2022 Deriv | motivo | TRAIL | 11 | 0 | 0 | 0 | 0,00 | 480,86 | 20,30 | 460,56 |
| 2022 Deriv | motivo | prazo | 4 | 2 | 2 | 0 | -7,29 | 47,61 | 6,40 | 41,21 |
| 2023 Deriv | motivo | SL | 25 | 25 | 18 | 0 | -1.217,13 | -1.142,33 | 74,80 | -1.217,13 |
| 2023 Deriv | motivo | TP | 7 | 0 | 0 | 0 | 0,00 | 586,63 | 21,33 | 565,30 |
| 2023 Deriv | motivo | TRAIL | 15 | 0 | 0 | 0 | 0,00 | 635,26 | 43,00 | 592,26 |
| 2023 Deriv | motivo | prazo | 2 | 1 | 0 | 0 | -28,60 | 9,24 | 3,40 | 5,84 |
| 2021 T4 Deriv | regime | alta | 1 | 1 | 0 | 0 | -47,97 | -44,07 | 3,90 | -47,97 |
| 2021 T4 Deriv | regime | baixa | 10 | 7 | 6 | 2 | -342,21 | -136,43 | 31,43 | -167,86 |
| 2021 T4 Deriv | regime | misto | 1 | 1 | 1 | 0 | -48,84 | -44,44 | 4,40 | -48,84 |
| 2021 Tickmill | regime | alta | 12 | 6 | 4 | 2 | -291,16 | 10,51 | 33,55 | -23,04 |
| 2021 Tickmill | regime | baixa | 25 | 16 | 13 | 5 | -741,89 | -226,43 | 83,61 | -310,04 |
| 2021 Tickmill | regime | misto | 7 | 4 | 2 | 0 | -198,34 | -59,80 | 26,40 | -86,20 |
| 2022 Deriv | regime | alta | 10 | 7 | 6 | 1 | -290,41 | -109,84 | 21,38 | -131,22 |
| 2022 Deriv | regime | baixa | 23 | 11 | 9 | 0 | -490,72 | 138,10 | 47,18 | 90,92 |
| 2022 Deriv | regime | misto | 9 | 7 | 3 | 0 | -333,54 | -227,86 | 20,00 | -247,86 |
| 2023 Deriv | regime | alta | 19 | 9 | 5 | 0 | -439,14 | 160,99 | 55,61 | 105,38 |
| 2023 Deriv | regime | baixa | 21 | 11 | 7 | 0 | -513,75 | 74,91 | 58,82 | 16,09 |
| 2023 Deriv | regime | misto | 9 | 6 | 6 | 0 | -292,84 | -147,10 | 28,10 | -175,20 |
| 2021 T4 Deriv | faixa | não voltou | 9 | 6 | 4 | 1 | -292,03 | -89,55 | 28,13 | -117,68 |
| 2021 T4 Deriv | faixa | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | faixa | não voltou | 30 | 14 | 8 | 4 | -644,80 | 206,67 | 94,76 | 111,91 |
| 2021 Tickmill | faixa | voltou | 14 | 12 | 11 | 3 | -586,59 | -482,39 | 48,80 | -531,19 |
| 2022 Deriv | faixa | não voltou | 26 | 13 | 10 | 1 | -535,80 | 221,31 | 55,76 | 165,55 |
| 2022 Deriv | faixa | voltou | 16 | 12 | 8 | 0 | -578,87 | -420,91 | 32,80 | -453,71 |
| 2023 Deriv | faixa | não voltou | 32 | 13 | 7 | 0 | -613,24 | 506,62 | 95,73 | 410,89 |
| 2023 Deriv | faixa | voltou | 17 | 13 | 11 | 0 | -632,49 | -417,82 | 46,80 | -464,62 |
| 2021 T4 Deriv | aberta_15m | não voltou | 9 | 6 | 4 | 1 | -292,03 | -89,55 | 28,13 | -117,68 |
| 2021 T4 Deriv | aberta_15m | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -49,60 | -45,60 | 4,00 | -49,60 |
| 2021 Tickmill | aberta_15m | não voltou | 29 | 13 | 7 | 3 | -595,20 | 252,27 | 90,76 | 161,51 |
| 2021 Tickmill | aberta_15m | voltou | 14 | 12 | 11 | 3 | -586,59 | -482,39 | 48,80 | -531,19 |
| 2022 Deriv | aberta_15m | não voltou | 26 | 13 | 10 | 1 | -535,80 | 221,31 | 55,76 | 165,55 |
| 2022 Deriv | aberta_15m | voltou | 16 | 12 | 8 | 0 | -578,87 | -420,91 | 32,80 | -453,71 |
| 2023 Deriv | aberta_15m | não voltou | 32 | 13 | 7 | 0 | -613,24 | 506,62 | 95,73 | 410,89 |
| 2023 Deriv | aberta_15m | voltou | 17 | 13 | 11 | 0 | -632,49 | -417,82 | 46,80 | -464,62 |

### B4

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 31 | 15 | 15 | 3 | -722,72 | -233,01 | 99,55 | -332,56 |
| 2021 Tickmill | total | todas | 124 | 57 | 57 | 7 | -2.621,97 | -902,98 | 373,07 | -1.276,05 |
| 2022 Deriv | total | todas | 111 | 43 | 43 | 1 | -1.866,48 | -474,19 | 224,23 | -698,42 |
| 2023 Deriv | total | todas | 120 | 49 | 49 | 10 | -2.354,91 | -237,97 | 340,41 | -578,38 |
| 2021 T4 Deriv | motivo | BE | 11 | 0 | 0 | 0 | 0,00 | 39,00 | 39,00 | 0,00 |
| 2021 T4 Deriv | motivo | SL | 15 | 15 | 15 | 3 | -722,72 | -674,32 | 48,40 | -722,72 |
| 2021 T4 Deriv | motivo | TP | 5 | 0 | 0 | 0 | 0,00 | 402,31 | 12,15 | 390,16 |
| 2021 Tickmill | motivo | BE | 47 | 0 | 0 | 0 | 0,00 | 146,00 | 146,00 | 0,00 |
| 2021 Tickmill | motivo | SL | 57 | 57 | 57 | 7 | -2.621,97 | -2.445,07 | 176,90 | -2.621,97 |
| 2021 Tickmill | motivo | TP | 15 | 0 | 0 | 0 | 0,00 | 1.168,57 | 40,77 | 1.127,80 |
| 2021 Tickmill | motivo | prazo | 5 | 0 | 0 | 0 | 0,00 | 227,52 | 9,40 | 218,12 |
| 2022 Deriv | motivo | BE | 52 | 0 | 0 | 0 | 0,00 | 110,60 | 110,60 | 0,00 |
| 2022 Deriv | motivo | SL | 40 | 40 | 40 | 1 | -1.854,07 | -1.772,07 | 82,00 | -1.854,07 |
| 2022 Deriv | motivo | TP | 14 | 0 | 0 | 0 | 0,00 | 1.081,57 | 25,83 | 1.055,74 |
| 2022 Deriv | motivo | prazo | 5 | 3 | 3 | 0 | -12,41 | 105,71 | 5,80 | 99,91 |
| 2023 Deriv | motivo | BE | 48 | 0 | 0 | 0 | 0,00 | 141,20 | 141,20 | 0,00 |
| 2023 Deriv | motivo | SL | 49 | 49 | 49 | 10 | -2.354,91 | -2.213,71 | 141,20 | -2.354,91 |
| 2023 Deriv | motivo | TP | 22 | 0 | 0 | 0 | 0,00 | 1.797,30 | 56,61 | 1.740,69 |
| 2023 Deriv | motivo | prazo | 1 | 0 | 0 | 0 | 0,00 | 37,24 | 1,40 | 35,84 |
| 2021 T4 Deriv | regime | alta | 4 | 3 | 3 | 0 | -144,41 | -131,11 | 13,30 | -144,41 |
| 2021 T4 Deriv | regime | baixa | 22 | 9 | 9 | 3 | -435,98 | 24,23 | 70,05 | -45,82 |
| 2021 T4 Deriv | regime | misto | 5 | 3 | 3 | 0 | -142,33 | -126,13 | 16,20 | -142,33 |
| 2021 Tickmill | regime | alta | 36 | 20 | 20 | 1 | -928,18 | -478,82 | 106,79 | -585,61 |
| 2021 Tickmill | regime | baixa | 72 | 29 | 29 | 6 | -1.334,51 | -234,18 | 216,21 | -450,39 |
| 2021 Tickmill | regime | misto | 16 | 8 | 8 | 0 | -359,28 | -189,98 | 50,07 | -240,05 |
| 2022 Deriv | regime | alta | 31 | 15 | 15 | 0 | -648,38 | -211,16 | 62,91 | -274,07 |
| 2022 Deriv | regime | baixa | 60 | 21 | 21 | 1 | -898,49 | -202,37 | 120,83 | -323,20 |
| 2022 Deriv | regime | misto | 20 | 7 | 7 | 0 | -319,61 | -60,66 | 40,49 | -101,15 |
| 2023 Deriv | regime | alta | 46 | 16 | 16 | 3 | -767,05 | 26,66 | 133,36 | -106,70 |
| 2023 Deriv | regime | baixa | 52 | 21 | 21 | 5 | -1.008,98 | -150,49 | 145,69 | -296,18 |
| 2023 Deriv | regime | misto | 22 | 12 | 12 | 2 | -578,88 | -114,14 | 61,36 | -175,50 |
| 2021 T4 Deriv | faixa | não voltou | 14 | 5 | 5 | 1 | -240,29 | -40,15 | 43,27 | -83,42 |
| 2021 T4 Deriv | faixa | voltou | 17 | 10 | 10 | 2 | -482,43 | -192,86 | 56,28 | -249,14 |
| 2021 Tickmill | faixa | não voltou | 66 | 21 | 21 | 3 | -958,95 | 291,64 | 196,03 | 95,61 |
| 2021 Tickmill | faixa | voltou | 58 | 36 | 36 | 4 | -1.663,02 | -1.194,62 | 177,04 | -1.371,66 |
| 2022 Deriv | faixa | não voltou | 61 | 21 | 21 | 0 | -842,67 | -2,38 | 121,03 | -123,41 |
| 2022 Deriv | faixa | voltou | 50 | 22 | 22 | 1 | -1.023,81 | -471,81 | 103,20 | -575,01 |
| 2023 Deriv | faixa | não voltou | 64 | 18 | 18 | 0 | -866,81 | 539,95 | 181,87 | 358,08 |
| 2023 Deriv | faixa | voltou | 56 | 31 | 31 | 10 | -1.488,10 | -777,92 | 158,54 | -936,46 |
| 2021 T4 Deriv | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -48,24 | -44,64 | 3,60 | -48,24 |
| 2021 T4 Deriv | aberta_15m | não voltou | 14 | 5 | 5 | 1 | -240,29 | -40,15 | 43,27 | -83,42 |
| 2021 T4 Deriv | aberta_15m | voltou | 16 | 9 | 9 | 1 | -434,19 | -148,22 | 52,68 | -200,90 |
| 2021 Tickmill | aberta_15m | já encerrada | 2 | 2 | 2 | 2 | -90,33 | -83,43 | 6,90 | -90,33 |
| 2021 Tickmill | aberta_15m | não voltou | 66 | 21 | 21 | 3 | -958,95 | 291,64 | 196,03 | 95,61 |
| 2021 Tickmill | aberta_15m | voltou | 56 | 34 | 34 | 2 | -1.572,69 | -1.111,19 | 170,14 | -1.281,33 |
| 2022 Deriv | aberta_15m | não voltou | 61 | 21 | 21 | 0 | -842,67 | -2,38 | 121,03 | -123,41 |
| 2022 Deriv | aberta_15m | voltou | 50 | 22 | 22 | 1 | -1.023,81 | -471,81 | 103,20 | -575,01 |
| 2023 Deriv | aberta_15m | já encerrada | 5 | 5 | 5 | 5 | -239,53 | -224,03 | 15,50 | -239,53 |
| 2023 Deriv | aberta_15m | não voltou | 64 | 18 | 18 | 0 | -866,81 | 539,95 | 181,87 | 358,08 |
| 2023 Deriv | aberta_15m | voltou | 51 | 26 | 26 | 5 | -1.248,57 | -553,89 | 143,04 | -696,93 |

### A

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 10 | 7 | 5 | 0 | -343,56 | -136,28 | 32,93 | -169,21 |
| 2021 Tickmill | total | todas | 31 | 20 | 14 | 2 | -932,17 | -297,80 | 100,02 | -397,82 |
| 2022 Deriv | total | todas | 34 | 21 | 15 | 1 | -923,44 | -187,04 | 72,33 | -259,37 |
| 2023 Deriv | total | todas | 33 | 16 | 10 | 0 | -783,95 | 144,64 | 96,40 | 48,24 |
| 2021 T4 Deriv | motivo | SL | 7 | 7 | 5 | 0 | -343,56 | -319,26 | 24,30 | -343,56 |
| 2021 T4 Deriv | motivo | TP | 1 | 0 | 0 | 0 | 0,00 | 82,62 | 2,43 | 80,19 |
| 2021 T4 Deriv | motivo | TRAIL | 2 | 0 | 0 | 0 | 0,00 | 100,36 | 6,20 | 94,16 |
| 2021 Tickmill | motivo | SL | 19 | 19 | 14 | 2 | -923,21 | -858,11 | 65,10 | -923,21 |
| 2021 Tickmill | motivo | TP | 3 | 0 | 0 | 0 | 0,00 | 249,29 | 9,72 | 239,57 |
| 2021 Tickmill | motivo | TRAIL | 4 | 0 | 0 | 0 | 0,00 | 160,76 | 11,60 | 149,16 |
| 2021 Tickmill | motivo | prazo | 5 | 1 | 0 | 0 | -8,96 | 150,26 | 13,60 | 136,66 |
| 2022 Deriv | motivo | SL | 19 | 19 | 13 | 1 | -916,15 | -872,85 | 43,30 | -916,15 |
| 2022 Deriv | motivo | TP | 3 | 0 | 0 | 0 | 0,00 | 248,10 | 7,83 | 240,27 |
| 2022 Deriv | motivo | TRAIL | 9 | 0 | 0 | 0 | 0,00 | 402,32 | 17,40 | 384,92 |
| 2022 Deriv | motivo | prazo | 3 | 2 | 2 | 0 | -7,29 | 35,39 | 3,80 | 31,59 |
| 2023 Deriv | motivo | SL | 16 | 16 | 10 | 0 | -783,95 | -735,65 | 48,30 | -783,95 |
| 2023 Deriv | motivo | TP | 4 | 0 | 0 | 0 | 0,00 | 337,20 | 11,70 | 325,50 |
| 2023 Deriv | motivo | TRAIL | 12 | 0 | 0 | 0 | 0,00 | 507,25 | 35,00 | 472,25 |
| 2023 Deriv | motivo | prazo | 1 | 0 | 0 | 0 | 0,00 | 35,84 | 1,40 | 34,44 |
| 2021 T4 Deriv | regime | alta | 1 | 1 | 0 | 0 | -49,20 | -45,20 | 4,00 | -49,20 |
| 2021 T4 Deriv | regime | baixa | 8 | 5 | 4 | 0 | -244,41 | -45,63 | 24,43 | -70,06 |
| 2021 T4 Deriv | regime | misto | 1 | 1 | 1 | 0 | -49,95 | -45,45 | 4,50 | -49,95 |
| 2021 Tickmill | regime | alta | 8 | 3 | 2 | 0 | -143,28 | 64,89 | 20,80 | 44,09 |
| 2021 Tickmill | regime | baixa | 18 | 13 | 10 | 2 | -594,85 | -232,06 | 59,52 | -291,58 |
| 2021 Tickmill | regime | misto | 5 | 4 | 2 | 0 | -194,04 | -130,63 | 19,70 | -150,33 |
| 2022 Deriv | regime | alta | 8 | 6 | 5 | 1 | -241,97 | -111,09 | 18,88 | -129,97 |
| 2022 Deriv | regime | baixa | 18 | 9 | 7 | 0 | -394,29 | 107,45 | 35,35 | 72,10 |
| 2022 Deriv | regime | misto | 8 | 6 | 3 | 0 | -287,18 | -183,40 | 18,10 | -201,50 |
| 2023 Deriv | regime | alta | 16 | 7 | 3 | 0 | -345,76 | 167,10 | 47,01 | 120,09 |
| 2023 Deriv | regime | baixa | 12 | 6 | 4 | 0 | -290,55 | 23,15 | 33,39 | -10,24 |
| 2023 Deriv | regime | misto | 5 | 3 | 3 | 0 | -147,64 | -45,61 | 16,00 | -61,61 |
| 2021 T4 Deriv | faixa | não voltou | 8 | 5 | 3 | 0 | -245,77 | -46,09 | 25,33 | -71,42 |
| 2021 T4 Deriv | faixa | voltou | 2 | 2 | 2 | 0 | -97,79 | -90,19 | 7,60 | -97,79 |
| 2021 Tickmill | faixa | não voltou | 20 | 10 | 5 | 1 | -446,64 | 124,33 | 61,42 | 62,91 |
| 2021 Tickmill | faixa | voltou | 11 | 10 | 9 | 1 | -485,53 | -422,13 | 38,60 | -460,73 |
| 2022 Deriv | faixa | não voltou | 22 | 11 | 8 | 1 | -437,72 | 190,40 | 48,43 | 141,97 |
| 2022 Deriv | faixa | voltou | 12 | 10 | 7 | 0 | -485,72 | -377,44 | 23,90 | -401,34 |
| 2023 Deriv | faixa | não voltou | 22 | 9 | 5 | 0 | -440,37 | 289,65 | 65,70 | 223,95 |
| 2023 Deriv | faixa | voltou | 11 | 7 | 5 | 0 | -343,58 | -145,01 | 30,70 | -175,71 |
| 2021 T4 Deriv | aberta_15m | não voltou | 8 | 5 | 3 | 0 | -245,77 | -46,09 | 25,33 | -71,42 |
| 2021 T4 Deriv | aberta_15m | voltou | 2 | 2 | 2 | 0 | -97,79 | -90,19 | 7,60 | -97,79 |
| 2021 Tickmill | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -49,60 | -45,60 | 4,00 | -49,60 |
| 2021 Tickmill | aberta_15m | não voltou | 19 | 9 | 4 | 0 | -397,04 | 169,93 | 57,42 | 112,51 |
| 2021 Tickmill | aberta_15m | voltou | 11 | 10 | 9 | 1 | -485,53 | -422,13 | 38,60 | -460,73 |
| 2022 Deriv | aberta_15m | não voltou | 22 | 11 | 8 | 1 | -437,72 | 190,40 | 48,43 | 141,97 |
| 2022 Deriv | aberta_15m | voltou | 12 | 10 | 7 | 0 | -485,72 | -377,44 | 23,90 | -401,34 |
| 2023 Deriv | aberta_15m | não voltou | 22 | 9 | 5 | 0 | -440,37 | 289,65 | 65,70 | 223,95 |
| 2023 Deriv | aberta_15m | voltou | 11 | 7 | 5 | 0 | -343,58 | -145,01 | 30,70 | -175,71 |

### B

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 23 | 14 | 9 | 1 | -691,41 | -65,10 | 76,41 | -141,51 |
| 2021 Tickmill | total | todas | 90 | 53 | 37 | 4 | -2.470,83 | -379,30 | 280,70 | -660,00 |
| 2022 Deriv | total | todas | 78 | 41 | 27 | 1 | -1.816,25 | 151,51 | 164,95 | -13,44 |
| 2023 Deriv | total | todas | 74 | 40 | 22 | 5 | -1.892,62 | -100,89 | 210,02 | -310,91 |
| 2021 T4 Deriv | motivo | SL | 14 | 14 | 9 | 1 | -691,41 | -641,21 | 50,20 | -691,41 |
| 2021 T4 Deriv | motivo | TP | 4 | 0 | 0 | 0 | 0,00 | 338,24 | 11,61 | 326,63 |
| 2021 T4 Deriv | motivo | TRAIL | 5 | 0 | 0 | 0 | 0,00 | 237,87 | 14,60 | 223,27 |
| 2021 Tickmill | motivo | SL | 51 | 51 | 36 | 4 | -2.448,87 | -2.277,47 | 171,40 | -2.448,87 |
| 2021 Tickmill | motivo | TP | 10 | 0 | 0 | 0 | 0,00 | 815,83 | 31,50 | 784,33 |
| 2021 Tickmill | motivo | TRAIL | 21 | 0 | 0 | 0 | 0,00 | 888,43 | 57,60 | 830,83 |
| 2021 Tickmill | motivo | prazo | 8 | 2 | 1 | 0 | -21,96 | 193,91 | 20,20 | 173,71 |
| 2022 Deriv | motivo | SL | 37 | 37 | 24 | 1 | -1.804,55 | -1.722,65 | 81,90 | -1.804,55 |
| 2022 Deriv | motivo | TP | 8 | 0 | 0 | 0 | 0,00 | 653,92 | 16,65 | 637,27 |
| 2022 Deriv | motivo | TRAIL | 25 | 0 | 0 | 0 | 0,00 | 1.057,07 | 54,30 | 1.002,77 |
| 2022 Deriv | motivo | prazo | 8 | 4 | 3 | 0 | -11,70 | 163,17 | 12,10 | 151,07 |
| 2023 Deriv | motivo | SL | 39 | 39 | 22 | 5 | -1.869,62 | -1.757,42 | 112,20 | -1.869,62 |
| 2023 Deriv | motivo | TP | 7 | 0 | 0 | 0 | 0,00 | 572,97 | 17,82 | 555,15 |
| 2023 Deriv | motivo | TRAIL | 25 | 0 | 0 | 0 | 0,00 | 1.046,02 | 73,50 | 972,52 |
| 2023 Deriv | motivo | prazo | 3 | 1 | 0 | 0 | -23,00 | 37,54 | 6,50 | 31,04 |
| 2021 T4 Deriv | regime | alta | 2 | 2 | 1 | 0 | -98,98 | -91,18 | 7,80 | -98,98 |
| 2021 T4 Deriv | regime | baixa | 17 | 8 | 5 | 1 | -395,27 | 209,44 | 54,81 | 154,63 |
| 2021 T4 Deriv | regime | misto | 4 | 4 | 3 | 0 | -197,16 | -183,36 | 13,80 | -197,16 |
| 2021 Tickmill | regime | alta | 23 | 16 | 11 | 1 | -737,46 | -355,82 | 70,15 | -425,97 |
| 2021 Tickmill | regime | baixa | 54 | 27 | 19 | 3 | -1.260,62 | 238,86 | 168,00 | 70,86 |
| 2021 Tickmill | regime | misto | 13 | 10 | 7 | 0 | -472,75 | -262,34 | 42,55 | -304,89 |
| 2022 Deriv | regime | alta | 17 | 11 | 8 | 1 | -440,69 | -54,73 | 39,54 | -94,27 |
| 2022 Deriv | regime | baixa | 45 | 21 | 14 | 0 | -938,37 | 245,68 | 91,48 | 154,20 |
| 2022 Deriv | regime | misto | 16 | 9 | 5 | 0 | -437,19 | -39,44 | 33,93 | -73,37 |
| 2023 Deriv | regime | alta | 32 | 16 | 8 | 3 | -771,00 | 67,75 | 93,76 | -26,01 |
| 2023 Deriv | regime | baixa | 32 | 17 | 9 | 1 | -811,00 | -54,23 | 88,34 | -142,57 |
| 2023 Deriv | regime | misto | 10 | 7 | 5 | 1 | -310,62 | -114,41 | 27,92 | -142,33 |
| 2021 T4 Deriv | faixa | não voltou | 12 | 8 | 4 | 0 | -394,87 | -99,77 | 38,15 | -137,92 |
| 2021 T4 Deriv | faixa | voltou | 11 | 6 | 5 | 1 | -296,54 | 34,67 | 38,26 | -3,59 |
| 2021 Tickmill | faixa | não voltou | 47 | 22 | 12 | 1 | -979,65 | 461,46 | 142,19 | 319,27 |
| 2021 Tickmill | faixa | voltou | 43 | 31 | 25 | 3 | -1.491,18 | -840,76 | 138,51 | -979,27 |
| 2022 Deriv | faixa | não voltou | 41 | 22 | 13 | 1 | -884,54 | 138,01 | 85,99 | 52,02 |
| 2022 Deriv | faixa | voltou | 37 | 19 | 14 | 0 | -931,71 | 13,50 | 78,96 | -65,46 |
| 2023 Deriv | faixa | não voltou | 39 | 17 | 7 | 0 | -813,72 | 442,14 | 109,32 | 332,82 |
| 2023 Deriv | faixa | voltou | 35 | 23 | 15 | 5 | -1.078,90 | -543,03 | 100,70 | -643,73 |
| 2021 T4 Deriv | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -49,58 | -45,88 | 3,70 | -49,58 |
| 2021 T4 Deriv | aberta_15m | não voltou | 12 | 8 | 4 | 0 | -394,87 | -99,77 | 38,15 | -137,92 |
| 2021 T4 Deriv | aberta_15m | voltou | 10 | 5 | 4 | 0 | -246,96 | 80,55 | 34,56 | 45,99 |
| 2021 Tickmill | aberta_15m | já encerrada | 3 | 3 | 3 | 3 | -143,81 | -132,61 | 11,20 | -143,81 |
| 2021 Tickmill | aberta_15m | não voltou | 46 | 21 | 11 | 0 | -931,29 | 505,92 | 138,29 | 367,63 |
| 2021 Tickmill | aberta_15m | voltou | 41 | 29 | 23 | 1 | -1.395,73 | -752,61 | 131,21 | -883,82 |
| 2022 Deriv | aberta_15m | não voltou | 41 | 22 | 13 | 1 | -884,54 | 138,01 | 85,99 | 52,02 |
| 2022 Deriv | aberta_15m | voltou | 37 | 19 | 14 | 0 | -931,71 | 13,50 | 78,96 | -65,46 |
| 2023 Deriv | aberta_15m | já encerrada | 4 | 4 | 4 | 4 | -190,43 | -178,93 | 11,50 | -190,43 |
| 2023 Deriv | aberta_15m | não voltou | 39 | 17 | 7 | 0 | -813,72 | 442,14 | 109,32 | 332,82 |
| 2023 Deriv | aberta_15m | voltou | 31 | 19 | 11 | 1 | -888,47 | -364,10 | 89,20 | -453,30 |

### C

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 12 | 8 | 7 | 2 | -391,38 | -147,18 | 39,93 | -187,11 |
| 2021 Tickmill | total | todas | 44 | 24 | 19 | 7 | -1.128,35 | -287,34 | 143,34 | -430,68 |
| 2022 Deriv | total | todas | 42 | 23 | 18 | 1 | -1.016,75 | -221,60 | 89,11 | -310,71 |
| 2023 Deriv | total | todas | 49 | 21 | 18 | 0 | -1.008,56 | 34,95 | 144,99 | -110,04 |
| 2021 T4 Deriv | motivo | SL | 8 | 8 | 7 | 2 | -391,38 | -363,48 | 27,90 | -391,38 |
| 2021 T4 Deriv | motivo | TP | 1 | 0 | 0 | 0 | 0,00 | 82,62 | 2,43 | 80,19 |
| 2021 T4 Deriv | motivo | TRAIL | 3 | 0 | 0 | 0 | 0,00 | 133,68 | 9,60 | 124,08 |
| 2021 Tickmill | motivo | SL | 23 | 23 | 19 | 7 | -1.119,39 | -1.039,79 | 79,60 | -1.119,39 |
| 2021 Tickmill | motivo | TP | 2 | 0 | 0 | 0 | 0,00 | 166,09 | 6,84 | 159,25 |
| 2021 Tickmill | motivo | TRAIL | 15 | 0 | 0 | 0 | 0,00 | 478,52 | 45,40 | 433,12 |
| 2021 Tickmill | motivo | prazo | 4 | 1 | 0 | 0 | -8,96 | 107,84 | 11,50 | 96,34 |
| 2022 Deriv | motivo | SL | 21 | 21 | 16 | 1 | -1.009,46 | -963,26 | 46,20 | -1.009,46 |
| 2022 Deriv | motivo | TP | 2 | 0 | 0 | 0 | 0,00 | 161,59 | 4,41 | 157,18 |
| 2022 Deriv | motivo | TRAIL | 17 | 0 | 0 | 0 | 0,00 | 584,76 | 35,90 | 548,86 |
| 2022 Deriv | motivo | prazo | 2 | 2 | 2 | 0 | -7,29 | -4,69 | 2,60 | -7,29 |
| 2023 Deriv | motivo | SL | 20 | 20 | 18 | 0 | -979,96 | -919,96 | 60,00 | -979,96 |
| 2023 Deriv | motivo | TP | 1 | 0 | 0 | 0 | 0,00 | 84,46 | 3,69 | 80,77 |
| 2023 Deriv | motivo | TRAIL | 27 | 0 | 0 | 0 | 0,00 | 897,05 | 79,30 | 817,75 |
| 2023 Deriv | motivo | prazo | 1 | 1 | 0 | 0 | -28,60 | -26,60 | 2,00 | -28,60 |
| 2021 T4 Deriv | regime | alta | 1 | 1 | 0 | 0 | -49,20 | -45,20 | 4,00 | -49,20 |
| 2021 T4 Deriv | regime | baixa | 10 | 6 | 6 | 2 | -292,23 | -56,53 | 31,43 | -87,96 |
| 2021 T4 Deriv | regime | misto | 1 | 1 | 1 | 0 | -49,95 | -45,45 | 4,50 | -49,95 |
| 2021 Tickmill | regime | alta | 12 | 6 | 4 | 2 | -289,72 | -69,09 | 33,70 | -102,79 |
| 2021 Tickmill | regime | baixa | 25 | 15 | 13 | 5 | -691,89 | -221,82 | 83,74 | -305,56 |
| 2021 Tickmill | regime | misto | 7 | 3 | 2 | 0 | -146,74 | 3,57 | 25,90 | -22,33 |
| 2022 Deriv | regime | alta | 10 | 6 | 6 | 1 | -241,09 | -51,04 | 21,38 | -72,42 |
| 2022 Deriv | regime | baixa | 23 | 11 | 9 | 0 | -490,72 | 21,93 | 47,73 | -25,80 |
| 2022 Deriv | regime | misto | 9 | 6 | 3 | 0 | -284,94 | -192,49 | 20,00 | -212,49 |
| 2023 Deriv | regime | alta | 19 | 7 | 5 | 0 | -343,82 | 94,90 | 56,69 | 38,21 |
| 2023 Deriv | regime | baixa | 21 | 8 | 7 | 0 | -369,76 | 89,19 | 60,10 | 29,09 |
| 2023 Deriv | regime | misto | 9 | 6 | 6 | 0 | -294,98 | -149,14 | 28,20 | -177,34 |
| 2021 T4 Deriv | faixa | não voltou | 9 | 5 | 4 | 1 | -244,39 | -11,79 | 28,33 | -40,12 |
| 2021 T4 Deriv | faixa | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | faixa | não voltou | 30 | 13 | 8 | 4 | -592,42 | 123,83 | 94,74 | 29,09 |
| 2021 Tickmill | faixa | voltou | 14 | 11 | 11 | 3 | -535,93 | -411,17 | 48,60 | -459,77 |
| 2022 Deriv | faixa | não voltou | 26 | 11 | 10 | 1 | -437,88 | 181,89 | 56,31 | 125,58 |
| 2022 Deriv | faixa | voltou | 16 | 12 | 8 | 0 | -578,87 | -403,49 | 32,80 | -436,29 |
| 2023 Deriv | faixa | não voltou | 32 | 10 | 7 | 0 | -469,73 | 331,73 | 97,99 | 233,74 |
| 2023 Deriv | faixa | voltou | 17 | 11 | 11 | 0 | -538,83 | -296,78 | 47,00 | -343,78 |
| 2021 T4 Deriv | aberta_15m | não voltou | 9 | 5 | 4 | 1 | -244,39 | -11,79 | 28,33 | -40,12 |
| 2021 T4 Deriv | aberta_15m | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -49,60 | -45,60 | 4,00 | -49,60 |
| 2021 Tickmill | aberta_15m | não voltou | 29 | 12 | 7 | 3 | -542,82 | 169,43 | 90,74 | 78,69 |
| 2021 Tickmill | aberta_15m | voltou | 14 | 11 | 11 | 3 | -535,93 | -411,17 | 48,60 | -459,77 |
| 2022 Deriv | aberta_15m | não voltou | 26 | 11 | 10 | 1 | -437,88 | 181,89 | 56,31 | 125,58 |
| 2022 Deriv | aberta_15m | voltou | 16 | 12 | 8 | 0 | -578,87 | -403,49 | 32,80 | -436,29 |
| 2023 Deriv | aberta_15m | não voltou | 32 | 10 | 7 | 0 | -469,73 | 331,73 | 97,99 | 233,74 |
| 2023 Deriv | aberta_15m | voltou | 17 | 11 | 11 | 0 | -538,83 | -296,78 | 47,00 | -343,78 |

### D

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 12 | 9 | 7 | 2 | -439,02 | -224,94 | 39,73 | -264,67 |
| 2021 Tickmill | total | todas | 44 | 27 | 19 | 7 | -1.241,80 | -268,45 | 143,66 | -412,11 |
| 2022 Deriv | total | todas | 42 | 28 | 18 | 1 | -1.190,44 | -325,47 | 88,30 | -413,77 |
| 2023 Deriv | total | todas | 49 | 28 | 18 | 0 | -1.351,37 | 110,46 | 142,56 | -32,10 |
| 2021 T4 Deriv | motivo | SL | 9 | 9 | 7 | 2 | -439,02 | -407,92 | 31,10 | -439,02 |
| 2021 T4 Deriv | motivo | TP | 1 | 0 | 0 | 0 | 0,00 | 82,62 | 2,43 | 80,19 |
| 2021 T4 Deriv | motivo | TRAIL | 2 | 0 | 0 | 0 | 0,00 | 100,36 | 6,20 | 94,16 |
| 2021 Tickmill | motivo | SL | 25 | 25 | 19 | 7 | -1.224,29 | -1.136,89 | 87,40 | -1.224,29 |
| 2021 Tickmill | motivo | TP | 4 | 0 | 0 | 0 | 0,00 | 334,01 | 12,06 | 321,95 |
| 2021 Tickmill | motivo | TRAIL | 6 | 0 | 0 | 0 | 0,00 | 323,96 | 21,00 | 302,96 |
| 2021 Tickmill | motivo | prazo | 9 | 2 | 0 | 0 | -17,51 | 210,47 | 23,20 | 187,27 |
| 2022 Deriv | motivo | SL | 24 | 24 | 16 | 1 | -1.152,85 | -1.098,35 | 54,50 | -1.152,85 |
| 2022 Deriv | motivo | TP | 5 | 0 | 0 | 0 | 0,00 | 406,33 | 10,80 | 395,53 |
| 2022 Deriv | motivo | TRAIL | 6 | 0 | 0 | 0 | 0,00 | 318,94 | 11,50 | 307,44 |
| 2022 Deriv | motivo | prazo | 7 | 4 | 2 | 0 | -37,59 | 47,61 | 11,50 | 36,11 |
| 2023 Deriv | motivo | SL | 27 | 27 | 18 | 0 | -1.322,77 | -1.241,07 | 81,70 | -1.322,77 |
| 2023 Deriv | motivo | TP | 10 | 0 | 0 | 0 | 0,00 | 838,75 | 29,16 | 809,59 |
| 2023 Deriv | motivo | TRAIL | 9 | 0 | 0 | 0 | 0,00 | 429,62 | 25,90 | 403,72 |
| 2023 Deriv | motivo | prazo | 3 | 1 | 0 | 0 | -28,60 | 83,16 | 5,80 | 77,36 |
| 2021 T4 Deriv | regime | alta | 1 | 1 | 0 | 0 | -47,97 | -44,07 | 3,90 | -47,97 |
| 2021 T4 Deriv | regime | baixa | 10 | 7 | 6 | 2 | -342,21 | -136,43 | 31,43 | -167,86 |
| 2021 T4 Deriv | regime | misto | 1 | 1 | 1 | 0 | -48,84 | -44,44 | 4,40 | -48,84 |
| 2021 Tickmill | regime | alta | 12 | 7 | 4 | 2 | -301,57 | -47,71 | 33,65 | -81,36 |
| 2021 Tickmill | regime | baixa | 25 | 16 | 13 | 5 | -741,89 | -200,18 | 83,61 | -283,79 |
| 2021 Tickmill | regime | misto | 7 | 4 | 2 | 0 | -198,34 | -20,56 | 26,40 | -46,96 |
| 2022 Deriv | regime | alta | 10 | 7 | 6 | 1 | -286,95 | -113,28 | 21,28 | -134,56 |
| 2022 Deriv | regime | baixa | 23 | 13 | 9 | 0 | -563,65 | 58,09 | 47,02 | 11,07 |
| 2022 Deriv | regime | misto | 9 | 8 | 3 | 0 | -339,84 | -270,28 | 20,00 | -290,28 |
| 2023 Deriv | regime | alta | 19 | 10 | 5 | 0 | -490,18 | 134,92 | 55,55 | 79,37 |
| 2023 Deriv | regime | baixa | 21 | 12 | 7 | 0 | -566,57 | 64,89 | 59,10 | 5,79 |
| 2023 Deriv | regime | misto | 9 | 6 | 6 | 0 | -294,62 | -89,35 | 27,91 | -117,26 |
| 2021 T4 Deriv | faixa | não voltou | 9 | 6 | 4 | 1 | -292,03 | -89,55 | 28,13 | -117,68 |
| 2021 T4 Deriv | faixa | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | faixa | não voltou | 30 | 15 | 8 | 4 | -655,21 | 213,94 | 94,86 | 119,08 |
| 2021 Tickmill | faixa | voltou | 14 | 12 | 11 | 3 | -586,59 | -482,39 | 48,80 | -531,19 |
| 2022 Deriv | faixa | não voltou | 26 | 15 | 10 | 1 | -587,57 | 129,19 | 55,50 | 73,69 |
| 2022 Deriv | faixa | voltou | 16 | 13 | 8 | 0 | -602,87 | -454,66 | 32,80 | -487,46 |
| 2023 Deriv | faixa | não voltou | 32 | 14 | 7 | 0 | -665,90 | 561,45 | 95,58 | 465,87 |
| 2023 Deriv | faixa | voltou | 17 | 14 | 11 | 0 | -685,47 | -450,99 | 46,98 | -497,97 |
| 2021 T4 Deriv | aberta_15m | não voltou | 9 | 6 | 4 | 1 | -292,03 | -89,55 | 28,13 | -117,68 |
| 2021 T4 Deriv | aberta_15m | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -49,60 | -45,60 | 4,00 | -49,60 |
| 2021 Tickmill | aberta_15m | não voltou | 29 | 14 | 7 | 3 | -605,61 | 259,54 | 90,86 | 168,68 |
| 2021 Tickmill | aberta_15m | voltou | 14 | 12 | 11 | 3 | -586,59 | -482,39 | 48,80 | -531,19 |
| 2022 Deriv | aberta_15m | não voltou | 26 | 15 | 10 | 1 | -587,57 | 129,19 | 55,50 | 73,69 |
| 2022 Deriv | aberta_15m | voltou | 16 | 13 | 8 | 0 | -602,87 | -454,66 | 32,80 | -487,46 |
| 2023 Deriv | aberta_15m | não voltou | 32 | 14 | 7 | 0 | -665,90 | 561,45 | 95,58 | 465,87 |
| 2023 Deriv | aberta_15m | voltou | 17 | 14 | 11 | 0 | -685,47 | -450,99 | 46,98 | -497,97 |

### E

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 12 | 9 | 7 | 2 | -439,02 | -233,74 | 39,73 | -273,47 |
| 2021 Tickmill | total | todas | 44 | 26 | 19 | 7 | -1.238,48 | -248,87 | 143,89 | -392,76 |
| 2022 Deriv | total | todas | 42 | 25 | 18 | 1 | -1.114,67 | -235,17 | 88,30 | -323,47 |
| 2023 Deriv | total | todas | 49 | 26 | 18 | 0 | -1.244,63 | 60,39 | 142,05 | -81,66 |
| 2021 T4 Deriv | motivo | SL | 9 | 9 | 7 | 2 | -439,02 | -407,92 | 31,10 | -439,02 |
| 2021 T4 Deriv | motivo | TP | 1 | 0 | 0 | 0 | 0,00 | 82,62 | 2,43 | 80,19 |
| 2021 T4 Deriv | motivo | TRAIL | 1 | 0 | 0 | 0 | 0,00 | 42,60 | 3,00 | 39,60 |
| 2021 T4 Deriv | motivo | prazo | 1 | 0 | 0 | 0 | 0,00 | 48,96 | 3,20 | 45,76 |
| 2021 Tickmill | motivo | SL | 25 | 25 | 19 | 7 | -1.229,52 | -1.141,72 | 87,80 | -1.229,52 |
| 2021 Tickmill | motivo | TP | 5 | 0 | 0 | 0 | 0,00 | 417,44 | 14,49 | 402,95 |
| 2021 Tickmill | motivo | TRAIL | 6 | 0 | 0 | 0 | 0,00 | 224,59 | 19,10 | 205,49 |
| 2021 Tickmill | motivo | prazo | 8 | 1 | 0 | 0 | -8,96 | 250,82 | 22,50 | 228,32 |
| 2022 Deriv | motivo | SL | 23 | 23 | 16 | 1 | -1.107,38 | -1.054,88 | 52,50 | -1.107,38 |
| 2022 Deriv | motivo | TP | 5 | 0 | 0 | 0 | 0,00 | 408,19 | 11,70 | 396,49 |
| 2022 Deriv | motivo | TRAIL | 10 | 0 | 0 | 0 | 0,00 | 363,91 | 17,70 | 346,21 |
| 2022 Deriv | motivo | prazo | 4 | 2 | 2 | 0 | -7,29 | 47,61 | 6,40 | 41,21 |
| 2023 Deriv | motivo | SL | 25 | 25 | 18 | 0 | -1.216,03 | -1.141,33 | 74,70 | -1.216,03 |
| 2023 Deriv | motivo | TP | 8 | 0 | 0 | 0 | 0,00 | 663,99 | 22,95 | 641,04 |
| 2023 Deriv | motivo | TRAIL | 14 | 0 | 0 | 0 | 0,00 | 528,49 | 41,00 | 487,49 |
| 2023 Deriv | motivo | prazo | 2 | 1 | 0 | 0 | -28,60 | 9,24 | 3,40 | 5,84 |
| 2021 T4 Deriv | regime | alta | 1 | 1 | 0 | 0 | -47,97 | -44,07 | 3,90 | -47,97 |
| 2021 T4 Deriv | regime | baixa | 10 | 7 | 6 | 2 | -342,21 | -145,23 | 31,43 | -176,66 |
| 2021 T4 Deriv | regime | misto | 1 | 1 | 1 | 0 | -48,84 | -44,44 | 4,40 | -48,84 |
| 2021 Tickmill | regime | alta | 12 | 6 | 4 | 2 | -293,02 | -3,48 | 33,75 | -37,23 |
| 2021 Tickmill | regime | baixa | 25 | 16 | 13 | 5 | -747,12 | -221,50 | 84,01 | -305,51 |
| 2021 Tickmill | regime | misto | 7 | 4 | 2 | 0 | -198,34 | -23,89 | 26,13 | -50,02 |
| 2022 Deriv | regime | alta | 10 | 7 | 6 | 1 | -290,41 | -122,23 | 21,38 | -143,61 |
| 2022 Deriv | regime | baixa | 23 | 11 | 9 | 0 | -490,72 | 128,78 | 46,92 | 81,86 |
| 2022 Deriv | regime | misto | 9 | 7 | 3 | 0 | -333,54 | -241,72 | 20,00 | -261,72 |
| 2023 Deriv | regime | alta | 19 | 9 | 5 | 0 | -439,14 | 180,27 | 55,23 | 125,04 |
| 2023 Deriv | regime | baixa | 21 | 11 | 7 | 0 | -513,75 | 33,33 | 58,82 | -25,49 |
| 2023 Deriv | regime | misto | 9 | 6 | 6 | 0 | -291,74 | -153,21 | 28,00 | -181,21 |
| 2021 T4 Deriv | faixa | não voltou | 9 | 6 | 4 | 1 | -292,03 | -98,35 | 28,13 | -126,48 |
| 2021 T4 Deriv | faixa | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | faixa | não voltou | 30 | 14 | 8 | 4 | -646,66 | 238,35 | 94,69 | 143,66 |
| 2021 Tickmill | faixa | voltou | 14 | 12 | 11 | 3 | -591,82 | -487,22 | 49,20 | -536,42 |
| 2022 Deriv | faixa | não voltou | 26 | 13 | 10 | 1 | -535,80 | 172,27 | 55,76 | 116,51 |
| 2022 Deriv | faixa | voltou | 16 | 12 | 8 | 0 | -578,87 | -407,44 | 32,54 | -439,98 |
| 2023 Deriv | faixa | não voltou | 32 | 13 | 7 | 0 | -612,14 | 503,26 | 95,25 | 408,01 |
| 2023 Deriv | faixa | voltou | 17 | 13 | 11 | 0 | -632,49 | -442,87 | 46,80 | -489,67 |
| 2021 T4 Deriv | aberta_15m | não voltou | 9 | 6 | 4 | 1 | -292,03 | -98,35 | 28,13 | -126,48 |
| 2021 T4 Deriv | aberta_15m | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -49,60 | -45,60 | 4,00 | -49,60 |
| 2021 Tickmill | aberta_15m | não voltou | 29 | 13 | 7 | 3 | -597,06 | 283,95 | 90,69 | 193,26 |
| 2021 Tickmill | aberta_15m | voltou | 14 | 12 | 11 | 3 | -591,82 | -487,22 | 49,20 | -536,42 |
| 2022 Deriv | aberta_15m | não voltou | 26 | 13 | 10 | 1 | -535,80 | 172,27 | 55,76 | 116,51 |
| 2022 Deriv | aberta_15m | voltou | 16 | 12 | 8 | 0 | -578,87 | -407,44 | 32,54 | -439,98 |
| 2023 Deriv | aberta_15m | não voltou | 32 | 13 | 7 | 0 | -612,14 | 503,26 | 95,25 | 408,01 |
| 2023 Deriv | aberta_15m | voltou | 17 | 13 | 11 | 0 | -632,49 | -442,87 | 46,80 | -489,67 |

### F

| Histórico | Grupo | Classe | N | Perdas | Perdas sem 0,5R | Perdas em até 30 min | Soma das perdas | Bruto | Custos | Líquido |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 T4 Deriv | total | todas | 12 | 9 | 7 | 2 | -439,02 | -224,94 | 39,73 | -264,67 |
| 2021 Tickmill | total | todas | 44 | 26 | 19 | 7 | -1.231,39 | -275,72 | 143,56 | -419,28 |
| 2022 Deriv | total | todas | 42 | 25 | 18 | 1 | -1.114,67 | -199,60 | 88,56 | -288,16 |
| 2023 Deriv | total | todas | 49 | 26 | 18 | 0 | -1.245,73 | 88,80 | 142,53 | -53,73 |
| 2021 T4 Deriv | motivo | SL | 9 | 9 | 7 | 2 | -439,02 | -407,92 | 31,10 | -439,02 |
| 2021 T4 Deriv | motivo | TP | 1 | 0 | 0 | 0 | 0,00 | 82,62 | 2,43 | 80,19 |
| 2021 T4 Deriv | motivo | TRAIL | 2 | 0 | 0 | 0 | 0,00 | 100,36 | 6,20 | 94,16 |
| 2021 Tickmill | motivo | SL | 25 | 25 | 19 | 7 | -1.222,43 | -1.135,13 | 87,30 | -1.222,43 |
| 2021 Tickmill | motivo | TP | 4 | 0 | 0 | 0 | 0,00 | 334,01 | 12,06 | 321,95 |
| 2021 Tickmill | motivo | TRAIL | 8 | 0 | 0 | 0 | 0,00 | 323,72 | 24,90 | 298,82 |
| 2021 Tickmill | motivo | prazo | 7 | 1 | 0 | 0 | -8,96 | 201,68 | 19,30 | 182,38 |
| 2022 Deriv | motivo | SL | 23 | 23 | 16 | 1 | -1.107,38 | -1.054,88 | 52,50 | -1.107,38 |
| 2022 Deriv | motivo | TP | 4 | 0 | 0 | 0 | 0,00 | 326,81 | 9,36 | 317,45 |
| 2022 Deriv | motivo | TRAIL | 11 | 0 | 0 | 0 | 0,00 | 480,86 | 20,30 | 460,56 |
| 2022 Deriv | motivo | prazo | 4 | 2 | 2 | 0 | -7,29 | 47,61 | 6,40 | 41,21 |
| 2023 Deriv | motivo | SL | 25 | 25 | 18 | 0 | -1.217,13 | -1.142,33 | 74,80 | -1.217,13 |
| 2023 Deriv | motivo | TP | 7 | 0 | 0 | 0 | 0,00 | 586,63 | 21,33 | 565,30 |
| 2023 Deriv | motivo | TRAIL | 15 | 0 | 0 | 0 | 0,00 | 635,26 | 43,00 | 592,26 |
| 2023 Deriv | motivo | prazo | 2 | 1 | 0 | 0 | -28,60 | 9,24 | 3,40 | 5,84 |
| 2021 T4 Deriv | regime | alta | 1 | 1 | 0 | 0 | -47,97 | -44,07 | 3,90 | -47,97 |
| 2021 T4 Deriv | regime | baixa | 10 | 7 | 6 | 2 | -342,21 | -136,43 | 31,43 | -167,86 |
| 2021 T4 Deriv | regime | misto | 1 | 1 | 1 | 0 | -48,84 | -44,44 | 4,40 | -48,84 |
| 2021 Tickmill | regime | alta | 12 | 6 | 4 | 2 | -291,16 | 10,51 | 33,55 | -23,04 |
| 2021 Tickmill | regime | baixa | 25 | 16 | 13 | 5 | -741,89 | -226,43 | 83,61 | -310,04 |
| 2021 Tickmill | regime | misto | 7 | 4 | 2 | 0 | -198,34 | -59,80 | 26,40 | -86,20 |
| 2022 Deriv | regime | alta | 10 | 7 | 6 | 1 | -290,41 | -109,84 | 21,38 | -131,22 |
| 2022 Deriv | regime | baixa | 23 | 11 | 9 | 0 | -490,72 | 138,10 | 47,18 | 90,92 |
| 2022 Deriv | regime | misto | 9 | 7 | 3 | 0 | -333,54 | -227,86 | 20,00 | -247,86 |
| 2023 Deriv | regime | alta | 19 | 9 | 5 | 0 | -439,14 | 160,99 | 55,61 | 105,38 |
| 2023 Deriv | regime | baixa | 21 | 11 | 7 | 0 | -513,75 | 74,91 | 58,82 | 16,09 |
| 2023 Deriv | regime | misto | 9 | 6 | 6 | 0 | -292,84 | -147,10 | 28,10 | -175,20 |
| 2021 T4 Deriv | faixa | não voltou | 9 | 6 | 4 | 1 | -292,03 | -89,55 | 28,13 | -117,68 |
| 2021 T4 Deriv | faixa | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | faixa | não voltou | 30 | 14 | 8 | 4 | -644,80 | 206,67 | 94,76 | 111,91 |
| 2021 Tickmill | faixa | voltou | 14 | 12 | 11 | 3 | -586,59 | -482,39 | 48,80 | -531,19 |
| 2022 Deriv | faixa | não voltou | 26 | 13 | 10 | 1 | -535,80 | 221,31 | 55,76 | 165,55 |
| 2022 Deriv | faixa | voltou | 16 | 12 | 8 | 0 | -578,87 | -420,91 | 32,80 | -453,71 |
| 2023 Deriv | faixa | não voltou | 32 | 13 | 7 | 0 | -613,24 | 506,62 | 95,73 | 410,89 |
| 2023 Deriv | faixa | voltou | 17 | 13 | 11 | 0 | -632,49 | -417,82 | 46,80 | -464,62 |
| 2021 T4 Deriv | aberta_15m | não voltou | 9 | 6 | 4 | 1 | -292,03 | -89,55 | 28,13 | -117,68 |
| 2021 T4 Deriv | aberta_15m | voltou | 3 | 3 | 3 | 1 | -146,99 | -135,39 | 11,60 | -146,99 |
| 2021 Tickmill | aberta_15m | já encerrada | 1 | 1 | 1 | 1 | -49,60 | -45,60 | 4,00 | -49,60 |
| 2021 Tickmill | aberta_15m | não voltou | 29 | 13 | 7 | 3 | -595,20 | 252,27 | 90,76 | 161,51 |
| 2021 Tickmill | aberta_15m | voltou | 14 | 12 | 11 | 3 | -586,59 | -482,39 | 48,80 | -531,19 |
| 2022 Deriv | aberta_15m | não voltou | 26 | 13 | 10 | 1 | -535,80 | 221,31 | 55,76 | 165,55 |
| 2022 Deriv | aberta_15m | voltou | 16 | 12 | 8 | 0 | -578,87 | -420,91 | 32,80 | -453,71 |
| 2023 Deriv | aberta_15m | não voltou | 32 | 13 | 7 | 0 | -613,24 | 506,62 | 95,73 | 410,89 |
| 2023 Deriv | aberta_15m | voltou | 17 | 13 | 11 | 0 | -632,49 | -417,82 | 46,80 | -464,62 |

## Cenários · Deriv 2022–26

| Regra | Base | Altos | Extremos | Base + 1 min | Base + 5 min | Extremos + 5 min |
| --- | --- | --- | --- | --- | --- | --- |
| B4 | -751,56 | -1.344,96 | -2.408,88 | 704,47 | -816,55 | -2.547,43 |
| A | 406,11 | 117,12 | -325,72 | 501,50 | 490,76 | -383,81 |
| B | 1.274,80 | 257,97 | -397,79 | 1.226,35 | 1.349,22 | -748,69 |
| C | 221,74 | 87,85 | -208,75 | 123,28 | 552,11 | -626,60 |
| D | 744,27 | 146,64 | -271,96 | 853,19 | 864,83 | -747,20 |
| E | 368,74 | 265,01 | -131,17 | 595,08 | 498,47 | -678,47 |
| F | 514,41 | Sem entradas | Sem entradas | 688,45 | 591,11 | Sem entradas |

## Deriv 2022–26 · Base

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 542 | 1.540,18 | -751,56 | 0,00 | 9,41% | 17,71% | 6 | Em aberto | 77,49% | 26,87% |
| A | Confirmação + amplitude | 157 | 456,07 | 406,11 | 1.157,67 | 4,71% | 6,23% | 6 | 1.575,9 | 25,06% | 10,25% |
| B | Espera 1 min + amplitude | 364 | 1.067,09 | 1.274,80 | 2.026,36 | 7,21% | 8,60% | 6 | 1.178,1 | 9,74% | 12,39% |
| C | Confirmação + trailing 0,75R | 229 | 653,17 | 221,74 | 973,30 | 4,90% | 7,11% | 4 | 1.671,6 | 38,82% | 12,36% |
| D | Confirmação + trailing 1,25R | 229 | 648,16 | 744,27 | 1.495,83 | 4,81% | 8,23% | 8 | 1.495,2 | 20,14% | 13,13% |
| E | Confirmação + trailing amplo | 229 | 646,43 | 368,74 | 1.120,30 | 5,06% | 8,26% | 6 | 1.631,2 | 33,18% | 14,01% |
| F | Confirmação + spread até 1 pip | 229 | 648,74 | 514,41 | 1.265,97 | 4,97% | 8,12% | 6 | 1.575,0 | 26,79% | 13,14% |

| Regra | 2022 | 2023 | 2024 | 2025 | 2026 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | -698,42 | -578,38 | -457,01 | 209,07 | 773,18 | -1.184,75 | -1.524,74 | -52,64 |
| A | -259,37 | 48,24 | -14,13 | 227,50 | 403,87 | -10,03 | 2,24 | -51,80 |
| B | -13,44 | -310,91 | 185,23 | 980,42 | 433,50 | 837,76 | 294,38 | -52,92 |
| C | -310,71 | -110,04 | 168,10 | -152,64 | 627,03 | -196,97 | -405,29 | -52,40 |
| D | -413,77 | -32,10 | 233,22 | 152,72 | 804,20 | 312,39 | -59,93 | -53,64 |
| E | -323,47 | -81,66 | 8,34 | 75,11 | 690,42 | -53,68 | -321,68 | -52,40 |
| F | -288,16 | -53,73 | 19,84 | 114,88 | 721,58 | 92,32 | -207,17 | -52,40 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 116 | 201 | 225 | 788,62 | 1.540,18 | 0,00 | -751,56 | -2,87 |
| A | 79 | 78 | 0 | 862,18 | 456,07 | 0,00 | 406,11 | 5,30 |
| B | 186 | 177 | 0 | 2.341,89 | 1.067,09 | 0,00 | 1.274,80 | 7,15 |
| C | 130 | 99 | 0 | 874,91 | 653,17 | 0,00 | 221,74 | 1,98 |
| D | 108 | 121 | 0 | 1.392,43 | 648,16 | 0,00 | 744,27 | 6,62 |
| E | 116 | 113 | 0 | 1.015,17 | 646,43 | 0,00 | 368,74 | 3,30 |
| F | 116 | 113 | 0 | 1.163,15 | 648,74 | 0,00 | 514,41 | 4,60 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 542 | 542 | -751,56 | -751,56 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 229 | 157 | 514,41 | 406,11 | -108,30 | -192,67 | -1,90 | -2,90 |
| B | F | 542 | 364 | 979,31 | 1.274,80 | 295,49 | -493,61 | -3,63 | -6,08 |
| C | A | 229 | 229 | 514,41 | 221,74 | -292,67 | 4,43 | -1,02 | -0,78 |
| D | A | 229 | 229 | 514,41 | 744,27 | 229,86 | -0,58 | 0,11 | -0,01 |
| E | A | 229 | 229 | 514,41 | 368,74 | -145,67 | -2,31 | 0,14 | 0,86 |
| F | A | 229 | 229 | 514,41 | 514,41 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 185 | 39 | 69 | 543,18 | -409,35 | -52,20 | -4,58 |
| regime | baixa | 277 | 59 | 100 | 769,98 | -230,58 | -52,00 | -1,72 |
| regime | misto | 80 | 18 | 32 | 227,02 | -111,63 | -52,64 | -2,89 |
| vol | alta | 24 | 3 | 14 | 32,72 | -270,28 | -52,00 | -23,74 |
| vol | baixa | 303 | 56 | 121 | 982,32 | -1.502,18 | -52,64 | -10,25 |
| vol | normal | 215 | 57 | 66 | 525,14 | 1.020,90 | -51,81 | 9,78 |
| motivo | BE | 225 | 0 | 0 | 659,60 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 194 | 0 | 194 | 563,10 | -9.390,45 | -52,64 | -100,00 |
| motivo | TP | 102 | 102 | 0 | 274,68 | 8.206,76 | 70,72 | 165,65 |
| motivo | prazo | 21 | 14 | 7 | 42,80 | 432,13 | -38,28 | 42,79 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 53 | 28 | 25 | 155,89 | 269,35 | -50,83 | 10,41 |
| regime | baixa | 75 | 38 | 37 | 213,91 | 168,67 | -51,80 | 4,61 |
| regime | misto | 29 | 13 | 16 | 86,27 | -31,91 | -50,40 | -2,25 |
| vol | alta | 8 | 2 | 6 | 12,07 | -132,69 | -50,83 | -34,52 |
| vol | baixa | 95 | 44 | 51 | 309,46 | -84,41 | -51,80 | -1,82 |
| vol | normal | 54 | 33 | 21 | 134,54 | 623,21 | -50,24 | 23,68 |
| motivo | SL | 72 | 0 | 72 | 209,40 | -3.519,58 | -51,80 | -100,08 |
| motivo | TP | 20 | 20 | 0 | 59,67 | 1.628,47 | 78,39 | 165,56 |
| motivo | TRAIL | 52 | 52 | 0 | 153,30 | 2.190,03 | 24,60 | 86,43 |
| motivo | prazo | 13 | 7 | 6 | 33,70 | 107,19 | -33,84 | 17,06 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 121 | 64 | 57 | 376,76 | 834,46 | -52,92 | 14,07 |
| regime | baixa | 187 | 94 | 92 | 530,36 | 283,95 | -52,44 | 3,10 |
| regime | misto | 56 | 28 | 28 | 159,97 | 156,39 | -52,80 | 5,69 |
| vol | alta | 16 | 5 | 11 | 23,17 | -183,96 | -50,83 | -23,86 |
| vol | baixa | 216 | 105 | 111 | 709,97 | 107,37 | -52,92 | 1,01 |
| vol | normal | 132 | 76 | 55 | 333,95 | 1.351,39 | -51,84 | 20,91 |
| motivo | SL | 165 | 0 | 165 | 493,80 | -8.078,54 | -52,92 | -100,03 |
| motivo | TP | 52 | 52 | 0 | 147,69 | 4.254,74 | 76,16 | 165,66 |
| motivo | TRAIL | 118 | 118 | 0 | 356,90 | 4.862,63 | 19,76 | 84,20 |
| motivo | prazo | 29 | 16 | 12 | 68,70 | 235,97 | -33,84 | 16,66 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 47 | 31 | 219,60 | 344,39 | -52,15 | 9,08 |
| regime | baixa | 115 | 65 | 50 | 327,38 | 173,04 | -52,40 | 3,07 |
| regime | misto | 36 | 18 | 18 | 106,19 | -295,69 | -50,40 | -16,90 |
| vol | alta | 13 | 6 | 7 | 18,00 | 2,51 | -50,60 | 0,40 |
| vol | baixa | 124 | 64 | 60 | 405,41 | -542,03 | -52,15 | -8,94 |
| vol | normal | 92 | 60 | 32 | 229,76 | 761,26 | -52,40 | 16,98 |
| motivo | SL | 94 | 0 | 94 | 263,60 | -4.587,87 | -52,40 | -100,06 |
| motivo | TP | 16 | 16 | 0 | 45,27 | 1.297,33 | 77,18 | 165,57 |
| motivo | TRAIL | 111 | 111 | 0 | 321,10 | 3.490,87 | 15,17 | 64,52 |
| motivo | prazo | 8 | 3 | 5 | 23,20 | 21,41 | -34,78 | 5,44 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 39 | 39 | 217,56 | 460,04 | -53,64 | 12,07 |
| regime | baixa | 115 | 56 | 59 | 325,15 | 512,07 | -53,48 | 9,04 |
| regime | misto | 36 | 13 | 23 | 105,45 | -227,84 | -51,81 | -12,95 |
| vol | alta | 13 | 5 | 8 | 18,07 | 34,64 | -51,70 | 5,49 |
| vol | baixa | 124 | 52 | 72 | 402,48 | -282,47 | -53,64 | -4,63 |
| vol | normal | 92 | 51 | 41 | 227,61 | 992,10 | -53,48 | 22,04 |
| motivo | SL | 110 | 0 | 110 | 315,40 | -5.388,87 | -53,64 | -100,05 |
| motivo | TP | 43 | 43 | 0 | 125,46 | 3.506,26 | 77,18 | 165,57 |
| motivo | TRAIL | 48 | 48 | 0 | 139,80 | 2.388,35 | 25,20 | 100,93 |
| motivo | prazo | 28 | 17 | 11 | 67,50 | 238,53 | -34,78 | 17,48 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 42 | 36 | 216,58 | 493,97 | -52,15 | 13,01 |
| regime | baixa | 115 | 60 | 55 | 324,56 | 197,74 | -52,40 | 3,51 |
| regime | misto | 36 | 14 | 22 | 105,29 | -322,97 | -50,40 | -18,41 |
| vol | alta | 13 | 6 | 7 | 17,77 | 47,04 | -49,35 | 7,57 |
| vol | baixa | 124 | 55 | 69 | 400,43 | -395,31 | -52,15 | -6,51 |
| vol | normal | 92 | 55 | 37 | 228,23 | 717,01 | -52,40 | 15,98 |
| motivo | SL | 106 | 0 | 106 | 302,30 | -5.173,05 | -52,40 | -100,05 |
| motivo | TP | 37 | 37 | 0 | 105,93 | 2.993,41 | 77,18 | 165,66 |
| motivo | TRAIL | 70 | 70 | 0 | 198,00 | 2.453,73 | 11,89 | 71,68 |
| motivo | prazo | 16 | 9 | 7 | 40,20 | 94,65 | -34,78 | 12,15 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 42 | 36 | 217,71 | 428,70 | -52,15 | 11,31 |
| regime | baixa | 115 | 60 | 55 | 325,36 | 372,93 | -52,40 | 6,63 |
| regime | misto | 36 | 14 | 22 | 105,67 | -287,22 | -50,40 | -16,37 |
| vol | alta | 13 | 6 | 7 | 17,90 | 37,21 | -49,35 | 5,99 |
| vol | baixa | 124 | 55 | 69 | 402,16 | -327,33 | -52,15 | -5,39 |
| vol | normal | 92 | 55 | 37 | 228,68 | 804,53 | -52,40 | 17,95 |
| motivo | SL | 106 | 0 | 106 | 301,90 | -5.164,70 | -52,40 | -100,05 |
| motivo | TP | 29 | 29 | 0 | 84,24 | 2.348,48 | 77,18 | 165,61 |
| motivo | TRAIL | 78 | 78 | 0 | 222,30 | 3.234,26 | 16,32 | 84,79 |
| motivo | prazo | 16 | 9 | 7 | 40,30 | 96,37 | -34,78 | 12,35 |

## Deriv 2022–26 · Altos

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 542 | 2.681,22 | -1.344,96 | 0,00 | 10,12% | 22,45% | 6 | Em aberto | 89,98% | 31,08% |
| A | Confirmação + amplitude | 157 | 799,65 | 117,12 | 1.462,08 | 4,81% | 7,73% | 6 | 1.771,0 | 42,75% | 12,14% |
| B | Espera 1 min + amplitude | 364 | 1.864,59 | 257,97 | 1.602,93 | 8,97% | 12,27% | 8 | 1.724,1 | 41,04% | 17,66% |
| C | Confirmação + trailing 0,75R | 229 | 1.154,88 | 87,85 | 1.432,81 | 5,33% | 7,11% | 4 | 1.703,6 | 46,28% | 13,50% |
| D | Confirmação + trailing 1,25R | 229 | 1.129,47 | 146,64 | 1.491,60 | 5,08% | 10,21% | 8 | 1.663,2 | 44,53% | 16,07% |
| E | Confirmação + trailing amplo | 229 | 1.130,31 | 265,01 | 1.609,97 | 4,75% | 8,69% | 6 | 1.639,1 | 38,38% | 14,87% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 1.344,96 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2022 | 2023 | 2024 | 2025 | 2026 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | -682,03 | -863,69 | -554,22 | 0,97 | 754,01 | -1.773,70 | -2.098,97 | -52,85 |
| A | -291,52 | -89,63 | -25,95 | 110,25 | 413,97 | -290,72 | -296,85 | -50,40 |
| B | -148,00 | -568,46 | 20,74 | 531,17 | 422,52 | -155,82 | -273,20 | -51,24 |
| C | -402,50 | -8,01 | 180,28 | -226,91 | 544,99 | -327,21 | -457,14 | -52,85 |
| D | -428,34 | -180,40 | -61,90 | 73,74 | 743,54 | -272,76 | -596,90 | -53,20 |
| E | -324,49 | -148,96 | 30,21 | -22,24 | 730,49 | -152,85 | -465,48 | -52,85 |
| F | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | — | 0,00 | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 118 | 212 | 212 | 1.336,26 | 2.681,22 | 0,00 | -1.344,96 | -5,16 |
| A | 77 | 80 | 0 | 916,77 | 799,65 | 0,00 | 117,12 | 1,54 |
| B | 179 | 185 | 0 | 2.122,56 | 1.864,59 | 0,00 | 257,97 | 1,46 |
| C | 127 | 102 | 0 | 1.242,73 | 1.154,88 | 0,00 | 87,85 | 0,79 |
| D | 103 | 126 | 0 | 1.276,11 | 1.129,47 | 0,00 | 146,64 | 1,31 |
| E | 114 | 115 | 0 | 1.395,32 | 1.130,31 | 0,00 | 265,01 | 2,38 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 542 | 542 | -1.344,96 | -1.344,96 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 229 | 157 | 300,55 | 117,12 | -183,43 | -338,34 | -1,37 | -2,44 |
| B | F | 542 | 364 | -100,30 | 257,97 | 358,27 | -858,87 | -4,47 | -6,33 |
| C | A | 229 | 229 | 300,55 | 87,85 | -212,70 | 16,89 | -1,99 | -1,08 |
| D | A | 229 | 229 | 300,55 | 146,64 | -153,91 | -8,52 | 1,11 | 1,49 |
| E | A | 229 | 229 | 300,55 | 265,01 | -35,54 | -7,68 | -0,41 | 0,30 |
| F | A | 229 | 0 | 300,55 | 0,00 | -300,55 | -1.137,99 | -9,10 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 185 | 41 | 70 | 943,20 | -346,65 | -52,85 | -3,91 |
| regime | baixa | 277 | 60 | 108 | 1.341,18 | -627,53 | -52,65 | -4,70 |
| regime | misto | 80 | 17 | 34 | 396,84 | -370,78 | -52,47 | -9,66 |
| vol | alta | 24 | 3 | 14 | 57,90 | -272,22 | -52,52 | -23,95 |
| vol | baixa | 303 | 56 | 129 | 1.708,44 | -1.939,87 | -52,85 | -13,33 |
| vol | normal | 215 | 59 | 69 | 914,88 | 867,13 | -52,65 | 8,37 |
| motivo | BE | 212 | 0 | 0 | 1.079,10 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 205 | 0 | 205 | 1.063,62 | -9.858,97 | -52,85 | -100,00 |
| motivo | TP | 102 | 102 | 0 | 452,10 | 8.053,77 | 70,72 | 163,62 |
| motivo | prazo | 23 | 16 | 7 | 86,40 | 460,24 | -40,04 | 41,60 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 53 | 27 | 26 | 273,84 | 98,34 | -50,40 | 3,82 |
| regime | baixa | 75 | 37 | 38 | 374,97 | 100,55 | -49,91 | 2,76 |
| regime | misto | 29 | 13 | 16 | 150,84 | -81,77 | -50,02 | -5,80 |
| vol | alta | 8 | 2 | 6 | 21,27 | -132,02 | -49,77 | -34,48 |
| vol | baixa | 95 | 43 | 52 | 541,41 | -228,46 | -50,40 | -4,93 |
| vol | normal | 54 | 32 | 22 | 236,97 | 477,60 | -49,80 | 18,30 |
| motivo | SL | 73 | 0 | 73 | 376,56 | -3.551,91 | -50,40 | -100,00 |
| motivo | TP | 19 | 19 | 0 | 94,05 | 1.520,24 | 77,50 | 163,25 |
| motivo | TRAIL | 48 | 48 | 0 | 251,28 | 2.017,37 | 20,80 | 86,74 |
| motivo | prazo | 17 | 10 | 7 | 77,76 | 131,42 | -35,70 | 16,02 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 121 | 62 | 59 | 656,19 | 443,95 | -51,20 | 7,58 |
| regime | baixa | 187 | 89 | 98 | 929,25 | -239,32 | -50,53 | -2,63 |
| regime | misto | 56 | 28 | 28 | 279,15 | 53,34 | -51,24 | 1,96 |
| vol | alta | 16 | 5 | 11 | 40,92 | -199,65 | -51,09 | -26,05 |
| vol | baixa | 216 | 100 | 116 | 1.237,77 | -523,83 | -51,24 | -4,99 |
| vol | normal | 132 | 74 | 58 | 585,90 | 981,45 | -50,92 | 15,35 |
| motivo | SL | 171 | 0 | 171 | 901,98 | -8.311,18 | -51,24 | -100,00 |
| motivo | TP | 45 | 45 | 0 | 208,05 | 3.578,76 | 73,50 | 163,54 |
| motivo | TRAIL | 114 | 114 | 0 | 611,64 | 4.724,72 | 20,80 | 85,61 |
| motivo | prazo | 34 | 20 | 14 | 142,92 | 265,67 | -35,70 | 16,21 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 46 | 32 | 386,13 | 300,41 | -52,85 | 7,92 |
| regime | baixa | 115 | 65 | 50 | 580,98 | 154,69 | -52,11 | 2,74 |
| regime | misto | 36 | 16 | 20 | 187,77 | -367,25 | -50,88 | -21,03 |
| vol | alta | 13 | 6 | 7 | 31,86 | 8,57 | -49,77 | 1,37 |
| vol | baixa | 124 | 63 | 61 | 715,14 | -574,51 | -52,85 | -9,46 |
| vol | normal | 92 | 58 | 34 | 407,88 | 653,79 | -52,11 | 14,58 |
| motivo | SL | 95 | 0 | 95 | 474,30 | -4.627,13 | -52,85 | -100,00 |
| motivo | TP | 16 | 16 | 0 | 74,70 | 1.286,85 | 77,18 | 163,49 |
| motivo | TRAIL | 108 | 108 | 0 | 553,32 | 3.465,94 | 12,48 | 65,76 |
| motivo | prazo | 10 | 3 | 7 | 52,56 | -37,81 | -36,72 | -7,66 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 38 | 40 | 380,16 | 197,94 | -52,85 | 5,22 |
| regime | baixa | 115 | 53 | 62 | 566,31 | 302,29 | -53,20 | 5,38 |
| regime | misto | 36 | 12 | 24 | 183,00 | -353,59 | -50,88 | -20,34 |
| vol | alta | 13 | 5 | 8 | 31,23 | 26,16 | -49,77 | 4,18 |
| vol | baixa | 124 | 49 | 75 | 698,04 | -588,32 | -52,85 | -9,72 |
| vol | normal | 92 | 49 | 43 | 400,20 | 708,80 | -53,20 | 15,85 |
| motivo | SL | 113 | 0 | 113 | 578,34 | -5.499,27 | -53,20 | -100,00 |
| motivo | TP | 40 | 40 | 0 | 190,05 | 3.195,91 | 76,38 | 163,43 |
| motivo | TRAIL | 47 | 47 | 0 | 237,78 | 2.315,96 | 27,74 | 100,84 |
| motivo | prazo | 29 | 16 | 13 | 123,30 | 134,04 | -48,50 | 9,57 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 41 | 37 | 378,93 | 315,09 | -52,85 | 8,32 |
| regime | baixa | 115 | 59 | 56 | 567,03 | 293,97 | -52,11 | 5,23 |
| regime | misto | 36 | 14 | 22 | 184,35 | -344,05 | -50,88 | -19,71 |
| vol | alta | 13 | 6 | 7 | 31,47 | 40,76 | -49,77 | 6,52 |
| vol | baixa | 124 | 54 | 70 | 699,51 | -541,51 | -52,85 | -8,94 |
| vol | normal | 92 | 54 | 38 | 399,33 | 765,76 | -52,11 | 17,12 |
| motivo | SL | 107 | 0 | 107 | 541,98 | -5.207,68 | -52,85 | -100,00 |
| motivo | TP | 39 | 39 | 0 | 184,05 | 3.116,37 | 76,38 | 163,50 |
| motivo | TRAIL | 63 | 63 | 0 | 315,00 | 2.239,44 | 8,61 | 72,91 |
| motivo | prazo | 20 | 12 | 8 | 89,28 | 116,88 | -36,72 | 12,06 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Deriv 2022–26 · Extremos

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 542 | 3.768,39 | -2.408,88 | 0,00 | 11,35% | 28,20% | 6 | Em aberto | 99,00% | 36,97% |
| A | Confirmação + amplitude | 157 | 1.138,57 | -325,72 | 2.083,16 | 6,00% | 10,61% | 6 | Em aberto | 71,55% | 15,00% |
| B | Espera 1 min + amplitude | 364 | 2.641,26 | -397,79 | 2.011,09 | 8,49% | 16,09% | 9 | Em aberto | 68,52% | 21,43% |
| C | Confirmação + trailing 0,75R | 229 | 1.630,43 | -208,75 | 2.200,13 | 4,64% | 9,38% | 5 | Em aberto | 62,90% | 15,50% |
| D | Confirmação + trailing 1,25R | 229 | 1.606,65 | -271,96 | 2.136,92 | 6,33% | 12,38% | 8 | Em aberto | 65,52% | 18,48% |
| E | Confirmação + trailing amplo | 229 | 1.602,87 | -131,17 | 2.277,71 | 4,94% | 11,07% | 6 | Em aberto | 57,85% | 17,20% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 2.408,88 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2022 | 2023 | 2024 | 2025 | 2026 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | -800,44 | -997,52 | -878,86 | -180,74 | 448,68 | -2.822,19 | -2.857,56 | -51,68 |
| A | -456,16 | -206,57 | -79,98 | 43,58 | 373,41 | -727,50 | -699,13 | -51,30 |
| B | -314,95 | -600,73 | -352,37 | 496,16 | 374,10 | -807,10 | -893,95 | -51,43 |
| C | -434,85 | -88,78 | -55,51 | -134,34 | 504,73 | -617,45 | -713,48 | -52,02 |
| D | -613,91 | -230,47 | -90,64 | -68,11 | 731,17 | -690,85 | -1.003,13 | -53,55 |
| E | -465,85 | -252,76 | 24,50 | -100,80 | 663,74 | -545,44 | -794,91 | -52,65 |
| F | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | — | 0,00 | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 113 | 223 | 206 | 1.359,51 | 3.768,39 | 0,00 | -2.408,88 | -9,36 |
| A | 75 | 82 | 0 | 812,85 | 1.138,57 | 0,00 | -325,72 | -4,28 |
| B | 172 | 192 | 0 | 2.243,47 | 2.641,26 | 0,00 | -397,79 | -2,26 |
| C | 122 | 107 | 0 | 1.421,68 | 1.630,43 | 0,00 | -208,75 | -1,87 |
| D | 100 | 129 | 0 | 1.334,69 | 1.606,65 | 0,00 | -271,96 | -2,44 |
| E | 112 | 117 | 0 | 1.471,70 | 1.602,87 | 0,00 | -131,17 | -1,18 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 542 | 542 | -2.408,88 | -2.408,88 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 229 | 157 | -141,55 | -325,72 | -184,17 | -481,59 | -0,99 | -2,16 |
| B | F | 542 | 364 | -881,27 | -397,79 | 483,48 | -1.210,76 | -5,06 | -7,12 |
| C | A | 229 | 229 | -141,55 | -208,75 | -67,20 | 10,27 | -2,22 | -1,66 |
| D | A | 229 | 229 | -141,55 | -271,96 | -130,41 | -13,51 | 0,78 | 1,32 |
| E | A | 229 | 229 | -141,55 | -131,17 | 10,38 | -17,29 | -0,53 | 0,04 |
| F | A | 229 | 0 | -141,55 | 0,00 | 141,55 | -1.620,16 | -11,60 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 185 | 42 | 75 | 1.321,14 | -569,64 | -51,68 | -6,50 |
| regime | baixa | 277 | 55 | 113 | 1.889,95 | -1.316,57 | -51,68 | -9,99 |
| regime | misto | 80 | 16 | 35 | 557,30 | -522,67 | -51,52 | -13,79 |
| vol | alta | 24 | 3 | 14 | 81,82 | -272,35 | -51,00 | -24,16 |
| vol | baixa | 303 | 52 | 137 | 2.399,60 | -2.680,52 | -51,68 | -18,64 |
| vol | normal | 215 | 58 | 72 | 1.286,97 | 543,99 | -51,68 | 5,32 |
| motivo | BE | 206 | 0 | 0 | 1.474,98 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 214 | 0 | 214 | 1.577,42 | -10.178,85 | -51,68 | -100,00 |
| motivo | TP | 95 | 95 | 0 | 562,59 | 7.302,64 | 70,20 | 161,75 |
| motivo | prazo | 27 | 18 | 9 | 153,40 | 467,33 | -41,80 | 36,25 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 53 | 26 | 27 | 387,59 | -46,34 | -51,30 | -1,80 |
| regime | baixa | 75 | 36 | 39 | 536,14 | -137,70 | -51,10 | -3,78 |
| regime | misto | 29 | 13 | 16 | 214,84 | -141,68 | -51,20 | -10,10 |
| vol | alta | 8 | 2 | 6 | 30,36 | -138,86 | -50,19 | -36,24 |
| vol | baixa | 95 | 41 | 54 | 768,29 | -565,45 | -51,30 | -12,24 |
| vol | normal | 54 | 32 | 22 | 339,92 | 378,59 | -51,20 | 14,47 |
| motivo | SL | 77 | 0 | 77 | 568,10 | -3.739,10 | -51,30 | -100,00 |
| motivo | TP | 16 | 16 | 0 | 112,35 | 1.254,41 | 75,00 | 160,88 |
| motivo | TRAIL | 49 | 49 | 0 | 366,08 | 1.990,30 | 17,60 | 83,74 |
| motivo | prazo | 15 | 10 | 5 | 92,04 | 168,67 | -33,06 | 23,36 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 121 | 60 | 61 | 928,51 | 176,84 | -51,00 | 3,03 |
| regime | baixa | 187 | 85 | 102 | 1.318,20 | -582,83 | -51,12 | -6,45 |
| regime | misto | 56 | 27 | 29 | 394,55 | 8,20 | -51,43 | 0,30 |
| vol | alta | 16 | 5 | 11 | 58,18 | -203,53 | -51,00 | -26,75 |
| vol | baixa | 216 | 94 | 122 | 1.747,77 | -1.009,22 | -51,43 | -9,66 |
| vol | normal | 132 | 73 | 59 | 835,31 | 814,96 | -50,60 | 12,78 |
| motivo | SL | 177 | 0 | 177 | 1.326,78 | -8.548,36 | -51,43 | -100,00 |
| motivo | TP | 42 | 42 | 0 | 270,06 | 3.287,22 | 73,50 | 161,42 |
| motivo | TRAIL | 108 | 108 | 0 | 814,84 | 4.424,28 | 17,16 | 84,84 |
| motivo | prazo | 37 | 22 | 15 | 229,58 | 439,07 | -33,06 | 24,62 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 44 | 34 | 543,24 | 237,46 | -52,02 | 6,27 |
| regime | baixa | 115 | 63 | 52 | 823,47 | -80,20 | -51,30 | -1,43 |
| regime | misto | 36 | 15 | 21 | 263,72 | -366,01 | -51,20 | -21,06 |
| vol | alta | 13 | 6 | 7 | 45,56 | -2,00 | -50,19 | -0,32 |
| vol | baixa | 124 | 60 | 64 | 1.005,06 | -641,58 | -52,02 | -10,61 |
| vol | normal | 92 | 56 | 36 | 579,81 | 434,83 | -51,30 | 9,73 |
| motivo | SL | 102 | 0 | 102 | 735,28 | -4.961,02 | -52,02 | -100,00 |
| motivo | TP | 20 | 20 | 0 | 133,35 | 1.582,96 | 75,27 | 161,30 |
| motivo | TRAIL | 99 | 99 | 0 | 706,94 | 3.155,72 | 11,76 | 65,62 |
| motivo | prazo | 8 | 3 | 5 | 54,86 | 13,59 | -31,80 | 3,49 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 36 | 42 | 539,36 | 61,25 | -53,55 | 1,62 |
| regime | baixa | 115 | 52 | 63 | 805,84 | 86,05 | -52,65 | 1,53 |
| regime | misto | 36 | 12 | 24 | 261,45 | -419,26 | -52,48 | -24,08 |
| vol | alta | 13 | 5 | 8 | 44,51 | 17,27 | -50,19 | 2,76 |
| vol | baixa | 124 | 47 | 77 | 990,23 | -806,52 | -53,55 | -13,33 |
| vol | normal | 92 | 48 | 44 | 571,91 | 517,29 | -52,65 | 11,57 |
| motivo | SL | 117 | 0 | 117 | 855,92 | -5.694,23 | -53,55 | -100,00 |
| motivo | TP | 37 | 37 | 0 | 246,33 | 2.930,92 | 75,00 | 161,27 |
| motivo | TRAIL | 48 | 48 | 0 | 345,80 | 2.319,16 | 26,22 | 99,24 |
| motivo | prazo | 27 | 15 | 12 | 158,60 | 172,19 | -33,06 | 13,24 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 40 | 38 | 534,94 | 235,73 | -52,44 | 6,23 |
| regime | baixa | 115 | 58 | 57 | 806,39 | 43,10 | -52,65 | 0,77 |
| regime | misto | 36 | 14 | 22 | 261,54 | -410,00 | -51,20 | -23,65 |
| vol | alta | 13 | 6 | 7 | 44,12 | 94,96 | -50,19 | 15,10 |
| vol | baixa | 124 | 52 | 72 | 990,03 | -845,80 | -52,56 | -14,00 |
| vol | normal | 92 | 54 | 38 | 568,72 | 619,67 | -52,65 | 13,87 |
| motivo | SL | 111 | 0 | 111 | 804,18 | -5.390,20 | -52,65 | -100,00 |
| motivo | TP | 38 | 38 | 0 | 248,01 | 2.996,94 | 75,00 | 161,41 |
| motivo | TRAIL | 62 | 62 | 0 | 443,04 | 2.112,78 | 5,20 | 69,86 |
| motivo | prazo | 18 | 12 | 6 | 107,64 | 149,31 | -33,06 | 17,24 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Deriv 2022–26 · Base + 1 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 542 | 1.553,04 | 704,47 | 0,00 | 6,97% | 9,57% | 4 | 954,0 | 27,64% | 18,52% |
| A | Confirmação + amplitude | 157 | 456,27 | 501,50 | -202,97 | 4,56% | 5,94% | 6 | 1.575,1 | 21,33% | 10,21% |
| B | Espera 1 min + amplitude | 364 | 1.070,52 | 1.226,35 | 521,88 | 5,46% | 8,36% | 7 | 1.179,0 | 9,71% | 12,26% |
| C | Confirmação + trailing 0,75R | 229 | 652,06 | 123,28 | -581,19 | 4,83% | 7,76% | 5 | 1.649,1 | 43,75% | 13,53% |
| D | Confirmação + trailing 1,25R | 229 | 649,51 | 853,19 | 148,72 | 4,54% | 7,72% | 8 | 1.121,2 | 16,38% | 12,42% |
| E | Confirmação + trailing amplo | 229 | 646,97 | 595,08 | -109,39 | 4,89% | 7,49% | 6 | 1.121,2 | 24,35% | 13,07% |
| F | Confirmação + spread até 1 pip | 229 | 649,42 | 688,45 | -16,02 | 5,08% | 7,93% | 6 | 1.131,0 | 20,80% | 12,60% |

| Regra | 2022 | 2023 | 2024 | 2025 | 2026 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | -259,42 | -366,14 | 317,35 | 431,40 | 581,28 | 274,31 | 123,19 | -52,70 |
| A | -254,24 | 77,54 | 18,11 | 205,41 | 454,68 | 84,52 | 46,82 | -50,83 |
| B | -37,92 | -161,70 | 2,32 | 803,67 | 619,98 | 799,02 | 422,68 | -52,92 |
| C | -393,86 | 53,66 | -2,40 | -116,96 | 582,84 | -294,38 | -459,56 | -52,40 |
| D | -397,61 | -6,79 | 200,79 | 242,07 | 814,73 | 421,31 | 38,46 | -53,64 |
| E | -311,07 | -12,04 | 94,59 | 55,55 | 768,05 | 169,51 | -172,97 | -52,40 |
| F | -276,12 | -30,77 | 85,61 | 109,53 | 800,20 | 257,65 | -111,75 | -52,40 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 125 | 185 | 232 | 2.257,51 | 1.553,04 | 0,00 | 704,47 | 2,66 |
| A | 80 | 77 | 0 | 957,77 | 456,27 | 0,00 | 501,50 | 6,54 |
| B | 186 | 178 | 0 | 2.296,87 | 1.070,52 | 0,00 | 1.226,35 | 6,86 |
| C | 127 | 102 | 0 | 775,34 | 652,06 | 0,00 | 123,28 | 1,10 |
| D | 110 | 119 | 0 | 1.502,70 | 649,51 | 0,00 | 853,19 | 7,58 |
| E | 117 | 112 | 0 | 1.242,05 | 646,97 | 0,00 | 595,08 | 5,31 |
| F | 117 | 112 | 0 | 1.337,87 | 649,42 | 0,00 | 688,45 | 6,15 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 542 | 542 | 704,47 | 704,47 | 0,00 | 0,00 | 0,00 | -0,00 |
| A | A | 229 | 157 | 688,45 | 501,50 | -186,95 | -193,15 | -1,99 | -2,39 |
| B | F | 542 | 364 | 1.043,48 | 1.226,35 | 182,87 | -498,21 | -3,37 | -5,36 |
| C | A | 229 | 229 | 688,45 | 123,28 | -565,17 | 2,64 | -0,16 | 0,93 |
| D | A | 229 | 229 | 688,45 | 853,19 | 164,74 | 0,09 | -0,21 | -0,19 |
| E | A | 229 | 229 | 688,45 | 595,08 | -93,37 | -2,45 | -0,43 | 0,47 |
| F | A | 229 | 229 | 688,45 | 688,45 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 185 | 47 | 60 | 547,98 | 595,63 | -52,46 | 6,59 |
| regime | baixa | 277 | 61 | 95 | 775,15 | 205,78 | -52,70 | 1,52 |
| regime | misto | 80 | 17 | 30 | 229,91 | -96,94 | -51,84 | -2,49 |
| vol | alta | 24 | 3 | 13 | 33,42 | -250,40 | -51,70 | -21,55 |
| vol | baixa | 303 | 69 | 110 | 990,66 | 76,58 | -52,46 | 0,52 |
| vol | normal | 215 | 53 | 62 | 528,96 | 878,29 | -52,70 | 8,38 |
| motivo | BE | 232 | 0 | 0 | 682,40 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 181 | 0 | 181 | 526,30 | -8.838,49 | -52,70 | -100,03 |
| motivo | TP | 111 | 111 | 0 | 302,94 | 8.985,26 | 75,40 | 165,63 |
| motivo | prazo | 18 | 14 | 4 | 41,40 | 557,70 | -5,04 | 63,90 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 53 | 27 | 26 | 156,19 | 174,56 | -50,83 | 6,73 |
| regime | baixa | 75 | 40 | 35 | 213,34 | 406,82 | -50,00 | 11,12 |
| regime | misto | 29 | 13 | 16 | 86,74 | -79,88 | -50,60 | -5,63 |
| vol | alta | 8 | 2 | 6 | 12,07 | -126,44 | -50,83 | -32,89 |
| vol | baixa | 95 | 44 | 51 | 309,73 | -63,11 | -50,60 | -1,36 |
| vol | normal | 54 | 34 | 20 | 134,47 | 691,05 | -50,24 | 26,25 |
| motivo | SL | 71 | 0 | 71 | 207,50 | -3.474,10 | -50,83 | -100,00 |
| motivo | TP | 21 | 21 | 0 | 63,27 | 1.711,34 | 78,39 | 165,55 |
| motivo | TRAIL | 52 | 52 | 0 | 151,80 | 2.171,15 | 17,98 | 85,65 |
| motivo | prazo | 13 | 7 | 6 | 33,70 | 93,11 | -33,21 | 14,82 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 121 | 64 | 57 | 378,18 | 658,35 | -52,92 | 11,09 |
| regime | baixa | 187 | 95 | 92 | 531,90 | 458,35 | -52,44 | 4,99 |
| regime | misto | 56 | 27 | 29 | 160,44 | 109,65 | -52,80 | 3,98 |
| vol | alta | 16 | 5 | 11 | 23,17 | -158,41 | -50,83 | -20,54 |
| vol | baixa | 216 | 103 | 113 | 712,39 | -59,08 | -52,92 | -0,56 |
| vol | normal | 132 | 78 | 54 | 334,96 | 1.443,84 | -51,84 | 22,26 |
| motivo | SL | 164 | 0 | 164 | 493,00 | -8.054,25 | -52,92 | -100,00 |
| motivo | TP | 49 | 49 | 0 | 142,02 | 3.998,13 | 76,16 | 165,63 |
| motivo | TRAIL | 121 | 121 | 0 | 364,10 | 5.121,92 | 18,60 | 86,15 |
| motivo | prazo | 30 | 16 | 14 | 71,40 | 160,55 | -34,96 | 10,94 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 45 | 33 | 219,53 | 217,38 | -52,15 | 5,72 |
| regime | baixa | 115 | 67 | 48 | 326,34 | 343,87 | -52,40 | 6,12 |
| regime | misto | 36 | 15 | 21 | 106,19 | -437,97 | -50,24 | -25,02 |
| vol | alta | 13 | 6 | 7 | 17,90 | 3,57 | -49,35 | 0,57 |
| vol | baixa | 124 | 63 | 61 | 404,99 | -547,65 | -52,15 | -9,02 |
| vol | normal | 92 | 58 | 34 | 229,17 | 667,36 | -52,40 | 14,91 |
| motivo | SL | 95 | 0 | 95 | 267,40 | -4.625,58 | -52,40 | -100,00 |
| motivo | TP | 18 | 18 | 0 | 50,76 | 1.458,45 | 77,18 | 165,61 |
| motivo | TRAIL | 106 | 106 | 0 | 304,20 | 3.304,33 | 12,96 | 63,95 |
| motivo | prazo | 10 | 3 | 7 | 29,70 | -13,92 | -33,21 | -2,81 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 39 | 39 | 219,00 | 380,06 | -53,64 | 9,93 |
| regime | baixa | 115 | 58 | 57 | 324,60 | 747,05 | -53,48 | 13,18 |
| regime | misto | 36 | 13 | 23 | 105,91 | -273,92 | -51,81 | -15,53 |
| vol | alta | 13 | 5 | 8 | 18,07 | 41,27 | -51,70 | 6,54 |
| vol | baixa | 124 | 53 | 71 | 402,18 | -116,98 | -53,64 | -1,91 |
| vol | normal | 92 | 52 | 40 | 229,26 | 928,90 | -53,48 | 20,56 |
| motivo | SL | 108 | 0 | 108 | 310,70 | -5.303,02 | -53,64 | -100,00 |
| motivo | TP | 42 | 42 | 0 | 124,11 | 3.434,24 | 77,18 | 165,57 |
| motivo | TRAIL | 52 | 52 | 0 | 149,50 | 2.540,71 | 25,68 | 99,12 |
| motivo | prazo | 27 | 16 | 11 | 65,20 | 181,26 | -34,02 | 13,73 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 41 | 37 | 216,95 | 501,85 | -52,15 | 13,18 |
| regime | baixa | 115 | 62 | 53 | 324,66 | 414,79 | -52,40 | 7,35 |
| regime | misto | 36 | 14 | 22 | 105,36 | -321,56 | -50,40 | -18,31 |
| vol | alta | 13 | 6 | 7 | 17,66 | 103,87 | -50,60 | 16,65 |
| vol | baixa | 124 | 55 | 69 | 401,07 | -358,33 | -52,15 | -5,89 |
| vol | normal | 92 | 56 | 36 | 228,24 | 849,54 | -52,40 | 18,89 |
| motivo | SL | 105 | 0 | 105 | 301,10 | -5.140,21 | -52,40 | -100,00 |
| motivo | TP | 40 | 40 | 0 | 114,57 | 3.247,50 | 77,18 | 165,64 |
| motivo | TRAIL | 68 | 68 | 0 | 190,90 | 2.399,84 | 7,92 | 72,26 |
| motivo | prazo | 16 | 9 | 7 | 40,40 | 87,95 | -34,02 | 11,23 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 41 | 37 | 218,09 | 406,52 | -52,15 | 10,69 |
| regime | baixa | 115 | 62 | 53 | 325,49 | 568,42 | -52,40 | 10,08 |
| regime | misto | 36 | 14 | 22 | 105,84 | -286,49 | -50,40 | -16,29 |
| vol | alta | 13 | 6 | 7 | 17,69 | 89,83 | -49,35 | 14,45 |
| vol | baixa | 124 | 55 | 69 | 402,85 | -336,32 | -52,15 | -5,53 |
| vol | normal | 92 | 56 | 36 | 228,88 | 934,94 | -52,40 | 20,80 |
| motivo | SL | 105 | 0 | 105 | 300,50 | -5.131,60 | -52,40 | -100,00 |
| motivo | TP | 31 | 31 | 0 | 89,82 | 2.524,87 | 77,18 | 165,59 |
| motivo | TRAIL | 77 | 77 | 0 | 218,70 | 3.207,23 | 15,52 | 85,24 |
| motivo | prazo | 16 | 9 | 7 | 40,40 | 87,95 | -34,02 | 11,23 |

## Deriv 2022–26 · Base + 5 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 542 | 1.537,25 | -816,55 | 0,00 | 7,72% | 15,52% | 4 | Em aberto | 80,01% | 26,12% |
| A | Confirmação + amplitude | 157 | 458,77 | 490,76 | 1.307,31 | 5,44% | 6,17% | 6 | 1.547,0 | 21,73% | 10,06% |
| B | Espera 1 min + amplitude | 364 | 1.079,90 | 1.349,22 | 2.165,77 | 5,21% | 5,97% | 4 | 336,9 | 7,56% | 11,25% |
| C | Confirmação + trailing 0,75R | 229 | 657,55 | 552,11 | 1.368,66 | 3,94% | 6,47% | 6 | 1.166,0 | 22,53% | 11,36% |
| D | Confirmação + trailing 1,25R | 229 | 649,88 | 864,83 | 1.681,38 | 4,54% | 7,97% | 7 | 1.574,8 | 17,41% | 12,44% |
| E | Confirmação + trailing amplo | 229 | 651,49 | 498,47 | 1.315,02 | 4,83% | 8,06% | 6 | 1.609,9 | 29,79% | 14,13% |
| F | Confirmação + spread até 1 pip | 229 | 654,34 | 591,11 | 1.407,66 | 4,55% | 7,94% | 6 | 1.592,9 | 25,60% | 13,42% |

| Regra | 2022 | 2023 | 2024 | 2025 | 2026 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | -485,14 | -571,55 | -171,08 | -138,02 | 549,24 | -1.244,15 | -1.365,79 | -52,15 |
| A | -352,31 | 8,33 | 44,58 | 266,08 | 524,08 | 74,47 | -33,32 | -51,70 |
| B | -130,00 | -134,26 | -14,86 | 947,68 | 680,66 | 916,98 | 401,54 | -52,92 |
| C | -293,71 | -92,84 | 171,49 | 45,74 | 721,43 | 123,40 | -169,32 | -53,64 |
| D | -365,32 | -209,40 | 227,73 | 156,29 | 1.055,53 | 422,05 | -190,70 | -54,12 |
| E | -404,59 | -102,11 | -59,19 | 145,53 | 918,83 | 60,69 | -420,36 | -54,12 |
| F | -369,79 | -140,15 | -25,01 | 192,66 | 933,40 | 153,33 | -342,29 | -54,12 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 110 | 192 | 240 | 720,70 | 1.537,25 | 0,00 | -816,55 | -3,12 |
| A | 80 | 77 | 0 | 949,53 | 458,77 | 0,00 | 490,76 | 6,37 |
| B | 188 | 176 | 0 | 2.429,12 | 1.079,90 | 0,00 | 1.349,22 | 7,49 |
| C | 131 | 98 | 0 | 1.209,66 | 657,55 | 0,00 | 552,11 | 4,90 |
| D | 108 | 121 | 0 | 1.514,71 | 649,88 | 0,00 | 864,83 | 7,68 |
| E | 115 | 114 | 0 | 1.149,96 | 651,49 | 0,00 | 498,47 | 4,42 |
| F | 115 | 114 | 0 | 1.245,45 | 654,34 | 0,00 | 591,11 | 5,24 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 542 | 542 | -816,55 | -816,55 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 229 | 157 | 591,11 | 490,76 | -100,35 | -195,57 | -1,78 | -3,35 |
| B | F | 542 | 364 | 1.077,69 | 1.349,22 | 271,53 | -499,94 | -5,20 | -6,72 |
| C | A | 229 | 229 | 591,11 | 552,11 | -39,00 | 3,21 | -1,47 | -2,05 |
| D | A | 229 | 229 | 591,11 | 864,83 | 273,72 | -4,46 | 0,03 | -0,98 |
| E | A | 229 | 229 | 591,11 | 498,47 | -92,64 | -2,85 | 0,12 | 0,71 |
| F | A | 229 | 229 | 591,11 | 591,11 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 185 | 46 | 63 | 539,04 | 406,51 | -52,15 | 4,56 |
| regime | baixa | 277 | 49 | 96 | 770,55 | -816,64 | -51,75 | -6,10 |
| regime | misto | 80 | 15 | 33 | 227,66 | -406,42 | -51,84 | -10,53 |
| vol | alta | 24 | 3 | 13 | 32,82 | -311,21 | -51,70 | -27,23 |
| vol | baixa | 303 | 58 | 117 | 979,78 | -1.135,79 | -52,15 | -7,76 |
| vol | normal | 215 | 49 | 62 | 524,65 | 630,45 | -51,81 | 6,06 |
| motivo | BE | 240 | 0 | 0 | 701,80 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 186 | 0 | 186 | 531,40 | -8.985,32 | -52,15 | -100,00 |
| motivo | TP | 97 | 97 | 0 | 257,85 | 7.749,71 | 71,10 | 165,62 |
| motivo | prazo | 19 | 13 | 6 | 46,20 | 419,06 | -36,90 | 45,35 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 53 | 27 | 26 | 156,57 | 186,70 | -51,70 | 7,17 |
| regime | baixa | 75 | 40 | 35 | 215,37 | 344,97 | -50,54 | 9,38 |
| regime | misto | 29 | 13 | 16 | 86,83 | -40,91 | -50,40 | -2,88 |
| vol | alta | 8 | 2 | 6 | 12,17 | -131,36 | -50,83 | -33,98 |
| vol | baixa | 95 | 42 | 53 | 311,12 | -215,42 | -51,70 | -4,61 |
| vol | normal | 54 | 36 | 18 | 135,48 | 837,54 | -50,38 | 31,68 |
| motivo | SL | 69 | 0 | 69 | 205,70 | -3.388,69 | -51,70 | -100,00 |
| motivo | TP | 20 | 20 | 0 | 59,67 | 1.628,98 | 77,50 | 165,62 |
| motivo | TRAIL | 54 | 54 | 0 | 157,50 | 2.193,91 | 21,40 | 82,91 |
| motivo | prazo | 14 | 6 | 8 | 35,90 | 56,56 | -35,26 | 8,30 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 121 | 64 | 57 | 381,39 | 777,74 | -52,92 | 12,96 |
| regime | baixa | 187 | 98 | 89 | 537,35 | 520,13 | -52,92 | 5,63 |
| regime | misto | 56 | 26 | 30 | 161,16 | 51,35 | -52,80 | 1,86 |
| vol | alta | 16 | 5 | 11 | 23,47 | -207,43 | -52,00 | -26,75 |
| vol | baixa | 216 | 104 | 112 | 717,14 | 48,45 | -52,92 | 0,45 |
| vol | normal | 132 | 79 | 53 | 339,29 | 1.508,20 | -52,92 | 23,04 |
| motivo | SL | 159 | 0 | 159 | 485,70 | -7.867,44 | -52,92 | -100,01 |
| motivo | TP | 49 | 49 | 0 | 145,80 | 4.022,41 | 76,16 | 165,62 |
| motivo | TRAIL | 127 | 127 | 0 | 379,80 | 5.160,57 | 20,33 | 82,13 |
| motivo | prazo | 29 | 12 | 17 | 68,60 | 33,68 | -35,96 | 2,36 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 44 | 34 | 221,68 | 143,11 | -53,64 | 3,74 |
| regime | baixa | 115 | 70 | 45 | 328,47 | 757,07 | -53,48 | 13,35 |
| regime | misto | 36 | 17 | 19 | 107,40 | -348,07 | -51,81 | -19,76 |
| vol | alta | 13 | 5 | 8 | 18,29 | -84,82 | -51,70 | -13,45 |
| vol | baixa | 124 | 62 | 62 | 407,47 | -554,39 | -53,64 | -9,08 |
| vol | normal | 92 | 64 | 28 | 231,79 | 1.191,32 | -53,48 | 26,33 |
| motivo | SL | 93 | 0 | 93 | 263,60 | -4.571,74 | -53,64 | -100,00 |
| motivo | TP | 20 | 20 | 0 | 52,65 | 1.634,16 | 77,18 | 165,71 |
| motivo | TRAIL | 108 | 108 | 0 | 319,80 | 3.511,77 | 11,52 | 66,20 |
| motivo | prazo | 8 | 3 | 5 | 21,50 | -22,08 | -36,12 | -5,53 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 36 | 42 | 218,49 | 201,31 | -53,64 | 5,28 |
| regime | baixa | 115 | 59 | 56 | 325,98 | 874,97 | -54,12 | 15,40 |
| regime | misto | 36 | 13 | 23 | 105,41 | -211,45 | -51,81 | -12,02 |
| vol | alta | 13 | 4 | 9 | 18,29 | -142,73 | -51,70 | -22,63 |
| vol | baixa | 124 | 49 | 75 | 403,22 | -402,19 | -53,64 | -6,58 |
| vol | normal | 92 | 55 | 37 | 228,37 | 1.409,75 | -54,12 | 31,21 |
| motivo | SL | 109 | 0 | 109 | 313,70 | -5.345,91 | -54,12 | -100,00 |
| motivo | TP | 44 | 44 | 0 | 128,88 | 3.603,90 | 76,23 | 165,59 |
| motivo | TRAIL | 47 | 47 | 0 | 135,20 | 2.297,60 | 33,60 | 99,17 |
| motivo | prazo | 29 | 17 | 12 | 72,10 | 309,24 | -36,12 | 21,79 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 40 | 38 | 218,36 | 405,50 | -53,64 | 10,60 |
| regime | baixa | 115 | 61 | 54 | 327,28 | 381,85 | -54,12 | 6,72 |
| regime | misto | 36 | 14 | 22 | 105,85 | -288,88 | -51,81 | -16,39 |
| vol | alta | 13 | 4 | 9 | 18,16 | -115,21 | -51,70 | -18,27 |
| vol | baixa | 124 | 52 | 72 | 403,83 | -625,45 | -53,64 | -10,23 |
| vol | normal | 92 | 59 | 33 | 229,50 | 1.239,13 | -54,12 | 27,39 |
| motivo | SL | 105 | 0 | 105 | 301,70 | -5.157,29 | -54,12 | -100,00 |
| motivo | TP | 40 | 40 | 0 | 112,59 | 3.268,28 | 77,18 | 165,66 |
| motivo | TRAIL | 68 | 68 | 0 | 196,20 | 2.349,79 | 15,84 | 70,15 |
| motivo | prazo | 16 | 7 | 9 | 41,00 | 37,69 | -36,12 | 4,79 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 40 | 38 | 220,23 | 320,84 | -53,64 | 8,36 |
| regime | baixa | 115 | 61 | 54 | 327,88 | 521,73 | -54,12 | 9,19 |
| regime | misto | 36 | 14 | 22 | 106,23 | -251,46 | -51,81 | -14,27 |
| vol | alta | 13 | 4 | 9 | 18,29 | -142,73 | -51,70 | -22,63 |
| vol | baixa | 124 | 52 | 72 | 405,06 | -532,77 | -53,64 | -8,72 |
| vol | normal | 92 | 59 | 33 | 230,99 | 1.266,61 | -54,12 | 27,95 |
| motivo | SL | 105 | 0 | 105 | 301,50 | -5.153,84 | -54,12 | -100,00 |
| motivo | TP | 31 | 31 | 0 | 91,44 | 2.542,39 | 77,18 | 165,64 |
| motivo | TRAIL | 77 | 77 | 0 | 220,40 | 3.164,87 | 20,48 | 83,30 |
| motivo | prazo | 16 | 7 | 9 | 41,00 | 37,69 | -36,12 | 4,79 |

## Deriv 2022–26 · Extremos + 5 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 542 | 3.782,61 | -2.547,43 | 0,00 | 10,14% | 26,48% | 6 | Em aberto | 99,30% | 37,05% |
| A | Confirmação + amplitude | 157 | 1.137,74 | -383,81 | 2.163,62 | 5,71% | 9,76% | 6 | Em aberto | 74,75% | 15,24% |
| B | Espera 1 min + amplitude | 364 | 2.641,36 | -748,69 | 1.798,74 | 9,35% | 16,79% | 8 | Em aberto | 79,89% | 23,95% |
| C | Confirmação + trailing 0,75R | 229 | 1.630,30 | -626,60 | 1.920,83 | 5,66% | 12,59% | 7 | Em aberto | 83,73% | 18,37% |
| D | Confirmação + trailing 1,25R | 229 | 1.597,99 | -747,20 | 1.800,23 | 7,89% | 16,40% | 8 | Em aberto | 84,60% | 21,77% |
| E | Confirmação + trailing amplo | 229 | 1.608,01 | -678,47 | 1.868,96 | 8,09% | 14,88% | 8 | Em aberto | 82,01% | 20,75% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 2.547,43 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2022 | 2023 | 2024 | 2025 | 2026 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | -855,09 | -688,85 | -818,87 | -306,68 | 122,06 | -2.954,46 | -2.669,49 | -51,06 |
| A | -422,97 | -268,52 | -21,12 | -0,29 | 329,09 | -789,74 | -712,90 | -51,30 |
| B | -390,66 | -735,41 | -415,99 | 320,24 | 473,13 | -1.158,19 | -1.221,82 | -51,68 |
| C | -460,80 | -474,21 | -65,45 | -120,04 | 493,90 | -1.038,43 | -1.120,50 | -52,65 |
| D | -534,10 | -701,88 | -218,43 | -67,08 | 774,29 | -1.166,33 | -1.521,49 | -53,55 |
| E | -472,73 | -656,45 | -53,15 | -145,81 | 649,67 | -1.096,33 | -1.328,14 | -52,65 |
| F | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | — | 0,00 | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 108 | 218 | 216 | 1.235,18 | 3.782,61 | 0,00 | -2.547,43 | -9,85 |
| A | 73 | 84 | 0 | 753,93 | 1.137,74 | 0,00 | -383,81 | -5,03 |
| B | 167 | 197 | 0 | 1.892,67 | 2.641,36 | 0,00 | -748,69 | -4,25 |
| C | 116 | 113 | 0 | 1.003,70 | 1.630,30 | 0,00 | -626,60 | -5,63 |
| D | 94 | 135 | 0 | 850,79 | 1.597,99 | 0,00 | -747,20 | -6,71 |
| E | 105 | 124 | 0 | 929,54 | 1.608,01 | 0,00 | -678,47 | -6,10 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 542 | 542 | -2.547,43 | -2.547,43 | 0,00 | -0,00 | 0,00 | 0,00 |
| A | A | 229 | 157 | -673,21 | -383,81 | 289,40 | -479,42 | -5,23 | -5,22 |
| B | F | 542 | 364 | -1.983,09 | -748,69 | 1.234,40 | -1.206,40 | -8,73 | -11,31 |
| C | A | 229 | 229 | -673,21 | -626,60 | 46,61 | 13,14 | -2,41 | -2,09 |
| D | A | 229 | 229 | -673,21 | -747,20 | -73,99 | -19,17 | 1,40 | 1,31 |
| E | A | 229 | 229 | -673,21 | -678,47 | -5,26 | -9,15 | -0,12 | 0,30 |
| F | A | 229 | 0 | -673,21 | 0,00 | 673,21 | -1.617,16 | -15,00 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 185 | 39 | 74 | 1.328,83 | -656,68 | -50,49 | -7,44 |
| regime | baixa | 277 | 53 | 108 | 1.893,06 | -1.288,01 | -50,82 | -9,75 |
| regime | misto | 80 | 16 | 36 | 560,72 | -602,74 | -51,06 | -15,81 |
| vol | alta | 24 | 3 | 13 | 82,13 | -309,22 | -50,19 | -27,31 |
| vol | baixa | 303 | 50 | 135 | 2.410,87 | -2.683,35 | -51,06 | -18,56 |
| vol | normal | 215 | 55 | 70 | 1.289,61 | 445,14 | -50,82 | 4,34 |
| motivo | BE | 216 | 0 | 0 | 1.560,26 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 212 | 0 | 212 | 1.551,42 | -10.117,94 | -51,06 | -100,00 |
| motivo | TP | 92 | 92 | 0 | 548,73 | 7.098,48 | 70,72 | 161,74 |
| motivo | prazo | 22 | 16 | 6 | 122,20 | 472,03 | -40,26 | 44,95 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 53 | 23 | 30 | 388,70 | -247,28 | -51,30 | -9,58 |
| regime | baixa | 75 | 37 | 38 | 533,42 | 46,13 | -50,82 | 1,26 |
| regime | misto | 29 | 13 | 16 | 215,62 | -182,66 | -51,20 | -12,98 |
| vol | alta | 8 | 2 | 6 | 30,57 | -131,73 | -50,19 | -34,18 |
| vol | baixa | 95 | 39 | 56 | 769,96 | -690,99 | -51,30 | -14,93 |
| vol | normal | 54 | 32 | 22 | 337,21 | 438,91 | -51,20 | 16,74 |
| motivo | SL | 77 | 0 | 77 | 577,98 | -3.746,57 | -51,30 | -100,00 |
| motivo | TP | 19 | 19 | 0 | 128,94 | 1.493,25 | 75,00 | 161,17 |
| motivo | TRAIL | 44 | 44 | 0 | 328,90 | 1.765,64 | 17,29 | 82,41 |
| motivo | prazo | 17 | 10 | 7 | 101,92 | 103,87 | -33,66 | 12,67 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 121 | 58 | 63 | 929,42 | 85,24 | -51,68 | 1,45 |
| regime | baixa | 187 | 84 | 103 | 1.316,48 | -590,81 | -51,12 | -6,52 |
| regime | misto | 56 | 25 | 31 | 395,46 | -243,12 | -51,20 | -8,97 |
| vol | alta | 16 | 5 | 11 | 58,13 | -211,99 | -51,00 | -27,94 |
| vol | baixa | 216 | 89 | 127 | 1.749,89 | -1.261,66 | -51,30 | -12,04 |
| vol | normal | 132 | 73 | 59 | 833,34 | 724,96 | -51,68 | 11,34 |
| motivo | SL | 180 | 0 | 180 | 1.359,54 | -8.709,37 | -51,68 | -100,00 |
| motivo | TP | 49 | 49 | 0 | 318,78 | 3.830,71 | 72,32 | 161,39 |
| motivo | TRAIL | 98 | 98 | 0 | 732,94 | 3.939,49 | 16,38 | 82,80 |
| motivo | prazo | 37 | 20 | 17 | 230,10 | 190,48 | -38,28 | 10,65 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 40 | 38 | 546,97 | -133,22 | -52,44 | -3,52 |
| regime | baixa | 115 | 62 | 53 | 819,92 | -31,97 | -52,65 | -0,57 |
| regime | misto | 36 | 14 | 22 | 263,41 | -461,41 | -51,20 | -26,56 |
| vol | alta | 13 | 5 | 8 | 45,56 | -95,67 | -50,19 | -15,30 |
| vol | baixa | 124 | 53 | 71 | 1.003,55 | -1.104,37 | -52,44 | -18,29 |
| vol | normal | 92 | 58 | 34 | 581,19 | 573,44 | -52,65 | 12,82 |
| motivo | SL | 107 | 0 | 107 | 782,34 | -5.203,95 | -52,65 | -100,00 |
| motivo | TP | 20 | 20 | 0 | 130,62 | 1.581,77 | 75,00 | 161,45 |
| motivo | TRAIL | 94 | 94 | 0 | 667,94 | 3.087,84 | 16,38 | 67,64 |
| motivo | prazo | 8 | 2 | 6 | 49,40 | -92,26 | -34,65 | -23,80 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 32 | 46 | 540,20 | -287,53 | -53,55 | -7,62 |
| regime | baixa | 115 | 51 | 64 | 799,97 | 4,21 | -52,65 | 0,07 |
| regime | misto | 36 | 11 | 25 | 257,82 | -463,88 | -52,48 | -26,69 |
| vol | alta | 13 | 3 | 10 | 45,30 | -192,03 | -50,19 | -30,86 |
| vol | baixa | 124 | 43 | 81 | 987,12 | -1.177,30 | -53,55 | -19,52 |
| vol | normal | 92 | 48 | 44 | 565,57 | 622,13 | -52,65 | 13,90 |
| motivo | SL | 122 | 0 | 122 | 887,64 | -5.907,06 | -53,55 | -100,00 |
| motivo | TP | 41 | 41 | 0 | 265,23 | 3.233,70 | 72,32 | 161,43 |
| motivo | TRAIL | 38 | 38 | 0 | 276,90 | 1.779,21 | 25,60 | 95,44 |
| motivo | prazo | 28 | 15 | 13 | 168,22 | 146,95 | -35,64 | 10,86 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 78 | 35 | 43 | 540,73 | -181,58 | -52,44 | -4,81 |
| regime | baixa | 115 | 56 | 59 | 804,54 | -41,98 | -52,65 | -0,75 |
| regime | misto | 36 | 14 | 22 | 262,74 | -454,91 | -52,48 | -26,13 |
| vol | alta | 13 | 4 | 9 | 44,91 | -116,87 | -50,19 | -18,68 |
| vol | baixa | 124 | 48 | 76 | 995,78 | -1.297,39 | -52,44 | -21,52 |
| vol | normal | 92 | 53 | 39 | 567,32 | 735,79 | -52,65 | 16,45 |
| motivo | SL | 115 | 0 | 115 | 830,70 | -5.570,38 | -52,65 | -100,00 |
| motivo | TP | 36 | 36 | 0 | 225,33 | 2.840,14 | 72,32 | 161,62 |
| motivo | TRAIL | 58 | 58 | 0 | 433,68 | 1.974,84 | 13,20 | 69,72 |
| motivo | prazo | 20 | 11 | 9 | 118,30 | 76,93 | -35,64 | 7,94 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Cenários · Tickmill 2020–21

| Regra | Base | Altos | Extremos | Base + 1 min | Base + 5 min | Extremos + 5 min |
| --- | --- | --- | --- | --- | --- | --- |
| B4 | -728,74 | -1.432,74 | -1.939,60 | -505,03 | -949,30 | -2.404,57 |
| A | -411,74 | -583,67 | -764,76 | -647,64 | -454,28 | -636,10 |
| B | -511,19 | -688,93 | -1.264,19 | -721,87 | -654,74 | -1.483,89 |
| C | -643,59 | -786,80 | -925,50 | -768,06 | -724,58 | -816,10 |
| D | -230,90 | -419,07 | -662,55 | -594,51 | -207,78 | -646,12 |
| E | -436,40 | -588,56 | -790,12 | -646,06 | -334,24 | -664,85 |
| F | -423,16 | Sem entradas | Sem entradas | -710,97 | -471,63 | Sem entradas |

## Tickmill 2020–21 · Base

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 242 | 707,33 | -728,74 | 0,00 | 13,21% | 16,37% | 5 | Em aberto | 86,58% | 20,86% |
| A | Confirmação + amplitude | 66 | 193,98 | -411,74 | 317,00 | 4,73% | 6,77% | 3 | Em aberto | 89,96% | 10,07% |
| B | Espera 1 min + amplitude | 174 | 521,76 | -511,19 | 217,55 | 8,15% | 9,24% | 7 | Em aberto | 79,14% | 17,10% |
| C | Confirmação + trailing 0,75R | 92 | 271,00 | -643,59 | 85,15 | 5,52% | 7,59% | 5 | Em aberto | 96,19% | 12,71% |
| D | Confirmação + trailing 1,25R | 92 | 272,57 | -230,90 | 497,84 | 5,90% | 6,63% | 6 | Em aberto | 69,60% | 11,49% |
| E | Confirmação + trailing amplo | 92 | 271,27 | -436,40 | 292,34 | 5,89% | 6,99% | 5 | Em aberto | 84,70% | 12,36% |
| F | Confirmação + spread até 1 pip | 92 | 271,46 | -423,16 | 305,58 | 6,11% | 6,89% | 5 | Em aberto | 84,07% | 12,19% |

| Regra | 2020 | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- |
| B4 | 547,31 | -1.276,05 | -1.168,10 | -1.276,05 | -54,40 |
| A | -13,92 | -397,82 | -821,16 | -397,82 | -50,94 |
| B | 148,81 | -660,00 | -930,13 | -660,00 | -51,68 |
| C | -212,91 | -430,68 | -1.048,87 | -430,68 | -50,02 |
| D | 181,21 | -412,11 | -651,96 | -412,11 | -51,68 |
| E | -43,64 | -392,76 | -847,73 | -392,76 | -50,40 |
| F | -3,88 | -419,28 | -834,49 | -419,28 | -50,37 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 52 | 97 | 93 | -21,41 | 707,33 | 0,00 | -728,74 | -6,28 |
| A | 28 | 38 | 0 | -217,76 | 193,98 | 0,00 | -411,74 | -12,70 |
| B | 80 | 94 | 0 | 10,57 | 521,76 | 0,00 | -511,19 | -6,05 |
| C | 44 | 48 | 0 | -372,59 | 271,00 | 0,00 | -643,59 | -14,38 |
| D | 40 | 52 | 0 | 41,67 | 272,57 | 0,00 | -230,90 | -5,07 |
| E | 41 | 51 | 0 | -165,13 | 271,27 | 0,00 | -436,40 | -9,65 |
| F | 41 | 51 | 0 | -151,70 | 271,46 | 0,00 | -423,16 | -9,37 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 242 | 242 | -728,74 | -728,74 | 0,00 | 0,00 | 0,00 | -0,00 |
| A | A | 92 | 66 | -423,16 | -411,74 | 11,42 | -77,48 | -0,11 | -2,12 |
| B | F | 242 | 174 | -701,15 | -511,19 | 189,96 | -201,32 | -5,38 | -4,20 |
| C | A | 92 | 92 | -423,16 | -643,59 | -220,43 | -0,46 | 0,71 | 0,52 |
| D | A | 92 | 92 | -423,16 | -230,90 | 192,26 | 1,11 | -0,26 | -0,71 |
| E | A | 92 | 92 | -423,16 | -436,40 | -13,24 | -0,19 | 0,11 | 0,17 |
| F | A | 92 | 92 | -423,16 | -423,16 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 84 | 18 | 36 | 236,96 | -423,44 | -53,90 | -10,35 |
| regime | baixa | 125 | 26 | 46 | 373,05 | -155,99 | -52,49 | -2,63 |
| regime | misto | 33 | 8 | 15 | 97,32 | -149,31 | -54,40 | -9,38 |
| vol | alta | 11 | 5 | 2 | 16,80 | 235,39 | -49,14 | 45,33 |
| vol | baixa | 141 | 26 | 62 | 468,29 | -865,59 | -53,90 | -12,70 |
| vol | normal | 90 | 21 | 33 | 222,24 | -98,54 | -54,40 | -2,30 |
| motivo | BE | 93 | 0 | 0 | 275,70 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 96 | 0 | 96 | 301,50 | -4.588,89 | -54,40 | -100,00 |
| motivo | TP | 44 | 44 | 0 | 113,13 | 3.544,33 | 70,56 | 165,69 |
| motivo | prazo | 9 | 8 | 1 | 17,00 | 315,82 | -9,60 | 73,57 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 19 | 14 | 5 | 47,08 | 447,14 | -49,91 | 48,08 |
| regime | baixa | 34 | 10 | 24 | 105,00 | -567,09 | -50,94 | -33,90 |
| regime | misto | 13 | 4 | 9 | 41,90 | -291,79 | -50,68 | -45,67 |
| vol | alta | 4 | 3 | 1 | 4,84 | 114,26 | -50,94 | 57,08 |
| vol | baixa | 38 | 13 | 25 | 130,62 | -537,02 | -50,68 | -28,70 |
| vol | normal | 24 | 12 | 12 | 58,52 | 11,02 | -50,19 | 0,94 |
| motivo | SL | 37 | 0 | 37 | 116,20 | -1.820,01 | -50,94 | -100,00 |
| motivo | TP | 8 | 8 | 0 | 21,78 | 648,99 | 79,38 | 165,53 |
| motivo | TRAIL | 15 | 15 | 0 | 40,50 | 600,20 | 28,80 | 81,50 |
| motivo | prazo | 6 | 5 | 1 | 15,50 | 159,08 | -8,96 | 54,31 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 56 | 29 | 27 | 157,21 | 109,24 | -51,52 | 3,98 |
| regime | baixa | 93 | 44 | 49 | 290,30 | -78,95 | -50,68 | -1,76 |
| regime | misto | 25 | 7 | 18 | 74,25 | -541,48 | -51,68 | -44,63 |
| vol | alta | 9 | 7 | 2 | 14,33 | 239,10 | -48,80 | 56,24 |
| vol | baixa | 99 | 40 | 59 | 338,17 | -737,24 | -51,52 | -15,25 |
| vol | normal | 66 | 33 | 33 | 169,26 | -13,05 | -51,68 | -0,41 |
| motivo | SL | 91 | 0 | 91 | 296,70 | -4.433,60 | -51,68 | -100,00 |
| motivo | TP | 20 | 20 | 0 | 56,16 | 1.604,32 | 76,44 | 165,56 |
| motivo | TRAIL | 53 | 53 | 0 | 144,80 | 2.131,36 | 27,72 | 82,95 |
| motivo | prazo | 10 | 7 | 3 | 24,10 | 186,73 | -13,00 | 38,68 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 17 | 11 | 72,14 | 57,69 | -50,02 | 4,25 |
| regime | baixa | 47 | 19 | 28 | 145,39 | -579,33 | -49,98 | -25,31 |
| regime | misto | 17 | 8 | 9 | 53,47 | -121,95 | -49,68 | -14,71 |
| vol | alta | 4 | 3 | 1 | 4,54 | 107,43 | -42,45 | 58,22 |
| vol | baixa | 54 | 21 | 33 | 181,93 | -824,50 | -50,02 | -31,21 |
| vol | normal | 34 | 20 | 14 | 84,53 | 73,48 | -49,98 | 4,46 |
| motivo | SL | 47 | 0 | 47 | 147,50 | -2.289,47 | -50,02 | -100,00 |
| motivo | TP | 6 | 6 | 0 | 16,20 | 484,66 | 79,38 | 165,49 |
| motivo | TRAIL | 35 | 35 | 0 | 95,80 | 1.064,88 | 14,57 | 62,77 |
| motivo | prazo | 4 | 3 | 1 | 11,50 | 96,34 | -8,96 | 49,05 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 15 | 13 | 72,18 | 241,04 | -51,52 | 17,41 |
| regime | baixa | 47 | 18 | 29 | 145,63 | -336,61 | -51,68 | -14,48 |
| regime | misto | 17 | 7 | 10 | 54,76 | -135,33 | -51,06 | -15,93 |
| vol | alta | 4 | 3 | 1 | 4,70 | 167,46 | -50,94 | 83,66 |
| vol | baixa | 54 | 19 | 35 | 183,49 | -573,52 | -51,68 | -21,32 |
| vol | normal | 34 | 18 | 16 | 84,38 | 175,16 | -50,22 | 10,50 |
| motivo | SL | 50 | 0 | 50 | 159,20 | -2.482,60 | -51,68 | -100,00 |
| motivo | TP | 16 | 16 | 0 | 38,97 | 1.315,42 | 79,38 | 165,64 |
| motivo | TRAIL | 13 | 13 | 0 | 43,70 | 626,75 | 30,68 | 96,92 |
| motivo | prazo | 13 | 11 | 2 | 30,70 | 309,53 | -8,96 | 48,74 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 72,23 | 143,25 | -50,22 | 10,40 |
| regime | baixa | 47 | 18 | 29 | 145,14 | -409,76 | -50,40 | -17,80 |
| regime | misto | 17 | 7 | 10 | 53,90 | -169,89 | -50,22 | -20,23 |
| vol | alta | 4 | 3 | 1 | 4,74 | 107,49 | -42,45 | 56,08 |
| vol | baixa | 54 | 19 | 35 | 182,45 | -703,31 | -50,40 | -26,37 |
| vol | normal | 34 | 19 | 15 | 84,08 | 159,42 | -50,22 | 9,60 |
| motivo | SL | 50 | 0 | 50 | 158,40 | -2.461,16 | -50,40 | -100,00 |
| motivo | TP | 14 | 14 | 0 | 36,27 | 1.138,30 | 79,38 | 165,58 |
| motivo | TRAIL | 19 | 19 | 0 | 52,20 | 635,72 | 17,75 | 68,29 |
| motivo | prazo | 9 | 8 | 1 | 24,40 | 250,74 | -8,96 | 56,93 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 72,03 | 207,61 | -50,18 | 15,11 |
| regime | baixa | 47 | 18 | 29 | 145,26 | -438,22 | -50,37 | -19,03 |
| regime | misto | 17 | 7 | 10 | 54,17 | -192,55 | -50,22 | -22,92 |
| vol | alta | 4 | 3 | 1 | 4,74 | 122,75 | -42,45 | 64,04 |
| vol | baixa | 54 | 19 | 35 | 182,15 | -674,31 | -50,37 | -25,32 |
| vol | normal | 34 | 19 | 15 | 84,57 | 128,40 | -50,22 | 7,73 |
| motivo | SL | 50 | 0 | 50 | 158,10 | -2.457,50 | -50,37 | -100,00 |
| motivo | TP | 12 | 12 | 0 | 31,86 | 976,34 | 79,38 | 165,55 |
| motivo | TRAIL | 22 | 22 | 0 | 60,30 | 853,20 | 28,80 | 79,05 |
| motivo | prazo | 8 | 7 | 1 | 21,20 | 204,80 | -8,96 | 52,54 |

## Tickmill 2020–21 · Altos

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 242 | 1.235,70 | -1.432,74 | 0,00 | 14,14% | 17,72% | 5 | Em aberto | 98,23% | 25,07% |
| A | Confirmação + amplitude | 66 | 339,78 | -583,67 | 849,07 | 5,69% | 7,86% | 3 | Em aberto | 96,79% | 11,26% |
| B | Espera 1 min + amplitude | 174 | 913,53 | -688,93 | 743,81 | 9,59% | 10,81% | 7 | Em aberto | 86,58% | 18,25% |
| C | Confirmação + trailing 0,75R | 92 | 477,48 | -786,80 | 645,94 | 6,49% | 8,80% | 5 | Em aberto | 98,44% | 13,83% |
| D | Confirmação + trailing 1,25R | 92 | 476,01 | -419,07 | 1.013,67 | 7,63% | 8,39% | 7 | Em aberto | 81,14% | 13,43% |
| E | Confirmação + trailing amplo | 92 | 475,41 | -588,56 | 844,18 | 6,30% | 7,71% | 5 | Em aberto | 92,04% | 13,25% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 1.432,74 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2020 | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- |
| B4 | -62,53 | -1.370,21 | -1.847,17 | -1.370,21 | -51,62 |
| A | -81,96 | -501,71 | -985,34 | -501,71 | -50,12 |
| B | 131,96 | -820,89 | -1.099,11 | -820,89 | -51,52 |
| C | -262,45 | -524,35 | -1.185,52 | -524,35 | -50,12 |
| D | 172,60 | -591,67 | -833,34 | -591,67 | -51,80 |
| E | -139,53 | -449,03 | -994,74 | -449,03 | -50,70 |
| F | 0,00 | 0,00 | — | 0,00 | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 48 | 104 | 91 | -197,04 | 1.235,70 | 0,00 | -1.432,74 | -12,44 |
| A | 27 | 39 | 0 | -243,89 | 339,78 | 0,00 | -583,67 | -18,21 |
| B | 79 | 95 | 0 | 224,60 | 913,53 | 0,00 | -688,93 | -8,21 |
| C | 43 | 49 | 0 | -309,32 | 477,48 | 0,00 | -786,80 | -17,63 |
| D | 38 | 54 | 0 | 56,94 | 476,01 | 0,00 | -419,07 | -9,22 |
| E | 40 | 52 | 0 | -113,15 | 475,41 | 0,00 | -588,56 | -13,07 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 242 | 242 | -1.432,74 | -1.432,74 | 0,00 | -0,00 | 0,00 | 0,00 |
| A | A | 92 | 66 | -612,08 | -583,67 | 28,41 | -137,25 | -0,19 | -2,16 |
| B | F | 242 | 174 | -1.000,41 | -688,93 | 311,48 | -348,24 | -6,03 | -5,24 |
| C | A | 92 | 92 | -612,08 | -786,80 | -174,72 | 0,45 | 0,74 | 0,41 |
| D | A | 92 | 92 | -612,08 | -419,07 | 193,01 | -1,02 | 0,33 | 0,02 |
| E | A | 92 | 92 | -612,08 | -588,56 | 23,52 | -1,62 | -0,34 | -0,16 |
| F | A | 92 | 0 | -612,08 | 0,00 | 612,08 | -477,03 | -8,05 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 84 | 17 | 37 | 412,05 | -569,80 | -51,62 | -14,10 |
| regime | baixa | 125 | 24 | 50 | 654,03 | -568,81 | -51,24 | -9,63 |
| regime | misto | 33 | 7 | 17 | 169,62 | -294,13 | -50,40 | -18,70 |
| vol | alta | 11 | 5 | 2 | 29,46 | 228,31 | -49,42 | 43,98 |
| vol | baixa | 141 | 25 | 67 | 814,38 | -1.234,18 | -51,48 | -18,30 |
| vol | normal | 90 | 18 | 35 | 391,86 | -426,87 | -51,62 | -10,03 |
| motivo | BE | 91 | 0 | 1 | 466,02 | -0,26 | -0,26 | -0,01 |
| motivo | SL | 102 | 0 | 102 | 570,42 | -4.845,24 | -51,62 | -100,01 |
| motivo | TP | 39 | 39 | 0 | 164,70 | 3.055,57 | 70,56 | 163,72 |
| motivo | prazo | 10 | 9 | 1 | 34,56 | 357,19 | -11,20 | 75,98 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 19 | 14 | 5 | 83,55 | 365,08 | -48,90 | 39,51 |
| regime | baixa | 34 | 9 | 25 | 182,25 | -643,87 | -50,12 | -39,13 |
| regime | misto | 13 | 4 | 9 | 73,98 | -304,88 | -49,98 | -47,91 |
| vol | alta | 4 | 3 | 1 | 7,98 | 114,48 | -42,55 | 61,73 |
| vol | baixa | 38 | 12 | 26 | 227,64 | -627,46 | -50,12 | -33,88 |
| vol | normal | 24 | 12 | 12 | 104,16 | -70,69 | -50,10 | -6,05 |
| motivo | SL | 38 | 0 | 38 | 210,60 | -1.847,43 | -50,12 | -100,00 |
| motivo | TP | 7 | 7 | 0 | 30,90 | 555,92 | 76,44 | 163,52 |
| motivo | TRAIL | 15 | 15 | 0 | 72,72 | 566,76 | 29,14 | 77,99 |
| motivo | prazo | 6 | 5 | 1 | 25,56 | 141,08 | -10,80 | 48,34 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 56 | 29 | 27 | 275,40 | 82,61 | -51,52 | 3,03 |
| regime | baixa | 93 | 43 | 50 | 507,09 | -199,90 | -51,24 | -4,47 |
| regime | misto | 25 | 7 | 18 | 131,04 | -571,64 | -50,40 | -47,57 |
| vol | alta | 9 | 7 | 2 | 24,99 | 229,03 | -49,20 | 54,10 |
| vol | baixa | 99 | 39 | 60 | 589,62 | -807,96 | -50,76 | -16,83 |
| vol | normal | 66 | 33 | 33 | 298,92 | -110,00 | -51,52 | -3,47 |
| motivo | SL | 92 | 0 | 92 | 527,58 | -4.438,74 | -51,52 | -100,00 |
| motivo | TP | 19 | 19 | 0 | 86,25 | 1.491,72 | 73,50 | 163,48 |
| motivo | TRAIL | 51 | 51 | 0 | 247,86 | 2.037,76 | 29,14 | 82,40 |
| motivo | prazo | 12 | 9 | 3 | 51,84 | 220,33 | -15,00 | 38,52 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 17 | 11 | 128,58 | 23,66 | -49,60 | 1,74 |
| regime | baixa | 47 | 18 | 29 | 254,82 | -662,77 | -50,12 | -29,13 |
| regime | misto | 17 | 8 | 9 | 94,08 | -147,69 | -49,47 | -17,88 |
| vol | alta | 4 | 3 | 1 | 7,98 | 105,12 | -42,55 | 56,68 |
| vol | baixa | 54 | 20 | 34 | 319,44 | -911,76 | -50,12 | -34,67 |
| vol | normal | 34 | 20 | 14 | 150,06 | 19,84 | -50,10 | 1,20 |
| motivo | SL | 48 | 0 | 48 | 266,58 | -2.328,33 | -50,12 | -100,00 |
| motivo | TP | 6 | 6 | 0 | 26,40 | 475,16 | 76,44 | 163,49 |
| motivo | TRAIL | 35 | 35 | 0 | 170,10 | 996,03 | 11,70 | 58,74 |
| motivo | prazo | 3 | 2 | 1 | 14,40 | 70,34 | -11,20 | 47,31 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 15 | 13 | 127,23 | 170,87 | -50,70 | 12,39 |
| regime | baixa | 47 | 17 | 30 | 252,57 | -342,89 | -51,52 | -14,79 |
| regime | misto | 17 | 6 | 11 | 96,21 | -247,05 | -51,80 | -29,20 |
| vol | alta | 4 | 3 | 1 | 7,95 | 160,29 | -51,06 | 81,13 |
| vol | baixa | 54 | 17 | 37 | 319,29 | -715,78 | -51,80 | -26,74 |
| vol | normal | 34 | 18 | 16 | 148,77 | 136,42 | -50,61 | 8,17 |
| motivo | SL | 52 | 0 | 52 | 295,92 | -2.573,01 | -51,80 | -100,00 |
| motivo | TP | 17 | 17 | 0 | 69,75 | 1.372,50 | 76,44 | 163,72 |
| motivo | TRAIL | 10 | 10 | 0 | 55,98 | 473,07 | 27,50 | 95,92 |
| motivo | prazo | 13 | 11 | 2 | 54,36 | 308,37 | -11,20 | 48,29 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 127,62 | 59,00 | -50,70 | 4,31 |
| regime | baixa | 47 | 17 | 30 | 254,31 | -516,70 | -50,53 | -22,47 |
| regime | misto | 17 | 7 | 10 | 93,48 | -130,86 | -50,16 | -15,66 |
| vol | alta | 4 | 3 | 1 | 7,98 | 100,31 | -42,55 | 54,09 |
| vol | baixa | 54 | 18 | 36 | 319,05 | -756,35 | -50,70 | -28,41 |
| vol | normal | 34 | 19 | 15 | 148,38 | 67,48 | -50,10 | 4,08 |
| motivo | SL | 51 | 0 | 51 | 286,38 | -2.500,16 | -50,70 | -100,00 |
| motivo | TP | 14 | 14 | 0 | 60,15 | 1.123,46 | 76,44 | 163,68 |
| motivo | TRAIL | 18 | 18 | 0 | 87,30 | 565,38 | 15,75 | 64,58 |
| motivo | prazo | 9 | 8 | 1 | 41,58 | 222,76 | -11,20 | 50,56 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Tickmill 2020–21 · Extremos

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 242 | 1.739,39 | -1.939,60 | 0,00 | 17,34% | 21,59% | 5 | Em aberto | 99,81% | 29,35% |
| A | Confirmação + amplitude | 66 | 482,58 | -764,76 | 1.174,84 | 7,23% | 9,67% | 5 | Em aberto | 98,22% | 13,38% |
| B | Espera 1 min + amplitude | 174 | 1.282,01 | -1.264,19 | 675,41 | 11,82% | 14,31% | 8 | Em aberto | 98,03% | 22,62% |
| C | Confirmação + trailing 0,75R | 92 | 679,60 | -925,50 | 1.014,10 | 7,24% | 9,96% | 6 | Em aberto | 99,49% | 15,30% |
| D | Confirmação + trailing 1,25R | 92 | 672,12 | -662,55 | 1.277,05 | 8,99% | 10,40% | 7 | Em aberto | 91,24% | 15,36% |
| E | Confirmação + trailing amplo | 92 | 673,73 | -790,12 | 1.149,48 | 8,00% | 9,97% | 6 | Em aberto | 95,43% | 15,57% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 1.939,60 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2020 | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- |
| B4 | -246,79 | -1.692,81 | -2.347,38 | -1.692,81 | -51,15 |
| A | -85,29 | -679,47 | -1.163,41 | -679,47 | -50,53 |
| B | -161,11 | -1.103,08 | -1.665,47 | -1.103,08 | -50,22 |
| C | -316,21 | -609,29 | -1.312,47 | -609,29 | -50,00 |
| D | 81,82 | -744,37 | -1.068,89 | -744,37 | -51,80 |
| E | -120,91 | -669,21 | -1.196,05 | -669,21 | -50,82 |
| F | 0,00 | 0,00 | — | 0,00 | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 47 | 113 | 83 | -200,21 | 1.739,39 | 0,00 | -1.939,60 | -16,99 |
| A | 25 | 41 | 0 | -282,18 | 482,58 | 0,00 | -764,76 | -23,90 |
| B | 73 | 101 | 0 | 17,82 | 1.282,01 | 0,00 | -1.264,19 | -15,25 |
| C | 42 | 50 | 0 | -245,90 | 679,60 | 0,00 | -925,50 | -20,78 |
| D | 36 | 56 | 0 | 9,57 | 672,12 | 0,00 | -662,55 | -14,67 |
| E | 38 | 54 | 0 | -116,39 | 673,73 | 0,00 | -790,12 | -17,59 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 242 | 242 | -1.939,60 | -1.939,60 | -0,00 | -0,00 | 0,00 | 0,00 |
| A | A | 92 | 66 | -772,49 | -764,76 | 7,73 | -194,44 | 0,01 | -1,92 |
| B | F | 242 | 174 | -1.665,86 | -1.264,19 | 401,67 | -480,72 | -6,36 | -5,67 |
| C | A | 92 | 92 | -772,49 | -925,50 | -153,01 | 2,58 | 0,30 | 0,00 |
| D | A | 92 | 92 | -772,49 | -662,55 | 109,94 | -4,90 | 0,74 | 0,06 |
| E | A | 92 | 92 | -772,49 | -790,12 | -17,63 | -3,29 | 0,31 | 0,27 |
| F | A | 92 | 0 | -772,49 | 0,00 | 772,49 | -677,02 | -9,66 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 84 | 16 | 40 | 580,56 | -740,22 | -51,15 | -18,46 |
| regime | baixa | 125 | 24 | 55 | 921,07 | -857,83 | -50,16 | -14,66 |
| regime | misto | 33 | 7 | 18 | 237,76 | -341,55 | -50,32 | -21,95 |
| vol | alta | 11 | 5 | 2 | 41,23 | 220,04 | -49,70 | 43,05 |
| vol | baixa | 141 | 25 | 72 | 1.144,99 | -1.408,67 | -51,15 | -21,04 |
| vol | normal | 90 | 17 | 39 | 553,17 | -750,97 | -50,40 | -17,83 |
| motivo | BE | 83 | 0 | 1 | 593,58 | -0,46 | -0,46 | -0,01 |
| motivo | SL | 111 | 0 | 111 | 871,26 | -5.224,81 | -51,15 | -100,01 |
| motivo | TP | 38 | 38 | 0 | 222,81 | 2.934,58 | 66,12 | 161,81 |
| motivo | prazo | 10 | 9 | 1 | 51,74 | 351,09 | -12,80 | 74,23 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 19 | 13 | 6 | 117,94 | 327,43 | -49,50 | 35,55 |
| regime | baixa | 34 | 8 | 26 | 259,34 | -776,46 | -50,53 | -47,28 |
| regime | misto | 13 | 4 | 9 | 105,30 | -315,73 | -50,32 | -49,57 |
| vol | alta | 4 | 3 | 1 | 12,22 | 92,04 | -42,65 | 49,38 |
| vol | baixa | 38 | 12 | 26 | 323,35 | -649,70 | -50,53 | -34,99 |
| vol | normal | 24 | 10 | 14 | 147,01 | -207,10 | -50,32 | -17,90 |
| motivo | SL | 39 | 0 | 39 | 305,50 | -1.888,15 | -50,53 | -100,08 |
| motivo | TP | 6 | 6 | 0 | 40,32 | 475,26 | 76,61 | 161,11 |
| motivo | TRAIL | 14 | 14 | 0 | 96,46 | 532,50 | 24,84 | 78,22 |
| motivo | prazo | 7 | 5 | 2 | 40,30 | 115,63 | -12,96 | 34,22 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 56 | 27 | 29 | 386,17 | -63,75 | -50,22 | -2,37 |
| regime | baixa | 93 | 39 | 54 | 711,24 | -622,47 | -49,95 | -14,11 |
| regime | misto | 25 | 7 | 18 | 184,60 | -577,97 | -49,81 | -48,60 |
| vol | alta | 9 | 7 | 2 | 35,92 | 196,30 | -47,12 | 46,92 |
| vol | baixa | 99 | 36 | 63 | 826,76 | -1.105,03 | -50,16 | -23,27 |
| vol | normal | 66 | 30 | 36 | 419,33 | -355,46 | -50,22 | -11,39 |
| motivo | SL | 97 | 0 | 97 | 784,68 | -4.621,15 | -50,22 | -100,03 |
| motivo | TP | 18 | 18 | 0 | 114,87 | 1.376,83 | 71,52 | 161,29 |
| motivo | TRAIL | 46 | 46 | 0 | 305,24 | 1.799,08 | 24,84 | 81,73 |
| motivo | prazo | 13 | 9 | 4 | 77,22 | 181,05 | -16,32 | 29,49 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 17 | 11 | 183,56 | 2,65 | -49,50 | 0,20 |
| regime | baixa | 47 | 17 | 30 | 362,65 | -768,53 | -50,00 | -33,77 |
| regime | misto | 17 | 8 | 9 | 133,39 | -159,62 | -49,40 | -19,44 |
| vol | alta | 4 | 3 | 1 | 12,22 | 82,68 | -42,65 | 44,36 |
| vol | baixa | 54 | 20 | 34 | 452,36 | -897,86 | -50,00 | -34,17 |
| vol | normal | 34 | 19 | 15 | 215,02 | -110,32 | -49,82 | -6,72 |
| motivo | SL | 49 | 0 | 49 | 386,36 | -2.371,70 | -50,00 | -100,07 |
| motivo | TP | 5 | 5 | 0 | 34,02 | 386,97 | 76,61 | 160,84 |
| motivo | TRAIL | 34 | 34 | 0 | 233,74 | 961,23 | 9,30 | 58,22 |
| motivo | prazo | 4 | 3 | 1 | 25,48 | 98,00 | -12,96 | 50,78 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 14 | 14 | 181,30 | 47,75 | -51,22 | 3,47 |
| regime | baixa | 47 | 16 | 31 | 356,21 | -487,60 | -51,80 | -21,23 |
| regime | misto | 17 | 6 | 11 | 134,61 | -222,70 | -51,12 | -26,40 |
| vol | alta | 4 | 3 | 1 | 12,09 | 139,05 | -51,18 | 70,03 |
| vol | baixa | 54 | 17 | 37 | 450,26 | -734,48 | -51,80 | -27,60 |
| vol | normal | 34 | 16 | 18 | 209,77 | -67,12 | -50,82 | -4,05 |
| motivo | SL | 54 | 0 | 54 | 431,86 | -2.652,85 | -51,80 | -100,06 |
| motivo | TP | 16 | 16 | 0 | 94,92 | 1.275,64 | 77,09 | 161,73 |
| motivo | TRAIL | 9 | 9 | 0 | 68,38 | 436,51 | 33,90 | 98,24 |
| motivo | prazo | 13 | 11 | 2 | 76,96 | 278,15 | -12,96 | 43,94 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 15 | 13 | 180,11 | 51,25 | -50,10 | 3,75 |
| regime | baixa | 47 | 16 | 31 | 360,16 | -665,57 | -50,82 | -29,07 |
| regime | misto | 17 | 7 | 10 | 133,46 | -175,80 | -49,95 | -21,06 |
| vol | alta | 4 | 3 | 1 | 11,42 | 98,00 | -42,65 | 52,58 |
| vol | baixa | 54 | 18 | 36 | 449,79 | -786,92 | -50,82 | -29,69 |
| vol | normal | 34 | 17 | 17 | 212,52 | -101,20 | -50,30 | -6,12 |
| motivo | SL | 52 | 0 | 52 | 412,88 | -2.539,74 | -50,82 | -100,06 |
| motivo | TP | 13 | 13 | 0 | 78,33 | 1.036,30 | 77,81 | 161,77 |
| motivo | TRAIL | 17 | 17 | 0 | 119,86 | 525,01 | 13,75 | 63,35 |
| motivo | prazo | 10 | 8 | 2 | 62,66 | 188,31 | -12,96 | 38,92 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Tickmill 2020–21 · Base + 1 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 242 | 712,16 | -505,03 | 0,00 | 8,73% | 12,89% | 5 | Em aberto | 76,38% | 18,75% |
| A | Confirmação + amplitude | 66 | 194,08 | -647,64 | -142,61 | 5,84% | 8,00% | 5 | Em aberto | 98,01% | 11,73% |
| B | Espera 1 min + amplitude | 174 | 522,44 | -721,87 | -216,84 | 8,46% | 9,56% | 7 | Em aberto | 88,22% | 18,19% |
| C | Confirmação + trailing 0,75R | 92 | 272,52 | -768,06 | -263,03 | 7,16% | 9,21% | 6 | Em aberto | 97,67% | 14,29% |
| D | Confirmação + trailing 1,25R | 92 | 270,93 | -594,51 | -89,48 | 8,57% | 9,48% | 7 | Em aberto | 88,73% | 14,86% |
| E | Confirmação + trailing amplo | 92 | 270,48 | -646,06 | -141,03 | 7,05% | 7,93% | 6 | Em aberto | 93,49% | 13,95% |
| F | Confirmação + spread até 1 pip | 92 | 271,11 | -710,97 | -205,94 | 7,09% | 8,52% | 6 | Em aberto | 95,87% | 14,19% |

| Regra | 2020 | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- |
| B4 | 316,91 | -821,94 | -937,77 | -821,94 | -53,30 |
| A | -135,47 | -512,17 | -1.036,47 | -512,17 | -50,37 |
| B | -26,23 | -695,64 | -1.131,67 | -695,64 | -50,96 |
| C | -187,18 | -580,88 | -1.137,39 | -580,88 | -50,37 |
| D | 65,09 | -659,60 | -1.008,78 | -659,60 | -51,68 |
| E | -170,40 | -475,66 | -1.054,04 | -475,66 | -50,53 |
| F | -136,52 | -574,45 | -1.120,04 | -574,45 | -50,37 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 52 | 92 | 98 | 207,13 | 712,16 | 0,00 | -505,03 | -4,33 |
| A | 27 | 39 | 0 | -453,56 | 194,08 | 0,00 | -647,64 | -20,14 |
| B | 79 | 95 | 0 | -199,43 | 522,44 | 0,00 | -721,87 | -8,55 |
| C | 44 | 48 | 0 | -495,54 | 272,52 | 0,00 | -768,06 | -17,11 |
| D | 36 | 56 | 0 | -323,58 | 270,93 | 0,00 | -594,51 | -13,12 |
| E | 40 | 52 | 0 | -375,58 | 270,48 | 0,00 | -646,06 | -14,38 |
| F | 40 | 52 | 0 | -439,86 | 271,11 | 0,00 | -710,97 | -15,85 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 242 | 242 | -505,03 | -505,03 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 92 | 66 | -710,97 | -647,64 | 63,33 | -77,03 | -0,52 | -2,45 |
| B | F | 242 | 174 | -867,53 | -721,87 | 145,66 | -200,54 | -5,57 | -4,10 |
| C | A | 92 | 92 | -710,97 | -768,06 | -57,09 | 1,41 | 0,69 | 0,10 |
| D | A | 92 | 92 | -710,97 | -594,51 | 116,46 | -0,18 | 0,97 | 0,68 |
| E | A | 92 | 92 | -710,97 | -646,06 | 64,91 | -0,63 | -0,58 | -0,23 |
| F | A | 92 | 92 | -710,97 | -710,97 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 84 | 15 | 33 | 237,88 | -459,42 | -53,30 | -11,24 |
| regime | baixa | 125 | 29 | 42 | 376,16 | 212,64 | -52,49 | 3,56 |
| regime | misto | 33 | 8 | 17 | 98,12 | -258,25 | -52,44 | -16,15 |
| vol | alta | 11 | 5 | 2 | 17,00 | 235,79 | -49,14 | 45,08 |
| vol | baixa | 141 | 26 | 58 | 470,50 | -663,47 | -53,30 | -9,71 |
| vol | normal | 90 | 21 | 32 | 224,66 | -77,35 | -52,80 | -1,80 |
| motivo | BE | 98 | 0 | 0 | 292,50 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 90 | 0 | 90 | 284,80 | -4.356,24 | -53,30 | -100,00 |
| motivo | TP | 44 | 44 | 0 | 114,66 | 3.530,69 | 73,50 | 165,68 |
| motivo | prazo | 10 | 8 | 2 | 20,20 | 320,52 | -12,48 | 67,76 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 19 | 14 | 5 | 47,50 | 347,33 | -49,91 | 37,63 |
| regime | baixa | 34 | 8 | 26 | 104,98 | -764,05 | -50,37 | -46,08 |
| regime | misto | 13 | 5 | 8 | 41,60 | -230,92 | -49,68 | -36,40 |
| vol | alta | 4 | 3 | 1 | 4,80 | 100,65 | -42,45 | 53,51 |
| vol | baixa | 38 | 13 | 25 | 130,28 | -601,44 | -50,37 | -32,33 |
| vol | normal | 24 | 11 | 13 | 59,00 | -146,85 | -49,98 | -12,58 |
| motivo | SL | 38 | 0 | 38 | 118,00 | -1.854,64 | -50,37 | -100,00 |
| motivo | TP | 4 | 4 | 0 | 12,78 | 323,31 | 79,87 | 165,38 |
| motivo | TRAIL | 19 | 19 | 0 | 51,30 | 745,03 | 19,20 | 80,82 |
| motivo | prazo | 5 | 4 | 1 | 12,00 | 138,66 | -9,52 | 56,93 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 56 | 29 | 27 | 157,13 | 39,83 | -50,96 | 1,46 |
| regime | baixa | 93 | 42 | 51 | 291,17 | -284,61 | -50,68 | -6,32 |
| regime | misto | 25 | 8 | 17 | 74,14 | -477,09 | -49,75 | -39,42 |
| vol | alta | 9 | 7 | 2 | 14,49 | 219,11 | -48,80 | 51,54 |
| vol | baixa | 99 | 39 | 60 | 337,73 | -885,40 | -50,40 | -18,36 |
| vol | normal | 66 | 33 | 33 | 170,22 | -55,58 | -50,96 | -1,74 |
| motivo | SL | 92 | 0 | 92 | 298,90 | -4.463,88 | -50,96 | -100,00 |
| motivo | TP | 16 | 16 | 0 | 47,34 | 1.282,22 | 77,48 | 165,53 |
| motivo | TRAIL | 55 | 55 | 0 | 149,10 | 2.239,89 | 19,20 | 83,81 |
| motivo | prazo | 11 | 8 | 3 | 27,10 | 219,90 | -12,50 | 41,49 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 17 | 11 | 72,50 | 54,50 | -50,22 | 4,00 |
| regime | baixa | 47 | 19 | 28 | 146,25 | -680,52 | -50,37 | -29,71 |
| regime | misto | 17 | 8 | 9 | 53,77 | -142,04 | -50,22 | -17,00 |
| vol | alta | 4 | 3 | 1 | 4,80 | 91,29 | -42,45 | 48,54 |
| vol | baixa | 54 | 21 | 33 | 182,92 | -879,37 | -50,37 | -33,18 |
| vol | normal | 34 | 20 | 14 | 84,80 | 20,02 | -50,22 | 1,21 |
| motivo | SL | 47 | 0 | 47 | 145,10 | -2.294,57 | -50,37 | -100,00 |
| motivo | TP | 3 | 3 | 0 | 7,92 | 243,65 | 80,52 | 165,55 |
| motivo | TRAIL | 39 | 39 | 0 | 111,50 | 1.200,20 | 15,19 | 63,17 |
| motivo | prazo | 3 | 2 | 1 | 8,00 | 82,66 | -9,52 | 56,20 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 14 | 14 | 72,50 | 63,09 | -51,52 | 4,57 |
| regime | baixa | 47 | 16 | 31 | 143,86 | -409,79 | -51,68 | -17,77 |
| regime | misto | 17 | 6 | 11 | 54,57 | -247,81 | -51,06 | -29,27 |
| vol | alta | 4 | 3 | 1 | 5,00 | 108,62 | -50,94 | 54,27 |
| vol | baixa | 54 | 17 | 37 | 181,50 | -665,46 | -51,68 | -24,93 |
| vol | normal | 34 | 16 | 18 | 84,43 | -37,67 | -51,22 | -2,26 |
| motivo | SL | 54 | 0 | 54 | 172,00 | -2.668,08 | -51,68 | -100,00 |
| motivo | TP | 15 | 15 | 0 | 40,23 | 1.222,08 | 77,52 | 165,46 |
| motivo | TRAIL | 11 | 11 | 0 | 31,50 | 560,96 | 37,82 | 103,90 |
| motivo | prazo | 12 | 10 | 2 | 27,20 | 290,53 | -13,80 | 49,61 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 72,29 | 40,81 | -50,53 | 2,99 |
| regime | baixa | 47 | 16 | 31 | 144,39 | -571,84 | -50,32 | -24,96 |
| regime | misto | 17 | 8 | 9 | 53,80 | -115,03 | -50,22 | -13,74 |
| vol | alta | 4 | 3 | 1 | 4,54 | 104,83 | -42,45 | 56,81 |
| vol | baixa | 54 | 19 | 35 | 181,48 | -735,12 | -50,32 | -27,72 |
| vol | normal | 34 | 18 | 16 | 84,46 | -15,77 | -50,53 | -0,95 |
| motivo | SL | 51 | 0 | 51 | 159,90 | -2.496,06 | -50,53 | -100,00 |
| motivo | TP | 12 | 12 | 0 | 31,68 | 970,34 | 79,20 | 165,58 |
| motivo | TRAIL | 21 | 21 | 0 | 58,10 | 648,99 | 9,25 | 63,55 |
| motivo | prazo | 8 | 7 | 1 | 20,80 | 230,67 | -9,52 | 59,32 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 72,40 | 57,18 | -50,18 | 4,21 |
| regime | baixa | 47 | 16 | 31 | 144,84 | -651,50 | -50,37 | -28,44 |
| regime | misto | 17 | 8 | 9 | 53,87 | -116,65 | -49,68 | -13,96 |
| vol | alta | 4 | 3 | 1 | 4,70 | 97,40 | -42,45 | 52,79 |
| vol | baixa | 54 | 19 | 35 | 181,61 | -739,54 | -50,37 | -27,89 |
| vol | normal | 34 | 18 | 16 | 84,80 | -68,83 | -49,98 | -4,17 |
| motivo | SL | 51 | 0 | 51 | 159,30 | -2.489,33 | -50,37 | -100,00 |
| motivo | TP | 7 | 7 | 0 | 20,61 | 569,91 | 80,32 | 165,46 |
| motivo | TRAIL | 27 | 27 | 0 | 73,50 | 1.026,14 | 19,20 | 78,24 |
| motivo | prazo | 7 | 6 | 1 | 17,70 | 182,31 | -9,52 | 53,54 |

## Tickmill 2020–21 · Base + 5 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 242 | 712,45 | -949,30 | 0,00 | 10,62% | 14,24% | 5 | Em aberto | 91,17% | 21,98% |
| A | Confirmação + amplitude | 66 | 194,22 | -454,28 | 495,02 | 4,33% | 6,74% | 5 | Em aberto | 91,73% | 10,57% |
| B | Espera 1 min + amplitude | 174 | 522,05 | -654,74 | 294,56 | 6,37% | 7,39% | 8 | Em aberto | 83,36% | 18,53% |
| C | Confirmação + trailing 0,75R | 92 | 271,85 | -724,58 | 224,72 | 5,91% | 8,05% | 6 | Em aberto | 97,46% | 13,80% |
| D | Confirmação + trailing 1,25R | 92 | 273,58 | -207,78 | 741,52 | 6,08% | 6,86% | 6 | Em aberto | 67,90% | 11,58% |
| E | Confirmação + trailing amplo | 92 | 272,48 | -334,24 | 615,06 | 5,35% | 5,95% | 6 | Em aberto | 76,95% | 12,06% |
| F | Confirmação + spread até 1 pip | 92 | 272,58 | -471,63 | 477,67 | 5,43% | 6,93% | 6 | Em aberto | 86,75% | 12,75% |

| Regra | 2020 | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- |
| B4 | 73,05 | -1.022,35 | -1.372,28 | -1.022,35 | -52,00 |
| A | -60,25 | -394,03 | -859,82 | -394,03 | -50,37 |
| B | -192,32 | -462,42 | -1.061,40 | -462,42 | -50,04 |
| C | -275,30 | -449,28 | -1.084,93 | -449,28 | -50,22 |
| D | 224,84 | -432,62 | -628,66 | -432,62 | -52,11 |
| E | -13,45 | -320,79 | -747,96 | -320,79 | -50,40 |
| F | -34,64 | -436,99 | -881,15 | -436,99 | -50,37 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 48 | 95 | 99 | -236,85 | 712,45 | 0,00 | -949,30 | -8,15 |
| A | 28 | 38 | 0 | -260,06 | 194,22 | 0,00 | -454,28 | -14,07 |
| B | 79 | 95 | 0 | -132,69 | 522,05 | 0,00 | -654,74 | -7,77 |
| C | 44 | 48 | 0 | -452,73 | 271,85 | 0,00 | -724,58 | -16,19 |
| D | 40 | 52 | 0 | 65,80 | 273,58 | 0,00 | -207,78 | -4,54 |
| E | 42 | 50 | 0 | -61,76 | 272,48 | 0,00 | -334,24 | -7,37 |
| F | 42 | 50 | 0 | -199,05 | 272,58 | 0,00 | -471,63 | -10,45 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 242 | 242 | -949,30 | -949,30 | 0,00 | 0,00 | 0,00 | -0,00 |
| A | A | 92 | 66 | -471,63 | -454,28 | 17,35 | -78,36 | -0,19 | -2,17 |
| B | F | 242 | 174 | -854,83 | -654,74 | 200,09 | -199,18 | -5,05 | -3,77 |
| C | A | 92 | 92 | -471,63 | -724,58 | -252,95 | -0,73 | 1,12 | 1,05 |
| D | A | 92 | 92 | -471,63 | -207,78 | 263,85 | 1,00 | -0,07 | -1,16 |
| E | A | 92 | 92 | -471,63 | -334,24 | 137,39 | -0,10 | -0,98 | -0,69 |
| F | A | 92 | 92 | -471,63 | -471,63 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 84 | 16 | 32 | 237,23 | -399,55 | -52,00 | -9,81 |
| regime | baixa | 125 | 26 | 47 | 376,92 | -240,21 | -51,10 | -4,02 |
| regime | misto | 33 | 6 | 16 | 98,30 | -309,54 | -51,68 | -19,37 |
| vol | alta | 11 | 6 | 2 | 17,00 | 266,77 | -49,14 | 51,01 |
| vol | baixa | 141 | 27 | 63 | 469,98 | -879,63 | -52,00 | -12,89 |
| vol | normal | 90 | 15 | 30 | 225,47 | -336,44 | -51,68 | -7,81 |
| motivo | BE | 99 | 0 | 0 | 292,00 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 93 | 0 | 93 | 296,90 | -4.488,30 | -52,00 | -100,00 |
| motivo | TP | 41 | 41 | 0 | 106,65 | 3.279,72 | 72,90 | 165,70 |
| motivo | prazo | 9 | 7 | 2 | 16,90 | 259,28 | -19,92 | 60,37 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 19 | 13 | 6 | 47,14 | 339,13 | -49,91 | 36,55 |
| regime | baixa | 34 | 10 | 24 | 105,18 | -605,56 | -50,37 | -36,44 |
| regime | misto | 13 | 5 | 8 | 41,90 | -187,85 | -49,68 | -29,44 |
| vol | alta | 4 | 3 | 1 | 4,90 | 77,37 | -42,45 | 40,37 |
| vol | baixa | 38 | 15 | 23 | 130,53 | -341,50 | -50,37 | -18,30 |
| vol | normal | 24 | 10 | 14 | 58,79 | -190,15 | -50,19 | -16,26 |
| motivo | SL | 36 | 0 | 36 | 110,80 | -1.760,69 | -50,37 | -100,00 |
| motivo | TP | 6 | 6 | 0 | 17,82 | 485,41 | 79,87 | 165,43 |
| motivo | TRAIL | 16 | 16 | 0 | 46,20 | 662,69 | 14,88 | 84,43 |
| motivo | prazo | 8 | 6 | 2 | 19,40 | 158,31 | -19,20 | 40,72 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 56 | 28 | 28 | 155,60 | 70,58 | -50,04 | 2,61 |
| regime | baixa | 93 | 42 | 51 | 292,12 | -392,40 | -49,91 | -8,71 |
| regime | misto | 25 | 9 | 16 | 74,33 | -332,92 | -49,68 | -27,46 |
| vol | alta | 9 | 7 | 2 | 14,70 | 177,17 | -48,80 | 41,81 |
| vol | baixa | 99 | 43 | 56 | 337,16 | -431,27 | -50,04 | -8,96 |
| vol | normal | 66 | 29 | 37 | 170,19 | -400,64 | -49,59 | -12,56 |
| motivo | SL | 90 | 0 | 90 | 287,40 | -4.360,65 | -50,04 | -100,00 |
| motivo | TP | 16 | 16 | 0 | 48,15 | 1.279,13 | 78,00 | 165,54 |
| motivo | TRAIL | 53 | 53 | 0 | 150,00 | 2.199,15 | 14,88 | 85,77 |
| motivo | prazo | 15 | 10 | 5 | 36,50 | 227,63 | -19,20 | 31,32 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 17 | 11 | 72,40 | 15,12 | -50,22 | 1,11 |
| regime | baixa | 47 | 19 | 28 | 145,55 | -577,43 | -49,98 | -25,25 |
| regime | misto | 17 | 8 | 9 | 53,90 | -162,27 | -50,22 | -19,54 |
| vol | alta | 4 | 3 | 1 | 4,70 | 62,32 | -42,45 | 33,77 |
| vol | baixa | 54 | 22 | 32 | 182,05 | -735,11 | -50,02 | -27,88 |
| vol | normal | 34 | 19 | 15 | 85,10 | -51,79 | -50,22 | -3,13 |
| motivo | SL | 47 | 0 | 47 | 146,20 | -2.288,11 | -50,22 | -100,00 |
| motivo | TP | 3 | 3 | 0 | 9,45 | 242,98 | 80,52 | 165,46 |
| motivo | TRAIL | 40 | 40 | 0 | 111,30 | 1.277,78 | 15,36 | 65,77 |
| motivo | prazo | 2 | 1 | 1 | 4,90 | 42,77 | -15,40 | 43,74 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 15 | 13 | 72,58 | 265,50 | -52,11 | 19,07 |
| regime | baixa | 47 | 17 | 30 | 145,90 | -389,23 | -51,68 | -16,70 |
| regime | misto | 17 | 8 | 9 | 55,10 | -84,05 | -51,06 | -9,90 |
| vol | alta | 4 | 3 | 1 | 4,70 | 163,82 | -50,94 | 81,84 |
| vol | baixa | 54 | 20 | 34 | 183,84 | -408,08 | -52,11 | -15,12 |
| vol | normal | 34 | 17 | 17 | 85,04 | 36,48 | -50,22 | 2,18 |
| motivo | SL | 50 | 0 | 50 | 158,30 | -2.488,28 | -52,11 | -100,00 |
| motivo | TP | 14 | 14 | 0 | 36,18 | 1.154,39 | 80,32 | 165,59 |
| motivo | TRAIL | 17 | 17 | 0 | 52,60 | 863,07 | 33,28 | 101,47 |
| motivo | prazo | 11 | 9 | 2 | 26,50 | 263,04 | -19,20 | 49,10 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 72,23 | 172,46 | -50,22 | 12,54 |
| regime | baixa | 47 | 18 | 29 | 146,51 | -488,85 | -50,40 | -21,11 |
| regime | misto | 17 | 8 | 9 | 53,74 | -17,85 | -50,22 | -2,12 |
| vol | alta | 4 | 3 | 1 | 4,64 | 101,49 | -42,45 | 53,96 |
| vol | baixa | 54 | 22 | 32 | 182,99 | -441,53 | -50,40 | -16,51 |
| vol | normal | 34 | 17 | 17 | 84,85 | 5,80 | -50,32 | 0,35 |
| motivo | SL | 48 | 0 | 48 | 151,40 | -2.368,34 | -50,40 | -100,00 |
| motivo | TP | 13 | 13 | 0 | 34,38 | 1.062,75 | 80,60 | 165,62 |
| motivo | TRAIL | 22 | 22 | 0 | 63,90 | 751,39 | 18,24 | 69,50 |
| motivo | prazo | 9 | 7 | 2 | 22,80 | 219,96 | -19,20 | 49,71 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 72,44 | 130,89 | -50,22 | 9,52 |
| regime | baixa | 47 | 18 | 29 | 145,74 | -503,31 | -50,37 | -21,87 |
| regime | misto | 17 | 8 | 9 | 54,40 | -99,21 | -50,22 | -11,83 |
| vol | alta | 4 | 3 | 1 | 4,90 | 77,37 | -42,45 | 40,37 |
| vol | baixa | 54 | 22 | 32 | 182,49 | -465,21 | -50,37 | -17,50 |
| vol | normal | 34 | 17 | 17 | 85,19 | -83,79 | -50,22 | -5,04 |
| motivo | SL | 48 | 0 | 48 | 150,60 | -2.357,92 | -50,37 | -100,00 |
| motivo | TP | 7 | 7 | 0 | 19,98 | 570,44 | 80,32 | 165,48 |
| motivo | TRAIL | 29 | 29 | 0 | 82,60 | 1.157,54 | 14,88 | 81,33 |
| motivo | prazo | 8 | 6 | 2 | 19,40 | 158,31 | -19,20 | 40,72 |

## Tickmill 2020–21 · Extremos + 5 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 242 | 1.705,32 | -2.404,57 | 0,00 | 17,92% | 23,83% | 5 | Em aberto | 100,00% | 31,59% |
| A | Confirmação + amplitude | 66 | 482,56 | -636,10 | 1.768,47 | 5,69% | 8,28% | 5 | Em aberto | 98,05% | 11,91% |
| B | Espera 1 min + amplitude | 174 | 1.277,95 | -1.483,89 | 920,68 | 11,75% | 15,45% | 8 | Em aberto | 99,06% | 24,50% |
| C | Confirmação + trailing 0,75R | 92 | 683,01 | -816,10 | 1.588,47 | 6,47% | 8,77% | 6 | Em aberto | 98,69% | 14,55% |
| D | Confirmação + trailing 1,25R | 92 | 677,49 | -646,12 | 1.758,45 | 7,95% | 10,19% | 8 | Em aberto | 90,54% | 15,39% |
| E | Confirmação + trailing amplo | 92 | 675,49 | -664,85 | 1.739,72 | 6,06% | 8,57% | 6 | Em aberto | 94,54% | 13,94% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 2.404,57 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2020 | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- | --- |
| B4 | -646,49 | -1.758,08 | -2.795,75 | -1.758,08 | -50,16 |
| A | -102,53 | -533,57 | -1.030,88 | -533,57 | -50,40 |
| B | -368,35 | -1.115,54 | -1.875,37 | -1.115,54 | -50,16 |
| C | -280,69 | -535,41 | -1.181,38 | -535,41 | -50,00 |
| D | 4,96 | -651,08 | -1.052,02 | -651,08 | -51,80 |
| E | -179,79 | -485,06 | -1.066,85 | -485,06 | -50,40 |
| F | 0,00 | 0,00 | — | 0,00 | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 42 | 116 | 84 | -699,25 | 1.705,32 | 0,00 | -2.404,57 | -21,59 |
| A | 26 | 40 | 0 | -153,54 | 482,56 | 0,00 | -636,10 | -19,85 |
| B | 70 | 104 | 0 | -205,94 | 1.277,95 | 0,00 | -1.483,89 | -18,00 |
| C | 43 | 49 | 0 | -133,09 | 683,01 | 0,00 | -816,10 | -18,28 |
| D | 36 | 56 | 0 | 31,37 | 677,49 | 0,00 | -646,12 | -14,22 |
| E | 39 | 53 | 0 | 10,64 | 675,49 | 0,00 | -664,85 | -14,80 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 242 | 242 | -2.404,57 | -2.404,57 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 92 | 66 | -710,76 | -636,10 | 74,66 | -197,80 | -0,66 | -2,23 |
| B | F | 242 | 174 | -2.062,52 | -1.483,89 | 578,63 | -479,82 | -5,27 | -6,17 |
| C | A | 92 | 92 | -710,76 | -816,10 | -105,34 | 2,65 | -0,17 | 0,41 |
| D | A | 92 | 92 | -710,76 | -646,12 | 64,64 | -2,87 | 1,25 | 1,25 |
| E | A | 92 | 92 | -710,76 | -664,85 | 45,91 | -4,87 | -0,37 | -0,20 |
| F | A | 92 | 0 | -710,76 | 0,00 | 710,76 | -680,36 | -8,95 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 84 | 13 | 39 | 569,45 | -914,59 | -50,16 | -23,44 |
| regime | baixa | 125 | 24 | 60 | 902,81 | -1.075,58 | -49,49 | -18,80 |
| regime | misto | 33 | 5 | 17 | 233,06 | -414,40 | -47,40 | -27,43 |
| vol | alta | 11 | 4 | 2 | 41,50 | 131,38 | -49,70 | 26,13 |
| vol | baixa | 141 | 24 | 75 | 1.120,88 | -1.696,86 | -50,16 | -26,03 |
| vol | normal | 90 | 14 | 39 | 542,94 | -839,09 | -49,06 | -20,39 |
| motivo | BE | 84 | 0 | 0 | 581,88 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 113 | 0 | 113 | 871,26 | -5.193,93 | -50,16 | -100,00 |
| motivo | TP | 33 | 33 | 0 | 189,00 | 2.471,21 | 64,80 | 161,79 |
| motivo | prazo | 12 | 9 | 3 | 63,18 | 318,15 | -22,77 | 58,17 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 19 | 12 | 7 | 119,13 | 242,33 | -49,50 | 26,36 |
| regime | baixa | 34 | 9 | 25 | 257,87 | -653,03 | -50,40 | -39,62 |
| regime | misto | 13 | 5 | 8 | 105,56 | -225,40 | -50,32 | -35,36 |
| vol | alta | 4 | 3 | 1 | 12,22 | 64,21 | -42,65 | 34,45 |
| vol | baixa | 38 | 14 | 24 | 320,84 | -419,15 | -50,40 | -22,61 |
| vol | normal | 24 | 9 | 15 | 149,50 | -281,16 | -50,32 | -24,14 |
| motivo | SL | 37 | 0 | 37 | 288,08 | -1.797,63 | -50,40 | -100,00 |
| motivo | TP | 6 | 6 | 0 | 43,68 | 471,39 | 76,61 | 160,50 |
| motivo | TRAIL | 15 | 15 | 0 | 101,92 | 567,33 | 30,58 | 77,92 |
| motivo | prazo | 8 | 5 | 3 | 48,88 | 122,81 | -21,60 | 31,84 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 56 | 23 | 33 | 384,19 | -352,75 | -50,16 | -13,26 |
| regime | baixa | 93 | 39 | 54 | 710,72 | -655,62 | -50,16 | -14,86 |
| regime | misto | 25 | 8 | 17 | 183,04 | -475,52 | -48,28 | -40,53 |
| vol | alta | 9 | 7 | 2 | 35,87 | 177,55 | -47,12 | 42,58 |
| vol | baixa | 99 | 37 | 62 | 818,94 | -953,74 | -50,16 | -20,24 |
| vol | normal | 66 | 26 | 40 | 423,14 | -707,70 | -49,66 | -22,73 |
| motivo | SL | 98 | 0 | 98 | 778,44 | -4.636,18 | -50,16 | -100,01 |
| motivo | TP | 17 | 17 | 0 | 114,45 | 1.299,93 | 70,68 | 160,97 |
| motivo | TRAIL | 44 | 44 | 0 | 294,84 | 1.695,01 | 26,64 | 80,95 |
| motivo | prazo | 15 | 9 | 6 | 90,22 | 157,35 | -21,84 | 22,28 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 16 | 12 | 182,36 | 9,62 | -49,50 | 0,71 |
| regime | baixa | 47 | 19 | 28 | 364,93 | -642,61 | -50,00 | -28,19 |
| regime | misto | 17 | 8 | 9 | 135,72 | -183,11 | -49,81 | -22,15 |
| vol | alta | 4 | 3 | 1 | 12,22 | 54,85 | -42,65 | 29,43 |
| vol | baixa | 54 | 22 | 32 | 454,99 | -757,00 | -50,00 | -28,78 |
| vol | normal | 34 | 18 | 16 | 215,80 | -113,95 | -49,82 | -6,92 |
| motivo | SL | 47 | 0 | 47 | 368,16 | -2.276,55 | -50,00 | -100,00 |
| motivo | TP | 4 | 4 | 0 | 26,25 | 311,84 | 77,28 | 161,19 |
| motivo | TRAIL | 38 | 38 | 0 | 269,88 | 1.116,53 | 8,28 | 60,47 |
| motivo | prazo | 3 | 1 | 2 | 18,72 | 32,08 | -19,88 | 21,82 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 14 | 14 | 181,82 | 145,41 | -51,22 | 10,54 |
| regime | baixa | 47 | 17 | 30 | 360,12 | -471,04 | -51,80 | -20,34 |
| regime | misto | 17 | 5 | 12 | 135,55 | -320,49 | -51,48 | -37,76 |
| vol | alta | 4 | 3 | 1 | 12,09 | 133,81 | -51,18 | 67,39 |
| vol | baixa | 54 | 17 | 37 | 452,97 | -721,64 | -51,80 | -26,95 |
| vol | normal | 34 | 16 | 18 | 212,43 | -58,29 | -50,32 | -3,49 |
| motivo | SL | 53 | 0 | 53 | 429,00 | -2.621,92 | -51,80 | -100,00 |
| motivo | TP | 15 | 15 | 0 | 90,93 | 1.196,00 | 77,09 | 161,72 |
| motivo | TRAIL | 12 | 12 | 0 | 84,50 | 563,21 | 28,00 | 94,89 |
| motivo | prazo | 12 | 9 | 3 | 73,06 | 216,59 | -21,60 | 36,75 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 28 | 14 | 14 | 182,15 | -37,55 | -50,10 | -2,75 |
| regime | baixa | 47 | 17 | 30 | 360,66 | -562,77 | -50,40 | -24,54 |
| regime | misto | 17 | 8 | 9 | 132,68 | -64,53 | -49,98 | -7,72 |
| vol | alta | 4 | 3 | 1 | 12,22 | 66,49 | -42,65 | 35,67 |
| vol | baixa | 54 | 20 | 34 | 450,08 | -623,38 | -50,40 | -23,50 |
| vol | normal | 34 | 16 | 18 | 213,19 | -107,96 | -50,10 | -6,52 |
| motivo | SL | 50 | 0 | 50 | 394,94 | -2.440,60 | -50,40 | -100,00 |
| motivo | TP | 12 | 12 | 0 | 77,49 | 948,65 | 77,74 | 161,27 |
| motivo | TRAIL | 19 | 19 | 0 | 131,04 | 606,89 | 16,25 | 65,31 |
| motivo | prazo | 11 | 8 | 3 | 72,02 | 220,21 | -21,60 | 41,11 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Cenários · Deriv T4 2021

| Regra | Base | Altos | Extremos | Base + 1 min | Base + 5 min | Extremos + 5 min |
| --- | --- | --- | --- | --- | --- | --- |
| B4 | -332,56 | -472,44 | -573,17 | -190,01 | -502,07 | -717,60 |
| A | -169,21 | -176,62 | -309,32 | -194,25 | -289,20 | -302,25 |
| B | -141,51 | -188,96 | -381,97 | -167,82 | -395,11 | -508,65 |
| C | -187,11 | -199,18 | -333,73 | -247,98 | -308,12 | -327,65 |
| D | -264,67 | -310,75 | -443,81 | -289,71 | -385,89 | -435,21 |
| E | -273,47 | -282,36 | -411,33 | -304,01 | -385,09 | -397,84 |
| F | -264,67 | Sem entradas | Sem entradas | -289,71 | -385,89 | Sem entradas |

## Deriv T4 2021 · Base

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 31 | 99,55 | -332,56 | 0,00 | 4,43% | 4,43% | 4 | Em aberto | 93,45% | 7,01% |
| A | Confirmação + amplitude | 10 | 32,93 | -169,21 | 163,35 | 2,86% | 2,86% | 4 | Em aberto | 100,00% | 3,91% |
| B | Espera 1 min + amplitude | 23 | 76,41 | -141,51 | 191,05 | 3,45% | 3,45% | 5 | Em aberto | 75,51% | 5,97% |
| C | Confirmação + trailing 0,75R | 12 | 39,93 | -187,11 | 145,45 | 3,04% | 3,04% | 4 | Em aberto | 94,90% | 4,06% |
| D | Confirmação + trailing 1,25R | 12 | 39,73 | -264,67 | 67,89 | 3,82% | 3,82% | 5 | Em aberto | 100,00% | 5,09% |
| E | Confirmação + trailing amplo | 12 | 39,73 | -273,47 | 59,09 | 3,84% | 3,84% | 5 | Em aberto | 100,00% | 5,11% |
| F | Confirmação + spread até 1 pip | 12 | 39,73 | -264,67 | 67,89 | 3,82% | 3,82% | 5 | Em aberto | 100,00% | 5,09% |

| Regra | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- |
| B4 | -332,56 | -722,72 | — | -49,20 |
| A | -169,21 | -343,56 | — | -49,98 |
| B | -141,51 | -525,85 | — | -49,98 |
| C | -187,11 | -391,38 | — | -49,95 |
| D | -264,67 | -439,02 | — | -49,98 |
| E | -273,47 | -439,02 | — | -49,98 |
| F | -264,67 | -439,02 | — | -49,98 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 5 | 15 | 11 | -233,01 | 99,55 | 0,00 | -332,56 | -22,32 |
| A | 3 | 7 | 0 | -136,28 | 32,93 | 0,00 | -169,21 | -34,51 |
| B | 9 | 14 | 0 | -65,10 | 76,41 | 0,00 | -141,51 | -12,48 |
| C | 4 | 8 | 0 | -147,18 | 39,93 | 0,00 | -187,11 | -31,81 |
| D | 3 | 9 | 0 | -224,94 | 39,73 | 0,00 | -264,67 | -45,18 |
| E | 3 | 9 | 0 | -233,74 | 39,73 | 0,00 | -273,47 | -46,68 |
| F | 3 | 9 | 0 | -224,94 | 39,73 | 0,00 | -264,67 | -45,18 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 31 | 31 | -332,56 | -332,56 | 0,00 | -0,00 | 0,00 | 0,00 |
| A | A | 12 | 10 | -264,67 | -169,21 | 95,46 | -6,80 | -0,96 | -1,18 |
| B | F | 31 | 23 | -399,41 | -141,51 | 257,90 | -23,89 | -2,51 | -3,06 |
| C | A | 12 | 12 | -264,67 | -187,11 | 77,56 | 0,20 | -0,78 | -1,03 |
| D | A | 12 | 12 | -264,67 | -264,67 | 0,00 | 0,00 | 0,00 | 0,00 |
| E | A | 12 | 12 | -264,67 | -273,47 | -8,80 | 0,00 | 0,02 | 0,02 |
| F | A | 12 | 12 | -264,67 | -264,67 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 4 | 0 | 3 | 13,30 | -144,41 | -48,47 | -75,06 |
| regime | baixa | 22 | 5 | 9 | 70,05 | -45,82 | -49,20 | -4,33 |
| regime | misto | 5 | 0 | 3 | 16,20 | -142,33 | -48,33 | -59,44 |
| vol | alta | 1 | 0 | 0 | 1,70 | 0,00 | 0,00 | 0,00 |
| vol | baixa | 14 | 1 | 8 | 52,47 | -308,43 | -49,20 | -45,76 |
| vol | normal | 16 | 4 | 7 | 45,38 | -24,13 | -49,00 | -3,14 |
| motivo | BE | 11 | 0 | 0 | 39,00 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 15 | 0 | 15 | 48,40 | -722,72 | -49,20 | -100,00 |
| motivo | TP | 5 | 5 | 0 | 12,15 | 390,16 | 76,89 | 165,62 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 4,00 | -49,20 | -49,20 | -100,00 |
| regime | baixa | 8 | 3 | 5 | 24,43 | -70,06 | -49,98 | -17,91 |
| regime | misto | 1 | 0 | 1 | 4,50 | -49,95 | -49,95 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 4 | 0 | 4 | 15,70 | -196,30 | -49,95 | -100,00 |
| vol | normal | 5 | 3 | 2 | 15,53 | 75,37 | -49,98 | 30,67 |
| motivo | SL | 7 | 0 | 7 | 24,30 | -343,56 | -49,98 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 2,43 | 80,19 | 80,19 | 165,92 |
| motivo | TRAIL | 2 | 2 | 0 | 6,20 | 94,16 | 46,80 | 95,65 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 2 | 0 | 2 | 7,80 | -98,98 | -49,78 | -100,00 |
| regime | baixa | 17 | 9 | 8 | 54,81 | 154,63 | -49,98 | 18,46 |
| regime | misto | 4 | 0 | 4 | 13,80 | -197,16 | -49,95 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 11 | 2 | 9 | 41,96 | -282,30 | -49,98 | -51,76 |
| vol | normal | 11 | 7 | 4 | 32,75 | 189,07 | -49,98 | 35,00 |
| motivo | SL | 14 | 0 | 14 | 50,20 | -691,41 | -49,98 | -100,00 |
| motivo | TP | 4 | 4 | 0 | 11,61 | 326,63 | 80,19 | 165,43 |
| motivo | TRAIL | 5 | 5 | 0 | 14,60 | 223,27 | 33,60 | 91,12 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 4,00 | -49,20 | -49,20 | -100,00 |
| regime | baixa | 10 | 4 | 6 | 31,43 | -87,96 | -49,20 | -17,99 |
| regime | misto | 1 | 0 | 1 | 4,50 | -49,95 | -49,95 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,70 | -245,50 | -49,95 | -100,00 |
| vol | normal | 6 | 4 | 2 | 18,53 | 106,67 | -49,00 | 36,24 |
| motivo | SL | 8 | 0 | 8 | 27,90 | -391,38 | -49,95 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 2,43 | 80,19 | 80,19 | 165,92 |
| motivo | TRAIL | 3 | 3 | 0 | 9,60 | 124,08 | 29,92 | 83,60 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 31,43 | -167,86 | -49,98 | -34,33 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 3 | 3 | 18,53 | 26,77 | -49,98 | 9,09 |
| motivo | SL | 9 | 0 | 9 | 31,10 | -439,02 | -49,98 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 2,43 | 80,19 | 80,19 | 165,92 |
| motivo | TRAIL | 2 | 2 | 0 | 6,20 | 94,16 | 46,80 | 95,65 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 31,43 | -176,66 | -49,98 | -36,13 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 3 | 3 | 18,53 | 17,97 | -49,98 | 6,10 |
| motivo | SL | 9 | 0 | 9 | 31,10 | -439,02 | -49,98 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 2,43 | 80,19 | 80,19 | 165,92 |
| motivo | TRAIL | 1 | 1 | 0 | 3,00 | 39,60 | 39,60 | 79,52 |
| motivo | prazo | 1 | 1 | 0 | 3,20 | 45,76 | 45,76 | 94,08 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 31,43 | -167,86 | -49,98 | -34,33 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 3 | 3 | 18,53 | 26,77 | -49,98 | 9,09 |
| motivo | SL | 9 | 0 | 9 | 31,10 | -439,02 | -49,98 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 2,43 | 80,19 | 80,19 | 165,92 |
| motivo | TRAIL | 2 | 2 | 0 | 6,20 | 94,16 | 46,80 | 95,65 |

## Deriv T4 2021 · Altos

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 31 | 174,72 | -472,44 | 0,00 | 4,92% | 4,92% | 4 | Em aberto | 98,69% | 8,27% |
| A | Confirmação + amplitude | 10 | 57,87 | -176,62 | 295,82 | 2,88% | 2,88% | 4 | Em aberto | 100,00% | 3,89% |
| B | Espera 1 min + amplitude | 23 | 133,02 | -188,96 | 283,48 | 3,50% | 3,50% | 5 | Em aberto | 83,58% | 6,13% |
| C | Confirmação + trailing 0,75R | 12 | 70,65 | -199,18 | 273,26 | 3,11% | 3,11% | 4 | Em aberto | 94,90% | 4,12% |
| D | Confirmação + trailing 1,25R | 12 | 69,24 | -310,75 | 161,69 | 3,94% | 3,94% | 5 | Em aberto | 100,00% | 5,26% |
| E | Confirmação + trailing amplo | 12 | 69,60 | -282,36 | 190,08 | 3,81% | 3,81% | 5 | Em aberto | 100,00% | 5,08% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 472,44 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- |
| B4 | -472,44 | -859,65 | — | -49,28 |
| A | -176,62 | -343,13 | — | -49,72 |
| B | -188,96 | -561,68 | — | -49,72 |
| C | -199,18 | -393,16 | — | -50,00 |
| D | -310,75 | -434,27 | — | -49,17 |
| E | -282,36 | -437,10 | — | -49,17 |
| F | 0,00 | — | — | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 5 | 18 | 8 | -297,72 | 174,72 | 0,00 | -472,44 | -31,80 |
| A | 3 | 7 | 0 | -118,75 | 57,87 | 0,00 | -176,62 | -36,16 |
| B | 9 | 14 | 0 | -55,94 | 133,02 | 0,00 | -188,96 | -16,79 |
| C | 4 | 8 | 0 | -128,53 | 70,65 | 0,00 | -199,18 | -33,81 |
| D | 3 | 9 | 0 | -241,51 | 69,24 | 0,00 | -310,75 | -53,78 |
| E | 3 | 9 | 0 | -212,76 | 69,60 | 0,00 | -282,36 | -48,63 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 31 | 31 | -472,44 | -472,44 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 12 | 10 | -276,33 | -176,62 | 99,71 | -12,09 | -0,94 | -1,21 |
| B | F | 31 | 23 | -445,16 | -188,96 | 256,20 | -42,21 | -2,50 | -3,04 |
| C | A | 12 | 12 | -276,33 | -199,18 | 77,15 | 0,69 | -0,72 | -0,98 |
| D | A | 12 | 12 | -276,33 | -310,75 | -34,42 | -0,72 | 0,12 | 0,17 |
| E | A | 12 | 12 | -276,33 | -282,36 | -6,03 | -0,36 | -0,01 | -0,02 |
| F | A | 12 | 0 | -276,33 | 0,00 | 276,33 | -69,96 | -3,82 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 4 | 0 | 4 | 23,58 | -192,46 | -48,98 | -100,00 |
| regime | baixa | 22 | 5 | 10 | 122,52 | -90,87 | -49,28 | -8,61 |
| regime | misto | 5 | 0 | 4 | 28,62 | -189,11 | -48,59 | -79,42 |
| vol | alta | 1 | 0 | 1 | 2,88 | -45,76 | -45,76 | -100,00 |
| vol | baixa | 14 | 1 | 10 | 92,25 | -400,42 | -48,75 | -59,62 |
| vol | normal | 16 | 4 | 7 | 79,59 | -26,26 | -49,28 | -3,42 |
| motivo | BE | 8 | 0 | 0 | 51,84 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 18 | 0 | 18 | 102,78 | -859,65 | -49,28 | -100,00 |
| motivo | TP | 5 | 5 | 0 | 20,10 | 387,21 | 76,70 | 163,75 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 7,02 | -48,75 | -48,75 | -100,00 |
| regime | baixa | 8 | 3 | 5 | 42,93 | -78,15 | -49,61 | -20,04 |
| regime | misto | 1 | 0 | 1 | 7,92 | -49,72 | -49,72 | -100,00 |
| vol | alta | 1 | 0 | 1 | 3,06 | -48,62 | -48,62 | -100,00 |
| vol | baixa | 4 | 0 | 4 | 27,90 | -197,06 | -49,72 | -100,00 |
| vol | normal | 5 | 3 | 2 | 26,91 | 69,06 | -49,17 | 28,45 |
| motivo | SL | 7 | 0 | 7 | 43,02 | -343,13 | -49,72 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 4,05 | 80,19 | 80,19 | 164,09 |
| motivo | TRAIL | 2 | 2 | 0 | 10,80 | 86,32 | 42,92 | 89,49 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 2 | 0 | 2 | 13,68 | -97,96 | -49,21 | -100,00 |
| regime | baixa | 17 | 9 | 8 | 95,04 | 104,73 | -49,61 | 12,59 |
| regime | misto | 4 | 0 | 4 | 24,30 | -195,73 | -49,72 | -100,00 |
| vol | alta | 1 | 0 | 1 | 3,06 | -48,62 | -48,62 | -100,00 |
| vol | baixa | 11 | 2 | 9 | 72,72 | -281,99 | -49,72 | -52,28 |
| vol | normal | 11 | 7 | 4 | 57,24 | 141,65 | -49,17 | 26,36 |
| motivo | SL | 14 | 0 | 14 | 88,20 | -685,33 | -49,72 | -100,00 |
| motivo | TP | 4 | 4 | 0 | 18,90 | 319,24 | 79,22 | 163,30 |
| motivo | TRAIL | 4 | 4 | 0 | 20,88 | 176,57 | 35,37 | 90,41 |
| motivo | prazo | 1 | 1 | 0 | 5,04 | 0,56 | 0,56 | 1,14 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 7,02 | -48,75 | -48,75 | -100,00 |
| regime | baixa | 10 | 4 | 6 | 55,71 | -100,71 | -50,00 | -20,52 |
| regime | misto | 1 | 0 | 1 | 7,92 | -49,72 | -49,72 | -100,00 |
| vol | alta | 1 | 0 | 1 | 3,06 | -48,62 | -48,62 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 35,10 | -247,06 | -50,00 | -100,00 |
| vol | normal | 6 | 4 | 2 | 32,49 | 96,50 | -49,20 | 32,88 |
| motivo | SL | 8 | 0 | 8 | 49,68 | -393,16 | -50,00 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 4,05 | 80,19 | 80,19 | 164,09 |
| motivo | TRAIL | 3 | 3 | 0 | 16,92 | 113,79 | 26,07 | 77,32 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 6,84 | -47,50 | -47,50 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 54,66 | -214,66 | -49,17 | -44,56 |
| regime | misto | 1 | 0 | 1 | 7,74 | -48,59 | -48,59 | -100,00 |
| vol | alta | 1 | 0 | 1 | 3,06 | -48,62 | -48,62 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 34,20 | -240,64 | -48,75 | -100,00 |
| vol | normal | 6 | 3 | 3 | 31,98 | -21,49 | -49,17 | -7,45 |
| motivo | SL | 9 | 0 | 9 | 54,54 | -434,27 | -49,17 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 3,90 | 77,22 | 77,22 | 164,09 |
| motivo | TRAIL | 1 | 1 | 0 | 5,58 | 43,40 | 43,40 | 90,91 |
| motivo | prazo | 1 | 1 | 0 | 5,22 | 2,90 | 2,90 | 5,95 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 7,02 | -48,75 | -48,75 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 54,84 | -185,02 | -49,17 | -38,28 |
| regime | misto | 1 | 0 | 1 | 7,74 | -48,59 | -48,59 | -100,00 |
| vol | alta | 1 | 0 | 1 | 3,06 | -48,62 | -48,62 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 34,56 | -243,47 | -48,98 | -100,00 |
| vol | normal | 6 | 3 | 3 | 31,98 | 9,73 | -49,17 | 3,37 |
| motivo | SL | 9 | 0 | 9 | 54,90 | -437,10 | -49,17 | -100,00 |
| motivo | TP | 1 | 1 | 0 | 3,90 | 77,22 | 77,22 | 164,09 |
| motivo | TRAIL | 1 | 1 | 0 | 5,22 | 35,67 | 35,67 | 73,21 |
| motivo | prazo | 1 | 1 | 0 | 5,58 | 41,85 | 41,85 | 87,66 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Deriv T4 2021 · Extremos

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 31 | 245,93 | -573,17 | 0,00 | 6,11% | 6,11% | 5 | Em aberto | 99,63% | 9,16% |
| A | Confirmação + amplitude | 10 | 83,46 | -309,32 | 263,85 | 3,87% | 3,87% | 4 | Em aberto | 100,00% | 4,19% |
| B | Espera 1 min + amplitude | 23 | 189,11 | -381,97 | 191,20 | 4,86% | 4,86% | 5 | Em aberto | 98,10% | 7,29% |
| C | Confirmação + trailing 0,75R | 12 | 101,14 | -333,73 | 239,44 | 4,12% | 4,12% | 5 | Em aberto | 100,00% | 4,90% |
| D | Confirmação + trailing 1,25R | 12 | 100,62 | -443,81 | 129,36 | 4,99% | 4,99% | 5 | Em aberto | 100,00% | 5,69% |
| E | Confirmação + trailing amplo | 12 | 100,62 | -411,33 | 161,84 | 4,82% | 4,82% | 5 | Em aberto | 100,00% | 5,40% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 573,17 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- |
| B4 | -573,17 | -950,04 | — | -49,84 |
| A | -309,32 | -390,24 | — | -49,83 |
| B | -381,97 | -708,15 | — | -49,84 |
| C | -333,73 | -438,08 | — | -49,53 |
| D | -443,81 | -483,76 | — | -49,83 |
| E | -411,33 | -483,76 | — | -49,83 |
| F | 0,00 | — | — | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 5 | 20 | 6 | -327,24 | 245,93 | 0,00 | -573,17 | -38,84 |
| A | 2 | 8 | 0 | -225,86 | 83,46 | 0,00 | -309,32 | -63,40 |
| B | 7 | 16 | 0 | -192,86 | 189,11 | 0,00 | -381,97 | -34,09 |
| C | 3 | 9 | 0 | -232,59 | 101,14 | 0,00 | -333,73 | -56,99 |
| D | 2 | 10 | 0 | -343,19 | 100,62 | 0,00 | -443,81 | -76,33 |
| E | 2 | 10 | 0 | -310,71 | 100,62 | 0,00 | -411,33 | -70,75 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 31 | 31 | -573,17 | -573,17 | 0,00 | -0,00 | 0,00 | 0,00 |
| A | A | 12 | 10 | -402,84 | -309,32 | 93,52 | -17,16 | -0,93 | -1,14 |
| B | F | 31 | 23 | -635,48 | -381,97 | 253,51 | -58,80 | -2,47 | -2,83 |
| C | A | 12 | 12 | -402,84 | -333,73 | 69,11 | 0,52 | -0,69 | -0,43 |
| D | A | 12 | 12 | -402,84 | -443,81 | -40,97 | 0,00 | 0,18 | 0,36 |
| E | A | 12 | 12 | -402,84 | -411,33 | -8,49 | 0,00 | 0,02 | 0,06 |
| F | A | 12 | 0 | -402,84 | 0,00 | 402,84 | -100,62 | -4,80 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 4 | 0 | 4 | 33,28 | -190,59 | -49,60 | -100,00 |
| regime | baixa | 22 | 5 | 12 | 172,35 | -195,73 | -49,84 | -18,64 |
| regime | misto | 5 | 0 | 4 | 40,30 | -186,85 | -48,30 | -79,47 |
| vol | alta | 1 | 0 | 1 | 4,16 | -46,08 | -46,08 | -100,00 |
| vol | baixa | 14 | 2 | 11 | 128,11 | -370,19 | -49,53 | -55,58 |
| vol | normal | 16 | 3 | 8 | 113,66 | -156,90 | -49,84 | -20,55 |
| motivo | BE | 6 | 0 | 0 | 52,52 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 20 | 0 | 20 | 163,80 | -950,04 | -49,84 | -100,00 |
| motivo | TP | 5 | 5 | 0 | 29,61 | 376,87 | 74,25 | 161,44 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,88 | -48,26 | -48,26 | -100,00 |
| regime | baixa | 8 | 2 | 6 | 62,40 | -211,61 | -49,83 | -54,23 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,42 | -48,96 | -48,96 | -100,00 |
| vol | baixa | 4 | 0 | 4 | 39,26 | -194,91 | -49,45 | -100,00 |
| vol | normal | 5 | 2 | 3 | 39,78 | -65,45 | -49,83 | -26,82 |
| motivo | SL | 8 | 0 | 8 | 67,86 | -390,24 | -49,83 | -100,00 |
| motivo | TRAIL | 2 | 2 | 0 | 15,60 | 80,92 | 40,31 | 82,86 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 2 | 0 | 2 | 18,98 | -95,51 | -48,26 | -100,00 |
| regime | baixa | 17 | 7 | 10 | 135,55 | -91,01 | -49,84 | -10,97 |
| regime | misto | 4 | 0 | 4 | 34,58 | -195,45 | -49,70 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,42 | -48,96 | -48,96 | -100,00 |
| vol | baixa | 11 | 2 | 9 | 102,06 | -283,03 | -49,68 | -52,93 |
| vol | normal | 11 | 5 | 6 | 82,63 | -49,98 | -49,84 | -9,31 |
| motivo | SL | 16 | 0 | 16 | 139,10 | -780,44 | -49,84 | -100,00 |
| motivo | TP | 3 | 3 | 0 | 20,37 | 234,61 | 76,89 | 160,88 |
| motivo | TRAIL | 4 | 4 | 0 | 29,64 | 163,86 | 31,98 | 84,38 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,88 | -48,26 | -48,26 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 80,08 | -236,02 | -49,53 | -48,38 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,42 | -48,96 | -48,96 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 49,40 | -244,44 | -49,53 | -100,00 |
| vol | normal | 6 | 3 | 3 | 47,32 | -40,33 | -48,96 | -13,80 |
| motivo | SL | 9 | 0 | 9 | 76,96 | -438,08 | -49,53 | -100,00 |
| motivo | TRAIL | 3 | 3 | 0 | 24,18 | 104,35 | 23,43 | 70,75 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,62 | -46,99 | -46,99 | -100,00 |
| regime | baixa | 10 | 2 | 8 | 79,82 | -347,37 | -49,83 | -71,63 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,16 | -46,08 | -46,08 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 49,14 | -243,17 | -49,53 | -100,00 |
| vol | normal | 6 | 2 | 4 | 47,32 | -154,56 | -49,83 | -52,90 |
| motivo | SL | 10 | 0 | 10 | 85,02 | -483,76 | -49,83 | -100,00 |
| motivo | prazo | 2 | 2 | 0 | 15,60 | 39,95 | 0,58 | 40,91 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,62 | -46,99 | -46,99 | -100,00 |
| regime | baixa | 10 | 2 | 8 | 79,82 | -314,89 | -49,83 | -64,93 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,16 | -46,08 | -46,08 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 49,14 | -243,17 | -49,53 | -100,00 |
| vol | normal | 6 | 2 | 4 | 47,32 | -122,08 | -49,83 | -41,78 |
| motivo | SL | 10 | 0 | 10 | 85,02 | -483,76 | -49,83 | -100,00 |
| motivo | TRAIL | 1 | 1 | 0 | 7,54 | 33,06 | 33,06 | 67,06 |
| motivo | prazo | 1 | 1 | 0 | 8,06 | 39,37 | 39,37 | 81,41 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Deriv T4 2021 · Base + 1 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 31 | 101,02 | -190,01 | 0,00 | 3,11% | 3,11% | 3 | Em aberto | 83,95% | 5,66% |
| A | Confirmação + amplitude | 10 | 33,20 | -194,25 | -4,24 | 2,86% | 2,86% | 4 | Em aberto | 100,00% | 3,91% |
| B | Espera 1 min + amplitude | 23 | 76,68 | -167,82 | 22,19 | 3,71% | 3,71% | 5 | Em aberto | 79,99% | 6,10% |
| C | Confirmação + trailing 0,75R | 12 | 40,10 | -247,98 | -57,97 | 3,39% | 3,39% | 4 | Em aberto | 100,00% | 4,20% |
| D | Confirmação + trailing 1,25R | 12 | 40,00 | -289,71 | -99,70 | 3,81% | 3,81% | 5 | Em aberto | 100,00% | 5,13% |
| E | Confirmação + trailing amplo | 12 | 40,00 | -304,01 | -114,00 | 3,88% | 3,88% | 5 | Em aberto | 100,00% | 5,16% |
| F | Confirmação + spread até 1 pip | 12 | 40,00 | -289,71 | -99,70 | 3,81% | 3,81% | 5 | Em aberto | 100,00% | 5,13% |

| Regra | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- |
| B4 | -190,01 | -588,46 | — | -49,58 |
| A | -194,25 | -343,61 | — | -49,98 |
| B | -167,82 | -520,22 | — | -50,12 |
| C | -247,98 | -390,20 | — | -49,95 |
| D | -289,71 | -439,07 | — | -49,98 |
| E | -304,01 | -439,07 | — | -49,98 |
| F | -289,71 | -439,07 | — | -49,98 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 6 | 13 | 12 | -88,99 | 101,02 | 0,00 | -190,01 | -12,56 |
| A | 3 | 7 | 0 | -161,05 | 33,20 | 0,00 | -194,25 | -39,62 |
| B | 9 | 14 | 0 | -91,14 | 76,68 | 0,00 | -167,82 | -14,79 |
| C | 4 | 8 | 0 | -207,88 | 40,10 | 0,00 | -247,98 | -42,25 |
| D | 3 | 9 | 0 | -249,71 | 40,00 | 0,00 | -289,71 | -49,46 |
| E | 3 | 9 | 0 | -264,01 | 40,00 | 0,00 | -304,01 | -51,90 |
| F | 3 | 9 | 0 | -249,71 | 40,00 | 0,00 | -289,71 | -49,46 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 31 | 31 | -190,01 | -190,01 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 12 | 10 | -289,71 | -194,25 | 95,46 | -6,80 | -0,95 | -1,21 |
| B | F | 31 | 23 | -423,90 | -167,82 | 256,08 | -23,79 | -2,44 | -3,01 |
| C | A | 12 | 12 | -289,71 | -247,98 | 41,73 | 0,10 | -0,41 | -0,93 |
| D | A | 12 | 12 | -289,71 | -289,71 | 0,00 | 0,00 | 0,00 | 0,00 |
| E | A | 12 | 12 | -289,71 | -304,01 | -14,30 | 0,00 | 0,07 | 0,03 |
| F | A | 12 | 12 | -289,71 | -289,71 | 0,00 | 0,00 | 0,00 | 0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 4 | 0 | 2 | 13,50 | -97,88 | -49,41 | -50,08 |
| regime | baixa | 22 | 6 | 7 | 71,12 | 102,40 | -49,58 | 9,53 |
| regime | misto | 5 | 0 | 4 | 16,40 | -194,53 | -49,20 | -80,11 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 14 | 1 | 8 | 53,26 | -311,38 | -49,58 | -45,47 |
| vol | normal | 16 | 5 | 4 | 46,06 | 169,65 | -49,41 | 21,77 |
| motivo | BE | 12 | 0 | 0 | 43,00 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 13 | 0 | 13 | 42,40 | -634,22 | -49,58 | -100,00 |
| motivo | TP | 5 | 5 | 0 | 12,42 | 398,45 | 78,66 | 165,62 |
| motivo | prazo | 1 | 1 | 0 | 3,20 | 45,76 | 45,76 | 94,08 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 4,00 | -49,20 | -49,20 | -100,00 |
| regime | baixa | 8 | 3 | 5 | 24,70 | -95,10 | -49,98 | -24,31 |
| regime | misto | 1 | 0 | 1 | 4,50 | -49,95 | -49,95 | -100,00 |
| vol | alta | 1 | 1 | 0 | 1,70 | 52,02 | 52,02 | 107,75 |
| vol | baixa | 4 | 0 | 4 | 15,70 | -196,30 | -49,95 | -100,00 |
| vol | normal | 5 | 2 | 3 | 15,80 | -49,97 | -49,98 | -20,33 |
| motivo | SL | 7 | 0 | 7 | 25,30 | -343,61 | -49,98 | -100,00 |
| motivo | TRAIL | 3 | 3 | 0 | 7,90 | 149,36 | 47,10 | 101,80 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 2 | 0 | 2 | 7,70 | -97,67 | -49,20 | -100,00 |
| regime | baixa | 17 | 9 | 8 | 55,18 | 127,01 | -50,12 | 15,13 |
| regime | misto | 4 | 0 | 4 | 13,80 | -197,16 | -49,95 | -100,00 |
| vol | alta | 1 | 1 | 0 | 1,70 | 52,02 | 52,02 | 107,75 |
| vol | baixa | 11 | 2 | 9 | 41,86 | -280,99 | -49,98 | -51,64 |
| vol | normal | 11 | 6 | 5 | 33,12 | 61,15 | -50,12 | 11,28 |
| motivo | SL | 14 | 0 | 14 | 51,20 | -691,94 | -50,12 | -100,00 |
| motivo | TP | 3 | 3 | 0 | 9,18 | 246,44 | 81,55 | 165,27 |
| motivo | TRAIL | 6 | 6 | 0 | 16,30 | 277,68 | 33,88 | 94,67 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 4 | 6 | 31,70 | -150,06 | -49,20 | -30,69 |
| regime | misto | 1 | 0 | 1 | 4,50 | -49,95 | -49,95 | -100,00 |
| vol | alta | 1 | 1 | 0 | 1,70 | 14,96 | 14,96 | 30,99 |
| vol | baixa | 5 | 0 | 5 | 19,60 | -244,27 | -49,95 | -100,00 |
| vol | normal | 6 | 3 | 3 | 18,80 | -18,67 | -49,00 | -6,34 |
| motivo | SL | 8 | 0 | 8 | 28,80 | -390,20 | -49,95 | -100,00 |
| motivo | TRAIL | 4 | 4 | 0 | 11,30 | 142,22 | 14,96 | 72,30 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 31,70 | -192,90 | -49,98 | -39,45 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 1 | 0 | 1,70 | 52,02 | 52,02 | 107,75 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 2 | 4 | 18,80 | -98,57 | -49,98 | -33,49 |
| motivo | SL | 9 | 0 | 9 | 32,10 | -439,07 | -49,98 | -100,00 |
| motivo | TRAIL | 3 | 3 | 0 | 7,90 | 149,36 | 47,10 | 101,80 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 31,70 | -207,20 | -49,98 | -42,37 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 1 | 0 | 1,70 | 45,56 | 45,56 | 94,37 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 2 | 4 | 18,80 | -106,41 | -49,98 | -36,15 |
| motivo | SL | 9 | 0 | 9 | 32,10 | -439,07 | -49,98 | -100,00 |
| motivo | TRAIL | 2 | 2 | 0 | 4,70 | 85,46 | 39,90 | 87,13 |
| motivo | prazo | 1 | 1 | 0 | 3,20 | 49,60 | 49,60 | 101,97 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 31,70 | -192,90 | -49,98 | -39,45 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 1 | 0 | 1,70 | 52,02 | 52,02 | 107,75 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 2 | 4 | 18,80 | -98,57 | -49,98 | -33,49 |
| motivo | SL | 9 | 0 | 9 | 32,10 | -439,07 | -49,98 | -100,00 |
| motivo | TRAIL | 3 | 3 | 0 | 7,90 | 149,36 | 47,10 | 101,80 |

## Deriv T4 2021 · Base + 5 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 31 | 100,10 | -502,07 | 0,00 | 5,64% | 5,64% | 3 | Em aberto | 99,83% | 7,58% |
| A | Confirmação + amplitude | 10 | 33,10 | -289,20 | 212,87 | 3,80% | 3,80% | 4 | Em aberto | 100,00% | 4,15% |
| B | Espera 1 min + amplitude | 23 | 76,07 | -395,11 | 106,96 | 5,92% | 5,92% | 5 | Em aberto | 98,50% | 7,21% |
| C | Confirmação + trailing 0,75R | 12 | 40,10 | -308,12 | 193,95 | 3,99% | 3,99% | 5 | Em aberto | 100,00% | 4,77% |
| D | Confirmação + trailing 1,25R | 12 | 40,00 | -385,89 | 116,18 | 4,76% | 4,76% | 5 | Em aberto | 100,00% | 5,30% |
| E | Confirmação + trailing amplo | 12 | 40,00 | -385,09 | 116,98 | 4,68% | 4,68% | 5 | Em aberto | 100,00% | 5,37% |
| F | Confirmação + spread até 1 pip | 12 | 40,00 | -385,89 | 116,18 | 4,76% | 4,76% | 5 | Em aberto | 100,00% | 5,30% |

| Regra | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- |
| B4 | -502,07 | -817,34 | — | -49,82 |
| A | -289,20 | -390,66 | — | -49,98 |
| B | -395,11 | -706,22 | — | -49,98 |
| C | -308,12 | -438,48 | — | -49,95 |
| D | -385,89 | -487,35 | — | -49,98 |
| E | -385,09 | -487,35 | — | -49,98 |
| F | -385,89 | -487,35 | — | -49,98 |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 4 | 17 | 10 | -401,97 | 100,10 | 0,00 | -502,07 | -33,61 |
| A | 2 | 8 | 0 | -256,10 | 33,10 | 0,00 | -289,20 | -59,13 |
| B | 7 | 16 | 0 | -319,04 | 76,07 | 0,00 | -395,11 | -35,27 |
| C | 3 | 9 | 0 | -268,02 | 40,10 | 0,00 | -308,12 | -52,50 |
| D | 2 | 10 | 0 | -345,89 | 40,00 | 0,00 | -385,89 | -65,88 |
| E | 2 | 10 | 0 | -345,09 | 40,00 | 0,00 | -385,09 | -65,74 |
| F | 2 | 10 | 0 | -345,89 | 40,00 | 0,00 | -385,89 | -65,88 |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 31 | 31 | -502,07 | -502,07 | 0,00 | 0,00 | 0,00 | 0,00 |
| A | A | 12 | 10 | -385,89 | -289,20 | 96,69 | -6,90 | -0,96 | -1,16 |
| B | F | 31 | 23 | -670,20 | -395,11 | 275,09 | -24,11 | -2,30 | -3,20 |
| C | A | 12 | 12 | -385,89 | -308,12 | 77,77 | 0,10 | -0,77 | -0,53 |
| D | A | 12 | 12 | -385,89 | -385,89 | 0,00 | 0,00 | 0,00 | -0,00 |
| E | A | 12 | 12 | -385,89 | -385,09 | 0,80 | 0,00 | -0,08 | 0,07 |
| F | A | 12 | 12 | -385,89 | -385,89 | 0,00 | 0,00 | 0,00 | -0,00 |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 4 | 0 | 3 | 13,20 | -142,71 | -47,97 | -74,69 |
| regime | baixa | 22 | 4 | 10 | 70,70 | -168,26 | -49,82 | -15,82 |
| regime | misto | 5 | 0 | 4 | 16,20 | -191,10 | -48,84 | -79,82 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 14 | 1 | 11 | 52,66 | -451,58 | -49,82 | -66,73 |
| vol | normal | 16 | 3 | 5 | 45,74 | -2,21 | -49,00 | -0,29 |
| motivo | BE | 10 | 0 | 0 | 33,40 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 17 | 0 | 17 | 56,80 | -817,34 | -49,82 | -100,00 |
| motivo | TP | 4 | 4 | 0 | 9,90 | 315,27 | 77,74 | 165,55 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 8 | 2 | 6 | 24,70 | -191,28 | -49,98 | -48,90 |
| regime | misto | 1 | 0 | 1 | 4,50 | -49,95 | -49,95 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 4 | 0 | 4 | 15,60 | -195,07 | -49,95 | -100,00 |
| vol | normal | 5 | 2 | 3 | 15,80 | -45,85 | -49,98 | -18,66 |
| motivo | SL | 8 | 0 | 8 | 26,90 | -390,66 | -49,98 | -100,00 |
| motivo | TRAIL | 2 | 2 | 0 | 6,20 | 101,46 | 47,70 | 103,07 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 2 | 0 | 2 | 7,60 | -96,44 | -48,47 | -100,00 |
| regime | baixa | 17 | 7 | 10 | 54,87 | -104,94 | -49,98 | -12,64 |
| regime | misto | 4 | 0 | 4 | 13,60 | -193,73 | -49,95 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 11 | 2 | 9 | 41,37 | -277,62 | -49,98 | -51,70 |
| vol | normal | 11 | 5 | 6 | 33,00 | -69,21 | -49,98 | -12,94 |
| motivo | SL | 16 | 0 | 16 | 55,00 | -779,00 | -49,98 | -100,00 |
| motivo | TP | 2 | 2 | 0 | 6,57 | 161,51 | 79,22 | 165,04 |
| motivo | TRAIL | 5 | 5 | 0 | 14,50 | 222,38 | 32,48 | 91,43 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 31,70 | -210,20 | -49,20 | -42,99 |
| regime | misto | 1 | 0 | 1 | 4,50 | -49,95 | -49,95 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,60 | -244,27 | -49,95 | -100,00 |
| vol | normal | 6 | 3 | 3 | 18,80 | -15,57 | -49,00 | -5,29 |
| motivo | SL | 9 | 0 | 9 | 30,50 | -438,48 | -49,95 | -100,00 |
| motivo | TRAIL | 3 | 3 | 0 | 9,60 | 130,36 | 28,90 | 87,83 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 2 | 8 | 31,70 | -289,08 | -49,98 | -59,12 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 2 | 4 | 18,80 | -94,45 | -49,98 | -32,09 |
| motivo | SL | 10 | 0 | 10 | 33,80 | -487,35 | -49,98 | -100,00 |
| motivo | TRAIL | 2 | 2 | 0 | 6,20 | 101,46 | 47,70 | 103,07 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 2 | 8 | 31,70 | -288,28 | -49,98 | -58,96 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 2 | 4 | 18,80 | -93,65 | -49,98 | -31,82 |
| motivo | SL | 10 | 0 | 10 | 33,80 | -487,35 | -49,98 | -100,00 |
| motivo | TRAIL | 1 | 1 | 0 | 3,00 | 40,50 | 40,50 | 81,33 |
| motivo | prazo | 1 | 1 | 0 | 3,20 | 61,76 | 61,76 | 126,97 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 3,90 | -47,97 | -47,97 | -100,00 |
| regime | baixa | 10 | 2 | 8 | 31,70 | -289,08 | -49,98 | -59,12 |
| regime | misto | 1 | 0 | 1 | 4,40 | -48,84 | -48,84 | -100,00 |
| vol | alta | 1 | 0 | 1 | 1,70 | -48,28 | -48,28 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 19,50 | -243,16 | -49,20 | -100,00 |
| vol | normal | 6 | 2 | 4 | 18,80 | -94,45 | -49,98 | -32,09 |
| motivo | SL | 10 | 0 | 10 | 33,80 | -487,35 | -49,98 | -100,00 |
| motivo | TRAIL | 2 | 2 | 0 | 6,20 | 101,46 | 47,70 | 103,07 |

## Deriv T4 2021 · Extremos + 5 min

| Regra | Estratégia | N | Custos | Líquido | Δ vs B4 | DD anual | DD total | Perdas seg. | Dias até recuperar | MC negativo | DD P95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | Original 1.13 | 31 | 248,25 | -717,60 | 0,00 | 7,71% | 7,71% | 6 | Em aberto | 100,00% | 9,75% |
| A | Confirmação + amplitude | 10 | 83,46 | -302,25 | 415,35 | 3,80% | 3,80% | 4 | Em aberto | 100,00% | 4,12% |
| B | Espera 1 min + amplitude | 23 | 189,37 | -508,65 | 208,95 | 6,89% | 6,89% | 6 | Em aberto | 99,64% | 8,28% |
| C | Confirmação + trailing 0,75R | 12 | 101,14 | -327,65 | 389,95 | 4,05% | 4,05% | 5 | Em aberto | 100,00% | 4,83% |
| D | Confirmação + trailing 1,25R | 12 | 100,62 | -435,21 | 282,39 | 4,91% | 4,91% | 5 | Em aberto | 100,00% | 5,67% |
| E | Confirmação + trailing amplo | 12 | 100,88 | -397,84 | 319,76 | 4,68% | 4,68% | 5 | Em aberto | 100,00% | 5,38% |
| F | Confirmação + spread até 1 pip | 0 | 0,00 | 0,00 | 717,60 | 0,00% | 0,00% | 0 | — | — | — |

| Regra | 2021 | Sem 5 maiores | Sem melhor ano | Pior operação |
| --- | --- | --- | --- | --- |
| B4 | -717,60 | -991,44 | — | -49,53 |
| A | -302,25 | -390,24 | — | -49,83 |
| B | -508,65 | -788,21 | — | -49,83 |
| C | -327,65 | -438,08 | — | -49,53 |
| D | -435,21 | -483,76 | — | -49,83 |
| E | -397,84 | -486,64 | — | -49,83 |
| F | 0,00 | — | — | — |

| Regra | Ganhos | Perdas | Breakeven acionado na saída | Bruto | Execução | Swap | Líquido | US$ por 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | 4 | 21 | 6 | -469,35 | 248,25 | 0,00 | -717,60 | -48,78 |
| A | 2 | 8 | 0 | -218,79 | 83,46 | 0,00 | -302,25 | -61,95 |
| B | 6 | 17 | 0 | -319,28 | 189,37 | 0,00 | -508,65 | -45,71 |
| C | 3 | 9 | 0 | -226,51 | 101,14 | 0,00 | -327,65 | -55,95 |
| D | 2 | 10 | 0 | -334,59 | 100,62 | 0,00 | -435,21 | -74,85 |
| E | 2 | 10 | 0 | -296,96 | 100,88 | 0,00 | -397,84 | -68,09 |
| F | 0 | 0 | 0 | 0,00 | 0,00 | 0,00 | 0,00 | — |

| Regra | Origem 1.15 | N anterior | N atual | Líquido anterior | Líquido atual | Δ líquido | Δ custos | Δ DD (p.p.) | Δ DD P95 (p.p.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B4 | B4 | 31 | 31 | -717,60 | -717,60 | 0,00 | -0,00 | 0,00 | 0,00 |
| A | A | 12 | 10 | -398,65 | -302,25 | 96,40 | -17,42 | -0,96 | -1,19 |
| B | F | 31 | 23 | -787,57 | -508,65 | 278,92 | -61,15 | -2,38 | -3,09 |
| C | A | 12 | 12 | -398,65 | -327,65 | 71,00 | 0,26 | -0,70 | -0,49 |
| D | A | 12 | 12 | -398,65 | -435,21 | -36,56 | -0,26 | 0,15 | 0,35 |
| E | A | 12 | 12 | -398,65 | -397,84 | 0,81 | 0,00 | -0,08 | 0,06 |
| F | A | 12 | 0 | -398,65 | 0,00 | 398,65 | -100,88 | -4,76 | — |

### Regimes e saídas · B4

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 4 | 0 | 4 | 32,76 | -187,64 | -48,00 | -100,00 |
| regime | baixa | 22 | 4 | 13 | 175,19 | -343,11 | -49,53 | -32,73 |
| regime | misto | 5 | 0 | 4 | 40,30 | -186,85 | -48,30 | -79,47 |
| vol | alta | 1 | 0 | 1 | 4,16 | -46,08 | -46,08 | -100,00 |
| vol | baixa | 14 | 1 | 11 | 129,70 | -446,91 | -49,53 | -67,24 |
| vol | normal | 16 | 3 | 9 | 114,39 | -224,61 | -48,44 | -29,54 |
| motivo | BE | 6 | 0 | 0 | 53,82 | 0,00 | 0,00 | 0,00 |
| motivo | SL | 21 | 0 | 21 | 169,78 | -991,44 | -49,53 | -100,00 |
| motivo | TP | 3 | 3 | 0 | 16,59 | 224,55 | 74,56 | 161,72 |
| motivo | prazo | 1 | 1 | 0 | 8,06 | 49,29 | 49,29 | 101,92 |

### Regimes e saídas · A

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,88 | -48,26 | -48,26 | -100,00 |
| regime | baixa | 8 | 2 | 6 | 62,40 | -204,54 | -49,83 | -52,42 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,42 | -48,96 | -48,96 | -100,00 |
| vol | baixa | 4 | 0 | 4 | 39,26 | -194,91 | -49,45 | -100,00 |
| vol | normal | 5 | 2 | 3 | 39,78 | -58,38 | -49,83 | -23,92 |
| motivo | SL | 8 | 0 | 8 | 67,86 | -390,24 | -49,83 | -100,00 |
| motivo | TRAIL | 2 | 2 | 0 | 15,60 | 87,99 | 41,18 | 90,10 |

### Regimes e saídas · B

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 2 | 0 | 2 | 18,72 | -94,24 | -47,25 | -100,00 |
| regime | baixa | 17 | 6 | 11 | 136,33 | -220,64 | -49,83 | -26,75 |
| regime | misto | 4 | 0 | 4 | 34,32 | -193,77 | -49,70 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,16 | -46,08 | -46,08 | -100,00 |
| vol | baixa | 11 | 2 | 9 | 101,49 | -276,59 | -49,45 | -52,02 |
| vol | normal | 11 | 4 | 7 | 83,72 | -185,98 | -49,83 | -34,76 |
| motivo | SL | 17 | 0 | 17 | 145,08 | -820,97 | -49,83 | -100,00 |
| motivo | TP | 2 | 2 | 0 | 14,91 | 157,07 | 76,89 | 160,26 |
| motivo | TRAIL | 4 | 4 | 0 | 29,38 | 155,25 | 32,76 | 80,13 |

### Regimes e saídas · C

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,88 | -48,26 | -48,26 | -100,00 |
| regime | baixa | 10 | 3 | 7 | 80,08 | -229,94 | -49,53 | -47,13 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,42 | -48,96 | -48,96 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 49,40 | -244,44 | -49,53 | -100,00 |
| vol | normal | 6 | 3 | 3 | 47,32 | -34,25 | -48,96 | -11,72 |
| motivo | SL | 9 | 0 | 9 | 76,96 | -438,08 | -49,53 | -100,00 |
| motivo | TRAIL | 3 | 3 | 0 | 24,18 | 110,43 | 22,44 | 74,87 |

### Regimes e saídas · D

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,62 | -46,99 | -46,99 | -100,00 |
| regime | baixa | 10 | 2 | 8 | 79,82 | -338,77 | -49,83 | -69,85 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,16 | -46,08 | -46,08 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 49,14 | -243,17 | -49,53 | -100,00 |
| vol | normal | 6 | 2 | 4 | 47,32 | -145,96 | -49,83 | -49,96 |
| motivo | SL | 10 | 0 | 10 | 85,02 | -483,76 | -49,83 | -100,00 |
| motivo | TRAIL | 1 | 1 | 0 | 8,06 | 46,81 | 46,81 | 96,79 |
| motivo | prazo | 1 | 1 | 0 | 7,54 | 1,74 | 1,74 | 3,53 |

### Regimes e saídas · E

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regime | alta | 1 | 0 | 1 | 9,62 | -46,99 | -46,99 | -100,00 |
| regime | baixa | 10 | 2 | 8 | 80,08 | -301,40 | -49,83 | -61,78 |
| regime | misto | 1 | 0 | 1 | 11,18 | -49,45 | -49,45 | -100,00 |
| vol | alta | 1 | 0 | 1 | 4,42 | -48,96 | -48,96 | -100,00 |
| vol | baixa | 5 | 0 | 5 | 49,14 | -243,17 | -49,53 | -100,00 |
| vol | normal | 6 | 2 | 4 | 47,32 | -105,71 | -49,83 | -36,18 |
| motivo | SL | 10 | 0 | 10 | 85,28 | -486,64 | -49,83 | -100,00 |
| motivo | TRAIL | 1 | 1 | 0 | 7,54 | 33,93 | 33,93 | 68,82 |
| motivo | prazo | 1 | 1 | 0 | 8,06 | 54,87 | 54,87 | 113,46 |

### Regimes e saídas · F

| Grupo | Classe | N | Ganhos | Perdas | Custos | Líquido | Pior | Por US$ 100 de risco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Sete carteiras independentes

B4 · Referência da Gen 1.13. Na hora local de Londres, calcula a máxima e mínima da sessão de 00h até 08h com pelo menos 30 velas M15 válidas. Usa o primeiro fechamento M15 acima da máxima nas velas iniciadas das 08h até antes das 12h. Uma compra possível por dia. Os seis ajustes usam o mesmo rompimento. A confirmação exige que o primeiro minuto seguinte feche em alta acima da máxima asiática. Todas as candidatas esperam um minuto e usam trailing. A regra de referência da 1.15 A usa confirmação, ativa a proteção em 1R e acompanha o maior fechamento M1 a uma distância igual ao maior entre 0,35R e três ATR14 M1 simples. Respeita o breakeven e 22 pontos de distância. O stop só sobe e passa a valer na vela seguinte.

A · Confirmação com amplitude asiática de 1 a 3 ATR14 H1, inclusive.

B · Mesma amplitude com espera simples de um minuto, sem confirmação, a partir da 1.15 F.

C e D · Confirmação com ativação do trailing e breakeven em 0,75R e 1,25R, respectivamente.

E · Confirmação com trailing mais distante, usando o maior entre 0,50R e quatro ATR14 M1. Ativação em 1R.

F · Confirmação com spread máximo de 1 pip na entrada simulada, incluindo o multiplicador de estresse. As operações bloqueadas são descritas em bloqueadas_F.csv com o resultado hipotético da carteira 1.15 A. O lucro dessa carteira incorpora seus próprios lotes.

Na análise de perdas, uma volta à faixa ocorre se um fechamento M1 nos primeiros 15 minutos após a entrada alcança ou cruza para baixo a máxima asiática. O diagnóstico considera os 15 minutos mesmo após saídas rápidas. A excursão favorável considera apenas os fechamentos observados durante a operação e o resultado da saída. Os rótulos retrospectivos não alteram os sinais.

Os parâmetros foram definidos antes da execução desta rodada. Não houve ajuste de modelo ou uso de API. O controle B4 foi comparado operação a operação com a Gen 1.13.

## Dados e execução

Deriv Demo de 2022 até 18/12/2026 às 17h UTC, com aquecimento desde maio de 2021. O trimestre final de 2021 é uma avaliação separada iniciada em outubro. Tickmill Demo usa 2019 para aquecimento, seguido dos anos 2020–2021 para avaliação. A meia-noite do servidor Tickmill equivale a 17h de Nova York na conversão usada. Conferimos a correlação das variações de fechamento por minuto no trecho comum. O histórico da Tickmill recebe a mesma estrutura de custos da Deriv com seu próprio spread observado. Não equivale a uma simulação das tarifas específicas de outra conta. Como as fontes e períodos mudam juntos e existe sobreposição em 2021, não somamos as carteiras.

O risco é de até 0,50% do saldo. O lote é arredondado para baixo em etapas de 0,01 e limitado a 50. Para todas as regras, medimos a distância do stop a partir do preço pago, em 1,8 vezes o ATR14 H1 simples, com piso técnico da corretora. O alvo fica a 3 ATR. Na B4, atingir 0,50R de lucro de liquidação no fechamento do minuto habilita o breakeven ajustado ao deslizamento de saída e ao swap já pago, respeitando a distância de 22 pontos. A mudança só vale no minuto seguinte. Uma lacuna ou um swap posterior pode resultar em perda. O stop prevalece em empate intraminuto, salvo se a abertura já tiver atingido o alvo.

Janela geral de dados de 02h a 19h UTC, com cobertura mínima de 12 minutos na M15 e 50 minutos na H1. Uma posição por carteira. Prazo de oito horas com corte trimestral e saída antes do fim de semana. A carteira aguarda desde a entrada no mínimo 15 minutos, 30 após perda e 60 após a terceira perda consecutiva. Bloqueio após perda de 3% do saldo de abertura do dia. As carteiras reiniciam o ano com US$ 10.000 e carregam o saldo entre trimestres.

O custo base inclui spread da M1 anterior com piso de 0,8 pip e deslizamento de 0,1 pip por execução a mercado. Compra no ask, saída no bid. Alvo executado no preço contratado. Sem comissão adicional. O swap BUY estimado no snapshot da Deriv é de US$ 11,44 por lote às 17h de Nova York, triplo às quartas. Há provisão no risco se a operação puder chegar à virada. A cobrança ocorre se a posição passar pela virada. As taxas históricas podem variar.

Altos equivale a 1,5 vez spread e swap, com 0,3 pip de deslizamento. Extremos equivale a duas vezes spread e swap, com 0,5 pip. Atrasos de um e cinco minutos mudam apenas a entrada, mantendo o ATR do sinal e recalculando a carteira. O cenário combinado soma custos extremos e cinco minutos de atraso. Sem cotação no minuto pedido, descartamos a oportunidade. Custos já descontados uma vez do resultado.

## Risco e limitações

O lucro agregado soma os anos sem capitalização entre anos. DD anual mostra a pior queda dentro de um ano, com marcação nos fechamentos M1 e na saída. DD total encadeia as trajetórias anuais proporcionalmente sem recalcular lotes. A recuperação mede dias corridos do pico da maior queda encadeada até recuperar o pico. Se o período termina antes, a recuperação está em aberto. Quedas intraminuto podem ser maiores.

Monte Carlo usa 10 mil trajetórias com reposição por regra e cenário em blocos circulares de cinco operações. Na base há também blocos de dez, quando possível. São compostos os retornos percentuais, incluindo os custos e os extremos internos de cada negócio. A frequência de término negativo vale para o horizonte de cada amostra, sem equivalência a uma probabilidade anual. O DD P95 é a queda que 95% das simulações não excederam. Essa simulação não recria sinais, retreinamento, spreads inéditos ou um regime novo. Há viés de seleção por comparar seis ajustes nos mesmos históricos já estudados.

## Reprodução

Execute eur116_test.py, eur116.py, eur116_mc.py, eur116_loss.py e eur116_report.py, nessa ordem, com docs/backtests, deployed/pilot/engine e a raiz do projeto no PYTHONPATH. Requer os caches das gerações 1.4 e 1.11, os sinais e o livro de operações 1.13, os sinais, operações e resumos 1.15, as especificações EURUSD e o ambiente Python do projeto. O pacote inclui scripts e resultados derivados, sem as bases M1.