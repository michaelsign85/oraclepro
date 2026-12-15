# LSTM e regras técnicas do Volatility 75 e 100

O último treino de sintéticos iniciado no painel foi para o Boom 1000. A VPS ficou sem memória antes de gravar o candidato e o controle do painel confirma a falha. O candidato local do Boom foi recuperado e avaliado com o histórico dos dois Volatility. O motor da VPS usa as regras técnicas de entrada dos sintéticos. [Registro do treino do Boom](2026-12-12-treino-boom-1000.md)

## Resultado na demo

Entre a reativação dos Volatility às 13h08 e a consulta às 14h12 de 13 de dezembro de 2026, horário de Manaus, o MT5 registrou quatro posições técnicas fechadas. As quatro terminaram com lucro. O líquido foi de **US$ 11,57**, sendo **US$ 5,07** no Volatility 75 e **US$ 6,50** no Volatility 100. A consulta encontrou zero posições abertas nesses índices. O Boom 1000 ficou sem entradas no intervalo.

## Replay histórico

O histórico da Deriv Demo cobre 27 de novembro a 4 de dezembro, em UTC e com fim exclusivo. O replay usa os preços M1 para entradas e saídas, velas M5 fechadas para o modelo e custos iguais nas duas variantes. O cenário base inclui spread, derrapagem adversa e swap estimado. O estresse aumenta spread e derrapagem e inclui comissão simulada. As duas versões começam com US$ 10.000 de saldo por índice. O período já foi utilizado em pesquisas anteriores.

O modelo do Boom atribuiu os 4.032 exemplos da soma dos dois índices à classe abaixo do corte de alta. O alvo do treino original é uma alta acima do custo estimado. Essa classe também inclui movimentos de baixa amplitude. Foram treinados dois LSTM específicos, um para cada índice, com cerca de 2.180 amostras anteriores ao período avaliado. A avaliação balanceada da direção foi de **50,92%** no Volatility 75 e **51,62%** no Volatility 100, diante de 50% na referência constante.

O filtro experimental veta uma proposta técnica apenas com previsão fortemente contrária, usando cortes fixos de 0,40 e 0,60 na pontuação de alta. Nenhum dos candidatos específicos atingiu esses cortes no período de avaliação. O replay mede a adição desse veto. A lógica legada de bônus de confiança por concordância fica fora desta comparação.

| Índice e custos | Operações, técnica / técnica + LSTM | Líquido em ambas | Drawdown em ambas |
| --- | ---: | ---: | ---: |
| Volatility 75, base | 145 / 145 | −US$ 469,33 | US$ 517,11 |
| Volatility 75, estresse | 40 / 40 | −US$ 116,71 | US$ 167,02 |
| Volatility 100, base | 52 / 52 | −US$ 25,52 | US$ 34,29 |
| Volatility 100, estresse | 0 / 0 | US$ 0,00 | US$ 0,00 |

A amostra da demo e o replay são janelas distintas. Os candidatos permanecem locais e o backtest não abriu ordens. Os pesos, hashes e métricas estão em `.quantlab/volatility-lstm-study/`. O candidato do Boom salvo em Keras 3.16 foi carregado no ambiente local dessa versão.
