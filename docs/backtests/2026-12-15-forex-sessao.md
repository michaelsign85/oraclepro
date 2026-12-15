# Forex | Sessão ampliada, controle da perda e custo de entrada

Estudo de 15/12/2026. Na VPS foram alterados os [horários da demo e os logs de execução](../operacao-hostinger.md). As estratégias deste experimento ficaram fora da VPS. O simulador não enviou ordens.

## Resultado e decisão

A ampliação do horário por si só piorou a referência M5. Foram 147 entradas adicionais no saldo da comparação, US$ 119,04 a mais de custos estimados e US$ 86,24 a mais de prejuízo. Os horários também mudam os intervalos entre entradas posteriores. A diferença não equivale ao resultado isolado dos negócios entre 03h56 e 09h04.

O filtro de margem adicional foi o que perdeu menos na janela de novembro e dezembro. Frente ao seletor sem margem, a redução do custo foi de US$ 43,69 e o líquido melhorou US$ 38,63. Somar de volta o custo estimado dá US$ 19,76 antes dos custos no seletor e US$ 14,70 com margem, para os negócios que cada um efetivamente simulou. A economia veio da redução da atividade. O filtro eliminou o GBPUSD e concentrou 47 das 54 operações em USDJPY. Nesse par, novembro rendeu US$ 14,66 e dezembro perdeu US$ 19,61. A regra ficou sem operações no estresse.

**Decisão** — manter o seletor e seus ajustes em pesquisa. A prioridade do Forex é melhorar o retorno por operação após o spread e verificar estabilidade em cada par. A margem adicional pode ser avaliada em paralelo, registrando os sinais aceitos e recusados em dados futuros sem enviar ordens. Só reavaliar a implantação depois de verificar lucro líquido em períodos separados, drawdown e atividade suficiente sob custos elevados. A amostra atual não sustenta uma estratégia vencedora.

## Novembro e dezembro

Resultados em US$ para 2–30/11 e 1–14/12 de 2026, em UTC. O líquido já inclui custos. DD é a maior queda do patrimônio conjunto, medido por minuto. A primeira coluna de cada cenário conta entradas. As linhas de saída antecipada conservam exatamente os negócios do seletor em cada cenário.

| Variante | Nº | Custo | Líquido | DD | Nº alto | Custo alto | Líquido alto | DD alto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M5 no horário anterior | 447 | 418,34 | −499,86 | 572,32 | 431 | 1.010,63 | −1.015,24 | 1.024,62 |
| M5 ampliado | 594 | 537,38 | −586,10 | 681,32 | 571 | 1.324,07 | −1.312,60 | 1.322,72 |
| Seletor XGBoost no horário anterior | 96 | 64,65 | −48,00 | 73,21 | 8 | 15,54 | −13,44 | 23,57 |
| Seletor ampliado | 113 | 76,44 | −56,68 | 72,53 | 10 | 19,11 | −17,23 | 27,36 |
| Saída a −0,50 R | 113 | 76,37 | −89,58 | 91,09 | 10 | 19,11 | −24,11 | 32,84 |
| Duas leituras negativas | 113 | 76,47 | −80,95 | 81,67 | 10 | 19,11 | −14,50 | 23,23 |
| Devolução de ganho | 113 | 76,44 | −56,68 | 72,53 | 10 | 19,11 | −17,23 | 27,36 |
| Seletor com margem extra | 54 | 32,75 | −18,05 | 33,76 | 0 | — | — | — |

### Por par no horário ampliado, custos calibrados

| Par | Estratégia | Nº | Vitórias | Custo | Líquido | DD |
|---|---|---:|---:|---:|---:|---:|
| EURUSD | M5 | 158 | 81 | 150,91 | −60,46 | 151,76 |
| EURUSD | Seletor | 18 | 8 | 15,70 | −25,10 | 34,90 |
| EURUSD | Margem extra | 7 | 2 | 5,95 | −13,10 | 21,70 |
| GBPUSD | M5 | 184 | 81 | 221,76 | −306,61 | 330,81 |
| GBPUSD | Seletor | 13 | 9 | 14,20 | −7,80 | 31,50 |
| GBPUSD | Margem extra | 0 | — | — | — | — |
| USDJPY | M5 | 252 | 110 | 164,70 | −219,03 | 253,13 |
| USDJPY | Seletor | 82 | 45 | 46,54 | −23,78 | 44,14 |
| USDJPY | Margem extra | 47 | 27 | 26,80 | −4,95 | 31,37 |

## Verificação retrospectiva em outubro

Para 1–30/10 (até 20h45 UTC), ajustei uma cópia separada do XGBoost com 2.312 operações de agosto e setembro encerradas antes de outubro. O modelo de novembro e dezembro usa agosto a outubro e ficou intacto. Os dois treinos usaram o horário anterior. Outubro já tinha sido estudado no projeto e a calibração do spread usa dados posteriores. Esta é uma verificação retrospectiva, sujeita a viés de seleção.

| Cenário | Nº | Custo | Líquido | DD |
|---|---:|---:|---:|---:|
| Seletor ampliado | 91 | 62,90 | −80,89 | 121,75 |
| Margem extra | 49 | 33,48 | +7,49 | 44,23 |
| Seletor ampliado com custos altos | 12 | 23,62 | −18,03 | 44,71 |
| Margem extra com custos altos | 0 | — | — | — |

Com margem extra, o EURUSD ganhou US$ 9,00 em oito operações, o GBPUSD ganhou US$ 20,40 em nove e o USDJPY perdeu US$ 21,91 em 32. O lucro combinado de outubro equivale a aproximadamente US$ 0,15 por operação e não se repetiu em novembro e dezembro.

## Como funcionam os testes

- A [referência anterior](2026-12-15-forex-orquestrador.md) usa M5 nos três pares e aproxima a vela em formação pelo primeiro preço. O seletor escolhe entre rompimento, reversão, pullback ou abstenção, usando velas fechadas M15 no euro e na libra e M5 no iene. A comparação entre M5 e seletor inclui mudanças de frequência, gestão e filtros. A comparação com margem altera apenas o critério de entrada do seletor.
- Na margem extra, a previsão antes de custos tem de exceder duas vezes o custo de ida e volta estimado na entrada. O lançamento dos custos ocorre uma vez. O filtro não usa informações da saída.
- R é o risco financeiro inicial até o stop. A cada fechamento M1, após as proteções existentes, o simulador estima o líquido de uma saída a mercado com bid/ask, conversão, derrapagem, comissão e swap. O primeiro corte exige perda de pelo menos 0,50 R a partir de três minutos. O segundo exige duas leituras M1 consecutivas com perda de pelo menos 0,30 R, a segunda pior que a primeira e com idade de pelo menos três minutos. O terceiro sai após registrar 0,50 R ou mais e depois cair para 0,10 R ou menos.
- Na comparação pareada, o simulador repete as entradas originais sem recalcular a espera entre negócios. Confere horário, lado, preço, volume, estratégia, spread, stop e alvo originais e impede que a nova saída ocorra depois da original. Também repeti o segundo corte com sinais livres, controle de exposição e intervalos recalculados. Os totais foram iguais.
- Com custos calibrados, o corte de 0,50 R afetou 38 entradas e eliminou 11 vitórias. O corte de duas leituras melhorou 23 operações e piorou 15, eliminando dez vitórias. A perda média caiu de US$ 4,96 para US$ 3,85, mas os acertos caíram de 62 para 52 e o ganho médio de US$ 3,17 para US$ 2,96. A devolução de ganho não disparou depois das proteções já existentes.
- Foram usados US$ 10 mil no início de cada simulação mensal e 0,10 lote. A curva combinada leva o saldo de novembro para dezembro sem transportar posições. O spread histórico é ajustado em 4, 4 e 6 pontos para EURUSD, GBPUSD e USDJPY com base em 26 observações de dezembro. A base considera comissão e derrapagem zero. O cenário alto amplia o spread calibrado em 50% com arredondamento para fora, adiciona dois pontos por execução a mercado e US$ 6 por lote de ida e volta. O custo inclui metade do spread de cada ponta e desconta o swap líquido.
- Stops e alvos são verificados por cotação. O DD por minuto pode omitir oscilações mais curtas. A execução da VPS pode reagir em outros instantes. Os dados históricos já foram examinados em pesquisas anteriores.

## Reprodução local

[Métricas por cenário e por par](forex-sessao-2026.json). Os totais por par cobrem novembro e dezembro, com outubro separado em `oct`. Pré-requisitos e dados privados seguem o [estudo do seletor](2026-12-15-forex-orquestrador.md). A partir da raiz do projeto, depois dos testes anteriores, execute os comandos abaixo.

```powershell
python docs/backtests/forex_full_session.py current
python docs/backtests/forex_full_session.py router
python docs/backtests/forex_exit_session.py fixed
python docs/backtests/forex_exit_session.py free two
python docs/backtests/forex_full_session.py reserve
python docs/backtests/forex_full_session.py oct
python docs/backtests/forex_session_results.py
```
