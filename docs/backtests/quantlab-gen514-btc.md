# QuantLab 5.14 · BTCUSD · Contribuição das compras

[Mensal em CSV](quantlab-gen514-months.csv) · [Todas as compras em CSV](quantlab-gen514-buys.csv) · [Resultados e simulações](quantlab-gen514-btc.json) · [Gen 5.13](quantlab-gen513-ev.md)

**A candidata rendeu mais que só vender nos quatro cenários anuais, com drawdown maior nos quatro.** Superou as vendas em 13 de 24 meses na referência e 11 de 24 sob custos altos. No cenário alto de 2026 o resultado direto do BUY foi negativo. A diferença favorável veio das mudanças na carteira de vendas. Mantivemos a demo intacta.

Os anos usados aqui já participaram da escolha da candidata. A análise mede estabilidade nesses mesmos dados. Uma validação independente exige datas novas e parâmetros congelados.

## Resultado realizado por ano em US$

Capital de US$ 10.000 reiniciado em janeiro. 2025 completo e 2026 até 14/12 inclusive, UTC. Cada linha corresponde a uma carteira separada. Custos já descontados. O DD máximo considera o patrimônio flutuante nas marcações M15. Os máximos em dólares e em percentual podem ocorrer em momentos diferentes.

| Ano | Custo | Carteira | N | Líq. BUY | Líq. SELL | Custos | Líquido | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | Referência | EV 0,75 · 25% | 217 | 500,31 | 1.273,59 | 238,32 | 1.773,90 | 601,37 | 5,85 | 9 |
| 2025 | Referência | Só SELL | 102 | 0,00 | 1.286,53 | 110,49 | 1.286,53 | 344,21 | 3,35 | 6 |
| 2025 | Referência | EV 1 · 0% | 202 | 464,94 | 1.285,40 | 233,83 | 1.750,34 | 672,55 | 6,50 | 8 |
| 2025 | Altos | EV 0,75 · 25% | 219 | 439,69 | 1.239,22 | 532,56 | 1.678,91 | 678,57 | 6,61 | 8 |
| 2025 | Altos | Só SELL | 103 | 0,00 | 1.192,95 | 263,09 | 1.192,95 | 419,58 | 4,09 | 6 |
| 2025 | Altos | EV 1 · 0% | 203 | 407,64 | 1.229,89 | 518,43 | 1.637,53 | 744,84 | 7,21 | 8 |
| 2026 | Referência | EV 0,75 · 25% | 189 | 310,77 | 2.132,44 | 260,84 | 2.443,21 | 653,07 | 5,56 | 8 |
| 2026 | Referência | Só SELL | 104 | 0,00 | 1.973,86 | 114,43 | 1.973,86 | 535,88 | 4,50 | 7 |
| 2026 | Referência | EV 1 · 0% | 182 | 288,59 | 2.017,09 | 256,39 | 2.305,68 | 731,50 | 6,72 | 8 |
| 2026 | Altos | EV 0,75 · 25% | 185 | -44,57 | 1.676,49 | 638,30 | 1.631,91 | 700,86 | 6,02 | 8 |
| 2026 | Altos | Só SELL | 103 | 0,00 | 1.526,31 | 343,82 | 1.526,31 | 549,59 | 4,79 | 8 |
| 2026 | Altos | EV 1 · 0% | 180 | -26,60 | 1.632,30 | 627,54 | 1.605,71 | 727,91 | 6,79 | 8 |

## Atribuição da diferença contra só vender

As carteiras receberam os mesmos sinais de venda elegíveis, 145 em 2025 e 147 em 2026. As compras afetam o saldo, a ocupação das duas vagas e a sequência de perdas. A diferença entre as carteiras inclui essas mudanças. Em 2026 sob custos altos, as compras renderam −US$ 44,57 e a parcela de vendas melhorou US$ 150,18. O ganho incremental da carteira foi US$ 105,60 após arredondamento.

| Ano | Custo | BUY | Δ SELL | Δ custos | Δ líquido | Δ DD em p.p. | Meses à frente do SELL | À frente da anterior |
|---|---|---|---|---|---|---|---|---|
| 2025 | Referência | 500,31 | -12,94 | 127,83 | 487,37 | 2,50 | 6 | 6 |
| 2025 | Altos | 439,69 | 46,27 | 269,47 | 485,96 | 2,53 | 6 | 5 |
| 2026 | Referência | 310,77 | 158,58 | 146,41 | 469,35 | 1,06 | 7 | 6 |
| 2026 | Altos | -44,57 | 150,18 | 294,48 | 105,60 | 1,23 | 5 | 4 |

## Mês a mês

Valores em US$ pelo mês da saída. A e B indicam a candidata e o SELL isolado. A coluna patrimônio A mostra a variação com posições em aberto. O DD de cada mês parte do patrimônio de abertura, sem reiniciar posições. A coluna anterior usa EV de US$ 1 sem ajuste. Diferenças de centavos podem surgir por arredondamento.

### Custos · Referência

| Mês | BUY de A | Custo A | Líq. A | Patrimônio A (Δ) | DD A % | Custo B | Líq. B | DD B % | Δ A − B | Líq. anterior |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-01 | -0,57 | 28,90 | 126,42 | 115,13 | 2,46 | 5,73 | 126,99 | 1,30 | -0,57 | 164,96 |
| 2025-02 | -122,93 | 10,08 | -104,56 | -93,27 | 3,84 | 7,24 | -8,62 | 2,91 | -95,94 | -88,72 |
| 2025-03 | -265,90 | 20,36 | -288,62 | -288,62 | 4,54 | 10,31 | -37,57 | 1,62 | -251,05 | -385,74 |
| 2025-04 | 95,20 | 28,22 | 71,94 | 71,94 | 1,99 | 0,58 | -10,24 | 1,92 | 82,18 | 89,60 |
| 2025-05 | 23,14 | 25,61 | 33,25 | 33,25 | 1,49 | 10,96 | 50,46 | 0,79 | -17,21 | 21,03 |
| 2025-06 | -70,32 | 8,18 | -77,82 | -77,82 | 2,22 | 5,82 | -22,44 | 1,69 | -55,38 | -1,10 |
| 2025-07 | 71,38 | 14,93 | 8,46 | 8,46 | 1,60 | 11,87 | -97,15 | 1,58 | 105,61 | -56,81 |
| 2025-08 | 123,77 | 16,81 | 108,14 | 108,14 | 1,31 | 12,01 | -15,63 | 1,03 | 123,77 | 164,79 |
| 2025-09 | 60,38 | 7,79 | 177,09 | 177,09 | 1,07 | 2,53 | 134,47 | 0,25 | 42,62 | 164,97 |
| 2025-10 | 278,06 | 13,28 | 690,63 | 690,63 | 1,05 | 7,63 | 431,20 | 0,90 | 259,43 | 606,68 |
| 2025-11 | 309,04 | 44,05 | 983,94 | 983,94 | 1,72 | 24,60 | 658,44 | 1,68 | 325,50 | 974,56 |
| 2025-12 | -0,94 | 20,10 | 45,02 | 45,02 | 2,15 | 11,21 | 76,62 | 1,34 | -31,60 | 96,12 |
| 2026-01 | 164,59 | 20,07 | 259,39 | 214,41 | 1,48 | 8,04 | 94,80 | 1,13 | 164,59 | 280,23 |
| 2026-02 | -375,84 | 14,32 | 95,74 | 140,73 | 4,66 | 8,33 | 385,89 | 1,91 | -290,15 | -31,52 |
| 2026-03 | 228,77 | 17,69 | 278,10 | 278,10 | 1,59 | 4,18 | -13,71 | 0,83 | 291,81 | 297,12 |
| 2026-04 | 322,11 | 29,42 | 242,99 | 242,99 | 2,34 | 12,00 | -81,05 | 1,30 | 324,04 | 188,42 |
| 2026-05 | 18,49 | 30,02 | -52,46 | -52,46 | 2,55 | 14,75 | -0,03 | 1,06 | -52,43 | 5,40 |
| 2026-06 | 64,87 | 42,76 | 660,57 | 660,57 | 2,39 | 21,26 | 587,43 | 1,64 | 73,14 | 632,12 |
| 2026-07 | 170,95 | 29,91 | 294,79 | 277,00 | 1,91 | 3,87 | 134,80 | 0,56 | 159,99 | 283,13 |
| 2026-08 | -141,91 | 18,67 | -108,93 | -91,14 | 1,20 | 5,66 | 38,14 | 0,35 | -147,07 | -59,98 |
| 2026-09 | -10,89 | 8,42 | -20,15 | -20,15 | 1,05 | 3,08 | -2,74 | 0,60 | -17,41 | -22,81 |
| 2026-10 | -97,99 | 14,87 | -140,04 | -140,04 | 1,93 | 5,75 | -19,78 | 1,22 | -120,26 | -138,06 |
| 2026-11 | -61,69 | 23,22 | 445,08 | 445,08 | 3,16 | 21,22 | 413,72 | 3,02 | 31,36 | 375,55 |
| 2026-12 | 29,31 | 11,47 | 488,14 | 488,14 | 3,27 | 6,28 | 436,39 | 3,32 | 51,75 | 496,08 |

### Custos · Altos

| Mês | BUY de A | Custo A | Líq. A | Patrimônio A (Δ) | DD A % | Custo B | Líq. B | DD B % | Δ A − B | Líq. anterior |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-01 | -8,13 | 61,99 | 108,32 | 95,81 | 2,48 | 19,96 | 116,45 | 1,30 | -8,13 | 147,65 |
| 2025-02 | -125,92 | 38,47 | -113,54 | -101,03 | 3,84 | 29,44 | -14,85 | 2,87 | -98,69 | -97,54 |
| 2025-03 | -273,45 | 48,74 | -303,49 | -303,49 | 4,68 | 21,71 | -49,10 | 1,67 | -254,39 | -398,30 |
| 2025-04 | 87,90 | 49,00 | 59,28 | 59,28 | 2,02 | 7,35 | -28,62 | 1,93 | 87,90 | 75,66 |
| 2025-05 | 9,56 | 53,31 | 42,85 | 42,85 | 1,59 | 21,93 | 72,81 | 0,82 | -29,96 | 30,80 |
| 2025-06 | -72,64 | 29,42 | -70,96 | -70,96 | 2,11 | 18,04 | -29,25 | 1,71 | -41,71 | -9,43 |
| 2025-07 | 67,40 | 35,09 | -51,16 | -51,16 | 1,61 | 19,69 | -153,77 | 1,82 | 102,61 | -116,97 |
| 2025-08 | 120,75 | 40,88 | 93,71 | 93,71 | 1,36 | 25,69 | -27,04 | 1,08 | 120,75 | 149,58 |
| 2025-09 | 58,10 | 22,37 | 171,85 | 171,85 | 1,08 | 7,58 | 131,38 | 0,25 | 40,47 | 158,87 |
| 2025-10 | 277,72 | 31,65 | 700,07 | 700,07 | 0,89 | 20,42 | 422,35 | 0,91 | 277,72 | 615,50 |
| 2025-11 | 305,39 | 75,42 | 998,81 | 998,81 | 1,67 | 46,40 | 688,19 | 1,71 | 310,62 | 1.002,42 |
| 2025-12 | -7,01 | 46,22 | 43,17 | 43,17 | 2,14 | 24,89 | 64,41 | 1,42 | -21,24 | 79,30 |
| 2026-01 | 45,64 | 40,92 | 107,85 | 61,03 | 1,60 | 24,11 | 42,34 | 1,27 | 65,51 | 128,63 |
| 2026-02 | -411,87 | 38,67 | 57,14 | 103,96 | 4,91 | 24,78 | 387,81 | 1,82 | -330,67 | -37,39 |
| 2026-03 | 234,80 | 39,63 | 308,71 | 308,71 | 1,42 | 14,10 | 5,96 | 0,84 | 302,75 | 308,71 |
| 2026-04 | 208,14 | 58,60 | 125,67 | 125,67 | 2,38 | 20,47 | -87,80 | 1,32 | 213,47 | 109,78 |
| 2026-05 | 24,85 | 57,59 | -58,40 | -58,40 | 2,60 | 30,59 | -11,45 | 1,11 | -46,95 | 4,82 |
| 2026-06 | 52,93 | 115,17 | 606,25 | 606,25 | 2,51 | 73,84 | 530,75 | 1,68 | 75,50 | 580,21 |
| 2026-07 | 104,60 | 68,06 | 194,48 | 173,94 | 2,00 | 22,11 | 118,53 | 0,59 | 75,95 | 199,12 |
| 2026-08 | -124,40 | 51,81 | -97,20 | -76,65 | 1,19 | 13,15 | 30,65 | 0,36 | -127,85 | -84,71 |
| 2026-09 | -21,48 | 18,13 | -124,27 | -124,27 | 1,27 | 11,22 | -102,78 | 1,06 | -21,49 | -124,27 |
| 2026-10 | -116,13 | 34,26 | -201,61 | -201,61 | 2,39 | 16,67 | -167,61 | 1,93 | -34,00 | -201,61 |
| 2026-11 | -59,76 | 67,96 | 317,73 | 317,73 | 3,54 | 58,11 | 376,53 | 3,12 | -58,80 | 310,04 |
| 2026-12 | 18,10 | 47,50 | 395,56 | 395,56 | 3,48 | 34,66 | 403,40 | 3,48 | -7,84 | 412,40 |

## Diagnóstico das compras

- Com custos de referência, 93 saídas pelo stop somaram −US$ 4.082,66. Outras 13 perdas ocorreram no vencimento. Os custos das 106 compras perdedoras foram US$ 132,34, cerca de 3% das perdas de US$ 4.463,50. Somente uma dessas perdas tinha resultado bruto não negativo com o mesmo percurso e os mesmos preços simulados.
- Em março de 2025 o BUY perdeu US$ 265,90. Em fevereiro de 2026 as sete compras encerraram pelo stop e perderam US$ 375,84. Cinco começaram com baixa eficiência direcional em H1. Nesse mês a carteira ainda ganhou US$ 95,74. Entre agosto e novembro de 2026, quatro meses seguidos tiveram resultado negativo no BUY.
- Das 106 perdedoras, 41 chegaram a avançar 0,5R e 18 alcançaram 1R antes da barra de saída. Entre as 92 vencedoras, 86 e 70 passaram pelos mesmos níveis. Um breakeven pode cortar vencedoras também. Os níveis usam a máxima M15 anterior à barra de saída, sem presumir a ordem de eventos na última vela. R é a distância do preço de entrada ao stop inicial. Lacunas podem ocultar excursões.
- A volatilidade acima da mediana concentrou US$ 780,23 dos US$ 811,08 ganhos pelo BUY na referência. Em 2026 com custos altos, até esse grupo perdeu US$ 9,08. O resultado das compras em H1 lateral e dos EVs de pelo menos US$ 1,50 mudou de sinal entre anos. Um veto baseado nesses recortes exige outro teste.
- No cenário alto de 2026 o resultado bruto do BUY foi US$ 252,95 diante de custos de US$ 297,53. Alterar os custos também altera lotes e execuções. O bruto é calculado adicionando custos às operações já executadas, sem simular uma carteira de custo zero.

Os grupos abaixo se sobrepõem. A perda acumulada é a soma absoluta dos resultados negativos. H1 usa o deslocamento de 24 horas dividido pela soma dos movimentos horários absolutos. Alta a partir de +20%, baixa até −20% e lateral entre esses valores.

### Compras · Referência

| Grupo | N | Perdas | Perda acumulada | Custo nas perdas | ≥0,5R nas perdas | ≥1R nas perdas | Custos totais | Líquido 2025 | Líquido 2026 | Líquido total |
|---|---|---|---|---|---|---|---|---|---|---|
| Todas | 198 | 106 | 4.463,50 | 132,34 | 41 | 18 | 273,05 | 500,31 | 310,77 | 811,08 |
| Stop | 93 | 93 | 4.082,66 | 93,75 | 33 | 15 | 93,75 | -2.164,31 | -1.918,35 | -4.082,66 |
| Prazo | 36 | 13 | 380,83 | 38,59 | 8 | 3 | 106,07 | -85,68 | 388,81 | 303,13 |
| Alvo | 69 | 0 | 0,00 | 0,00 | 0 | 0 | 73,23 | 2.750,30 | 1.840,32 | 4.590,62 |
| H1 alta | 59 | 29 | 1.271,01 | 37,75 | 9 | 5 | 86,27 | 384,96 | -118,94 | 266,03 |
| H1 lateral | 115 | 64 | 2.727,47 | 79,02 | 26 | 10 | 153,30 | -223,72 | 451,25 | 227,53 |
| H1 baixa | 24 | 13 | 465,01 | 15,57 | 6 | 3 | 33,48 | 339,06 | -21,54 | 317,53 |
| Vol. alta | 75 | 35 | 2.076,82 | 75,51 | 15 | 6 | 158,40 | 556,68 | 223,55 | 780,23 |
| Sem redução | 123 | 71 | 2.386,68 | 56,83 | 26 | 12 | 114,65 | -56,37 | 87,23 | 30,86 |
| EV [0,75 a 1) | 27 | 15 | 502,08 | 15,30 | 8 | 4 | 28,81 | 301,56 | -147,79 | 153,78 |
| EV [1 a 1,50) | 104 | 53 | 2.101,33 | 42,27 | 19 | 9 | 114,39 | 654,71 | -137,27 | 517,45 |
| EV ≥ 1,50 | 67 | 38 | 1.860,09 | 74,77 | 14 | 5 | 129,86 | -455,97 | 595,83 | 139,86 |

### Compras · Altos

| Grupo | N | Perdas | Perda acumulada | Custo nas perdas | ≥0,5R nas perdas | ≥1R nas perdas | Custos totais | Líquido 2025 | Líquido 2026 | Líquido total |
|---|---|---|---|---|---|---|---|---|---|---|
| Todas | 199 | 108 | 4.613,55 | 306,71 | 39 | 17 | 577,88 | 439,69 | -44,57 | 395,12 |
| Stop | 95 | 95 | 4.233,03 | 245,99 | 32 | 14 | 245,99 | -2.190,27 | -2.042,76 | -4.233,03 |
| Prazo | 35 | 13 | 380,52 | 60,72 | 7 | 3 | 154,94 | -110,11 | 290,52 | 180,41 |
| Alvo | 69 | 0 | 0,00 | 0,00 | 0 | 0 | 176,94 | 2.740,07 | 1.707,66 | 4.447,74 |
| H1 alta | 59 | 30 | 1.286,23 | 86,99 | 9 | 5 | 177,73 | 369,68 | -188,45 | 181,23 |
| H1 lateral | 115 | 64 | 2.768,88 | 180,10 | 25 | 9 | 325,93 | -234,79 | 245,37 | 10,58 |
| H1 baixa | 25 | 14 | 558,43 | 39,62 | 5 | 3 | 74,22 | 304,80 | -101,49 | 203,32 |
| Vol. alta | 74 | 35 | 2.169,05 | 134,65 | 14 | 6 | 270,26 | 529,41 | -9,08 | 520,33 |
| Sem redução | 125 | 73 | 2.444,50 | 172,07 | 25 | 11 | 307,62 | -89,72 | -35,49 | -125,21 |
| EV [0,75 a 1) | 26 | 14 | 492,86 | 37,06 | 8 | 4 | 67,70 | 293,44 | -137,99 | 155,45 |
| EV [1 a 1,50) | 106 | 57 | 2.199,25 | 136,14 | 19 | 8 | 264,51 | 624,52 | -452,35 | 172,17 |
| EV ≥ 1,50 | 67 | 37 | 1.921,44 | 133,51 | 12 | 5 | 245,67 | -478,26 | 545,77 | 67,50 |

## Monte Carlo pareado

Reamostramos blocos circulares de dias consecutivos dentro de cada ano, com 10.000 trajetórias por configuração e as mesmas datas sorteadas para as três carteiras e ambos os custos. A amostra combinada pondera cada dia igualmente e simula 365 dias. A simulação por ano usa a duração observada, 365 ou 348 dias. O sorteio pode ligar o fim de um ano ao começo do próprio ano.

Usamos retornos líquidos compostos sobre US$ 10.000 e preservamos máximos, mínimos e queda interna das marcações M15 do dia. Os custos apresentados são os custos no dia da saída relativos ao patrimônio de abertura do dia original e redimensionados pelo patrimônio simulado. Não há segundo desconto. A reamostragem preserva os efeitos históricos de tamanho e restrições dentro da série. Não recalcula posições, viradas de lote nem sequências de risco nas junções. As frequências são condicionais a este histórico. P5 e P95 delimitam os 90% centrais de cada métrica.

### Monte Carlo · Referência

| Amostra | Bloco | Carteira | Custo P50 | Líq. P5 | Líq. P50 | Líq. P95 | DD P50 % | DD P95 % | Prejuízo % | DD ≥10% |
|---|---|---|---|---|---|---|---|---|---|---|
| Ambos | 14 | EV 0,75 · 25% | 262,48 | 481,40 | 2.122,36 | 4.167,33 | 5,16 | 8,37 | 1,23 | 1,47 |
| Ambos | 14 | Só SELL | 116,38 | 332,67 | 1.615,98 | 3.331,27 | 3,59 | 5,54 | 1,15 | 0,01 |
| Ambos | 14 | EV 1 · 0% | 258,04 | 415,11 | 2.048,95 | 4.053,98 | 5,51 | 9,06 | 1,57 | 2,63 |
| Ambos | 7 | EV 0,75 · 25% | 262,35 | 526,94 | 2.134,41 | 4.231,42 | 5,04 | 8,43 | 1,16 | 1,46 |
| Ambos | 7 | Só SELL | 116,64 | 347,24 | 1.592,00 | 3.414,10 | 3,56 | 5,62 | 1,28 | 0,05 |
| Ambos | 7 | EV 1 · 0% | 258,48 | 436,05 | 2.058,54 | 4.156,60 | 5,37 | 9,15 | 1,55 | 2,78 |
| Ambos | 28 | EV 0,75 · 25% | 261,21 | 498,05 | 2.121,96 | 4.236,01 | 5,29 | 8,22 | 1,25 | 1,15 |
| Ambos | 28 | Só SELL | 115,32 | 308,32 | 1.610,39 | 3.400,40 | 3,74 | 5,39 | 1,46 | 0,02 |
| Ambos | 28 | EV 1 · 0% | 257,08 | 411,14 | 2.049,31 | 4.118,76 | 5,71 | 9,38 | 1,79 | 3,42 |
| 2025 | 7 | EV 0,75 · 25% | 250,46 | 319,75 | 1.760,24 | 3.497,37 | 5,00 | 8,61 | 1,97 | 1,92 |
| 2025 | 7 | Só SELL | 112,25 | 303,06 | 1.250,07 | 2.488,64 | 3,20 | 4,94 | 1,07 | 0,00 |
| 2025 | 7 | EV 1 · 0% | 246,37 | 286,64 | 1.734,45 | 3.470,12 | 5,17 | 8,98 | 2,28 | 2,84 |
| 2026 | 7 | EV 0,75 · 25% | 260,88 | 654,11 | 2.380,14 | 4.756,90 | 5,06 | 8,29 | 0,93 | 1,17 |
| 2026 | 7 | Só SELL | 115,27 | 367,29 | 1.890,69 | 4.066,40 | 3,92 | 6,21 | 1,70 | 0,06 |
| 2026 | 7 | EV 1 · 0% | 256,54 | 486,58 | 2.239,60 | 4.606,09 | 5,57 | 9,35 | 1,55 | 3,32 |

### Monte Carlo · Altos

| Amostra | Bloco | Carteira | Custo P50 | Líq. P5 | Líq. P50 | Líq. P95 | DD P50 % | DD P95 % | Prejuízo % | DD ≥10% |
|---|---|---|---|---|---|---|---|---|---|---|
| Ambos | 14 | EV 0,75 · 25% | 613,35 | 103,04 | 1.669,59 | 3.633,98 | 5,90 | 9,73 | 3,96 | 4,30 |
| Ambos | 14 | Só SELL | 311,15 | 80,63 | 1.344,49 | 3.026,05 | 4,14 | 6,57 | 3,68 | 0,13 |
| Ambos | 14 | EV 1 · 0% | 600,77 | 53,87 | 1.629,66 | 3.585,52 | 6,09 | 10,14 | 4,41 | 5,53 |
| Ambos | 7 | EV 0,75 · 25% | 614,27 | 133,71 | 1.667,18 | 3.701,11 | 5,70 | 9,84 | 3,64 | 4,47 |
| Ambos | 7 | Só SELL | 312,03 | 124,58 | 1.328,13 | 3.065,53 | 4,02 | 6,51 | 3,20 | 0,13 |
| Ambos | 7 | EV 1 · 0% | 601,93 | 65,75 | 1.640,57 | 3.667,02 | 5,92 | 10,25 | 4,25 | 5,81 |
| Ambos | 28 | EV 0,75 · 25% | 610,62 | 127,43 | 1.662,25 | 3.701,14 | 6,02 | 9,44 | 3,56 | 3,54 |
| Ambos | 28 | Só SELL | 309,76 | 43,24 | 1.347,56 | 3.106,91 | 4,54 | 6,66 | 4,32 | 0,12 |
| Ambos | 28 | EV 1 · 0% | 599,55 | 51,00 | 1.633,59 | 3.683,40 | 6,09 | 10,40 | 4,34 | 6,21 |
| 2025 | 7 | EV 0,75 · 25% | 565,48 | 225,46 | 1.672,64 | 3.412,27 | 5,15 | 8,93 | 2,69 | 2,59 |
| 2025 | 7 | Só SELL | 270,09 | 217,10 | 1.155,19 | 2.381,12 | 3,30 | 5,22 | 1,74 | 0,01 |
| 2025 | 7 | EV 1 · 0% | 551,04 | 174,63 | 1.621,78 | 3.358,57 | 5,34 | 9,42 | 3,14 | 3,48 |
| 2026 | 7 | EV 0,75 · 25% | 631,33 | -58,96 | 1.575,10 | 3.801,94 | 6,26 | 10,81 | 5,75 | 7,99 |
| 2026 | 7 | Só SELL | 341,40 | -6,04 | 1.445,86 | 3.533,65 | 4,76 | 7,79 | 5,11 | 0,64 |
| 2026 | 7 | EV 1 · 0% | 622,62 | -107,64 | 1.544,26 | 3.813,67 | 6,49 | 11,32 | 6,41 | 9,99 |

### Comparação nas mesmas trajetórias de 365 dias com blocos de 14 dias

| Custos | Contra | Δ líquido P5 | Δ P50 | Δ P95 | Mais lucro % | Menor DD % | Ambos % |
|---|---|---|---|---|---|---|---|
| Referência | Só SELL | -533,43 | 478,15 | 1.600,85 | 77,78 | 8,58 | 8,35 |
| Referência | EV 1 · 0% | -290,29 | 76,30 | 484,52 | 63,09 | 72,68 | 52,46 |
| Altos | Só SELL | -658,30 | 298,77 | 1.324,64 | 69,73 | 9,20 | 8,70 |
| Altos | EV 1 · 0% | -308,80 | 30,28 | 408,18 | 55,79 | 64,96 | 43,72 |

A vantagem de lucro da candidata sobre vender sozinho inclui zero entre P5 e P95 nos dois cenários. Sob custos altos, a frequência de maior lucro cai para 56,90% quando usamos apenas o histórico de 2026 em blocos semanais. A comparação não estabelece superioridade em dados futuros.

## Execução e reprodução

Mantivemos as regras de [5.13](quantlab-gen513-ev.md), inclusive spread, derrapagem, comissão e swap. A referência usa spread da barra anterior, derrapagem a mercado de US$ 0,002 por BTC e comissão zero. No cenário alto, spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 e comissão de US$ 6 por lote de ida e volta. Swap de −17,59% ao ano com divisor 360, às 22h UTC e triplo na segunda.

A análise reconstrói o patrimônio com os registros congelados das gerações 5.12 e 5.13, sem treinar o modelo novamente. Verificamos os hashes dos registros e cotações, os limites, a execução contábil e os totais mensais de 1.989 operações incluindo repetições entre carteiras. A candidata tem duas operações com lacunas em 2025 e uma em 2026 por cenário. Preservamos as séries originais. O painel funciona com o JSON agregado. A reprodução completa requer as duas pastas locais de resultados anteriores e os dois arquivos de cotações. Uma segunda execução produziu arquivos idênticos. Passaram 103 testes e 80 combinações do painel.

```powershell
python -B gen514_report.py docs/backtests/quantlab-gen514-btc.json ../QuantLab-Gen514.html
python -B gen514.py ../quantlab-results ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen514-replica
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_gen512.py tests/test_gen513.py tests/test_gen514.py tests/test_robustness.py --tb=short
```
