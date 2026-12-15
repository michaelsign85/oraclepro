# QuantLab 5.13 · BTCUSD · Valor esperado e volatilidade nas compras

[Registro das 140 simulações](quantlab-gen513-trials.csv) · [Curvas e métricas](quantlab-gen513-ev.json) · [Gen 5.12](quantlab-gen512-buy.md)

**A combinação escolhida só com 2025 perdeu vantagem em 2026.** EV de US$ 0,50 com intensidade de 25% aumentou o lucro de 2025 em US$ 315,36 na referência e US$ 310,79 sob custos altos. Em 2026 o lucro caiu US$ 317,47 e US$ 408,38 frente à referência. A redução do drawdown se repetiu. Com custos altos em 2026, as compras da candidata perderam US$ 499,20.

**A única combinação que aumentou o líquido e reduziu o DD percentual nas quatro comparações foi EV de US$ 0,75 com intensidade de 25%.** A vantagem líquida variou de US$ 23,56 a US$ 137,53 e se manteve ao excluir entradas com lacunas. Identificamos essa variante depois de examinar os dois anos. Os intervalos da diferença de lucro incluem zero e nenhum ganho da grade foi significativo a 5% com o ajuste de múltiplos testes. Em 2026 com custos altos o BUY dessa variante perdeu US$ 44,57. O SELL rendeu US$ 1.676,49 e sustentou a carteira. Não alteramos a demo.

A intensidade de 25% tem efeito diferente conforme o período. Mantendo EV 0,75, o ajuste retirou US$ 134,29 em 2025 e adicionou US$ 140,34 em 2026 com custos de referência. A liderança por lucro também mudou. Em 2025 venceu EV 0,50 sem ajuste e em 2026 venceu EV 1,50 com intensidade de 100%. Esta última combinação rendeu US$ 2.590,01 em 2026 e US$ 1.063,78 em 2025. Os sinais com EV entre US$ 1,50 e US$ 2 tiveram resultado médio negativo em 2025 e positivo em 2026 na escala do modelo. Um corte mais alto não garantiu melhores entradas.

## Escolha em 2025 e verificação em 2026

A referência exige EV ≥ US$ 1 e não usa ajuste por volatilidade. Com no mínimo 40 compras executadas em cada cenário de custo em 2025, escolhemos a carteira de maior lucro no pior dos dois cenários e a de maior razão mínima entre líquido e drawdown em dólares. Os dois critérios escolheram EV ≥ US$ 0,50 com intensidade de 25%. A seleção foi salva antes de calcular 2026. Ambos os períodos já foram investigados nas gerações anteriores.

As linhas intermediárias isolam o efeito de cada alteração. Todas as carteiras começam com US$ 10.000. Valores em US$ após custos. 2025 completo e 2026 até 14/12 inclusive, em UTC. DD é a maior queda do patrimônio desde um pico. Os máximos em dólares e percentual podem ocorrer em episódios diferentes.

### Custos · Referência

| Ano | EV | Vol. % | BUY | SELL | Líq. BUY | Líq. SELL | Custos | Líquido | Δ ref. | DD US$ | DD % | Sem lacunas |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | 1,00 | 0 | 99 | 103 | 464,94 | 1.285,40 | 233,83 | 1.750,34 | 0,00 | 672,55 | 6,50 | 1.803,81 |
| 2025 | 0,50 | 0 | 130 | 102 | 781,18 | 1.349,73 | 273,36 | 2.130,91 | 380,57 | 626,70 | 6,09 | 2.210,39 |
| 2025 | 1,00 | 25 | 102 | 103 | 368,48 | 1.304,04 | 228,03 | 1.672,51 | -77,83 | 686,78 | 6,65 | 1.748,56 |
| 2025 | 0,50 | 25 | 131 | 103 | 760,95 | 1.304,75 | 268,38 | 2.065,70 | 315,36 | 621,42 | 6,04 | 2.158,71 |
| 2025 | 0,75 | 0 | 113 | 101 | 599,89 | 1.308,30 | 242,66 | 1.908,19 | 157,85 | 581,97 | 5,66 | 1.966,88 |
| 2025 | 0,75 | 25 | 115 | 102 | 500,31 | 1.273,59 | 238,32 | 1.773,90 | 23,56 | 601,37 | 5,85 | 1.903,09 |
| 2025 | 1,00 | 100 | 105 | 102 | 376,59 | 1.297,91 | 219,33 | 1.674,49 | -75,85 | 694,85 | 6,72 | 1.732,83 |
| 2026 | 1,00 | 0 | 76 | 106 | 288,59 | 2.017,09 | 256,39 | 2.305,68 | 0,00 | 731,50 | 6,72 | 2.299,89 |
| 2026 | 0,50 | 0 | 88 | 104 | -71,91 | 1.949,02 | 271,29 | 1.877,11 | -428,57 | 667,09 | 6,12 | 1.875,97 |
| 2026 | 1,00 | 25 | 76 | 105 | 317,57 | 2.062,02 | 252,33 | 2.379,59 | 73,91 | 731,50 | 6,74 | 2.381,75 |
| 2026 | 0,50 | 25 | 89 | 104 | 4,69 | 1.983,52 | 265,17 | 1.988,21 | -317,47 | 651,71 | 5,55 | 1.987,06 |
| 2026 | 0,75 | 0 | 81 | 106 | 227,72 | 2.075,15 | 270,72 | 2.302,87 | -2,81 | 699,43 | 6,14 | 2.302,23 |
| 2026 | 0,75 | 25 | 83 | 106 | 310,77 | 2.132,44 | 260,84 | 2.443,21 | 137,53 | 653,07 | 5,56 | 2.441,77 |
| 2026 | 1,00 | 100 | 77 | 106 | 381,46 | 2.070,52 | 231,25 | 2.451,98 | 146,30 | 651,15 | 5,71 | 2.446,19 |

### Custos · Altos

| Ano | EV | Vol. % | BUY | SELL | Líq. BUY | Líq. SELL | Custos | Líquido | Δ ref. | DD US$ | DD % | Sem lacunas |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | 1,00 | 0 | 100 | 103 | 407,64 | 1.229,89 | 518,43 | 1.637,53 | 0,00 | 744,84 | 7,21 | 1.665,03 |
| 2025 | 0,50 | 0 | 131 | 101 | 680,63 | 1.262,84 | 596,51 | 1.943,47 | 305,94 | 655,92 | 6,38 | 1.970,97 |
| 2025 | 1,00 | 25 | 103 | 102 | 312,44 | 1.219,38 | 507,77 | 1.531,82 | -105,71 | 794,38 | 7,71 | 1.559,32 |
| 2025 | 0,50 | 25 | 132 | 102 | 697,22 | 1.251,10 | 587,41 | 1.948,32 | 310,79 | 627,53 | 6,12 | 1.960,80 |
| 2025 | 0,75 | 0 | 114 | 101 | 536,82 | 1.226,97 | 545,66 | 1.763,79 | 126,26 | 616,82 | 6,00 | 1.784,07 |
| 2025 | 0,75 | 25 | 117 | 102 | 439,69 | 1.239,22 | 532,56 | 1.678,91 | 41,38 | 678,57 | 6,61 | 1.706,41 |
| 2025 | 1,00 | 100 | 106 | 103 | 325,45 | 1.212,42 | 491,06 | 1.537,86 | -99,67 | 767,60 | 7,44 | 1.588,33 |
| 2026 | 1,00 | 0 | 77 | 103 | -26,60 | 1.632,30 | 627,54 | 1.605,71 | 0,00 | 727,91 | 6,79 | 1.601,78 |
| 2026 | 0,50 | 0 | 90 | 102 | -555,12 | 1.661,90 | 648,15 | 1.106,78 | -498,93 | 709,77 | 6,49 | 1.106,52 |
| 2026 | 1,00 | 25 | 78 | 104 | 22,20 | 1.624,47 | 617,41 | 1.646,67 | 40,96 | 700,86 | 6,51 | 1.642,74 |
| 2026 | 0,50 | 25 | 91 | 102 | -499,20 | 1.696,53 | 637,33 | 1.197,33 | -408,38 | 673,00 | 6,15 | 1.197,07 |
| 2026 | 0,75 | 0 | 82 | 103 | -77,10 | 1.676,49 | 648,45 | 1.599,39 | -6,32 | 707,68 | 6,19 | 1.595,46 |
| 2026 | 0,75 | 25 | 82 | 103 | -44,57 | 1.676,49 | 638,30 | 1.631,91 | 26,20 | 700,86 | 6,02 | 1.627,99 |
| 2026 | 1,00 | 100 | 78 | 104 | 151,19 | 1.610,29 | 589,82 | 1.761,48 | 155,77 | 680,42 | 5,77 | 1.757,55 |

## Calibração do XGBoost

Cada sinal de tendência H4 foi avaliado isoladamente na escala usada na Gen 5.1, com US$ 10.000 fixos, risco de 0,3%, exposição máxima de 25%, execução em H1, custos altos e prazo de 24 h. Excluímos o fim da amostra sem horizonte completo e operações com lacunas. EV é uma previsão em dólares nessa escala. Os sinais podem se sobrepor e não devem ser somados como se formassem uma carteira.

| EV | N 2025 | Previsto | Médio obtido | N 2026 | Previsto | Médio obtido |
|---|---|---|---|---|---|---|
| < 0 | 98 | -0,89 | -3,48 | 83 | -0,83 | -3,65 |
| [0,00 a 0,50) | 42 | 0,23 | -3,76 | 41 | 0,30 | -5,96 |
| [0,50 a 0,75) | 26 | 0,62 | -1,16 | 31 | 0,61 | -4,05 |
| [0,75 a 1,00) | 25 | 0,84 | 7,57 | 12 | 0,84 | -5,64 |
| [1,00 a 1,25) | 43 | 1,13 | 3,27 | 22 | 1,14 | 0,27 |
| [1,25 a 1,50) | 59 | 1,40 | 0,83 | 38 | 1,41 | -2,61 |
| [1,50 a 2,00) | 31 | 1,70 | -4,51 | 22 | 1,71 | 2,72 |
| ≥ 2,00 | 21 | 2,30 | 1,73 | 14 | 2,46 | 7,17 |

## Estabilidade das duas candidatas

Diferença de lucro das carteiras de EV 0,50 e 0,75 a 25% contra a referência. Faixa central de 90% de 10 mil reamostragens pareadas do resultado realizado por dia em blocos circulares. Mantemos as operações originais. Os valores p ajustados usam o máximo das 34 diferenças padronizadas e centradas de retornos diários em cada ano e cenário. A correção não abrange as gerações anteriores.

| Ano | Custos | EV | Dias por bloco | Δ líquido | P5 | P95 | p ajustado |
|---|---|---|---|---|---|---|---|
| 2025 | Referência | 0,50 | 7 | 315,36 | -267,72 | 899,68 | 0.73833 |
| 2025 | Referência | 0,50 | 28 | 315,36 | -231,86 | 869,71 | 0.71433 |
| 2025 | Referência | 0,75 | 7 | 23,56 | -327,76 | 403,12 | 0.9524 |
| 2025 | Referência | 0,75 | 28 | 23,56 | -302,84 | 354,78 | 0.94581 |
| 2025 | Altos | 0,50 | 7 | 310,79 | -256,09 | 879,15 | 0.73143 |
| 2025 | Altos | 0,50 | 28 | 310,79 | -223,27 | 848,58 | 0.71173 |
| 2025 | Altos | 0,75 | 7 | 41,38 | -311,94 | 416,50 | 0.93821 |
| 2025 | Altos | 0,75 | 28 | 41,38 | -281,32 | 364,00 | 0.93581 |
| 2026 | Referência | 0,50 | 7 | -317,47 | -694,70 | 52,46 | 1.0 |
| 2026 | Referência | 0,50 | 28 | -317,47 | -734,85 | 104,67 | 1.0 |
| 2026 | Referência | 0,75 | 7 | 137,53 | -126,22 | 423,06 | 0.80702 |
| 2026 | Referência | 0,75 | 28 | 137,53 | -116,02 | 395,84 | 0.76132 |
| 2026 | Altos | 0,50 | 7 | -408,38 | -796,75 | -27,31 | 1.0 |
| 2026 | Altos | 0,50 | 28 | -408,38 | -785,04 | -33,95 | 1.0 |
| 2026 | Altos | 0,75 | 7 | 26,20 | -207,59 | 271,34 | 0.9572 |
| 2026 | Altos | 0,75 | 28 | 26,20 | -168,47 | 233,13 | 0.93181 |

## Grade completa

Valores em US$. A coluna BUY é o resultado líquido apenas das compras. Os custos, o líquido e o DD percentual consideram a carteira inteira. O CSV detalha spread, derrapagem, comissão e swap.

### Grade · Referência

| EV | Vol. % | 2025 BUY | 2025 Custos | 2025 Líquido | 2025 DD % | 2026 BUY | 2026 Custos | 2026 Líquido | 2026 DD % |
|---|---|---|---|---|---|---|---|---|---|
| 0,00 | 0 | 463,81 | 290,96 | 1.739,11 | 8,74 | -580,15 | 282,21 | 1.376,96 | 7,04 |
| 0,00 | 25 | 282,34 | 277,89 | 1.574,68 | 9,15 | -463,72 | 274,14 | 1.515,95 | 6,46 |
| 0,00 | 50 | 299,03 | 271,58 | 1.589,99 | 8,98 | -412,93 | 270,35 | 1.534,47 | 6,54 |
| 0,00 | 75 | 219,49 | 264,72 | 1.490,99 | 9,43 | -299,20 | 265,18 | 1.644,91 | 6,10 |
| 0,00 | 100 | 205,74 | 258,31 | 1.489,74 | 9,45 | -183,62 | 257,93 | 1.758,80 | 5,56 |
| 0,50 | 0 | 781,18 | 273,36 | 2.130,91 | 6,09 | -71,91 | 271,29 | 1.877,11 | 6,12 |
| 0,50 | 25 | 760,95 | 268,38 | 2.065,70 | 6,04 | 4,69 | 265,17 | 1.988,21 | 5,55 |
| 0,50 | 50 | 612,08 | 257,91 | 1.937,10 | 5,75 | 50,69 | 258,84 | 2.001,94 | 5,63 |
| 0,50 | 75 | 574,06 | 253,12 | 1.878,25 | 6,35 | 145,43 | 253,63 | 2.174,76 | 5,29 |
| 0,50 | 100 | 573,74 | 245,46 | 1.877,93 | 6,33 | 223,38 | 248,07 | 2.286,60 | 5,24 |
| 0,75 | 0 | 599,89 | 242,66 | 1.908,19 | 5,66 | 227,72 | 270,72 | 2.302,87 | 6,14 |
| 0,75 | 25 | 500,31 | 238,32 | 1.773,90 | 5,85 | 310,77 | 260,84 | 2.443,21 | 5,56 |
| 0,75 | 50 | 445,98 | 232,05 | 1.735,40 | 5,78 | 281,18 | 257,07 | 2.373,09 | 5,64 |
| 0,75 | 75 | 366,52 | 226,60 | 1.658,61 | 6,66 | 320,75 | 245,87 | 2.453,19 | 5,24 |
| 0,75 | 100 | 383,49 | 225,60 | 1.675,58 | 6,58 | 378,75 | 244,32 | 2.455,91 | 5,74 |
| 1,00 | 0 | 464,94 | 233,83 | 1.750,34 | 6,50 | 288,59 | 256,39 | 2.305,68 | 6,72 |
| 1,00 | 25 | 368,48 | 228,03 | 1.672,51 | 6,65 | 317,57 | 252,33 | 2.379,59 | 6,74 |
| 1,00 | 50 | 393,61 | 223,31 | 1.694,53 | 6,33 | 320,04 | 241,39 | 2.422,53 | 6,23 |
| 1,00 | 75 | 355,39 | 218,24 | 1.649,05 | 6,84 | 362,30 | 236,01 | 2.444,66 | 5,80 |
| 1,00 | 100 | 376,59 | 219,33 | 1.674,49 | 6,72 | 381,46 | 231,25 | 2.451,98 | 5,71 |
| 1,25 | 0 | 19,40 | 213,81 | 1.308,03 | 7,12 | 221,36 | 247,38 | 2.148,62 | 5,72 |
| 1,25 | 25 | -16,18 | 210,99 | 1.243,23 | 7,24 | 228,69 | 241,76 | 2.238,14 | 5,63 |
| 1,25 | 50 | -24,71 | 206,91 | 1.263,93 | 6,96 | 253,43 | 237,06 | 2.261,73 | 5,57 |
| 1,25 | 75 | 18,42 | 204,36 | 1.307,05 | 6,56 | 267,01 | 230,44 | 2.275,32 | 5,56 |
| 1,25 | 100 | 79,82 | 201,37 | 1.335,27 | 6,05 | 315,24 | 225,63 | 2.359,09 | 5,46 |
| 1,50 | 0 | -492,08 | 164,19 | 793,74 | 8,70 | 373,43 | 203,24 | 2.430,65 | 5,38 |
| 1,50 | 25 | -407,66 | 161,38 | 842,44 | 8,40 | 387,37 | 198,63 | 2.432,24 | 5,38 |
| 1,50 | 50 | -340,57 | 162,50 | 921,37 | 7,83 | 408,33 | 198,08 | 2.434,06 | 5,33 |
| 1,50 | 75 | -284,54 | 160,97 | 977,40 | 7,25 | 427,88 | 189,09 | 2.577,83 | 4,90 |
| 1,50 | 100 | -181,97 | 158,80 | 1.063,78 | 6,38 | 433,11 | 186,46 | 2.590,01 | 4,91 |
| 2,00 | 0 | 84,82 | 147,78 | 1.349,47 | 3,54 | 186,66 | 164,65 | 2.226,88 | 5,28 |
| 2,00 | 25 | 70,06 | 146,15 | 1.334,71 | 3,39 | 179,73 | 163,88 | 2.219,95 | 5,29 |
| 2,00 | 50 | 85,35 | 146,12 | 1.349,99 | 3,39 | 193,05 | 160,96 | 2.233,27 | 5,28 |
| 2,00 | 75 | 48,00 | 143,72 | 1.312,64 | 3,39 | 183,15 | 158,02 | 2.223,37 | 5,28 |
| 2,00 | 100 | 65,96 | 141,23 | 1.330,60 | 3,24 | 185,52 | 155,85 | 2.234,04 | 5,28 |

### Grade · Altos

| EV | Vol. % | 2025 BUY | 2025 Custos | 2025 Líquido | 2025 DD % | 2026 BUY | 2026 Custos | 2026 Líquido | 2026 DD % |
|---|---|---|---|---|---|---|---|---|---|
| 0,00 | 0 | 334,52 | 640,98 | 1.587,43 | 9,59 | -1.148,63 | 680,03 | 481,78 | 9,78 |
| 0,00 | 25 | 212,11 | 621,50 | 1.445,56 | 10,05 | -996,56 | 677,34 | 620,15 | 8,57 |
| 0,00 | 50 | 204,49 | 608,71 | 1.435,15 | 9,80 | -839,06 | 669,03 | 768,23 | 7,63 |
| 0,00 | 75 | 92,67 | 593,39 | 1.280,69 | 10,36 | -800,46 | 660,94 | 823,81 | 7,45 |
| 0,00 | 100 | 168,81 | 591,79 | 1.390,91 | 9,87 | -682,77 | 646,08 | 967,65 | 6,89 |
| 0,50 | 0 | 680,63 | 596,51 | 1.943,47 | 6,38 | -555,12 | 648,15 | 1.106,78 | 6,49 |
| 0,50 | 25 | 697,22 | 587,41 | 1.948,32 | 6,12 | -499,20 | 637,33 | 1.197,33 | 6,15 |
| 0,50 | 50 | 543,84 | 572,58 | 1.819,14 | 6,50 | -411,86 | 621,57 | 1.325,21 | 5,84 |
| 0,50 | 75 | 512,51 | 560,47 | 1.759,56 | 7,00 | -307,05 | 616,90 | 1.366,89 | 5,51 |
| 0,50 | 100 | 501,74 | 553,03 | 1.724,95 | 7,05 | -249,62 | 607,32 | 1.410,28 | 5,36 |
| 0,75 | 0 | 536,82 | 545,66 | 1.763,79 | 6,00 | -77,10 | 648,45 | 1.599,39 | 6,19 |
| 0,75 | 25 | 439,69 | 532,56 | 1.678,91 | 6,61 | -44,57 | 638,30 | 1.631,91 | 6,02 |
| 0,75 | 50 | 385,70 | 522,84 | 1.648,76 | 6,56 | -30,32 | 625,86 | 1.639,46 | 5,95 |
| 0,75 | 75 | 305,29 | 519,01 | 1.541,62 | 7,46 | 36,05 | 612,57 | 1.707,07 | 5,85 |
| 0,75 | 100 | 310,09 | 511,84 | 1.522,60 | 7,49 | 132,45 | 610,90 | 1.894,30 | 5,67 |
| 1,00 | 0 | 407,64 | 518,43 | 1.637,53 | 7,21 | -26,60 | 627,54 | 1.605,71 | 6,79 |
| 1,00 | 25 | 312,44 | 507,77 | 1.531,82 | 7,71 | 22,20 | 617,41 | 1.646,67 | 6,51 |
| 1,00 | 50 | 338,87 | 499,57 | 1.558,25 | 7,33 | 23,50 | 606,66 | 1.647,98 | 6,34 |
| 1,00 | 75 | 299,57 | 497,96 | 1.518,94 | 7,76 | 78,40 | 595,55 | 1.695,65 | 5,86 |
| 1,00 | 100 | 325,45 | 491,06 | 1.537,86 | 7,44 | 151,19 | 589,82 | 1.761,48 | 5,77 |
| 1,25 | 0 | -78,45 | 463,72 | 1.089,37 | 8,99 | 13,59 | 591,10 | 1.604,25 | 6,09 |
| 1,25 | 25 | -88,53 | 459,88 | 1.073,15 | 8,58 | 20,60 | 577,59 | 1.601,50 | 6,03 |
| 1,25 | 50 | -93,99 | 451,98 | 1.070,43 | 8,54 | 64,47 | 576,76 | 1.716,58 | 5,91 |
| 1,25 | 75 | -82,22 | 448,01 | 1.082,19 | 7,93 | 108,40 | 564,77 | 1.756,84 | 5,83 |
| 1,25 | 100 | 15,31 | 447,45 | 1.169,91 | 7,29 | 152,01 | 559,70 | 1.800,05 | 5,75 |
| 1,50 | 0 | -520,31 | 360,98 | 619,59 | 9,76 | 339,60 | 506,48 | 1.893,95 | 5,72 |
| 1,50 | 25 | -442,04 | 360,03 | 678,01 | 9,26 | 362,12 | 498,35 | 1.928,68 | 5,64 |
| 1,50 | 50 | -364,36 | 359,29 | 813,38 | 8,53 | 367,17 | 494,71 | 1.926,04 | 5,58 |
| 1,50 | 75 | -328,39 | 360,30 | 860,40 | 8,02 | 422,19 | 485,64 | 1.969,27 | 5,46 |
| 1,50 | 100 | -202,56 | 357,31 | 986,23 | 7,05 | 418,12 | 476,90 | 1.967,65 | 5,40 |
| 2,00 | 0 | 71,37 | 326,20 | 1.258,03 | 3,74 | 171,09 | 426,23 | 1.758,74 | 5,56 |
| 2,00 | 25 | 57,08 | 323,61 | 1.243,73 | 3,79 | 151,21 | 423,29 | 1.738,87 | 5,57 |
| 2,00 | 50 | 74,52 | 321,61 | 1.261,17 | 3,64 | 178,94 | 421,85 | 1.746,81 | 5,57 |
| 2,00 | 75 | 33,91 | 318,16 | 1.220,57 | 4,04 | 170,96 | 415,63 | 1.747,36 | 5,57 |
| 2,00 | 100 | 54,50 | 316,43 | 1.241,15 | 3,81 | 173,66 | 412,78 | 1.745,84 | 5,57 |

## Regras de execução e controles

- Usamos velas fechadas. As compras de tendência H4 duram até 24 h com o XGBoost congelado da Gen 5.1. As vendas técnicas de rompimento duram até 12 h e exigem eficiência absoluta H1 de pelo menos 20%. Stop de 2 ATR e alvo de 3 ATR. Trailing só na venda a partir de 0,50R com distância de 0,25R e efeito na próxima barra M15.
- Até duas posições de cada vez, risco máximo por entrada de 2% e exposição bruta limitada a 50% na entrada. Três perdas consecutivas reduzem os limites à metade até uma saída não negativa. Lote mínimo e passo de 0,01. Vendas e compras compartilham capital, limite de posições e sequência de perdas, por isso o resultado SELL pode mudar.
- Para novas compras, multiplicamos os dois tetos por 1 − intensidade × (1 − k). O fator k é a mediana histórica da volatilidade dividida pela volatilidade recente, limitado a 1. Usamos o desvio padrão de 24 retornos logarítmicos horários e a mediana das 720 janelas anteriores ao bloco atual. Com menos de 648 observações válidas, mantemos os limites. Com intensidade de 25% e k de 0,60, o multiplicador é 0,90.
- Referência com spread da barra anterior, US$ 0,002 por BTC de derrapagem a mercado e sem comissão. No cenário alto, spread mínimo de US$ 25 por BTC, US$ 2 de derrapagem a mercado e US$ 6 de comissão por lote completo de ida e volta. Swap estimado de −17,59% ao ano dividido por 360 às 22h UTC, triplo na segunda. Cada cenário recalcula as posições. Arredondamentos podem gerar diferenças de centavos.
- Incluímos o patrimônio flutuante em M15. O DD dentro da vela pode ser maior. A coluna sem lacunas recalcula todas as carteiras excluindo os horários de entrada de qualquer posição que atravessou uma falha na série, em conjunto para todas as variantes. Foram 3 e 2 horários em 2025 e 2026, respectivamente.
- As duas configurações de controle reproduziram a Gen 5.12. A auditoria recalculou a previsão, a direção, os tetos e a conciliação de lucro e custos de 25.845 operações, com repetições entre cenários. Passaram 98 testes do projeto e 280 combinações de seletores do painel.

## Reprodução

A geração do painel requer apenas o JSON agregado. Para recalcular, use o ambiente do QuantLab com os arquivos de cotações e o modelo local, apontando para uma pasta nova.

```powershell
python -B gen513_report.py docs/backtests/quantlab-gen513-ev.json ../QuantLab-Gen513.html
python -B gen513.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen513-replica
python -B gen513_audit.py ../quantlab-results/gen513-replica ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_gen512.py tests/test_gen513.py tests/test_robustness.py --tb=short
```
