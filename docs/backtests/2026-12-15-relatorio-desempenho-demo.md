# Desempenho da Deriv Demo por ativo

**Período da conta:** 10 de dezembro de 2026 às 03h44 a 15 de dezembro às 01h24, horário de Manaus. A primeira entrada do Oracle Pro foi às 19h47 de 10 de dezembro. O extrato contém 172 posições fechadas e uma aberta. Das fechadas, 169 foram do bot, duas foram testes de custo e uma foi operação móvel. Os quadros de desempenho abaixo usam as 169 posições do bot.

## Resultado consolidado

| Indicador | Resultado |
| --- | ---: |
| Resultado líquido realizado do bot | **−US$ 167,29** |
| Posições ganhadoras / perdedoras / zeradas | 92 / 75 / 2 |
| Taxa de acerto | 54,4% |
| Ganho médio / perda média | +US$ 10,05 / −US$ 14,56 |
| Ganhos somados / perdas somadas | +US$ 924,39 / −US$ 1.091,68 |
| Fator de lucro | 0,85 |
| Drawdown máximo realizado | US$ 273,49 |
| Saldo / patrimônio da conta no corte | US$ 9.832,79 / US$ 9.829,64 |
| Resultado flutuante no corte | −US$ 3,15 em uma venda de XAUUSD |

A conta começou com US$ 10.000. Os testes de custo totalizaram −US$ 0,19 e a operação móvel rendeu US$ 0,27. A soma desses negócios e do resultado do bot concilia o saldo ao centavo. O flutuante no corte também concilia a diferença entre saldo e patrimônio.

## Desempenho por par e índice

| Ativo | Fechadas | Ganhos / perdas / zeros | Líquido | Ganho médio | Perda média | Drawdown realizado |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| XAUUSD | 61 | 31 / 28 / 2 | **−US$ 137,36** | US$ 18,75 | −US$ 25,67 | US$ 238,43 |
| BTCUSD | 28 | 16 / 12 / 0 | **+US$ 47,76** | US$ 8,87 | −US$ 7,84 | US$ 34,42 |
| EURUSD | 11 | 5 / 6 / 0 | −US$ 12,50 | US$ 1,86 | −US$ 3,63 | US$ 14,50 |
| GBPUSD | 7 | 4 / 3 / 0 | +US$ 0,40 | US$ 3,78 | −US$ 4,90 | US$ 12,50 |
| USDJPY | 14 | 11 / 3 / 0 | **+US$ 22,62** | US$ 2,76 | −US$ 2,58 | US$ 3,04 |
| Volatility 75 Index | 21 | 10 / 11 / 0 | **−US$ 94,15** | US$ 11,10 | −US$ 18,65 | US$ 108,82 |
| Volatility 100 Index | 27 | 15 / 12 / 0 | +US$ 5,94 | US$ 2,36 | −US$ 2,46 | US$ 9,89 |

O ouro e o Volatility 75 perderam US$ 231,51 somados. Os demais ativos compensaram US$ 64,22. O BTC teve o maior lucro líquido e o USDJPY teve o maior acerto, 78,6% em 14 posições. O conjunto Forex fechou em +US$ 10,52. O EURUSD operou somente na venda e sua perda média foi quase o dobro do ganho médio. O GBPUSD ficou próximo do zero, com sete posições. O Boom 1000 ficou sem entradas registradas nesta conta no período.

No ouro, 59 das 61 posições fechadas foram vendas. `AI_CONFIRMED` concentrou 44 entradas e −US$ 173,80. `TREND_FOLLOW` somou −US$ 73,56 em cinco posições, `TREND_PULLBACK` somou +US$ 64,16 em nove e `RANGE_BOUNCE` somou +US$ 45,84 em três. A maior perda do ouro foi −US$ 61,15, fechada às 22h33 de 14 de dezembro. Esses números descrevem as entradas que ocorreram com cada estratégia.

No Volatility 75, `VOL_REVERSAL` somou −US$ 71,10 em 13 posições. `VOL_BREAKOUT` fechou duas posições e somou +US$ 24,53. No Volatility 100, `VOL_REVERSAL` somou +US$ 15,14 em 14 posições. Os dois índices continuam com os sintéticos desativados durante a semana.

## Resultado por dia de fechamento

| Dia em Manaus | Posições do bot | Líquido realizado |
| --- | ---: | ---: |
| 10/12 | 4 | +US$ 51,72 |
| 11/12 | 33 | +US$ 31,84 |
| 12/12 | 40 | −US$ 68,52 |
| 13/12 | 32 | −US$ 16,17 |
| 14/12 | 57 | −US$ 154,08 |
| 15/12 até 01h24 | 3 | −US$ 12,08 |

## Acompanhamento do corte antecipado do ouro

O motor carregou a nova proteção às 01h16 de Manaus. No corte do extrato, uma venda de ouro de 0,09 lote, aberta às 01h16min04s, seguia em aberto com −US$ 3,15 flutuantes. O recorte posterior à ativação ainda estava sem posições fechadas e sem evento `EMERGÊNCIA ANTECIPADA`. As duas operações de ouro fechadas hoje no quadro resumido foram anteriores à ativação do ajuste.

Na checagem posterior às 01h26, a mesma posição seguia aberta e marcava +US$ 10,17 flutuantes. Esse valor pertence à segunda consulta e fica fora do patrimônio registrado no corte das 01h24.

## Como os resultados foram calculados

- Os negócios do MT5 foram agrupados pelo identificador da posição. Os ganhos, perdas, swaps, comissões e taxas foram somados por posição. O extrato do bot registrou US$ 0,00 em comissões e taxas e +US$ 0,31 de swap. O spread já está refletido nos preços executados.
- O drawdown realizado mede a maior queda a partir de um pico da sequência de resultados fechados em cada grupo. Essa métrica usa os fechamentos e omite as oscilações flutuantes entre eles. Os drawdowns de ativos diferentes têm picos em momentos diferentes.
- A taxa de acerto usa todas as posições fechadas, incluindo as duas zeradas. O fator de lucro divide ganhos somados pela magnitude das perdas somadas.
- O CSV `operacoes-deriv-demo-2026-12-15.csv` contém a linha por posição, com ativo, direção, horários, estratégia, motivo quando registrado, preços, custos e resultado.
