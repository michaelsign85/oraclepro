# Direção das entradas e influência do H1 no ouro

Desde 14 de dezembro à meia-noite até 15 de dezembro de 2026 às 01h37, horário de Manaus, o Oracle Pro abriu 60 posições na Deriv Demo. Foram 58 vendas e duas compras. A direção vem do negócio de entrada do MT5, agrupado pelo identificador da posição.

| Ativo | Compras | Vendas |
| --- | ---: | ---: |
| XAUUSD | 0 | 33 |
| BTCUSD | 0 | 13 |
| EURUSD | 0 | 7 |
| GBPUSD | 0 | 5 |
| USDJPY | 2 | 0 |

No histórico completo do relatório das 01h24, o ouro tinha 59 vendas e duas compras fechadas. Desde 14 de dezembro, as 32 vendas já encerradas no corte daquele relatório perderam US$ 171,52. O BTC tinha oito compras e 20 vendas fechadas no histórico completo. O USDJPY tinha dez compras e quatro vendas. O resultado das vendas depende do ativo e do período.

## Onde a preferência aparece

Nas 120 avaliações M5 de ouro registradas nos logs consultados de 14 e 15 de dezembro, o motor técnico gerou 36 compras, 46 vendas e 38 neutros. O sinal combinado terminou com zero compras, 63 vendas e 57 neutros. O candidato `225c2ef21b37` deu pontuações de 0,21 a 0,44. A regra do modelo classifica valores abaixo de 0,47 como venda e exige valor acima de 0,53 para compra. Essas avaliações incluem consultas de sinais e de posições e, portanto, têm uma frequência diferente dos negócios executados.

O Automatic Gold usa H1 e as EMAs 21 e 55 para classificar o regime e usa M5 para os indicadores e níveis de entrada. Entre as 46 avaliações que chegaram ao classificador de regime, 38 foram marcadas como `TREND_DOWN` e oito como `RANGE`. O ramo `AI_CONFIRMED` combina o regime de baixa com o sinal de venda e pode liberar uma operação enquanto o MACD do M5 já acelera para cima. O viés da pontuação já aparece antes dessa etapa. O [estudo do candidato](2026-12-12-auditoria-vendas-ouro.md) identificou que o alvo de treino agrupou quedas, estabilidade e altas pequenas na mesma classe.

Em Forex e BTC, a verificação comum de entrada inclui H1, M15 e exceções técnicas. Nos mesmos logs, o sinal combinado gerou nove compras de EURUSD, três de GBPUSD, três de USDJPY e cinco de BTCUSD. Houve rejeições de ambos os lados na etapa de verificação, incluindo vendas de USDJPY. Os logs desse bloqueio também incluem regras de Bollinger e M15, além da direção do H1.

## Teste isolado do regime H1 versus M15

O teste usa as janelas de 10 a 21 de agosto e 7 a 30 de setembro. Os dois braços usam o mesmo modelo, as entradas M5 em velas fechadas e o corte de emergência antecipado. Na variante, somente a série usada para calcular o regime muda de H1 para M15. As EMAs 21/55 e as fórmulas do classificador permanecem as mesmas. Essa substituição é uma hipótese diferente de exigir uma confirmação adicional do M15.

| Período e custos | Compras / vendas com H1 | Compras / vendas com M15 | Líquido H1 → M15 | Drawdown H1 → M15 |
| --- | ---: | ---: | ---: | ---: |
| Agosto, base | 36 / 160 | 29 / 165 | +US$ 191,15 → −US$ 648,06 | US$ 300,31 → US$ 708,03 |
| Agosto, elevados | 35 / 149 | 28 / 157 | +US$ 59,46 → −US$ 763,69 | US$ 303,00 → US$ 820,75 |
| Setembro, base | 25 / 477 | 40 / 436 | +US$ 424,30 → +US$ 665,81 | US$ 579,57 → US$ 384,82 |
| Setembro, elevados | 25 / 477 | 39 / 432 | +US$ 307,62 → +US$ 283,04 | US$ 627,63 → US$ 630,55 |

O regime M15 aumentou as compras somente em setembro. Nesse período, as compras continuaram negativas nos dois cenários de custo. A variante do regime M15 ficou em pesquisa. A demo segue com o modelo atual, entradas em M5 e contexto do ouro em H1. Os JSON por posição estão em `D:\trading\oracle-backtest-data\ouro-regime-h1-m15`.
