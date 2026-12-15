# Forex | Seleção de estratégias por regime de mercado

Estudo local de 15 de dezembro de 2026 na Deriv Demo. Nenhuma ordem foi enviada pelo teste. Os modelos experimentais ficam fora do servidor.

## Decisão

Manter as variantes fora da demo. A IA perdeu US$ 48,00 em 96 operações, contra US$ 490,72 em 415 operações pelas regras fixas e US$ 109,20 em 175 pela mista. Na comparação com a mista, o custo caiu US$ 65,20 e o líquido melhorou US$ 61,20. Mantidos os mesmos negócios, o resultado antes dos custos estimados seria US$ 16,65 na IA e US$ 20,65 na mista. Não é uma simulação sem spread.

A IA acertou 53 de 96 operações (55,2%). Cada acerto rendeu em média US$ 3,25 e cada perda custou US$ 5,12. O fator de lucro foi 0,78. Em 13 das 96 entradas havia mais de um sinal técnico. Nas outras 83, o modelo só podia aceitar ou recusar a única estratégia disponível. O GBPUSD ganhou US$ 3,40 em 12 operações e perdeu US$ 5,20 ao excluir o melhor dia. No estresse, a IA executou apenas oito operações, todas de rompimento. O próximo teste deve isolar o tamanho das perdas, mantendo as entradas de referência fixas.

## Método

Foram simuladas operações de EURUSD e GBPUSD em M15 e USDJPY em M5. A referência atual usa M5 nos três pares e aproxima a entrada na vela em formação pelo primeiro preço. A segunda referência é a [regra mista estudada em novembro](2026-12-15-forex-liquido-novembro.md), que decide com velas fechadas, veto neural e critérios técnicos de entrada.

Nas cinco variantes de pesquisa, a entrada passa a depender dos sinais abaixo em barras encerradas. O veto neural de entrada, os filtros anteriores de MACD e de qualidade e a adaptação do stop e alvo pelo sinal anterior são substituídos. Por isso, o efeito isolado da IA deve ser avaliado em relação à seleção por regras e às estratégias independentes.

- **Rompimento** exige o primeiro fechamento acima da máxima ou abaixo da mínima das 20 velas precedentes.
- **Reversão** exige o retorno de fora da banda de dois desvios em 20 barras, com movimento do fechamento na direção da volta.
- **Pullback** exige toque na média exponencial de 12 e fechamento a favor da tendência, com a média de 36 inclinada na mesma direção.
- **Regras** usa a razão entre o deslocamento absoluto em 12 barras e o caminho total percorrido. Considera tendência quando essa razão alcança 0,30 e a separação entre médias atinge 0,60 ATR. Nessa situação busca rompimento e depois pullback na direção das médias. Em lateralização, com razão até 0,20 e separação abaixo de 0,60 ATR, considera a reversão. Na transição não opera.
- **IA** usa um XGBoost local para pontuar cada sinal existente, com identificação da estratégia, do par e do regime, distância entre médias, momento, volatilidade, horário, direção e spread. Escolhe a maior previsão positiva de resultado líquido ou fica de fora. Em empate segue a ordem rompimento, reversão e pullback. Não inventa novas direções de operação. Limites de risco e de exposição podem vetar a proposta.

## Treino e execução

O treino usa 3.562 operações simuladas de agosto a outubro de 2026 em 3.469 combinações distintas de ativo e instante. Foram 1.093 rompimentos, 838 reversões e 1.631 pullbacks. Os exemplos podem se sobrepor e não são observações independentes. Um único regressor de 80 árvores com profundidade máxima 3 foi ajustado aos cenários calibrados e congelado antes da avaliação. O estresse utiliza os mesmos pesos.

O alvo de treino soma ao líquido da operação encerrada uma estimativa de custo na entrada. Para calcular a expectativa líquida, o modelo desconta a estimativa do cenário em avaliação, baseada no spread atual, na derrapagem e na comissão. Essa aproximação usa a última cotação M1 encerrada para conversão em ienes. A apuração final usa os preços simulados da operação e inclui os custos uma só vez.

O stop inicial das variantes novas é de 1,8 ATR e o alvo de 2,625 ATR antes dos arredondamentos e mínimos da corretora. Valem o teto de spread de 20% da distância ao stop, o intervalo do motor após as entradas e o limite de uma posição por direção compartilhado entre euro e libra. Posições já abertas conservam o acompanhamento por minuto, breakeven, trailing, reanálise M5 e saídas antecipadas. O USDJPY conserva o modelo de saída de junho e julho. As proteções podem atuar em intervalos diferentes na VPS. Os testes não medem execução em conta real.

Os dados de validação cobrem 2 a 30 de novembro e 1 a 14 de dezembro de 2026 em UTC, com 17.391.212 cotações históricas. Cada período começou sem posições, com US$ 10.000 e ordens de 0,10 lote. A curva agregada carrega o resultado financeiro de novembro. Os stops e alvos são verificados por cotação. O drawdown máximo é calculado sobre o patrimônio conjunto a cada minuto e pode omitir oscilações mais curtas. Novembro já tinha sido usado em outros estudos, sem entrar no treino deste seletor.

Na base calibrada, foram acrescentados 4 pontos de spread em EURUSD e GBPUSD e 6 pontos em USDJPY conforme 26 observações de dezembro. Essa calibração retrospectiva limita a interpretação fora da amostra. Comissão explícita e derrapagem são zero. No estresse, o spread calibrado sobe 50% com arredondamento para fora, mais dois pontos por execução a mercado e US$ 6 por lote de ida e volta. O custo soma metade do spread de cada ponta, comissão, derrapagem e swap líquido. As operações podem variar entre cenários.

## Carteira Forex

Valores em dólares. O líquido já inclui custos. DD é a queda máxima desde o pico anterior. O resultado sem o melhor dia subtrai a maior variação diária do patrimônio em UTC, mantendo as demais operações. Totais podem diferir um centavo das parcelas arredondadas.

| Custos | Regra | Operações | Custos (US$) | Nov. | Dez. | Líquido | Média | DD máx. | Sem melhor dia |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Calibrados | Atual | 447 | 418,34 | −470,66 | −29,20 | −499,86 | −1,12 | 572,32 | −550,39 |
| Calibrados | Mista | 175 | 129,85 | −92,77 | −16,44 | −109,20 | −0,62 | 124,02 | −132,57 |
| Calibrados | Rompimento | 551 | 415,22 | −239,33 | −243,55 | −482,88 | −0,88 | 508,07 | −504,14 |
| Calibrados | Reversão | 420 | 311,48 | −307,23 | −57,52 | −364,75 | −0,87 | 370,69 | −379,23 |
| Calibrados | Pullback | 794 | 715,77 | −812,33 | −240,43 | −1052,76 | −1,33 | 1070,00 | −1052,78 |
| Calibrados | Regras | 415 | 353,97 | −306,61 | −184,11 | −490,72 | −1,18 | 501,23 | −516,55 |
| Calibrados | IA | 96 | 64,65 | −33,12 | −14,88 | −48,00 | −0,50 | 73,21 | −62,47 |
| Altos | Atual | 431 | 1010,63 | −808,59 | −206,65 | −1015,24 | −2,36 | 1024,62 | −1052,73 |
| Altos | Mista | 111 | 231,81 | −153,17 | −72,77 | −225,94 | −2,04 | 233,56 | −240,31 |
| Altos | Rompimento | 363 | 787,11 | −579,87 | −285,50 | −865,37 | −2,38 | 883,33 | −874,61 |
| Altos | Reversão | 261 | 548,36 | −464,85 | −166,58 | −631,42 | −2,42 | 632,22 | −635,13 |
| Altos | Pullback | 485 | 1106,44 | −1002,68 | −369,58 | −1372,25 | −2,83 | 1373,38 | −1372,25 |
| Altos | Regras | 274 | 600,12 | −481,39 | −217,20 | −698,60 | −2,55 | 703,82 | −706,00 |
| Altos | IA | 8 | 15,54 | 1,12 | −14,56 | −13,44 | −1,68 | 23,57 | −17,41 |

## Resultado por par

| Custos | Regra | Par | Nº | Acertos | Custos (US$) | Líquido | DD máx. |
|---|---|---|---:|---:|---:|---:|---:|
| Calibrados | Atual | EURUSD | 110 | 55 | 111,21 | −66,76 | 128,66 |
| Calibrados | Atual | GBPUSD | 134 | 55 | 172,51 | −235,71 | 252,51 |
| Calibrados | Atual | USDJPY | 203 | 84 | 134,62 | −197,38 | 232,23 |
| Calibrados | Mista | EURUSD | 34 | 16 | 30,75 | −55,20 | 63,40 |
| Calibrados | Mista | GBPUSD | 26 | 9 | 29,25 | −24,30 | 44,90 |
| Calibrados | Mista | USDJPY | 115 | 57 | 69,85 | −29,70 | 76,81 |
| Calibrados | Rompimento | EURUSD | 140 | 80 | 138,48 | −59,73 | 109,13 |
| Calibrados | Rompimento | GBPUSD | 80 | 38 | 87,85 | −159,40 | 171,20 |
| Calibrados | Rompimento | USDJPY | 331 | 143 | 188,90 | −263,75 | 267,70 |
| Calibrados | Reversão | EURUSD | 116 | 39 | 108,44 | −132,34 | 147,74 |
| Calibrados | Reversão | GBPUSD | 47 | 16 | 52,60 | −85,50 | 92,00 |
| Calibrados | Reversão | USDJPY | 257 | 110 | 150,44 | −146,91 | 162,32 |
| Calibrados | Pullback | EURUSD | 211 | 95 | 236,52 | −275,27 | 281,27 |
| Calibrados | Pullback | GBPUSD | 147 | 61 | 210,26 | −360,46 | 376,26 |
| Calibrados | Pullback | USDJPY | 436 | 162 | 268,99 | −417,03 | 461,48 |
| Calibrados | Regras | EURUSD | 103 | 48 | 116,27 | −95,97 | 99,07 |
| Calibrados | Regras | GBPUSD | 74 | 32 | 92,03 | −152,28 | 173,08 |
| Calibrados | Regras | USDJPY | 238 | 94 | 145,67 | −242,47 | 266,38 |
| Calibrados | IA | EURUSD | 12 | 5 | 10,80 | −21,80 | 34,50 |
| Calibrados | IA | GBPUSD | 12 | 9 | 13,05 | 3,40 | 24,60 |
| Calibrados | IA | USDJPY | 72 | 39 | 40,80 | −29,60 | 43,78 |
| Altos | Atual | EURUSD | 108 | 46 | 272,31 | −229,36 | 254,16 |
| Altos | Atual | GBPUSD | 127 | 47 | 376,41 | −402,31 | 402,31 |
| Altos | Atual | USDJPY | 196 | 78 | 361,91 | −383,57 | 395,81 |
| Altos | Mista | EURUSD | 26 | 10 | 61,75 | −76,30 | 79,20 |
| Altos | Mista | GBPUSD | 19 | 7 | 51,70 | −42,90 | 60,70 |
| Altos | Mista | USDJPY | 66 | 29 | 118,36 | −106,74 | 126,41 |
| Altos | Rompimento | EURUSD | 104 | 49 | 262,36 | −250,56 | 277,76 |
| Altos | Rompimento | GBPUSD | 63 | 27 | 172,10 | −214,40 | 226,50 |
| Altos | Rompimento | USDJPY | 196 | 84 | 352,65 | −400,41 | 412,34 |
| Altos | Reversão | EURUSD | 76 | 21 | 179,55 | −182,40 | 194,60 |
| Altos | Reversão | GBPUSD | 35 | 9 | 92,95 | −111,00 | 114,80 |
| Altos | Reversão | USDJPY | 150 | 37 | 275,86 | −338,02 | 343,07 |
| Altos | Pullback | EURUSD | 126 | 48 | 325,00 | −376,00 | 377,90 |
| Altos | Pullback | GBPUSD | 103 | 38 | 309,00 | −423,95 | 431,15 |
| Altos | Pullback | USDJPY | 256 | 85 | 472,44 | −572,30 | 575,19 |
| Altos | Regras | EURUSD | 78 | 30 | 184,80 | −192,30 | 192,30 |
| Altos | Regras | GBPUSD | 57 | 21 | 155,10 | −165,80 | 200,90 |
| Altos | Regras | USDJPY | 139 | 47 | 260,22 | −340,50 | 347,55 |
| Altos | IA | EURUSD | 1 | 0 | 2,20 | −14,90 | 16,30 |
| Altos | IA | GBPUSD | 1 | 1 | 2,60 | 2,60 | 6,60 |
| Altos | IA | USDJPY | 6 | 3 | 10,74 | −1,14 | 14,88 |

## Seleção de sinais

| Custos | Seletor | Estratégia | Nº | Líquido |
|---|---|---|---:|---:|
| Calibrados | Regras | Rompimento | 242 | −225,15 |
| Calibrados | Regras | Reversão | 55 | −79,50 |
| Calibrados | Regras | Pullback | 118 | −186,07 |
| Calibrados | IA | Rompimento | 78 | −31,69 |
| Calibrados | IA | Reversão | 8 | −19,34 |
| Calibrados | IA | Pullback | 10 | 3,03 |
| Altos | Regras | Rompimento | 159 | −336,67 |
| Altos | Regras | Reversão | 39 | −122,41 |
| Altos | Regras | Pullback | 76 | −239,52 |
| Altos | IA | Rompimento | 8 | −13,44 |

## Reprodução

[Métricas e curvas diárias](forex-orquestrador-2026.json). Os dados históricos e os modelos ficam nas pastas privadas da [validação de novembro](2026-12-15-forex-liquido-novembro.md), com os dados de dezembro em `../oracle-backtest-data/forex-regime-dezembro`. Os comandos partem da raiz do projeto.

```powershell
python docs/backtests/forex_timeframes.py predict dec
python docs/backtests/forex_timeframes.py baseline dec
python docs/backtests/forex_router.py aug sep oct
python docs/backtests/forex_router_fit.py
python docs/backtests/forex_router.py nov dec router
python docs/backtests/forex_router_results.py
python docs/backtests/forex_router_report.py ../oracle-backtest-data/forex-orquestrador-20261215/metrics.json
```

O último comando também aceita o arquivo agregado versionado para gerar o painel sem histórico privado ou acesso ao MT5.
