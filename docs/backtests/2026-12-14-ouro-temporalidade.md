# Ouro, frequência das entradas e confirmação no M15

Na Deriv Demo, até 21h49 de Manaus em 14 de dezembro de 2026, o bot encerrou 48 posições com −US$ 74,88 líquidos. O ouro fez 27 vendas, 13 ganhos, 12 perdas e dois resultados zerados, somando −US$ 112,96. O BTC somou +US$ 49,31 e os três pares de Forex, −US$ 11,23. A queda máxima do saldo realizado no ouro foi US$ 176,08. O extrato exclui as ordens de medição dos custos.

Às 17h50, o monitor encerrou duas vendas de ouro juntas por aceleração do MACD e alta do RSI. O prejuízo foi de US$ 66,03. As posições tinham entrado às 17h20 (`TREND_FOLLOW`, 0,08 lote) e às 17h35 (`AI_CONFIRMED`, 0,09 lote). Às 20h20, outra venda `AI_CONFIRMED` abriu com regime de baixa no H1, MACD M5 em +1,34 e RSI M5 de 75,9. A operação perdeu US$ 52,98 no stop.

## Replay de 10 a 21 de agosto

| Cenário | Operações base / estresse | Líquido base / estresse (US$) | Drawdown base / estresse (US$) |
| --- | ---: | ---: | ---: |
| M5 atual | 199 / 187 | +159,01 / −9,19 | 310,30 / 311,10 |
| Sinal de M5, entradas só a cada 15 minutos | 148 / 149 | −7,44 / −6,25 | 222,57 / 286,41 |
| Sinal de M5, direção confirmada pelo M15 | 162 / 152 | +142,67 / +62,67 | 235,95 / 254,56 |
| M5 com limite de uma posição de ouro | 187 / 179 | −103,68 / −249,69 | 251,45 / 327,06 |

Na cadência de 15 minutos, o modelo e os indicadores continuam usando M5. A entrada só pode ocorrer no fechamento do quarto de hora. Na confirmação por M15, o sinal continua podendo abrir a cada cinco minutos. Compra exige EMA8 acima da EMA21 na última vela M15 fechada. Para venda, vale a condição simétrica. Os cenários usam o modelo atual e os parâmetros, as velas fechadas, o histórico M1 e os custos do [comparativo de agosto](2026-12-14-ouro-modelos-agosto.md). As saídas mantêm a lógica do replay de referência com avaliação por minuto. O drawdown de agosto inclui posições abertas marcadas no fechamento de cada M1. O drawdown da sessão demo acima usa negócios realizados.

A confirmação no M15 preservou a maior parte do líquido no custo base, reduziu o drawdown nos dois cenários e terminou positiva sob estresse. Limitar a uma posição eliminou sobreposições, mas piorou o líquido nas duas estruturas de custos. Os JSON por operação ficam em `D:\trading\oracle-backtest-data\ouro-modelos-2026-08\estudo-temporalidade`.

A troca global de timeframe também altera os dados que entram no modelo, treinado em M5. O intervalo base entre ordens sobe de 15 para 45 minutos. A reavaliação de uma posição aberta pela IA passa a exigir 30 minutos de posição, ante 10 no M5. O Automatic Gold ainda busca M5 para os indicadores de entrada e H1 para o regime. O estudo manteve o timeframe global e o modelo da VPS. Os resultados de agosto servem para selecionar a hipótese a validar em outra janela.
