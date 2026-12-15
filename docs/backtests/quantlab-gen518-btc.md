# QuantLab 5.18 · BTCUSD · Validação temporal e concentração de lucro

[60 carteiras](quantlab-gen518-trials.csv) · [12 janelas de treino e previsão](quantlab-gen518-scores.csv) · [Resultados trimestrais](quantlab-gen518-quarter.csv) · [Resultados completos](quantlab-gen518-btc.json) · [Gen 5.17](quantlab-gen517-btc.md)

**F é a finalista para um teste em paralelo, com SELL isolado como controle.** Sob retreino trimestral, F teve o maior lucro somado das três candidatas em cada cenário. A vantagem sobre só vender foi pequena e desapareceu sob custos extremos. Em 2024 as candidatas empataram na base e perderam sob custos altos. Em 2026 nenhuma comprou. E ainda lidera com o modelo antigo congelado em 2025–2026 e custos de referência ou altos. O estudo não justifica substituir a demo, que permaneceu inalterada.

## O que foi testado

- As três candidatas da [Gen 5.17](quantlab-gen517-btc.md) operam o rompimento técnico de venda com filtro H1 e trailing. Nas compras de tendência H4 usam o XGBoost com EV mínimo de US$ 0,75, ajuste de volatilidade de 25%, breakeven em 0,5R e saída antecipada. B trata zero ao centavo como neutro em qualquer sequência. E exige vitória efetiva para restaurar limites após três perdas. F acrescenta a E o filtro de volatilidade acima da mediana. SELL usa apenas vendas com o contador de E. Cada carteira refaz sequências, saldo, lotes e vagas. Não ajustamos parâmetros após olhar os resultados.
- Cotações reais históricas de BTCUSD da Deriv. Em consulta de leitura importamos 31.598 barras M15 de 07/02/2024 às 15h45 até 01/01/2025 às 23h45 UTC. As 7.901 aberturas compartilhadas com H1 coincidiram e as 192 velas de sobreposição com o arquivo de 2025 eram idênticas. A série tem intervalos sem preço. Nenhuma posição dos testes principais cruzou lacunas identificadas pelo simulador.
- Primeiro dia completo em 08/02/2024. 2025 completo. Último dia em 14/12/2026. Datas em UTC. Cada ano começa com US$ 10.000, sem capitalização de um ano para outro. Dentro do ano os sinais mudam a cada trimestre, com saldo, posições abertas e perdas consecutivas preservados. Resultados trimestrais por data de saída. Os períodos de 2024 e 2026 são parciais e não foram anualizados.
- Reestimamos o XGBoost 12 vezes com os hiperparâmetros de 5.1. Treino crescente desde 01/01/2022. Reservamos os 12 meses anteriores à janela para calibrar a regressão linear do valor esperado. Cada exemplo precisa ter horizonte de 24 h encerrado estritamente antes da fronteira. O primeiro teste vai de 08/02 a 31/03/2024. Os seguintes começam no primeiro dia de cada trimestre. O limite monetário permanece na escala usada no treino, com US$ 10.000 fixos, risco de 0,3%, exposição de 25% e saídas H1 sob custos altos.
- O comparativo congelado usa o modelo treinado em 2022–2023 e calibrado em 2024. Usá-lo para testar 2024 introduziria informação futura. Por isso ele aparece apenas em 2025 e 2026, onde os resultados das três candidatas em custos normais e altos reproduzem os da Gen 5.17. O walk-forward refaz treino e calibração. São protocolos diferentes.
- A carteira usa marcações M15, stop de 2 ATR, alvo de 3 ATR, até duas posições e tetos de 2% de risco por entrada e 50% de exposição bruta, reduzidos à metade após três perdas. O DD percentual mede a maior queda desde um pico do patrimônio incluindo posições abertas. O DD intrabar pode ser maior.

## Auditoria de dados futuros

**Não foi detectado vazamento temporal nas verificações.** O modelo refeito para janeiro de 2025 reproduziu o SHA-256 do modelo original, tamanho das amostras, inclinação e intercepto. As colunas do modelo não incluem retorno futuro, peso nem rótulo. O lucro futuro é usado só no rótulo. A ponderação por sobreposição considera somente os eventos da própria amostra delimitada.

1. Comparamos em cada janela as propostas das barras anteriores com as produzidas sobre o histórico completo. Verificamos treinamento e calibração sem sobreposição do horizonte dos rótulos. Comparamos também as previsões até o fim de cada janela com as calculadas na série completa.
2. Em uma entrada de compra por janela apagamos a vela de entrada e todo o futuro, repetindo o cálculo das propostas, dos indicadores e dos fatores de risco até aquela entrada. O H4 usa grupos completos. As variáveis de preço e volume conservam a defasagem adicional da Gen 5.1. A execução usa o spread positivo da barra anterior e alterações de stop só valem na barra seguinte.
3. Recalculamos as 985 previsões de compra pela API nativa do XGBoost e verificamos as 70 aprovações. Os 265 sinais brutos de 2026 ficaram abaixo de US$ 0,75. O maior EV foi US$ 0,660314. Só 3 das 12 janelas tiveram aprovação de compra. Não se pode atribuir o resultado de 2026 à seleção de compras.
4. As regras e o limiar monetário já foram escolhidos após examinar os anos recentes. O walk-forward controla o tempo do ajuste dos modelos, mas não desfaz o viés de seleção da pesquisa. 2024 também já foi usado na calibração original. A série de execução M15 de 2024 é adicional. Nenhum desses anos equivale a um teste prospectivo independente.

| Início teste | Fim exclusivo | Início calibração | Treino | Calibração | Sinais BUY | EV máximo | BUY aprovados | SELL elegíveis |
|---|---|---|---|---|---|---|---|---|
| 2024-02-08 | 2024-04-01 | 2023-02-08 | 747 | 694 | 71 | -0.599293 | 0 | 3 |
| 2024-04-01 | 2024-07-01 | 2023-04-01 | 818 | 763 | 72 | -0.224219 | 0 | 37 |
| 2024-07-01 | 2024-10-01 | 2023-07-01 | 984 | 743 | 101 | -0.978032 | 0 | 45 |
| 2024-10-01 | 2025-01-01 | 2023-10-01 | 1151 | 767 | 125 | 1.194687 | 5 | 21 |
| 2025-01-01 | 2025-04-01 | 2024-01-01 | 1368 | 789 | 83 | 2.213855 | 50 | 43 |
| 2025-04-01 | 2025-07-01 | 2024-04-01 | 1583 | 736 | 113 | 1.359615 | 15 | 27 |
| 2025-07-01 | 2025-10-01 | 2024-07-01 | 1730 | 803 | 85 | 0.651157 | 0 | 31 |
| 2025-10-01 | 2026-01-01 | 2024-10-01 | 1921 | 812 | 70 | 0.17179 | 0 | 44 |
| 2026-01-01 | 2026-04-01 | 2025-01-01 | 2157 | 731 | 66 | 0.009919 | 0 | 35 |
| 2026-04-01 | 2026-07-01 | 2025-04-01 | 2320 | 708 | 82 | -0.293772 | 0 | 48 |
| 2026-07-01 | 2026-10-01 | 2025-07-01 | 2534 | 654 | 77 | 0.660314 | 0 | 24 |
| 2026-10-01 | 2026-12-15 | 2025-10-01 | 2735 | 628 | 40 | 0.59957 | 0 | 40 |

### Influência da calibração no número de aprovações

Cruzamos as árvores e a calibração antigas com as de cada janela, mantendo o limite de US$ 0,75. São propostas antes das restrições de execução. As colunas híbridas são diagnósticas e não foram simuladas como estratégias.

| Ano | Árvores e calibração antigas | Só árvores antigas | Só calibração antiga | Ambas atualizadas |
|---|---|---|---|---|
| 2025 | 182 | 59 | 197 | 65 |
| 2026 | 108 | 3 | 155 | 0 |

O efeito da recalibração foi dominante em 2026. Mesmo as árvores antigas aprovaram apenas 3 dos 265 sinais quando aplicamos a calibração de cada janela. Os 155 aprovados no sentido inverso não constituem evidência de rentabilidade. A escala de EV estimada nos exemplos H1 sob custos altos não é uma previsão literal de lucro por operação na carteira M15.

## Custos simulados

| Cenário | Spread por BTC | Derrapagem a mercado por BTC | Comissão por lote de ida e volta | Swap anual estimado |
|---|---|---|---|---|
| Referência | Histórico defasado | US$ 0,002 | Zero | −17,59% |
| Alto | Piso de US$ 25 | US$ 2 | US$ 6 | −17,59% |
| Extremo | Piso de US$ 75 | US$ 6 | US$ 18 | −35,18% |

O cenário extremo é um choque hipotético de três vezes os custos unitários do cenário alto e duas vezes o financiamento. O swap usa divisor 360, cobrança às 22h UTC e triplo na segunda. As especificações históricas de cada data não foram reconstruídas. Cada cenário recalcula a trajetória, inclusive lotes e decisões. O alvo executa no preço limite. O stop aceita a abertura pior em caso de salto.

## Resultados por ano e dependência dos dez maiores ganhos

Valores em US$ já líquidos de custos. A coluna “10 maiores” soma os dez maiores ganhos líquidos daquele ano em cada carteira e cenário. “Subtração” apenas retira esses ganhos. “Recálculo” exclui aqueles dez horários e simula novamente todas as operações, inclusive as substitutas que passaram a caber no limite de exposição. DD novo é o drawdown desse recálculo. A escolha das exclusões usa os resultados futuros somente para medir sensibilidade. Não representa um filtro de entrada negociável.

### Walk-forward · Referência

| Ano | Perfil | BUY / SELL | Custos | Líquido | DD % | 10 maiores | Subtração | Recálculo | DD novo % |
|---|---|---|---|---|---|---|---|---|---|
| 2024 | B | 4 / 73 | 83,65 | 108,25 | 4,25 | 1.054,06 | -945,81 | -871,74 | 8,72 |
| 2024 | E | 4 / 73 | 83,65 | 108,25 | 4,25 | 1.054,06 | -945,81 | -871,74 | 8,72 |
| 2024 | F | 3 / 73 | 83,55 | 108,25 | 4,25 | 1.054,06 | -945,81 | -871,74 | 8,72 |
| 2024 | SELL | 0 / 73 | 80,68 | 114,03 | 4,20 | 1.034,69 | -920,66 | -917,53 | 9,18 |
| 2025 | B | 48 / 102 | 149,58 | 1.015,44 | 5,29 | 1.269,28 | -253,83 | 109,89 | 7,61 |
| 2025 | E | 48 / 104 | 150,64 | 1.116,86 | 5,37 | 1.336,73 | -219,87 | 104,68 | 7,66 |
| 2025 | F | 18 / 103 | 126,63 | 1.380,87 | 4,30 | 1.369,19 | 11,68 | 334,10 | 6,02 |
| 2025 | SELL | 0 / 102 | 110,49 | 1.286,53 | 3,35 | 1.199,41 | 87,11 | 343,72 | 4,08 |
| 2026 | B | 0 / 104 | 114,43 | 1.973,86 | 4,50 | 1.817,23 | 156,63 | 700,97 | 3,57 |
| 2026 | E | 0 / 104 | 114,43 | 1.973,86 | 4,50 | 1.817,23 | 156,63 | 700,97 | 3,57 |
| 2026 | F | 0 / 104 | 114,43 | 1.973,86 | 4,50 | 1.817,23 | 156,63 | 700,97 | 3,57 |
| 2026 | SELL | 0 / 104 | 114,43 | 1.973,86 | 4,50 | 1.817,23 | 156,63 | 700,97 | 3,57 |

### Walk-forward · Altos

| Ano | Perfil | BUY / SELL | Custos | Líquido | DD % | 10 maiores | Subtração | Recálculo | DD novo % |
|---|---|---|---|---|---|---|---|---|---|
| 2024 | B | 4 / 73 | 254,64 | -288,12 | 5,20 | 1.039,08 | -1.327,20 | -1.060,22 | 10,60 |
| 2024 | E | 4 / 73 | 254,64 | -288,12 | 5,20 | 1.039,08 | -1.327,20 | -1.060,22 | 10,60 |
| 2024 | F | 3 / 73 | 253,24 | -288,12 | 5,20 | 1.039,08 | -1.327,20 | -1.060,22 | 10,60 |
| 2024 | SELL | 0 / 73 | 243,34 | -280,63 | 5,12 | 1.019,71 | -1.300,34 | -1.106,57 | 11,07 |
| 2025 | B | 48 / 102 | 362,11 | 908,39 | 6,03 | 1.246,10 | -337,71 | 37,26 | 7,37 |
| 2025 | E | 48 / 103 | 366,10 | 984,03 | 6,05 | 1.339,41 | -355,39 | 17,53 | 8,38 |
| 2025 | F | 18 / 102 | 303,05 | 1.265,09 | 4,99 | 1.371,82 | -106,73 | 216,10 | 6,72 |
| 2025 | SELL | 0 / 103 | 263,09 | 1.192,95 | 4,09 | 1.206,22 | -13,27 | 271,48 | 4,76 |
| 2026 | B | 0 / 103 | 343,82 | 1.526,31 | 4,79 | 1.751,28 | -224,97 | 242,92 | 4,78 |
| 2026 | E | 0 / 103 | 343,82 | 1.526,31 | 4,79 | 1.751,28 | -224,97 | 242,92 | 4,78 |
| 2026 | F | 0 / 103 | 343,82 | 1.526,31 | 4,79 | 1.751,28 | -224,97 | 242,92 | 4,78 |
| 2026 | SELL | 0 / 103 | 343,82 | 1.526,31 | 4,79 | 1.751,28 | -224,97 | 242,92 | 4,78 |

### Walk-forward · Extremos

| Ano | Perfil | BUY / SELL | Custos | Líquido | DD % | 10 maiores | Subtração | Recálculo | DD novo % |
|---|---|---|---|---|---|---|---|---|---|
| 2024 | B | 4 / 73 | 633,63 | -743,45 | 7,55 | 958,64 | -1.702,09 | -1.554,24 | 15,54 |
| 2024 | E | 4 / 73 | 636,78 | -777,88 | 7,89 | 958,64 | -1.736,52 | -1.554,24 | 15,54 |
| 2024 | F | 3 / 73 | 632,58 | -777,88 | 7,89 | 958,64 | -1.736,52 | -1.554,24 | 15,54 |
| 2024 | SELL | 0 / 73 | 597,97 | -686,73 | 6,98 | 958,64 | -1.645,37 | -1.500,68 | 15,01 |
| 2025 | B | 50 / 101 | 885,53 | 160,87 | 8,72 | 1.039,03 | -878,16 | -656,32 | 12,11 |
| 2025 | E | 50 / 102 | 905,71 | 196,07 | 8,88 | 1.113,66 | -917,59 | -698,46 | 12,61 |
| 2025 | F | 18 / 102 | 750,48 | 529,90 | 7,00 | 1.084,75 | -554,85 | -339,99 | 9,28 |
| 2025 | SELL | 0 / 101 | 664,68 | 555,97 | 6,33 | 1.006,33 | -450,36 | -226,71 | 8,27 |
| 2026 | B | 0 / 101 | 908,77 | 925,35 | 4,70 | 1.637,44 | -712,09 | -320,78 | 7,16 |
| 2026 | E | 0 / 101 | 908,77 | 925,35 | 4,70 | 1.637,44 | -712,09 | -320,78 | 7,16 |
| 2026 | F | 0 / 101 | 908,77 | 925,35 | 4,70 | 1.637,44 | -712,09 | -320,78 | 7,16 |
| 2026 | SELL | 0 / 101 | 908,77 | 925,35 | 4,70 | 1.637,44 | -712,09 | -320,78 | 7,16 |

### Congelado · Referência

| Ano | Perfil | BUY / SELL | Custos | Líquido | DD % | 10 maiores | Subtração | Recálculo | DD novo % |
|---|---|---|---|---|---|---|---|---|---|
| 2025 | B | 128 / 103 | 228,98 | 2.210,05 | 2,92 | 1.383,12 | 826,93 | 1.173,14 | 4,67 |
| 2025 | E | 128 / 104 | 234,75 | 2.443,62 | 2,89 | 1.475,50 | 968,12 | 1.251,57 | 4,83 |
| 2025 | F | 35 / 102 | 163,62 | 2.246,45 | 2,87 | 1.475,50 | 770,95 | 934,95 | 3,73 |
| 2025 | SELL | 0 / 102 | 110,49 | 1.286,53 | 3,35 | 1.199,41 | 87,11 | 343,72 | 4,08 |
| 2026 | B | 89 / 107 | 215,95 | 2.528,67 | 5,16 | 1.946,74 | 581,93 | 935,72 | 4,51 |
| 2026 | E | 89 / 107 | 217,29 | 2.517,39 | 5,16 | 1.946,74 | 570,65 | 924,44 | 4,51 |
| 2026 | F | 43 / 103 | 183,31 | 2.292,45 | 5,09 | 1.907,18 | 385,27 | 748,02 | 4,25 |
| 2026 | SELL | 0 / 104 | 114,43 | 1.973,86 | 4,50 | 1.817,23 | 156,63 | 700,97 | 3,57 |

### Congelado · Altos

| Ano | Perfil | BUY / SELL | Custos | Líquido | DD % | 10 maiores | Subtração | Recálculo | DD novo % |
|---|---|---|---|---|---|---|---|---|---|
| 2025 | B | 128 / 103 | 550,08 | 1.877,40 | 3,05 | 1.342,34 | 535,06 | 952,29 | 5,04 |
| 2025 | E | 128 / 106 | 565,01 | 2.071,27 | 3,26 | 1.459,56 | 611,71 | 1.078,87 | 6,09 |
| 2025 | F | 35 / 102 | 369,85 | 2.004,79 | 2,88 | 1.463,19 | 541,60 | 764,59 | 5,65 |
| 2025 | SELL | 0 / 103 | 263,09 | 1.192,95 | 4,09 | 1.206,22 | -13,27 | 271,48 | 4,76 |
| 2026 | B | 88 / 104 | 590,74 | 1.901,88 | 5,76 | 1.867,14 | 34,73 | 470,47 | 5,97 |
| 2026 | E | 88 / 103 | 597,77 | 1.889,05 | 5,76 | 1.867,14 | 21,90 | 465,11 | 5,91 |
| 2026 | F | 42 / 103 | 476,96 | 1.752,98 | 5,42 | 1.867,14 | -114,16 | 286,25 | 5,20 |
| 2026 | SELL | 0 / 103 | 343,82 | 1.526,31 | 4,79 | 1.751,28 | -224,97 | 242,92 | 4,78 |

### Congelado · Extremos

| Ano | Perfil | BUY / SELL | Custos | Líquido | DD % | 10 maiores | Subtração | Recálculo | DD novo % |
|---|---|---|---|---|---|---|---|---|---|
| 2025 | B | 135 / 101 | 1.374,95 | 814,75 | 7,14 | 1.131,35 | -316,61 | -123,93 | 11,08 |
| 2025 | E | 135 / 101 | 1.396,44 | 873,95 | 7,08 | 1.194,27 | -320,33 | -110,25 | 12,03 |
| 2025 | F | 35 / 101 | 884,09 | 1.053,41 | 4,29 | 1.221,57 | -168,16 | 30,64 | 8,53 |
| 2025 | SELL | 0 / 101 | 664,68 | 555,97 | 6,33 | 1.006,33 | -450,36 | -226,71 | 8,27 |
| 2026 | B | 94 / 101 | 1.492,40 | 725,26 | 6,52 | 1.715,07 | -989,81 | -450,60 | 8,58 |
| 2026 | E | 94 / 101 | 1.498,02 | 681,45 | 6,92 | 1.715,07 | -1.033,62 | -497,65 | 9,09 |
| 2026 | F | 42 / 102 | 1.185,60 | 736,97 | 5,54 | 1.686,42 | -949,46 | -537,92 | 8,45 |
| 2026 | SELL | 0 / 101 | 908,77 | 925,35 | 4,70 | 1.637,44 | -712,09 | -320,78 | 7,16 |

### Concentração ao longo de todo o histórico de cada protocolo

A soma é aritmética, com reinício de US$ 10.000 por ano. A última coluna subtrai apenas dez operações no conjunto inteiro de cada perfil e custo. Os valores de 2024 estão presentes só no walk-forward. Para comparar protocolos com a mesma duração, use 2025 e 2026 nas tabelas anuais.

#### Walk-forward

| Custo | Perfil | Custos | Líquido | Pior DD anual % | 10 maiores | % dos ganhos brutos¹ | Sem 10 no conjunto |
|---|---|---|---|---|---|---|---|
| Referência | B | 347,66 | 3.097,55 | 5,29 | 1.995,99 | 20,02 | 1.101,57 |
| Referência | E | 348,72 | 3.198,97 | 5,37 | 2.017,12 | 19,99 | 1.181,85 |
| Referência | F | 324,61 | 3.462,98 | 4,50 | 2.036,79 | 20,34 | 1.426,19 |
| Referência | SELL | 305,60 | 3.374,42 | 4,50 | 2.000,78 | 21,33 | 1.373,64 |
| Altos | B | 960,57 | 2.146,58 | 6,03 | 1.948,98 | 20,69 | 197,61 |
| Altos | E | 964,56 | 2.222,22 | 6,05 | 2.000,86 | 21,00 | 221,36 |
| Altos | F | 900,11 | 2.503,28 | 5,20 | 2.023,81 | 21,38 | 479,48 |
| Altos | SELL | 850,25 | 2.438,63 | 5,12 | 1.979,37 | 22,38 | 459,26 |
| Extremos | B | 2.427,93 | 342,77 | 8,72 | 1.770,62 | 21,88 | -1.427,86 |
| Extremos | E | 2.451,26 | 343,54 | 8,88 | 1.804,56 | 22,01 | -1.461,01 |
| Extremos | F | 2.291,83 | 677,37 | 7,89 | 1.770,62 | 21,72 | -1.093,25 |
| Extremos | SELL | 2.171,42 | 794,59 | 6,98 | 1.764,26 | 22,93 | -969,67 |

#### Congelado

| Custo | Perfil | Custos | Líquido | Pior DD anual % | 10 maiores | % dos ganhos brutos¹ | Sem 10 no conjunto |
|---|---|---|---|---|---|---|---|
| Referência | B | 444,93 | 4.738,72 | 5,16 | 2.088,91 | 18,14 | 2.649,81 |
| Referência | E | 452,04 | 4.961,01 | 5,16 | 2.102,48 | 17,82 | 2.858,53 |
| Referência | F | 346,93 | 4.538,90 | 5,09 | 2.081,69 | 21,21 | 2.457,21 |
| Referência | SELL | 224,92 | 3.260,39 | 4,50 | 1.967,19 | 26,90 | 1.293,19 |
| Altos | B | 1.140,82 | 3.779,28 | 5,76 | 2.019,36 | 18,73 | 1.759,92 |
| Altos | E | 1.162,78 | 3.960,32 | 5,76 | 2.051,76 | 18,61 | 1.908,56 |
| Altos | F | 846,81 | 3.757,77 | 5,42 | 2.051,76 | 22,17 | 1.706,01 |
| Altos | SELL | 606,91 | 2.719,26 | 4,79 | 1.936,07 | 27,97 | 783,19 |
| Extremos | B | 2.867,35 | 1.540,01 | 7,14 | 1.760,49 | 19,56 | -220,48 |
| Extremos | E | 2.894,46 | 1.555,40 | 7,08 | 1.794,42 | 19,66 | -239,03 |
| Extremos | F | 2.069,69 | 1.790,38 | 5,54 | 1.803,68 | 23,57 | -13,30 |
| Extremos | SELL | 1.573,45 | 1.481,32 | 6,33 | 1.688,81 | 28,03 | -207,49 |

¹ A participação divide a soma dos dez maiores ganhos líquidos pela soma dos ganhos de todas as vencedoras após custos, antes de descontar as operações perdedoras.

## Decisão técnica

- No walk-forward, F somou US$ 3.462,98 na referência contra US$ 3.374,42 do SELL. Com custos altos, a vantagem foi de US$ 64,65. Com custos extremos ficou US$ 117,22 atrás. A vantagem depende de poucas compras, 3 em 2024 e 18 em 2025 na referência. Em 2026 todos os resultados vieram de vendas.
- E congelada rendeu US$ 4.961,01 em 2025–2026 com custos de referência. O retreino de E nos mesmos anos rendeu US$ 3.090,72. Não aplicar o modelo antigo em 2024 nem assumir que a versão retreinada replica a estratégia estudada na Gen 5.17.
- Retirar as dez melhores operações de cada ano deixou a F retreinada com −US$ 945,81 em 2024, US$ 11,68 em 2025 e US$ 156,63 em 2026 na referência. Proibir as entradas e recalcular produziu −US$ 871,74, US$ 334,10 e US$ 700,97. Retirar só dez em todo o período deixou US$ 1.426,19 na referência e −US$ 1.093,25 no extremo.
- Se a próxima etapa exigir uma candidata, usar F e registrar E congelada e SELL como controles paralelos em datas novas. Preservar a separação entre previsão, filtro, execução e custos. A ausência de compras no último ano e a sensibilidade a poucos ganhos impedem declarar uma vencedora robusta. Nenhuma ordem ou alteração da demo foi feita.

## Reprodução

Os arquivos de mercado e modelos permanecem fora do Git. O JSON agregado basta para renderizar o painel. A reprodução usa Python do QuantLab com os módulos da pesquisa, modelo original e arquivos de velas locais, incluindo o novo arquivo M15. Usar pastas de saída novas. O SHA-256 dos insumos está no JSON. Há 60 carteiras principais, mais seus recálculos. A reconciliação adicional conferiu custos, líquido e a exclusão aritmética dos dez maiores ganhos em 7.738 registros, contando repetições. Passaram 140 testes automatizados e 36 combinações dos seletores do painel.

```powershell
python -B gen518_report.py docs/backtests/quantlab-gen518-btc.json ../QuantLab-Gen518.html
python -B gen518_fit.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../quantlab-results/gen518-replica-fit
python -B gen518.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../oracle-backtest-data/gen518-btcusd-m15-pre2025.json.gz ../quantlab-results/gen518-replica-fit ../quantlab-results/gen518-replica-btc
python -B gen518_frozen.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../quantlab-results/gen518-replica-frozen
python -B gen518_check.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen518-replica-fit ../quantlab-results/gen518-replica-btc ../quantlab-results/gen518-replica-frozen
python -B gen518_bundle.py ../quantlab-results/gen518-replica-fit ../quantlab-results/gen518-replica-btc ../quantlab-results/gen518-replica-frozen ../quantlab-results/gen518-replica-release
python -B gen518_report.py ../quantlab-results/gen518-replica-release/quantlab-gen518-btc.json ../QuantLab-Gen518-replica.html
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_gen512.py tests/test_gen513.py tests/test_gen514.py tests/test_gen515.py tests/test_gen516.py tests/test_gen517.py tests/test_gen518.py tests/test_robustness.py --tb=short
```
