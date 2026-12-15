# Forex | Previsão de rentabilidade líquida das entradas

Estudo local de 15 de dezembro de 2026. Treino de agosto a outubro, validação de 2 a 30 de novembro de 2026 em UTC. A Deriv Demo permaneceu com a versão anterior. Os testes rodaram em um simulador sem acesso a ordens.

## Decisão

Manter os novos modelos fora da demo. A previsão de lucro líquido reduziu a perda de US$ 92,77 para US$ 32,11 em relação à regra mista, mas reduziu a quantidade de operações de 121 para 42. A perda por operação ficou perto de US$ 0,77 nos dois casos. A segunda regra, ponderando a probabilidade de lucro pelo ganho e perda médios, perdeu US$ 41,40 em 40 operações.

A previsão anterior de 30 minutos ganhou US$ 15,32 em seis operações e reteve US$ 7,51 sem a melhor delas. Com custos altos não houve operações. Em [outubro](2026-12-15-forex-entradas-outubro.md), o mesmo filtro perdeu US$ 22,44 em 11 operações. Somar os dois testes mensais independentes dá uma perda de US$ 7,12 em 17 operações, com pouca evidência de estabilidade.

## Comparação

Resultados simulados em dólares, capital de referência de US$ 10.000 e 0,10 lote. O lucro líquido já inclui os custos. DD é o drawdown máximo da curva marcada a mercado por minuto. A carteira usa horários sincronizados e a exposição compartilhada entre EURUSD e GBPUSD. O traço indica média indefinida por falta de operações.

- **Atual** aproxima a regra da VPS com a primeira cotação da vela M5 em formação.
- **Mista** usa entradas M15 para EURUSD e GBPUSD e M5 para USDJPY. Exige velas fechadas, ausência de voto neural contrário e spread de até 20% da distância ao stop. Limita a uma posição na mesma direção em EURUSD e GBPUSD, com prioridade do EURUSD em empate. O USDJPY mantém a saída adicional via XGBoost treinada em junho e julho.
- **30 min** acrescenta à mista o modelo anterior treinado em agosto e setembro, com pesos congelados. Aceita a entrada se o deslocamento previsto a favor da posição exceder os custos estimados.
- **Líquido** acrescenta à mista um regressor XGBoost que estima o resultado líquido em dólares. Libera apenas previsões positivas.
- **Probabilidade** acrescenta à mista um classificador XGBoost que estima a probabilidade de lucro. A regra pondera a média dos ganhos por essa probabilidade e a média dos resultados não positivos pelo complemento. A entrada exige expectativa positiva.

### Custos calibrados

| Regra | Par | Operações | Ganhos | Custos | Líquido | Média | DD máx. |
|---|---|---:|---:|---:|---:|---:|---:|
| Atual | EURUSD | 77 | 36 | 80,71 | −113,46 | −1,47 | 120,46 |
| Atual | GBPUSD | 84 | 35 | 99,75 | −154,40 | −1,84 | 168,00 |
| Atual | USDJPY | 143 | 54 | 98,01 | −202,80 | −1,42 | 212,38 |
| Atual | **Carteira** | 304 | 125 | 278,47 | −470,66 | −1,55 | 477,88 |
| Mista | EURUSD | 25 | 13 | 22,60 | −36,70 | −1,47 | 47,60 |
| Mista | GBPUSD | 15 | 7 | 17,70 | 4,40 | 0,29 | 12,20 |
| Mista | USDJPY | 81 | 34 | 50,83 | −60,47 | −0,75 | 71,93 |
| Mista | **Carteira** | 121 | 54 | 91,13 | −92,77 | −0,77 | 110,75 |
| 30 min | EURUSD | 1 | 1 | 1,05 | 2,70 | 2,70 | 2,70 |
| 30 min | GBPUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| 30 min | USDJPY | 5 | 3 | 2,83 | 12,62 | 2,52 | 7,02 |
| 30 min | **Carteira** | 6 | 4 | 3,88 | 15,32 | 2,55 | 7,02 |
| Líquido | EURUSD | 9 | 6 | 8,25 | −17,30 | −1,92 | 26,40 |
| Líquido | GBPUSD | 2 | 1 | 2,65 | −1,80 | −0,90 | 5,50 |
| Líquido | USDJPY | 31 | 13 | 17,81 | −13,01 | −0,42 | 38,31 |
| Líquido | **Carteira** | 42 | 20 | 28,71 | −32,11 | −0,77 | 47,06 |
| Probabilidade | EURUSD | 9 | 5 | 8,20 | −8,80 | −0,98 | 15,30 |
| Probabilidade | GBPUSD | 4 | 2 | 4,90 | −14,30 | −3,58 | 18,00 |
| Probabilidade | USDJPY | 27 | 11 | 15,47 | −18,30 | −0,68 | 30,41 |
| Probabilidade | **Carteira** | 40 | 18 | 28,57 | −41,40 | −1,03 | 46,10 |

### Custos altos

| Regra | Par | Operações | Ganhos | Custos | Líquido | Média | DD máx. |
|---|---|---:|---:|---:|---:|---:|---:|
| Atual | EURUSD | 75 | 28 | 192,21 | −231,16 | −3,08 | 236,06 |
| Atual | GBPUSD | 79 | 30 | 220,10 | −244,50 | −3,10 | 259,10 |
| Atual | USDJPY | 138 | 50 | 257,32 | −332,92 | −2,41 | 341,11 |
| Atual | **Carteira** | 292 | 108 | 669,63 | −808,59 | −2,77 | 810,36 |
| Mista | EURUSD | 17 | 6 | 40,35 | −55,70 | −3,28 | 61,10 |
| Mista | GBPUSD | 11 | 6 | 30,30 | 5,20 | 0,47 | 18,30 |
| Mista | USDJPY | 53 | 21 | 95,21 | −102,67 | −1,94 | 109,85 |
| Mista | **Carteira** | 81 | 33 | 165,86 | −153,17 | −1,89 | 160,07 |
| 30 min | EURUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| 30 min | GBPUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| 30 min | USDJPY | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| 30 min | **Carteira** | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| Líquido | EURUSD | 2 | 1 | 4,95 | −3,80 | −1,90 | 7,60 |
| Líquido | GBPUSD | 1 | 0 | 2,40 | −18,10 | −18,10 | 18,10 |
| Líquido | USDJPY | 5 | 2 | 8,97 | −9,36 | −1,87 | 15,70 |
| Líquido | **Carteira** | 8 | 3 | 16,32 | −31,26 | −3,91 | 41,20 |
| Probabilidade | EURUSD | 2 | 2 | 4,75 | 5,20 | 2,60 | 6,50 |
| Probabilidade | GBPUSD | 1 | 0 | 2,40 | −18,10 | −18,10 | 18,10 |
| Probabilidade | USDJPY | 7 | 5 | 12,63 | 5,96 | 0,85 | 9,61 |
| Probabilidade | **Carteira** | 10 | 7 | 19,78 | −6,94 | −0,69 | 23,05 |

## Qualidade das previsões

A comparação abaixo utiliza exatamente as propostas executadas pela mista, inclusive as que seriam rejeitadas. Erro absoluto médio em US$ contra a previsão de zero e erro quadrático médio de probabilidade (Brier) contra a taxa histórica de acerto do par. Em ambas as métricas, menor é melhor. O simulador completo permite que os vetos mudem as propostas seguintes.

| Custos | Par | Erro do modelo | Erro prevendo zero | Brier do modelo | Brier histórico |
|---|---|---:|---:|---:|---:|
| Calibrados | EURUSD | 3,126 | 3,220 | 0,2474 | 0,2646 |
| Calibrados | GBPUSD | 3,662 | 3,867 | 0,2455 | 0,2495 |
| Calibrados | USDJPY | 3,136 | 3,130 | 0,2413 | 0,2436 |
| Calibrados | **Carteira** | 3,199 | 3,240 | 0,2431 | 0,2486 |
| Altos | EURUSD | 4,134 | 4,594 | 0,2119 | 0,2284 |
| Altos | GBPUSD | 4,634 | 4,418 | 0,2929 | 0,2663 |
| Altos | USDJPY | 3,573 | 3,881 | 0,2265 | 0,2400 |
| Altos | **Carteira** | 3,835 | 4,104 | 0,2324 | 0,2412 |

Na base calibrada o filtro de líquido teria barrado 54 das 81 entradas originais de USDJPY, que somaram −US$ 56,10, e 13 das 15 entradas de GBPUSD, que somaram +US$ 6,20. O efeito variou entre os pares. A pequena melhora de previsão na carteira não produziu lucro líquido com os dois novos filtros.

### Alvo antes do stop

Um classificador auxiliar foi treinado em 282 das 322 operações da base calibrada com desfecho observável. Calculamos qual nível original seria tocado primeiro em até 24 horas, sem mover o stop, usando bid nas compras e ask nas vendas. Descartamos horizontes incompletos no fim de cada arquivo e casos sem toque. Esse diagnóstico não altera as operações simuladas.

Em novembro, 114 das 121 operações tinham desfecho observável e 31 atingiriam primeiro o alvo. O Brier foi 0,1964 contra 0,2002 com a frequência histórica. Das 121 propostas, as 14 com previsão acima de 50% somaram −US$ 7,38 com a gestão efetiva. Esse total é uma seleção retrospectiva das operações da mista, sem simular novas entradas após cada veto.

## Método e limitações

- Para cada cenário de custos, os dois modelos novos foram treinados nos mesmos registros de operações encerradas da mista. A base calibrada tem 322 exemplos, com 135 ganhos e apenas sete saídas diretamente pelo alvo. O estresse tem 235 exemplos. Os cenários se sobrepõem e não devem ser tratados como exemplos independentes. O lucro inclui a gestão de saída, breakeven, trailing, saídas antecipadas e custos. O treino não utiliza campos futuros da posição como variáveis de decisão.
- Cada modelo é conjunto para os três ativos, com indicador de par, direção, spread relativo ao ATR, horário cíclico, momento, tendência, amplitude e atividade nas velas encerradas. São 55 árvores de profundidade 2. A amostra pequena torna incertas as previsões individuais. A regra de probabilidade usa médias históricas por par. As previsões não foram recalibradas em novembro.
- As amostras de agosto e setembro usam a simulação M15 conjunta de euro e libra e a M5 independente de iene. Outubro usa a mista diretamente. Novembro já apareceu em estudos anteriores do projeto, mas não integra o treino destes modelos. A calibração de spread usa dados posteriores ao mês simulado.
- Foram lidas 12.095.614 cotações de novembro da Deriv. Stops e alvos foram verificados a cada cotação. A gestão foi recalculada por minuto, com reanálise neural no M5. O drawdown pode omitir quedas intraminuto e o teste não reproduz latência ou rejeições da corretora.
- O cenário calibrado acrescenta 4 pontos ao spread histórico de EURUSD e GBPUSD e 6 ao de USDJPY, usando 26 observações de dezembro. A comissão explícita e a derrapagem são zero. No estresse o spread calibrado aumenta em 50%, arredondado para fora, com derrapagem de dois pontos por execução a mercado e US$ 6 por lote de ida e volta. A estimativa dos custos inclui metade do spread de cada ponta, derrapagem, comissão e swap líquido. Os custos e os pesos treinados para cada cenário podem mudar as entradas.

## Reprodução

[Métricas e curvas diárias](forex-liquido-novembro-2026.json). São necessários os dados locais das etapas anteriores e as velas com aquecimento e ticks de novembro em `../oracle-backtest-data/forex-liquido-novembro`. O relatório HTML também pode ser gerado diretamente com o JSON versionado.

```powershell
python docs/backtests/forex_timeframes.py predict nov
python docs/backtests/forex_timeframes.py baseline nov
python docs/backtests/forex_net.py
python docs/backtests/forex_net_replay.py
python docs/backtests/forex_net_barriers.py
python docs/backtests/forex_net_results.py
python docs/backtests/forex_entry_report.py ../oracle-backtest-data/forex-liquido-novembro/metrics.json
```
