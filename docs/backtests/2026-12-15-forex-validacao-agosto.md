# Forex | Validação dos ajustes combinados em agosto de 2026

Análise feita em 15/12/2026. O teste foi local e não enviou ordens. O terminal da Hostinger permaneceu em execução com as regras anteriores.

## Resultado

A perda caiu 90,3% e o drawdown máximo da carteira caiu 77,9% no cenário calibrado. As operações diminuíram 65,5%, de 325 para 112. A perda média por operação passou de US$ 1,24 para US$ 0,35. O EURUSD continuou perdendo US$ 1,55 por entrada. O USDJPY gerou US$ 10,72 em 52 operações, com fator de lucro de 1,12. O saldo do USDJPY ficou negativo ao aumentar os custos.

O ganho relativo da carteira foi de US$ 363,73. A redução dos custos estimados correspondeu a US$ 207,38 dessa diferença. O restante veio da mudança do resultado antes dos custos, com entradas e saídas diferentes. Esse cálculo não mede o efeito causal de cada filtro.

## Custos calibrados pela demo

Valores em US$. O resultado líquido já inclui os custos. Drawdown representa a maior queda em relação ao pico anterior da curva de patrimônio.

| Estratégia | Par | Operações | Custos | Líquido | Drawdown máximo |
|---|---|---:|---:|---:|---:|
| Atual | EURUSD | 96 | 80,89 | −163,54 | 167,04 |
| Atual | GBPUSD | 93 | 93,63 | −142,68 | 150,48 |
| Atual | USDJPY | 136 | 115,72 | −96,79 | 114,58 |
| Atual | Carteira | 325 | 290,24 | −403,01 | 404,27 |
| Velas fechadas | EURUSD | 99 | 93,09 | −149,64 | 168,30 |
| Velas fechadas | GBPUSD | 99 | 94,40 | −162,70 | 165,50 |
| Velas fechadas | USDJPY | 135 | 103,89 | −47,11 | 66,57 |
| Velas fechadas | Carteira | 333 | 291,38 | −359,46 | 365,72 |
| Combinada | EURUSD | 26 | 19,45 | −40,20 | 68,10 |
| Combinada | GBPUSD | 34 | 28,15 | −9,80 | 16,50 |
| Combinada | USDJPY | 52 | 35,26 | 10,72 | 45,25 |
| Combinada | Carteira | 112 | 82,86 | −39,28 | 89,54 |

## Estresse de custos

| Estratégia | Par | Operações | Custos | Líquido | Drawdown máximo |
|---|---|---:|---:|---:|---:|
| Atual | EURUSD | 92 | 206,74 | −284,14 | 286,24 |
| Atual | GBPUSD | 88 | 221,25 | −291,70 | 295,20 |
| Atual | USDJPY | 125 | 264,12 | −251,65 | 256,16 |
| Atual | Carteira | 305 | 692,11 | −827,49 | 827,49 |
| Combinada | EURUSD | 12 | 25,50 | −19,10 | 41,20 |
| Combinada | GBPUSD | 17 | 38,40 | −40,40 | 47,40 |
| Combinada | USDJPY | 27 | 50,95 | −3,16 | 27,84 |
| Combinada | Carteira | 56 | 114,85 | −62,66 | 90,00 |

## Método e limites

- Período de 03/08/2026 às 00h00 até 01/09/2026 às 00h00 UTC, fim exclusivo. Todas as sessões de agosto, com dados anteriores para aquecer indicadores. A janela é anterior ao [estudo de setembro a dezembro](2026-12-15-forex.md). A rede CNN com GRU de abril permanece a original. Repeti o treino do XGBoost com dados de junho e julho para evitar usar um modelo treinado após o período de teste. Foram 508 propostas executadas, das quais 449 geraram exemplos de saída. A amostra de treino foi conjunta para os três pares, com identificação do ativo. Somente o modelo de saída do USDJPY foi usado na estratégia combinada.
- A referência aproxima a entrada atual pela primeira cotação M5, com os indicadores da barra que começa, a sequência neural até a última barra encerrada e a confirmação M15 e H1 pela cotação corrente. A decisão do robô na VPS pode atrasar alguns segundos. O controle intermediário fecha as três temporalidades antes de decidir. A reanálise neural de posições usa os mesmos sinais fechados entre as variantes. Não há uso de extremos posteriores da vela para decidir a entrada.
- A combinação usa os três períodos encerrados. O sinal contrário da rede veta a entrada e um voto neutro permite seguir para os outros filtros. O spread não pode superar 20% da distância até o stop. EURUSD e GBPUSD compartilham o limite de uma posição por direção, com prioridade fixa do EURUSD em empate. Os dois fluxos são sincronizados em ordem cronológica. O USDJPY recebe uma única avaliação adicional do XGBoost na primeira observação negativa entre os minutos 3 e 9. O modelo recomenda encerrar se estimar vantagem sobre a manutenção. Não foi usado o XGBoost de entrada.
- Na combinação calibrada, a rede vetou 212 propostas e o filtro de spread rejeitou outras 108. O controle conjunto barrou três entradas de EURUSD e dez de GBPUSD. Houve 41 avaliações do XGBoost e seis fechamentos adicionais no USDJPY. São contagens sequenciais. A comparação não isola o ganho de cada regra. O cenário intermediário isola o efeito de decidir com velas fechadas.
- A sequência de 11.108.606 ticks da Deriv definiu a ordem dos toques em stop e alvo. Todos os minutos M1 do período tinham cotações. O acompanhamento técnico, o breakeven e o trailing foram recalculados a cada minuto. No servidor as proteções também podem ser recalculadas entre minutos. O histórico não reproduz latência, rejeições e todas as condições de execução da VPS.
- A diferença mediana entre o spread do histórico por tick e o spread em 26 solicitações executadas na Deriv Demo em dezembro, comparadas no mesmo segundo, foi de quatro pontos em EURUSD e GBPUSD e seis em USDJPY. A simulação alargou as duas pontas igualmente. A calibração é retrospectiva, a partir de poucas observações. Não comprova os custos exatos de agosto. A comissão explícita foi zero na base, com derrapagem mediana zero. No estresse, o spread calibrado aumenta em 50%, arredondado para fora, com dois pontos de derrapagem por execução a mercado e US$ 6 de comissão por lote de ida e volta.
- Os custos informados somam metade do spread de cada ponta, comissão, derrapagem simulada e swap líquido com o sinal invertido. O spread já entra nos preços bid/ask. O swap usa taxas do corte e rollover aproximado às 22h UTC. Valores em ienes foram convertidos em dólares na cotação da simulação.
- Saldo de referência de US$ 10.000. Todas as ordens ficaram em 0,10 lote. Sessão de 09h05 a 03h55 de Manaus. O teste usa apenas Forex. A curva conjunta soma os resultados marcados a mercado no mesmo minuto, carregando o último valor nos minutos ausentes. Não se somam os drawdowns individuais. O limite de oito posições e a perda diária de 5% não foram atingidos. O drawdown minuto a minuto pode omitir quedas mais breves.
- A soma pode diferir em um centavo das parcelas exibidas por causa de arredondamentos. [Métricas completas](forex-agosto-2026-metricas.json).

## Reprodução local

A pasta privada `../oracle-backtest-data/forex-validacao-agosto` guarda a configuração, os modelos, o histórico Deriv e as curvas. A partir da raiz do repositório, com esses dados disponíveis, executar na ordem abaixo.

```powershell
python docs/backtests/forex_august.py prepare
python docs/backtests/forex_opening.py
python docs/backtests/forex_august.py test
python docs/backtests/forex_august_summary.py
python docs/backtests/forex_august_report.py
```
