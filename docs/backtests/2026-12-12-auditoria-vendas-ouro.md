# Concentração de vendas no Automatic Gold

Em 12 de dezembro de 2026, a consulta ao extrato da Deriv Demo encontrou 23 posições de ouro do Oracle Pro, todas encerradas. Foram 22 vendas e uma compra. A compra final entrou às 16h55 de sexta, a 3.721,04, e rendeu US$ 26,80. A direção foi contada pelo negócio de abertura de cada posição. A seta azul do MT5 também marca a recompra de fechamento de uma venda. [Histórico de operações no MT5](https://www.metatrader5.com/en/terminal/help/trading/performing_deals)

## Operações revisadas

Em 11 de dezembro, horário de Manaus. As duas vendas usaram `AI_CONFIRMED` com H1 em baixa. O log de análise técnica também indicava venda nos dois casos.

| Entrada | Ticket | Preço de entrada | MACD do Automatic Gold na entrada | Resultado |
| --- | ---: | ---: | ---: | ---: |
| 11h25 | 4815287183 | 3.693,59 | −0,01 | −US$ 28,86 |
| 12h00 | 4815322275 | 3.693,30 | +0,58 | −US$ 17,73 |

O mínimo de 3.683,67 ocorreu na vela das 11h15. A vela seguinte fechou a 3.693,67, recuperando US$ 8,25 no preço em cinco minutos. A primeira venda entrou logo depois. Com dados já fechados naquele instante, o histograma MACD do Automatic Gold vinha de −1,876 para −0,752. Na segunda venda, o histograma era positivo tanto na última vela fechada (+0,792) quanto no log ao vivo (+0,58). O ramo `AI_CONFIRMED` permite a venda com H1 descendente e sinal de venda combinado, sem exigir que o histograma do próprio Automatic Gold confirme. As duas perdas foram encerradas pelo monitor de risco, que registrou MACD positivo acelerando.

O filtro de confirmação técnica do backtest anterior teria admitido as duas entradas, pois ele verifica a direção do sinal técnico combinado. Um bloqueio por histograma positivo do Automatic Gold, aplicado só a esse tipo de entrada, teria barrado a segunda no replay do sinal registrado. Ainda é necessário medir o efeito dessa hipótese em ganhos, perdas e drawdown em outro período.

## Origem do viés

- O candidato `225c2ef21b37` esteve carregado nas operações. Nos 85 sinais registrados para XAUUSD da noite de quinta ao fechamento de sexta, os escores brutos ficaram entre 0,19 e 0,33. O sinal combinado gerou 46 vendas, 37 neutros e duas compras. O backtest de setembro com a regra atual e o mesmo candidato teve 481 vendas em 506 entradas.
- O alvo binário do treinamento separa altas acima de 0,062% de todos os outros resultados. Na reprodução das 2.292 amostras de validação final, 607 altas abaixo do corte e três velas sem movimento ficaram na mesma classe que as 1.146 quedas. O candidato atribuiu todas as amostras a essa classe e acertou zero das 536 altas acima do corte. Os escores ficaram entre 0,122 e 0,400, sempre abaixo do limiar bruto de venda de 0,47. Isso reproduz os 76,6% de acurácia simples e 50% de acurácia balanceada do relatório salvo.
- A consulta usada pelo motor ao vivo começa na barra zero do MT5, incluindo a vela em formação. O treinamento do candidato e o backtest histórico usaram velas fechadas. Há uma divergência de informação entre avaliação e execução. [Referência do índice de barras do MT5](https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesfrompos_py)

O próximo teste deve padronizar velas fechadas no sinal, usar rótulos simétricos de alta, baixa e neutro com custos de preço e medir separadamente o reconhecimento de altas e baixas. Um filtro de reversão no M5 deve ser avaliado separadamente da mudança no modelo.
