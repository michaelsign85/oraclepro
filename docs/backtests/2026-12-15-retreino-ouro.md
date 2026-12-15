# Retreino do Automatic Gold em 15 de dezembro

Durante o treino, as novas entradas de XAUUSD ficaram pausadas na Deriv Demo. EURUSD, GBPUSD, USDJPY e BTCUSD continuaram ativos. O perfil anterior e o modelo selecionado foram preservados em `/opt/oracle-mt5-wine/state/gold-retrain-20261215/runtime-before.json`.

## Treinamento e validação

Foram coletadas 20.515 velas fechadas de cinco minutos, de setembro até o corte de 15 de dezembro às 05h40 UTC. O alvo usa a mudança da próxima vela M5. Movimentos acima do custo estimado são alta ou baixa conforme a direção. Dentro do custo, o alvo é neutro. O custo usa o spread histórico e quatro pontos de derrapagem estimada na operação completa.

O conjunto de treino teve 13.710 exemplos e a validação teve 2.474, ambos anteriores a dezembro e separados por uma lacuna de 481 velas de entrada. A avaliação final teve 2.799 exemplos de dezembro. Foram treinados dois candidatos. O primeiro recalibrou a camada de decisão do modelo anterior de metais com um alvo simétrico. O segundo treinou três classes explícitas e converteu o resultado para o escore único consumido pelo motor.

| Modelo | Escores de compra / venda / neutros no teste | Acurácia balanceada nas três classes |
| --- | ---: | ---: |
| Anterior `225c2ef21b37` | 0 / 2.799 / 0 | 33,33% |
| Camada de decisão retreinada `46583d6b1fe7` | 27 / 17 / 2.755 | 33,10% |
| Três classes `153b208aff36` | 0 / 74 / 2.725 | 33,40% |

Os escores usam os limiares atuais do motor, acima de 0,53 para compra e abaixo de 0,47 para venda. O candidato de três classes mantém a maior parte dos escores na zona neutra. Isso dá mais espaço aos indicadores técnicos no sinal combinado. As previsões diretas ainda têm pouca distinção entre os resultados observados.

## Comparação operacional

Replay de 1º de dezembro às 00h a 15 de dezembro às 05h40 UTC, com velas de sinal fechadas, execução em M1, stop e corte antecipado atuais. O custo base usa spread observado, swap estimado e dois pontos de derrapagem por execução. Os custos elevados usam 1,5 vez o spread, US$ 0,05 de derrapagem no preço e US$ 6 de comissão por lote em ida e volta. O saldo inicial de cada corrida é US$ 10.000. O drawdown inclui posições abertas avaliadas a cada fechamento M1.

| Modelo | Líquido base | Drawdown base | Líquido sob custos elevados | Drawdown sob custos elevados |
| --- | ---: | ---: | ---: | ---: |
| Anterior | −US$ 484,08 | US$ 604,96 | −US$ 708,24 | US$ 827,98 |
| Camada de decisão retreinada | −US$ 271,40 | US$ 507,80 | −US$ 437,75 | US$ 601,10 |
| Três classes | −US$ 180,76 | US$ 417,16 | −US$ 370,09 | US$ 533,45 |

No custo base, o candidato de três classes gerou 60 compras e 70 vendas no motor completo, ante 28 compras e 184 vendas do modelo anterior. O líquido ficou negativo em todos os cenários. Nas posições abertas de 11 de dezembro em diante, o candidato de três classes somou +US$ 59,96 no cenário base e −US$ 2,39 sob custos elevados. O recorte está contido no replay completo e herda sua sequência de negociações.

Os arquivos de treino, os replays por operação e os dois modelos ficam em `D:\trading\oracle-backtest-data\ouro-retreino-2026-12-15`.

## Retomada da demo

O ouro voltou a operar às **01h47 de Manaus em 15 de dezembro**, com o candidato `153b208aff36`. O motor confirmou o carregamento do modelo e a execução habilitada. A retomada manteve as entradas M5, o limite diário de 3% e o corte de emergência a partir de três minutos. Forex e BTC seguem no perfil clássico. O candidato anterior permanece salvo para comparação e reversão.
