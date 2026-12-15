# Forex | Validação do XGBoost de entrada em outubro de 2026

Experimento local de 15 de dezembro de 2026 com a Deriv Demo. A VPS manteve a versão anterior. Os parâmetros foram definidos com dados de agosto e setembro. A comparação cobre 1º de outubro às 00h até 30 de outubro às 20h45 UTC, com o fim exclusivo.

## Decisão

Manter as regras experimentais fora da demo. Na carteira, a regra mista perdeu US$ 48,33 em 115 operações. O filtro de entrada por XGBoost reduziu a perda para US$ 22,44 em 11 operações. A perda média aumentou de US$ 0,42 para US$ 2,04. O menor drawdown ocorreu com exposição muito menor. O dólar iene teve perda de US$ 37,14 em apenas seis entradas. O filtro evitou totalmente a libra, que tinha resultado líquido positivo. Sob estresse, a regra com XGBoost ficou sem operações.

O bloqueio de horário também não foi consistente. Com custos calibrados, o EURUSD voltou a ganhar justamente no período que mais perdeu no treino. No GBPUSD a faixa ruim se repetiu, mas foram apenas sete entradas em outubro nesse intervalo. Com o bloqueio, o GBPUSD ganhou US$ 26,00 na base e US$ 20,10 no estresse. Sem a melhor operação do estresse, a soma das demais ficou em −US$ 6,40. Não há base para restringir a operação dos três pares por esse resultado.

A próxima hipótese é treinar o filtro com o resultado líquido das próprias decisões de entrada e saída, verificando a qualidade por operação e a cobertura em outro período. A previsão de deslocamento em 30 minutos pode discordar do resultado com stops móveis e saídas antecipadas.

## Resultados por regra e por par

Valores em dólares com saldo inicial de US$ 10.000 e 0,10 lote. O líquido já inclui os custos. DD é a queda máxima desde o pico anterior do patrimônio, marcado por minuto e agregado no mesmo relógio. A coluna média é o líquido por operação. O traço representa ausência de operações.

- **Atual** aproxima a estratégia da demo pelo primeiro preço da vela M5 em formação.
- **M5 filtrado** aplica em todos os pares as [regras combinadas](2026-12-15-forex-temporalidades.md) com velas fechadas, veto da rede contrária, spread limitado a 20% da distância ao stop, exposição compartilhada entre EURUSD e GBPUSD e saída adicional do USDJPY pelo XGBoost de junho e julho.
- **Mista** aplica as mesmas regras no M15 para EURUSD e GBPUSD e no M5 para USDJPY. Os pesos da rede anterior são fixos.
- **Horário**, **XGBoost** e **Ambos** partem da mista e acrescentam respectivamente o bloqueio horário, a previsão líquida na entrada e as duas condições simultâneas. As decisões subsequentes são recalculadas a cada simulação.

### Custos calibrados

| Regra | Par | Operações | Ganhos | Custos | Líquido | Média | DD máx. |
|---|---|---:|---:|---:|---:|---:|---:|
| Atual | EURUSD | 89 | 43 | 72,25 | −27,20 | −0,31 | 69,70 |
| Atual | GBPUSD | 83 | 38 | 73,30 | −78,90 | −0,95 | 113,10 |
| Atual | USDJPY | 155 | 60 | 130,33 | −179,25 | −1,16 | 216,64 |
| Atual | **Carteira** | 327 | 141 | 275,88 | −285,35 | −0,87 | 367,24 |
| M5 filtrado | EURUSD | 36 | 18 | 26,50 | 3,20 | 0,09 | 28,60 |
| M5 filtrado | GBPUSD | 34 | 18 | 27,35 | −46,00 | −1,35 | 65,70 |
| M5 filtrado | USDJPY | 57 | 20 | 36,25 | −59,43 | −1,04 | 92,53 |
| M5 filtrado | **Carteira** | 127 | 56 | 90,10 | −102,23 | −0,81 | 137,83 |
| Mista | EURUSD | 36 | 16 | 26,75 | −0,80 | −0,02 | 44,70 |
| Mista | GBPUSD | 22 | 12 | 18,70 | 11,90 | 0,54 | 32,10 |
| Mista | USDJPY | 57 | 20 | 36,25 | −59,43 | −1,04 | 92,53 |
| Mista | **Carteira** | 115 | 48 | 81,70 | −48,33 | −0,42 | 100,25 |
| Horário | EURUSD | 22 | 9 | 16,50 | −22,00 | −1,00 | 27,30 |
| Horário | GBPUSD | 16 | 10 | 13,90 | 26,00 | 1,63 | 24,50 |
| Horário | USDJPY | 49 | 17 | 31,43 | −65,25 | −1,33 | 86,51 |
| Horário | **Carteira** | 87 | 36 | 61,83 | −61,25 | −0,70 | 112,18 |
| XGBoost | EURUSD | 5 | 3 | 3,90 | 14,70 | 2,94 | 6,10 |
| XGBoost | GBPUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| XGBoost | USDJPY | 6 | 1 | 3,94 | −37,14 | −6,19 | 46,03 |
| XGBoost | **Carteira** | 11 | 4 | 7,84 | −22,44 | −2,04 | 38,13 |
| Ambos | EURUSD | 3 | 1 | 2,20 | −3,70 | −1,23 | 8,50 |
| Ambos | GBPUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| Ambos | USDJPY | 6 | 1 | 3,94 | −37,14 | −6,19 | 46,03 |
| Ambos | **Carteira** | 9 | 2 | 6,14 | −40,84 | −4,54 | 49,73 |

### Estresse

| Regra | Par | Operações | Ganhos | Custos | Líquido | Média | DD máx. |
|---|---|---:|---:|---:|---:|---:|---:|
| Atual | EURUSD | 87 | 28 | 197,20 | −183,90 | −2,11 | 227,00 |
| Atual | GBPUSD | 82 | 33 | 196,60 | −195,40 | −2,38 | 226,30 |
| Atual | USDJPY | 147 | 53 | 298,75 | −309,36 | −2,10 | 345,59 |
| Atual | **Carteira** | 316 | 114 | 692,55 | −688,66 | −2,18 | 772,69 |
| M5 filtrado | EURUSD | 23 | 12 | 48,15 | −14,10 | −0,61 | 27,40 |
| M5 filtrado | GBPUSD | 22 | 7 | 50,55 | −94,30 | −4,29 | 101,00 |
| M5 filtrado | USDJPY | 38 | 14 | 70,68 | −83,80 | −2,21 | 110,96 |
| M5 filtrado | **Carteira** | 83 | 33 | 169,38 | −192,20 | −2,32 | 216,56 |
| Mista | EURUSD | 33 | 13 | 71,30 | −22,40 | −0,68 | 44,20 |
| Mista | GBPUSD | 23 | 11 | 53,75 | −8,50 | −0,37 | 44,20 |
| Mista | USDJPY | 38 | 14 | 70,68 | −83,80 | −2,21 | 110,96 |
| Mista | **Carteira** | 94 | 38 | 195,73 | −114,70 | −1,22 | 170,50 |
| Horário | EURUSD | 21 | 7 | 45,65 | −45,60 | −2,17 | 45,60 |
| Horário | GBPUSD | 17 | 10 | 40,30 | 20,10 | 1,18 | 32,10 |
| Horário | USDJPY | 34 | 13 | 63,47 | −77,05 | −2,27 | 93,23 |
| Horário | **Carteira** | 72 | 30 | 149,42 | −102,55 | −1,42 | 158,67 |
| XGBoost | EURUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| XGBoost | GBPUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| XGBoost | USDJPY | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| XGBoost | **Carteira** | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| Ambos | EURUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| Ambos | GBPUSD | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| Ambos | USDJPY | 0 | 0 | 0,00 | 0,00 | — | 0,00 |
| Ambos | **Carteira** | 0 | 0 | 0,00 | 0,00 | — | 0,00 |

## Qualidade da previsão isolada

Cada modelo usa os últimos candles completos do seu par. O alvo é o deslocamento do preço médio entre bid e ask em 30 minutos, em ATR de 14 barras e limitado entre −4 e +4 ATR durante o treino. Para os erros abaixo foi usado o deslocamento observado sem truncamento. O comparador simples prevê deslocamento zero. Valores de erro em pontos do MT5. A direção ignora preços inalterados.

| Par | Treino | Teste | Acerto de direção | Erro absoluto médio | Erro prevendo zero |
|---|---:|---:|---:|---:|---:|
| EURUSD | 4038 | 1605 | 50,63% | 41,04 | 40,55 |
| GBPUSD | 4036 | 1599 | 47,53% | 43,85 | 43,19 |
| USDJPY | 12093 | 4829 | 52,07% | 61,69 | 61,63 |

O erro absoluto médio foi maior que o da previsão de deslocamento zero nos três pares. O acerto de direção isolado não captou a magnitude dos erros.

Os horizontes de previsão se sobrepõem. A métrica considera todas as velas elegíveis dentro da sessão configurada, mesmo sem sinal técnico de negociação. O número de exemplos não corresponde ao de operações independentes.

## Horários por par

A faixa excluída tem a pior média líquida negativa entre as que somaram ao menos oito operações no período de desenvolvimento, considerando cada par na temporalidade escolhida antes do novo veto e antes de sincronizar temporalidades diferentes. Horários de Manaus, com limite final exclusivo. A sessão permite entradas das 09h05 às 03h55. Cada célula contém o resultado líquido em US$ e a contagem de operações.

| Par | Período | 00h–04h | 09h–13h | 13h–17h | 17h–24h | Faixa bloqueada |
|---|---|---:|---:|---:|---:|---|
| EURUSD | Ago. e set. | −15,40 (14) | −31,00 (16) | −11,30 (12) | −3,10 (10) | 09h–13h |
| EURUSD | Outubro | 4,70 (9) | 18,40 (15) | −17,80 (7) | −6,10 (5) | 09h–13h |
| GBPUSD | Ago. e set. | 5,50 (14) | 6,70 (15) | −29,50 (12) | −11,40 (5) | 13h–17h |
| GBPUSD | Outubro | 10,80 (5) | 14,80 (7) | −5,10 (7) | −8,60 (3) | 13h–17h |
| USDJPY | Ago. e set. | −25,26 (25) | 15,26 (34) | −23,32 (11) | 16,99 (39) | 13h–17h |
| USDJPY | Outubro | 18,62 (15) | −38,69 (12) | 1,70 (10) | −41,06 (20) | 13h–17h |

A tabela de outubro usa as entradas da regra mista sem nenhum dos novos filtros. As simulações com vetos alteram a exposição, os intervalos e as entradas seguintes. Por isso o resultado de um veto não equivale a subtrair o resultado das operações barradas.

## Execução e limites

- O XGBoost de entrada foi ajustado separadamente em cada par, com 80 árvores, profundidade 3 e semente 731. São 13 variáveis de retornos, médias, amplitude e atividade. O horário não é variável de entrada. As amostras com lacunas na janela futura ou com alvo no período seguinte são descartadas. As últimas cotações usadas como alvos precedem outubro. Outubro já apareceu em outro estudo do projeto. Seus pesos não foram reaproveitados.
- O modelo só libera uma proposta da estratégia se o deslocamento previsto na direção do sinal superar o spread observado, a comissão e a derrapagem previstas. A previsão usa o spread de entrada como estimativa de ida e volta. A apuração usa as duas pontas e inclui swap, que não é previsto no filtro.
- Foram lidas 16.631.096 cotações históricas de outubro. O motor considera a sequência de bid e ask para stops e alvos, gestão por minuto e reanálise neural M5. O drawdown pode omitir quedas intraminuto. Os dados não reproduzem toda a latência, o spread futuro ou as rejeições de ordens.
- Na base, o spread histórico é alargado em 4 pontos no EURUSD e GBPUSD e 6 no USDJPY conforme mediana de 26 observações da demo em dezembro. Essa calibração retrospectiva afeta todos os cenários. Comissão explícita e derrapagem são zero na base. No estresse, o spread calibrado é ampliado em 50% e arredondado para fora, com dois pontos por execução a mercado e US$ 6 por lote de ida e volta. A exposição pode mudar com esses custos.
- A carteira inclui apenas Forex. Os resultados por par dependem da regra de exposição conjunta. Os modelos não foram publicados e os cenários não enviaram ordens.

## Reprodução

[Métricas e curvas diárias](forex-entradas-outubro-2026.json). Os insumos privados de agosto, setembro e outubro ficam em `../oracle-backtest-data`. É necessário ter os arquivos da [etapa anterior](2026-12-15-forex-temporalidades.md), os ticks por par e as velas de outubro com aquecimento em `forex-entrada-outubro`. Na raiz do repositório executar os comandos abaixo.

```powershell
python docs/backtests/forex_timeframes.py predict oct
python docs/backtests/forex_timeframes.py baseline oct
python docs/backtests/forex_entry_fit.py
python docs/backtests/forex_entry_test.py m5 mixed model both hours
python docs/backtests/forex_entry_results.py
python docs/backtests/forex_entry_report.py ../oracle-backtest-data/forex-entrada-outubro/metrics.json
```

O último comando também aceita o JSON versionado para regenerar o relatório sem o MT5 e sem os dados privados.
