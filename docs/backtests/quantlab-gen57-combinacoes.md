# QuantLab 5.7 · BTCUSD na Deriv

O maior lucro líquido com custos altos em 2025 foi de US$ 2.526,21, com risco de 2% por entrada, teto de exposição de 100% e uma posição. Em 2026, esse perfil teve lucro de US$ 1.317,90 e drawdown de US$ 1.824,54 no mesmo cenário. A posição adicional ajudou em 2026, mas reduziu o lucro de 2025 nesse nível de exposição. A demo ficou inalterada.

## Como ler o estudo

O teste cruzou risco de 0,50%, 0,75%, 1%, 1,50% e 2% por entrada com tetos de 25%, 50%, 75% e 100% sobre o saldo realizado, permitindo uma ou duas posições. As 40 combinações e a referência foram executadas nos dois anos, sob dois cenários de custo. São 164 simulações principais. Cada uma começa com US$ 10.000 e não carrega posições ou capital do ano anterior. 2025 é completo e 2026 vai até 14 de dezembro, inclusive, em UTC.

As três partes de cada perfil indicam risco por entrada, teto de exposição e número máximo de posições. O valor em dólares do drawdown (DD) mede a maior queda desde um pico anterior do patrimônio. O DD percentual usa o pico correspondente a cada queda. O maior recuo percentual pode ocorrer em outro momento que o maior recuo em dólares. Todos os lucros são líquidos das despesas simuladas.

## Duas escolhas feitas só com 2025

Antes de executar 2026, o programa salvou a escolha e as métricas de 2025 em arquivos verificáveis por hash. Os períodos já foram estudados nas gerações anteriores e não constituem uma validação independente.

1. **Maior lucro sob estresse** — Perfil 2% / 100% / 1. Na base, o lucro de 2025 foi de US$ 2.957,72. Até setembro acumulava −US$ 500,69, e os três últimos meses somaram US$ 3.458,41 pelo mês de saída UTC. Sob estresse, o lucro de 2026 ficou US$ 1.208,31 abaixo do resultado de 2025, sem anualizar o período parcial.
2. **Melhor relação entre lucro e drawdown** — Perfil 0,75% / 25% / 1. Para cada combinação calculamos o lucro líquido dividido pelo DD em dólares em cada cenário de custos e escolhemos o maior dos piores quocientes. Em 2025, sob estresse, o resultado foi US$ 674,06 / US$ 405,03 (1,66). Em 2026 caiu para US$ 376,97 / US$ 414,00 (0,91). A referência da [Gen 5.6](quantlab-gen56-risco.md) teve 1,30 em 2026 sob estresse.

Os desempates priorizam menor DD máximo em dólares entre os custos, menor risco, menor teto e menos posições. O controle 0,30% / 25% / 1 permanece fora da seleção.

## Efeito da segunda posição

Cada linha compara os 20 pares de risco e teto mantendo todo o restante constante. Uma melhora simultânea significa lucro estritamente maior e DD em dólares estritamente menor.

| Ano e custos | Lucro maior | Igual | Lucro menor | DD maior | Melhora simultânea |
|---|---:|---:|---:|---:|---:|
| 2025 base | 5 | 4 | 11 | 16 | 0 |
| 2025 altos | 7 | 1 | 12 | 16 | 0 |
| 2026 base | 18 | 2 | 0 | 14 | 0 |
| 2026 altos | 14 | 0 | 6 | 15 | 1 |

Nenhum dos 20 pares aumentou o lucro nos quatro cenários. No perfil 2% / 100%, permitir a segunda posição reduziu o líquido de 2025 sob estresse em US$ 429,54 e aumentou o de 2026 em US$ 346,04. Houve 8 e 12 entradas com outra posição aberta, respectivamente. O benefício depende de quando o segundo sinal ocorre e de quanto do limite ainda está disponível.

## Comparação exploratória por drawdown observado

Apliquei, depois dos testes, cinco limites de DD percentual apenas para organizar os resultados. Entre as combinações que respeitaram cada limite nas quatro simulações, a tabela mostra a de maior lucro mínimo. Os limites são retrospectivos, sem garantia de proteção futura. Não foram adicionados bloqueios ao bot.

| Limite de DD | Combinações elegíveis | Perfil | Menor líquido em USD | Maior DD observado |
|---|---:|---|---:|---:|
| 5% | 9 | 1,50% / 25% / 2 | 556,94 | 4,405% |
| 10% | 17 | 1,50% / 50% / 1 | 907,17 | 9,953% |
| 15% | 30 | 2% / 75% / 1 | 1.212,31 | 14,943% |
| 20% | 38 | 2% / 75% / 2 | 1.594,60 | 15,538% |
| 25% | 40 | 2% / 100% / 2 | 1.663,94 | 22,139% |

O último passo acrescentou US$ 69,34 ao menor lucro observado e aumentou o maior drawdown em 6,601 pontos percentuais. Com 1,50% / 25% / 2, nenhuma segunda posição abriu na base em ambos os anos. Sob estresse, só uma abriu em 2025 e três em 2026. A vantagem de permitir duas posições nesse perfil tem pouca evidência.

## Resultados de 2025

N é a quantidade de operações na base. As colunas de custos, lucro e DD estão em dólares. A primeira linha é a referência.

| Risco | Teto | Posições | N | Custos | Líquido | DD | N sob estresse | Custos altos | Líquido sob estresse | DD sob estresse |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,30% | 25% | 1 | 213 | 87,29 | 526,44 | 297,71 | 214 | 203,11 | 440,39 | 355,88 |
| 0,50% | 25% | 1 | 217 | 111,81 | 661,59 | 391,96 | 218 | 253,69 | 576,75 | 457,45 |
| 0,75% | 25% | 1 | 217 | 114,32 | 792,75 | 341,47 | 218 | 264,34 | 674,06 | 405,03 |
| 1,00% | 25% | 1 | 217 | 115,58 | 741,02 | 378,18 | 218 | 266,47 | 649,49 | 447,43 |
| 1,50% | 25% | 1 | 217 | 115,58 | 741,02 | 378,18 | 218 | 266,47 | 649,49 | 447,43 |
| 2,00% | 25% | 1 | 217 | 115,58 | 741,02 | 378,18 | 218 | 266,47 | 649,49 | 447,43 |
| 0,50% | 50% | 1 | 217 | 175,61 | 997,95 | 640,02 | 218 | 413,01 | 746,21 | 799,89 |
| 0,75% | 50% | 1 | 217 | 231,97 | 1233,91 | 839,52 | 218 | 531,87 | 1078,71 | 950,05 |
| 1,00% | 50% | 1 | 217 | 247,10 | 1447,13 | 879,65 | 218 | 566,63 | 1242,34 | 1009,93 |
| 1,50% | 50% | 1 | 217 | 251,97 | 1584,03 | 870,69 | 218 | 581,77 | 1330,19 | 1034,97 |
| 2,00% | 50% | 1 | 217 | 253,23 | 1447,28 | 959,63 | 218 | 582,40 | 1296,50 | 1063,20 |
| 0,50% | 75% | 1 | 217 | 203,76 | 1129,19 | 669,27 | 218 | 478,18 | 924,17 | 773,63 |
| 0,75% | 75% | 1 | 217 | 277,85 | 1526,51 | 973,58 | 218 | 637,00 | 1176,68 | 1153,08 |
| 1,00% | 75% | 1 | 217 | 331,61 | 1672,25 | 1298,37 | 218 | 753,06 | 1407,16 | 1447,88 |
| 1,50% | 75% | 1 | 217 | 388,46 | 2206,71 | 1325,95 | 218 | 859,49 | 1819,63 | 1553,57 |
| 2,00% | 75% | 1 | 217 | 393,56 | 2319,49 | 1377,03 | 218 | 879,13 | 1971,65 | 1581,53 |
| 0,50% | 100% | 1 | 217 | 214,34 | 1224,30 | 668,94 | 218 | 500,40 | 981,70 | 728,53 |
| 0,75% | 100% | 1 | 217 | 309,04 | 1743,46 | 989,62 | 218 | 717,15 | 1388,71 | 1204,05 |
| 1,00% | 100% | 1 | 217 | 375,04 | 1901,43 | 1439,04 | 218 | 861,17 | 1569,32 | 1653,24 |
| 1,50% | 100% | 1 | 217 | 483,79 | 2489,59 | 1842,26 | 218 | 1088,39 | 2157,06 | 2070,99 |
| 2,00% | 100% | 1 | 217 | 524,09 | 2957,72 | 1911,47 | 218 | 1170,70 | 2526,21 | 2110,84 |
| 0,50% | 25% | 2 | 222 | 112,99 | 600,66 | 449,16 | 222 | 255,32 | 486,86 | 514,89 |
| 0,75% | 25% | 2 | 218 | 115,51 | 765,10 | 369,12 | 220 | 265,87 | 639,77 | 432,77 |
| 1,00% | 25% | 2 | 217 | 115,58 | 741,02 | 378,18 | 219 | 268,01 | 665,52 | 447,43 |
| 1,50% | 25% | 2 | 217 | 115,58 | 741,02 | 378,18 | 219 | 268,01 | 665,52 | 447,43 |
| 2,00% | 25% | 2 | 217 | 115,58 | 741,02 | 378,18 | 219 | 268,01 | 665,52 | 447,43 |
| 0,50% | 50% | 2 | 265 | 197,48 | 1069,55 | 754,09 | 266 | 449,92 | 775,76 | 835,63 |
| 0,75% | 50% | 2 | 236 | 239,74 | 1226,21 | 957,75 | 241 | 539,81 | 1057,95 | 1043,55 |
| 1,00% | 50% | 2 | 225 | 250,63 | 1336,05 | 1007,12 | 224 | 564,58 | 1126,29 | 1135,53 |
| 1,50% | 50% | 2 | 219 | 253,53 | 1497,09 | 949,58 | 220 | 583,01 | 1296,98 | 1074,71 |
| 2,00% | 50% | 2 | 217 | 253,23 | 1447,28 | 959,63 | 218 | 582,40 | 1296,50 | 1063,20 |
| 0,50% | 75% | 2 | 275 | 240,28 | 1226,87 | 892,45 | 278 | 544,44 | 713,21 | 1042,30 |
| 0,75% | 75% | 2 | 264 | 304,65 | 1525,09 | 1173,46 | 265 | 693,60 | 1176,74 | 1401,27 |
| 1,00% | 75% | 2 | 252 | 346,89 | 1668,52 | 1440,56 | 255 | 778,27 | 1421,14 | 1632,62 |
| 1,50% | 75% | 2 | 224 | 383,25 | 1860,68 | 1567,50 | 225 | 858,05 | 1655,66 | 1717,88 |
| 2,00% | 75% | 2 | 221 | 391,43 | 2151,59 | 1489,04 | 222 | 875,30 | 1913,17 | 1644,44 |
| 0,50% | 100% | 2 | 290 | 260,21 | 1172,52 | 1077,04 | 294 | 593,60 | 739,54 | 1144,30 |
| 0,75% | 100% | 2 | 271 | 362,54 | 1745,54 | 1328,02 | 271 | 807,35 | 1221,20 | 1621,23 |
| 1,00% | 100% | 2 | 264 | 412,99 | 2092,64 | 1655,69 | 266 | 933,93 | 1647,43 | 1903,42 |
| 1,50% | 100% | 2 | 241 | 491,83 | 2490,09 | 2066,11 | 241 | 1099,68 | 1913,25 | 2321,82 |
| 2,00% | 100% | 2 | 226 | 518,81 | 2684,21 | 2102,58 | 226 | 1156,75 | 2096,67 | 2388,03 |

## Resultados de 2026

N é a quantidade de operações na base. As colunas de custos, lucro e DD estão em dólares. A primeira linha é a referência.

| Risco | Teto | Posições | N | Custos | Líquido | DD | N sob estresse | Custos altos | Líquido sob estresse | DD sob estresse |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,30% | 25% | 1 | 192 | 99,37 | 491,05 | 205,85 | 192 | 246,28 | 304,34 | 234,03 |
| 0,50% | 25% | 1 | 193 | 123,66 | 534,73 | 392,96 | 193 | 301,86 | 280,77 | 380,04 |
| 0,75% | 25% | 1 | 193 | 127,01 | 658,83 | 410,45 | 193 | 313,84 | 376,97 | 414,00 |
| 1,00% | 25% | 1 | 193 | 128,34 | 769,66 | 410,45 | 193 | 327,26 | 498,08 | 414,00 |
| 1,50% | 25% | 1 | 193 | 129,26 | 831,07 | 410,45 | 193 | 329,09 | 541,32 | 414,00 |
| 2,00% | 25% | 1 | 193 | 129,74 | 805,15 | 410,45 | 193 | 330,22 | 514,74 | 414,00 |
| 0,50% | 50% | 1 | 193 | 189,12 | 774,31 | 469,04 | 193 | 472,16 | 329,08 | 457,28 |
| 0,75% | 50% | 1 | 193 | 246,43 | 1167,40 | 683,31 | 193 | 608,12 | 597,86 | 687,30 |
| 1,00% | 50% | 1 | 193 | 264,87 | 1239,00 | 869,00 | 193 | 655,74 | 648,61 | 860,20 |
| 1,50% | 50% | 1 | 193 | 272,27 | 1491,99 | 941,39 | 193 | 683,49 | 907,17 | 944,30 |
| 2,00% | 50% | 1 | 193 | 277,62 | 1674,75 | 964,33 | 193 | 700,02 | 1111,09 | 944,30 |
| 0,50% | 75% | 1 | 193 | 207,89 | 891,10 | 469,04 | 193 | 523,70 | 396,41 | 466,92 |
| 0,75% | 75% | 1 | 193 | 301,95 | 1277,01 | 711,17 | 193 | 732,10 | 542,10 | 714,12 |
| 1,00% | 75% | 1 | 193 | 371,98 | 1630,68 | 938,32 | 193 | 892,22 | 837,23 | 931,37 |
| 1,50% | 75% | 1 | 193 | 422,61 | 1929,27 | 1349,48 | 193 | 1010,26 | 954,89 | 1331,50 |
| 2,00% | 75% | 1 | 193 | 431,87 | 2196,25 | 1483,65 | 193 | 1040,76 | 1212,31 | 1433,85 |
| 0,50% | 100% | 1 | 193 | 214,70 | 934,21 | 469,04 | 193 | 538,27 | 422,39 | 457,28 |
| 0,75% | 100% | 1 | 193 | 328,98 | 1416,18 | 711,17 | 193 | 806,33 | 671,06 | 751,66 |
| 1,00% | 100% | 1 | 193 | 418,98 | 1751,08 | 976,65 | 193 | 1014,66 | 843,97 | 958,18 |
| 1,50% | 100% | 1 | 193 | 549,32 | 2543,00 | 1452,50 | 193 | 1303,73 | 1227,45 | 1426,39 |
| 2,00% | 100% | 1 | 193 | 584,90 | 2653,77 | 1802,50 | 193 | 1388,12 | 1317,90 | 1824,54 |
| 0,50% | 25% | 2 | 200 | 124,35 | 603,95 | 392,96 | 199 | 306,38 | 315,14 | 380,04 |
| 0,75% | 25% | 2 | 196 | 127,60 | 780,77 | 410,56 | 199 | 320,64 | 464,33 | 414,00 |
| 1,00% | 25% | 2 | 195 | 128,64 | 837,07 | 410,45 | 196 | 329,84 | 547,85 | 414,11 |
| 1,50% | 25% | 2 | 193 | 129,26 | 831,07 | 410,45 | 195 | 331,10 | 556,94 | 414,11 |
| 2,00% | 25% | 2 | 193 | 129,74 | 805,15 | 410,45 | 195 | 332,23 | 530,36 | 414,11 |
| 0,50% | 50% | 2 | 224 | 203,57 | 871,12 | 491,35 | 226 | 510,29 | 299,45 | 597,93 |
| 0,75% | 50% | 2 | 209 | 252,60 | 1234,92 | 706,50 | 210 | 621,88 | 661,48 | 695,06 |
| 1,00% | 50% | 2 | 198 | 267,09 | 1424,91 | 874,01 | 199 | 665,28 | 803,98 | 860,20 |
| 1,50% | 50% | 2 | 197 | 275,39 | 1693,14 | 941,39 | 199 | 688,89 | 1048,52 | 944,30 |
| 2,00% | 50% | 2 | 196 | 279,29 | 1750,64 | 964,33 | 197 | 703,60 | 1186,31 | 949,61 |
| 0,50% | 75% | 2 | 239 | 243,22 | 1043,80 | 591,91 | 240 | 607,83 | 293,67 | 746,15 |
| 0,75% | 75% | 2 | 225 | 326,66 | 1420,85 | 794,30 | 228 | 796,17 | 483,14 | 948,08 |
| 1,00% | 75% | 2 | 217 | 386,50 | 1793,93 | 971,65 | 218 | 927,32 | 839,48 | 958,64 |
| 1,50% | 75% | 2 | 199 | 431,48 | 2212,06 | 1365,80 | 198 | 1039,35 | 1268,45 | 1322,48 |
| 2,00% | 75% | 2 | 199 | 440,08 | 2592,75 | 1490,27 | 198 | 1067,15 | 1594,60 | 1455,56 |
| 0,50% | 100% | 2 | 242 | 261,28 | 1101,64 | 601,75 | 242 | 648,12 | 323,26 | 727,77 |
| 0,75% | 100% | 2 | 237 | 376,48 | 1600,63 | 905,23 | 237 | 926,15 | 518,00 | 1166,82 |
| 1,00% | 100% | 2 | 227 | 459,14 | 1962,53 | 1109,86 | 228 | 1109,60 | 767,29 | 1326,92 |
| 1,50% | 100% | 2 | 212 | 567,02 | 2719,62 | 1509,49 | 213 | 1350,68 | 1383,65 | 1463,06 |
| 2,00% | 100% | 2 | 201 | 595,68 | 3022,07 | 1837,07 | 203 | 1429,50 | 1663,94 | 1832,80 |

## Premissas e verificações

- Usamos o mesmo modelo XGBoost congelado para BUY de até 24 horas e o rompimento técnico para SELL de até 12 horas. Os sinais usam H1 fechado e o simulador usa M15. Stop inicial de 2 ATR (1R) e alvo de 1,5R. O trailing das vendas ativa a partir de 0,50R no fechamento e segue a 0,25R, com efeito na próxima barra.
- Cada nova posição precisa de um sinal elegível. Sinais conflitantes no mesmo horário são descartados. As posições podem ter direções opostas e dividem o limite bruto, sem compensação. A carteira reavalia a exposição ao entrar, sem liquidar automaticamente se o preço mudar depois. Cada posição tem seu próprio orçamento de risco. A soma dos riscos pode ultrapassar o percentual individual.
- O tamanho é limitado pelo risco até o stop, a exposição disponível e o volume máximo do instrumento. O lote mínimo e o passo são de 0,01. Sob custos altos, 2% / 100% / 1 teve em 2026 risco médio planejado de 1,33% e exposição média na entrada de 91,53%. O DD usa aberturas, fechamentos e execuções sincronizadas, incluindo posições flutuantes. Sem ticks, as máximas perdas intrabar podem ser maiores.
- Spread da barra anterior, comissão zero e derrapagem a mercado de US$ 0,002 por BTC na base. Sob estresse, spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 por BTC a mercado e comissão de US$ 6 por lote de ida e volta. Swap estimado em −17,59% ao ano, divisor 360, às 22h UTC, triplo na segunda. A execução e o lote podem mudar sob custos altos.
- A verificação de lacunas exclui os mesmos horários de entrada afetados em qualquer cenário e refaz a carteira até não restarem operações atravessando cotações ausentes. Foram três horários em 2025 e um em 2026. Com 2% / 100% / 2, o líquido sob estresse passou de US$ 2.096,67 a US$ 2.285,63 em 2025 e de US$ 1.663,94 a US$ 1.652,64 em 2026. É um diagnóstico retrospectivo.
- Para 2% / 100% / 2, a faixa central de 90% da diferença de lucro sob estresse contra a referência ficou entre −US$ 770,74 e +US$ 4.158,43 em 2025 e entre −US$ 1.588,73 e +US$ 4.494,96 em 2026. Foram 10 mil reamostragens pareadas de blocos circulares de dois dias do resultado realizado. Ambas admitem piora. A seleção entre 40 combinações aumenta a possibilidade de encontrar um bom resultado por acaso.
- Algumas combinações tiveram entradas, lotes e saídas idênticos. Das 40, houve 34 trajetórias distintas em 2025 na base, 35 em 2025 sob estresse, 38 em 2026 na base e 40 em 2026 sob estresse. Os resultados se sobrepõem e não devem ser somados.
- O simulador reproduziu a referência e quatro cenários equivalentes da Gen 5.6 nos dois anos e custos. Os hashes de ambos os extratos e do relatório completo de uma nova execução da Gen 5.6 coincidiram com os originais. A auditoria independente de contabilização da Gen 5.7 conferiu 35.242 posições contando as repetições. Passaram os 63 testes automatizados e 1.600 seleções no painel.

## Reprodução

O primeiro comando cria o painel a partir do [JSON agregado](quantlab-gen57-combinacoes.json). Os demais usam o ambiente do QuantLab, os arquivos históricos locais e uma pasta nova de saída.

```powershell
python -B gen57_report.py docs/backtests/quantlab-gen57-combinacoes.json ../QuantLab-Gen57.html

$archive = "../oracle-backtest-data/gen5-btcusd-20261215.json.gz"
$model = "../quantlab-results/gen51-btc/24-BUY-XGB.json"
$m15 = "../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz"
$out = "../quantlab-results/gen57-replica"
python -B gen57.py $archive $model $m15 $out
python -B gen56_audit.py $out $archive $m15
python -B gen57_report.py "$out/report.json" "$out/report.html"
python -B -m pytest -q tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_robustness.py
```
