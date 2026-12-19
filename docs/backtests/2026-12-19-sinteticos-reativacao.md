# Sintéticos na Deriv Demo em 19/12/2026

Recorte de 00h48min41s a 01h30min58s de Manaus (UTC−4). Consulta de leitura ao MT5, ao arquivo oracle-engine.log e ao registro de envios do Risk Wall na VPS. Quatro execuções agrupadas por position_id, todas do bot (magic 202603). Nenhuma posição sintética no início ou no fim do recorte. Os horários abaixo são de Manaus.

| Ativo | Posição | Lote | Entrada SELL | Saída | Risco inicial até o SL | Resultado líquido |
|---|---|---:|---|---|---:|---:|
| Volatility 100 | 4822436077 | 1,000 | 00h50min05s a 431,52 | 01h00min11s a 432,92 | US$ 3,15 | −US$ 1,40 |
| Volatility 75 | 4822442669 | 0,112 | 01h07min07s a 38.882,24 | 01h17min02s a 39.101,29 | US$ 24,36 | −US$ 24,53 |
| Boom 1000 | Sem entrada | — | — | — | — | US$ 0,00 |

Saldo de US$ 9.762,05 para US$ 9.736,12. Perda e drawdown de saldo realizado de US$ 25,93 (0,266%). A queda de patrimônio intraposição pode diferir. Os dois fechamentos foram negativos. Comissão, taxa e swap zerados. O spread já está nos preços executados. Usando os spreads das barras M1 de entrada e saída e metade de cada lado, o custo aproximado é US$ 0,21 no V100 e US$ 1,73 no V75. Não descontar novamente. O V75 saiu 1,59 acima do stop de 39.099,70, cerca de US$ 0,18 além do preço planejado, antes dos arredondamentos.

## Decisões e proteção

As duas vendas vieram da regra técnica VOL_REVERSAL. O código de entrada passa direção da IA ausente e confiança fixa de 0,5. Os cinco supervisores adaptativos de BTC, ouro e Forex não decidem essas entradas. O Risk Wall aprovou as duas ordens e reconheceu uma perda anterior no segundo envio. O gestor registrou os dois resultados. O primeiro ciclo mostrou M5 atrasado às 00h49 e não gerou ordem. Não houve novo aviso de atraso a partir das 00h50. Convém bloquear a avaliação até a primeira sincronização confirmada.

O motor usa a vela em formação. Reconstituição com 300 fechamentos M5 da Deriv anteriores a cada entrada, MACD 12/26/9 com médias exponenciais e RSI de sete períodos. A vela fechada depois da entrada serve apenas para diagnóstico. A decisão do motor foi conferida nos registros da VPS.

* V100 teve histograma fechado em alta de +0,8846 para +0,8915. Na abertura da vela seguinte o motor observou queda ainda acima de zero e vendeu com RSI 81. A regra de sinal negativo do histograma vale só para o V75. Com essa exigência, a venda do V100 seria barrada naquele instante. O melhor lucro amostrado foi US$ 0,06. A saída de emergência aos 606 segundos limitou a perda a US$ 1,40. O H1 bloqueou novas tentativas de venda.
* V75 teve histograma fechado de +13,16 às 01h05. O cruzamento negativo apareceu durante a vela das 01h05 às 01h10 e passou pelo filtro já ativo. Às 01h10 o histograma fechou em −5,79. Usar só velas fechadas adiaria o sinal e ainda permitiria uma venda posterior. Aguardar o fechamento por si só não resolve o caso.
* Boom 1000 teve 41 avaliações bloqueadas por ADX abaixo de 14 a partir das 00h50. São reavaliações de mercado, não 41 operações independentes. Manter o limiar durante a avaliação.

## V75 e devolução do lucro

O monitor registrou US$ 7,77 de lucro às 01h09min20s (46% do ATR indicado pelo gestor), US$ 1,25 às 01h09min50s e −US$ 13,12 às 01h13min09s. O melhor preço de recompra estimado pela mínima M1 mais spread foi 38.800,95 (38.785,52 + 15,43), ganho de 81,29 em preço ou cerca de US$ 9,10. A mínima da barra pode não coincidir com a amostragem do monitor.

A primeira faixa de proteção específica exige mais de 0,5 ATR da entrada. O MT5 retornou distância mínima de stop de 10.770 pontos de 0,01, ou 107,70 em preço. Se essa especificação era a mesma durante a operação, nem a melhor excursão estimada permitiria mover o SL até a entrada. Não houve tentativa rejeitada de ajuste registrada. O gestor observa a posição a cada poucos segundos, mas a avaliação de saída antecipada por prejuízo nos sintéticos aguarda 600 segundos. O V75 fechou em 595 segundos, com o último registro de perda ainda em espera.

## Experimentos propostos, sem mudança na demo

1. Reproduzir a regra atual e comparar com entradas apenas em M5 fechado, impedindo uso de histórico atrasado. Separar o V100 com histograma confirmado na direção.
2. No V75, testar uma saída pelo motor ao devolver 50% do pico após atingir 0,25R, mantendo o SL do servidor. R é o risco monetário inicial até o stop. Com os registros discretos do gestor, 0,25R equivale a US$ 6,09 e foi ultrapassado às 01h08min39s. Após o pico de US$ 7,77 o primeiro registro abaixo da metade foi US$ 1,25 às 01h09min50s. Esse é um gatilho ilustrativo, sem garantia de execução ou lucro. O V100 não acionou essa regra.
3. Separadamente testar revisão de prejuízo a partir de 180 segundos com dois sinais adversos e o limite atual de 600 segundos como controle. Comparar também o risco financeiro entre índices. O risco inicial do V75 foi 7,7 vezes o do V100.
4. Validar em fins de semana independentes com spread, desvio de execução, lote mínimo, distância de stop e simulação intrabar. Medir líquido, drawdown, perdas reduzidas e ganhos interrompidos. Duas vendas são insuficientes para escolher parâmetros.

Referências locais em [sessão anterior](2026-12-14-comparacao-demo-sinteticos.md) e [teste do filtro MACD no V75](2026-12-14-volatility-fim-de-semana.md).
