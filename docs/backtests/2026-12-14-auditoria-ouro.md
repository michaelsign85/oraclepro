# Auditoria do Automatic Gold na Deriv Demo

Em 14 de dezembro de 2026, até 12h58 de Manaus, o Automatic Gold fechou nove vendas. Cinco ganhos somaram US$ 83,48. Quatro perdas somaram US$ 88,30. O resultado foi −US$ 4,82, excluída a ordem de medição de custos. O mesmo recorte de 10 e 11 de dezembro havia somado +US$ 55,79 em 23 operações da demo.

| Entrada (Manaus) | Estratégia | MACD M5 no log | MACD da vela fechada | Melhor flutuante estimado pelos ticks | Líquido | Saída |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 01h10 | `AI_CONFIRMED` | +1,03 | +0,8908 | +US$ 0,40 | −US$ 50,40 | Stop às 01h15 |
| 02h00 | `TREND_PULLBACK` | −0,13 | −0,1797 | +US$ 3,60 | −US$ 6,35 | Gestão do bot às 02h10 |
| 02h45 | `TREND_PULLBACK` | +0,12 | −0,0200 | +US$ 11,25 | −US$ 13,55 | Gestão do bot às 02h55 |
| 12h00 | `AI_CONFIRMED` | +0,27 | −0,0252 | +US$ 8,04 | −US$ 18,00 | Gestão do bot às 12h13 |

A maior perda foi de uma venda de 0,08 lote executada a 3.708,95. O Automatic Gold considerou o H1 de baixa, enquanto o MACD M5 estava positivo e o RSI estava em 67,6. O stop original de 3.715,14 representava US$ 49,52 de risco calculado a partir do preço de entrada. Ele executou a 3.715,25, acrescentando US$ 0,88 à perda. O extrato registrou zero de comissão, taxas e swap nessa operação. A trajetória usa o preço *ask* para estimar o valor de fechamento das vendas.

Às 02h45, o monitor fechou a venda com MACD positivo acelerando e EMA8 acima da EMA21. Às 12h00, o MACD da última vela fechada ainda era levemente negativo e já estava positivo no sinal ao vivo. O monitor também fechou essa venda quando o MACD acelerou para cima. O código atual coleta a vela em formação para o sinal ao vivo. O candidato `225c2ef21b37` estava carregado. Na avaliação anterior, o candidato teve 50% de acurácia balanceada e deixou de reconhecer todas as 536 altas acima do limiar da validação.

A triagem com MACD (8, 21, 5) das velas M5 fechadas teria vetado a venda de −US$ 50,40 e três vencedoras que somaram +US$ 46,92. Essa conta considera apenas os negócios observados. Alterar as entradas muda a sequência de operações e pode mudar o resultado total. Um filtro diferente, de concordância da direção técnica no `AI_CONFIRMED`, já reduziu o lucro e aumentou o drawdown no replay anterior.

Para uma próxima comparação cronológica, use o mesmo período e custos em cada variante. Compare o candidato atual com o modelo original e com um controle técnico. Teste separadamente um veto a retomadas de alta no M5 usando velas fechadas, e depois verifique a sensibilidade do resultado ao limite de risco por entrada. A VPS permaneceu com a configuração consultada.

[Validação do candidato](2026-12-12-auditoria-vendas-ouro.md) · [Backtest de confirmação técnica](2026-12-12-ouro-btc-fora-da-amostra.md)
