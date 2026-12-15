# QuantLab 5.12 · BTCUSD · Compras e ajuste por volatilidade

**O XGBoost original foi o filtro de compra com maior lucro nos quatro cenários principais.** A gestão por volatilidade aplicada aos dois lados reduziu o drawdown nos quatro, mas também cortou o lucro. O ajuste exclusivo nas compras, testado depois, liderou em 2026 e piorou o resultado de 2025. A referência continua sendo a candidata da [Gen 5.11](quantlab-gen511-sell.md). Nenhuma alteração na demo.

[Registro dos testes](quantlab-gen512-trials.csv) · [Curvas e resultados por mês](quantlab-gen512-buy.json)

## O valor das compras

- A técnica pura usa todos os sinais de compra de tendência H4 elegíveis. O XGBoost selecionou 156 dos 351 sinais em 2025 e 96 dos 265 em 2026. É a mesma calibração congelada da Gen 5.1. Com custos de referência, as compras executadas passaram de 191 para 99 em 2025 e de 146 para 76 em 2026. O lucro da carteira aumentou em US$ 244,97 e US$ 1.650,22, respectivamente.
- A confirmação H1 exige que o deslocamento em 24 horas seja positivo e corresponda a pelo menos 20% da soma das variações horárias absolutas. Em 2026, acrescentá-la ao XGBoost deixou 30 propostas de compra elegíveis e 28 executadas. Essas compras perderam US$ 300,60 na base. Sem a confirmação adicional, as 76 compras executadas ganharam US$ 288,59.
- A carteira só de vendas mede a contribuição incremental de permitir compras. As direções compartilham saldo, vagas e gestão de risco. Em 2026 sob custos altos, as compras XGBoost perderam US$ 26,60 diretamente, mas a carteira com compras superou a de vendas isoladas em US$ 79,40. O resultado das vendas mudou junto com o tamanho e a sequência das posições. Em todas as variantes mantivemos os mesmos 145 sinais de venda elegíveis em 2025 e 147 em 2026.
- Os anos de teste já foram examinados em gerações anteriores. Nenhum modelo foi retreinado ou consultado por API. Os resultados não validam a estratégia em datas novas.

## Comparações lado a lado

Carteiras de US$ 10.000 reiniciadas em janeiro. 2025 completo e 2026 até 14 de dezembro, inclusive, em UTC. Valores em US$ já líquidos, com os custos mostrados separadamente. Cada linha é uma simulação completa. O Δ compara com o XGBoost original. O DD máximo percentual pode ocorrer em outro episódio que o DD máximo em dólares. A espera é o maior número de dias abaixo de um pico. ≥ indica que a queda continuava aberta.

As primeiras quatro linhas alteram apenas o filtro de compras. A quinta remove as compras. A sexta isola o ajuste de volatilidade no XGBoost original. As últimas duas são diagnósticos por direção definidos após os resultados iniciais.

### 2025 · Custos de referência

| Variante | BUY / SELL | Líquido BUY | Líquido SELL | Custos | Líquido total | Δ | DD US$ | DD % | Espera em dias |
|---|---|---|---|---|---|---|---|---|---|
| XGBoost | 99 / 103 | 464,94 | 1.285,40 | 233,83 | 1.750,34 | 0,00 | 672,55 | 6,50 | 264,01 |
| Técnica pura | 191 / 100 | 207,64 | 1.297,74 | 330,80 | 1.505,37 | -244,97 | 1.106,37 | 10,69 | 264,06 |
| Técnica + H1 | 70 / 103 | 89,30 | 1.287,52 | 187,61 | 1.376,81 | -373,53 | 589,86 | 5,72 | 267,88 |
| XGBoost + H1 | 24 / 102 | 160,92 | 1.256,13 | 144,22 | 1.417,05 | -333,29 | 409,09 | 3,98 | 249,67 |
| Só vendas | 0 / 102 | 0,00 | 1.286,53 | 110,49 | 1.286,53 | -463,81 | 344,21 | 3,35 | 249,68 |
| XGBoost + vol. | 105 / 103 | 371,72 | 892,26 | 189,95 | 1.263,98 | -486,36 | 532,67 | 5,18 | 264,01 |
| Vol. só BUY | 105 / 102 | 376,59 | 1.297,91 | 219,33 | 1.674,49 | -75,85 | 694,85 | 6,72 | 249,73 |
| Vol. só SELL | 100 / 103 | 477,83 | 901,69 | 203,84 | 1.379,52 | -370,82 | 648,37 | 6,28 | 260,88 |

### 2025 · Custos altos

| Variante | BUY / SELL | Líquido BUY | Líquido SELL | Custos | Líquido total | Δ | DD US$ | DD % | Espera em dias |
|---|---|---|---|---|---|---|---|---|---|
| XGBoost | 100 / 103 | 407,64 | 1.229,89 | 518,43 | 1.637,53 | 0,00 | 744,84 | 7,21 | 264,19 |
| Técnica pura | 191 / 102 | 132,81 | 1.285,35 | 722,86 | 1.418,16 | -219,37 | 1.151,54 | 11,14 | 280,34 |
| Técnica + H1 | 70 / 103 | 33,46 | 1.224,91 | 434,55 | 1.258,37 | -379,16 | 684,85 | 6,66 | 267,88 |
| XGBoost + H1 | 24 / 102 | 153,69 | 1.200,64 | 325,93 | 1.354,33 | -283,20 | 467,34 | 4,56 | 249,68 |
| Só vendas | 0 / 103 | 0,00 | 1.192,95 | 263,09 | 1.192,95 | -444,58 | 419,58 | 4,09 | 249,73 |
| XGBoost + vol. | 107 / 102 | 374,62 | 814,55 | 424,56 | 1.189,16 | -448,37 | 563,10 | 5,48 | 264,18 |
| Vol. só BUY | 106 / 103 | 325,45 | 1.212,42 | 491,06 | 1.537,86 | -99,67 | 767,60 | 7,44 | 266,01 |
| Vol. só SELL | 101 / 102 | 420,21 | 824,30 | 452,75 | 1.244,51 | -393,02 | 669,39 | 6,49 | 264,06 |

### 2026 · Custos de referência

| Variante | BUY / SELL | Líquido BUY | Líquido SELL | Custos | Líquido total | Δ | DD US$ | DD % | Espera em dias |
|---|---|---|---|---|---|---|---|---|---|
| XGBoost | 76 / 106 | 288,59 | 2.017,09 | 256,39 | 2.305,68 | 0,00 | 731,50 | 6,72 | 85,34 |
| Técnica pura | 146 / 103 | -1.253,88 | 1.909,34 | 305,00 | 655,46 | -1.650,22 | 879,16 | 8,22 | 303,37 |
| Técnica + H1 | 60 / 103 | -815,64 | 1.915,10 | 201,95 | 1.099,47 | -1.206,21 | 802,57 | 7,34 | 167,98 |
| XGBoost + H1 | 28 / 105 | -300,60 | 1.943,08 | 162,77 | 1.642,49 | -663,19 | 541,39 | 4,80 | 162,52 |
| Só vendas | 0 / 104 | 0,00 | 1.973,86 | 114,43 | 1.973,86 | -331,82 | 535,88 | 4,50 | 116,64 |
| XGBoost + vol. | 79 / 106 | 465,28 | 975,75 | 199,19 | 1.441,03 | -864,65 | 541,74 | 5,18 | 85,09 |
| Vol. só BUY | 77 / 106 | 381,46 | 2.070,52 | 231,25 | 2.451,98 | 146,30 | 651,15 | 5,71 | 86,85 |
| Vol. só SELL | 77 / 106 | 265,90 | 995,50 | 220,90 | 1.261,40 | -1.044,28 | 711,63 | 6,77 | 85,09 |

### 2026 · Custos altos

| Variante | BUY / SELL | Líquido BUY | Líquido SELL | Custos | Líquido total | Δ | DD US$ | DD % | Espera em dias |
|---|---|---|---|---|---|---|---|---|---|
| XGBoost | 77 / 103 | -26,60 | 1.632,30 | 627,54 | 1.605,71 | 0,00 | 727,91 | 6,79 | 113,43 |
| Técnica pura | 148 / 103 | -1.837,25 | 1.539,40 | 734,10 | -297,85 | -1.903,56 | 1.591,60 | 15,09 | ≥ 308,83 |
| Técnica + H1 | 60 / 103 | -965,68 | 1.570,76 | 531,53 | 605,09 | -1.000,62 | 1.026,99 | 9,52 | ≥ 192,20 |
| XGBoost + H1 | 28 / 102 | -354,06 | 1.585,34 | 440,31 | 1.231,28 | -374,43 | 757,97 | 6,87 | 167,96 |
| Só vendas | 0 / 103 | 0,00 | 1.526,31 | 343,82 | 1.526,31 | -79,40 | 549,59 | 4,79 | 116,64 |
| XGBoost + vol. | 80 / 101 | 130,04 | 660,06 | 474,74 | 790,10 | -815,61 | 526,94 | 5,11 | ≥ 108,94 |
| Vol. só BUY | 78 / 104 | 151,19 | 1.610,29 | 589,82 | 1.761,48 | 155,77 | 680,42 | 5,77 | 88,51 |
| Vol. só SELL | 77 / 101 | -66,29 | 643,55 | 512,61 | 577,26 | -1.028,45 | 714,50 | 6,92 | 113,48 |

## Volatility targeting

Aplicamos um ajuste preventivo de tamanho nas entradas, com limite máximo igual ao da referência. A volatilidade corrente é o desvio padrão amostral dos 24 últimos retornos logarítmicos horários. O alvo é a mediana das 720 leituras horárias de volatilidade anteriores a essa janela, com pelo menos 648 leituras válidas. A razão entre alvo e volatilidade corrente multiplica o orçamento de risco e o limite bruto disponível para a carteira na entrada, antes de descontar a exposição em aberto. O multiplicador nunca supera 1. Sem dados suficientes ou com volatilidade nula, mantemos os limites anteriores. Não há aumento de alavancagem nem ajuste retroativo das posições existentes.

Em 2026 na base, o ajuste nos dois lados reduziu a exposição média nas entradas de 44,20% para 34,28%. O lucro das compras subiu de US$ 288,59 para US$ 465,28, mas o das vendas caiu de US$ 2.017,09 para US$ 975,75. Esse resultado motivou as duas verificações exploratórias. “Entradas reduzidas” conta limites reduzidos pela volatilidade, mesmo quando o arredondamento preservou o lote.

| Ano | Custos | Variante | Entradas reduzidas | Risco médio % | Exposição média % | Líquido | DD % | Líquido sem lacunas |
|---|---|---|---|---|---|---|---|---|
| 2025 | Base | XGBoost | 0 / 202 | 0,60 | 43,27 | 1.750,34 | 6,50 | 1.803,81 |
| 2025 | Base | XGBoost + vol. | 112 / 208 | 0,44 | 35,90 | 1.263,98 | 5,18 | 1.338,15 |
| 2025 | Base | Vol. só BUY | 33 / 207 | 0,55 | 41,14 | 1.674,49 | 6,72 | 1.732,83 |
| 2025 | Base | Vol. só SELL | 79 / 203 | 0,48 | 37,76 | 1.379,52 | 6,28 | 1.446,69 |
| 2025 | Altos | XGBoost | 0 / 203 | 0,60 | 43,37 | 1.637,53 | 7,21 | 1.665,03 |
| 2025 | Altos | XGBoost + vol. | 112 / 209 | 0,43 | 35,63 | 1.189,16 | 5,48 | 1.211,47 |
| 2025 | Altos | Vol. só BUY | 33 / 209 | 0,55 | 41,09 | 1.537,86 | 7,44 | 1.588,33 |
| 2025 | Altos | Vol. só SELL | 79 / 203 | 0,49 | 37,83 | 1.244,51 | 6,49 | 1.272,00 |
| 2026 | Base | XGBoost | 0 / 182 | 0,68 | 44,20 | 2.305,68 | 6,72 | 2.299,89 |
| 2026 | Base | XGBoost + vol. | 117 / 185 | 0,45 | 34,28 | 1.441,03 | 5,18 | 1.435,24 |
| 2026 | Base | Vol. só BUY | 37 / 183 | 0,63 | 41,93 | 2.451,98 | 5,71 | 2.446,19 |
| 2026 | Base | Vol. só SELL | 79 / 183 | 0,50 | 36,76 | 1.261,40 | 6,77 | 1.255,61 |
| 2026 | Altos | XGBoost | 0 / 180 | 0,69 | 43,87 | 1.605,71 | 6,79 | 1.601,78 |
| 2026 | Altos | XGBoost + vol. | 113 / 181 | 0,46 | 34,29 | 790,10 | 5,11 | 786,17 |
| 2026 | Altos | Vol. só BUY | 37 / 182 | 0,63 | 41,41 | 1.761,48 | 5,77 | 1.757,55 |
| 2026 | Altos | Vol. só SELL | 75 / 178 | 0,51 | 36,91 | 577,26 | 6,92 | 573,33 |

## Custos, execução e limites

- Os sinais usam apenas velas concluídas. Vendas técnicas de rompimento com eficiência H1 absoluta de pelo menos 20% e duração de até 12 horas. Compras de até 24 horas. Stop inicial de 2 ATR, alvo de 3 ATR e trailing nas vendas a partir de 0,50R com distância de 0,25R e efeito na próxima barra M15. O XGBoost usa a regra de tendência H4 e o mesmo limiar de valor esperado da geração anterior.
- Até duas posições. Risco máximo por entrada de 2% e exposição bruta máxima na entrada de 50% do saldo. Após três perdas consecutivas os tetos passam a 1% e 25% até a próxima saída não negativa. O ajuste por volatilidade se aplica depois desse corte. Lote mínimo e passo de 0,01. Empates na vela de saída seguem a ordem de entrada.
- Na referência usamos o spread da vela anterior, comissão zero e US$ 0,002 por BTC de derrapagem a mercado. Sob custos altos o spread mínimo é US$ 25 por BTC, a derrapagem a mercado é US$ 2 por BTC e a comissão de ida e volta é US$ 6 por lote. Swap estimado de −17,59% ao ano com divisor 360, às 22h UTC, triplo na segunda. Os custos alteram a trajetória da carteira. Os resultados das direções podem diferir do total por um centavo devido ao arredondamento.
- O DD inclui patrimônio flutuante e execuções sincronizadas em M15. As perdas entre marcações podem ser maiores. A análise de lacunas excluiu quatro horários de entrada por ano de todos os cenários. Após recalcular as carteiras, o XGBoost continuou à frente da técnica pura e das duas confirmações H1 nos quatro cenários.
- As faixas centrais de 90% da diferença de lucro usam 10 mil sorteios pareados de blocos circulares de 7 e 28 dias de resultado realizado. Na base em 2026, para volatilidade só no BUY contra XGBoost, a faixa semanal vai de −US$ 133,97 a +US$ 448,67. Em 2025 vai de −US$ 426,18 a +US$ 316,00. Os sorteios não recalculam posições. Os valores p no CSV usam o máximo das sete diferenças de retornos diários centradas e padronizadas contra XGBoost por ano e custo. Não houve superioridade confirmada a 5%. O teste não corrige todas as pesquisas passadas.
- A execução inicial teve seis variantes. Acrescentamos os dois diagnósticos de volatilidade sem mudar a trajetória das seis anteriores. Os 32 cenários somam 5.781 operações incluindo repetições. A auditoria recalculou custos, líquido, direção do filtro e limites de volatilidade a partir dos dados horários. Os controles reproduziram a Gen 5.11. Passaram 94 testes automatizados e 128 combinações de seletores do painel.

## Reprodução

O painel requer apenas o JSON agregado. Os demais comandos usam o ambiente Python do QuantLab, os arquivos locais de cotações e o modelo congelado. Escolha uma nova pasta de saída.

```powershell
python -B gen512_report.py docs/backtests/quantlab-gen512-buy.json ../QuantLab-Gen512.html
python -B gen512.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen512-replica
python -B gen512_audit.py ../quantlab-results/gen512-replica ../oracle-backtest-data/gen5-btcusd-20261215.json.gz
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_gen512.py tests/test_robustness.py --tb=short
```
