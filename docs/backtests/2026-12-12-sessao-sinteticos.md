# Sessão de sintéticos na Deriv Demo

Em 12 de dezembro de 2026, horário de Manaus, o bot abriu a primeira posição às 14h27, encerrou a última às 23h32 e foi pausado às 23h34. O extrato foi agrupado por posição, usando a direção do negócio de abertura e somando lucro, swap, comissões e taxas. O extrato não registrou cobranças separadas nesses negócios. Os preços executados já incorporam o efeito do spread. [Campos de negócios do MT5](https://www.mql5.com/en/docs/constants/tradingconstants/dealproperties)

| Ativo | Operações | Ganhos / perdas | Ganho médio | Perda média | Resultado líquido |
| --- | ---: | ---: | ---: | ---: | ---: |
| Volatility 75 | 18 | 9 / 9 | US$ 11,77 | US$ 20,07 | −US$ 74,74 |
| Volatility 100 | 17 | 9 / 8 | US$ 2,88 | US$ 2,71 | +US$ 4,21 |
| Boom 1000 | 0 | — | — | — | US$ 0,00 |
| **Total** | **35** | **18 / 17** | **US$ 7,32** | **US$ 11,90** | **−US$ 70,53** |

O saldo caiu de US$ 10.085,57 para US$ 10.015,04, uma redução de 0,70%. O drawdown do saldo realizado foi de US$ 99,78. As perdas somaram US$ 202,35 e os ganhos somaram US$ 131,82. A sessão terminou sem posições sintéticas abertas. A posição anterior de USDJPY continuava aberta com stop e alvo registrados.

## Onde as perdas se concentraram

- **Volatility 75.** Foram 16 vendas com saldo de −US$ 99,27 e duas compras com +US$ 24,53. `VOL_REVERSAL` respondeu por 11 negócios, seis ganhos, cinco perdas e −US$ 46,62. `VOL_TREND_PULLBACK` somou −US$ 25,63 em dois negócios e `VOL_MEAN_REVERT` somou −US$ 27,02 em três. `VOL_BREAKOUT` somou +US$ 24,53 nas duas compras. O risco médio no stop inicial foi US$ 28,48 nesse ativo, contra US$ 3,78 no Volatility 100.
- **Corte de perdas.** Sete das nove perdas do Volatility 75 foram encerradas pelo monitor de risco entre 10min01s e 10min03s após a entrada. Elas somaram −US$ 124,17. As duas restantes encerraram por stop e somaram −US$ 56,47. Entre as nove perdedoras, o maior lucro flutuante observado pelos ticks foi de US$ 6,11. A entrada e o tempo para reconhecer que o sinal falhou merecem teste separado do trailing em posições vencedoras.
- **Intervalo após uma perda.** A venda no Volatility 75 fechada às 23h10min43s perdeu US$ 18,77. Três segundos depois, outra venda pelo mesmo tipo de reversão abriu e perdeu US$ 20,27. O rastreador atualiza a sequência no motor geral, mas as saídas comuns do Volatility não alimentam o intervalo adaptativo do motor de sintéticos. Houve sete reentradas em menos de dez minutos após perda no Volatility 75. Juntas, elas renderam US$ 32,49 na sequência observada. Corrigir o intervalo restaura o comportamento esperado e o efeito no resultado precisa ser testado com a sequência completa.
- **Alterações de stop.** A auditoria registrou 179 alterações aceitas, três rejeições por stop inválido e dois timeouts. Houve 489 mensagens locais de espera de confirmação para uma única posição de Volatility 100, que ainda fechou com +US$ 3,16. Esse problema operacional ficou separado da concentração das perdas do Volatility 75.

O critério de teste é comparar cada ativo separadamente com o mesmo capital em risco. Vale isolar o intervalo adaptativo e testar a confirmação das reversões em velas fechadas, medindo lucro líquido, perda média e drawdown em outro período. O bot permanece pausado.
