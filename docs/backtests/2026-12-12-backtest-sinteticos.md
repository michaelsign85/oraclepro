# Backtest do intervalo após perdas e dos ajustes de Sintéticos

O teste usou velas da Deriv Demo de 27 de novembro de 2026 às 00h até 4 de dezembro de 2026 às 00h, UTC, com limite final exclusivo. São 10.080 velas M1 por ativo e um período anterior à [sessão analisada em 12 de dezembro](2026-12-12-sessao-sinteticos.md). Cada cenário começou com US$ 10.000 para um único ativo, com a configuração de risco do motor e posições simuladas independentemente.

## Correção do intervalo após perdas

O motor confirma o fechamento no histórico do MT5 e registra uma única vez o resultado líquido da posição, incluindo lucro, swap, comissões e taxas. Fechamentos parciais são acumulados até a saída completa. Se a entrada é anterior à janela de busca, o motor consulta todos os negócios pelo identificador da posição. O intervalo vigente é de 10 minutos após uma perda e de 30 minutos a partir de três perdas consecutivas, contado do fechamento confirmado. Se a leitura das posições ou do histórico falhar, o motor segura novas entradas. A correção está na VPS nos commits `c697997` e `a4eb405`. A consulta por posição foi verificada com um fechamento real da conta demo. O terminal continuou aberto, o bot permaneceu pausado e as ordens demo permaneceram desabilitadas. [Histórico de negócios por posição no MT5](https://www.mql5.com/en/docs/python_metatrader5/mt5historydealsget_py)

## Volatility 75 Index

A confirmação experimental se aplica apenas às entradas `VOL_REVERSAL` do Volatility 75. Na vela M5 fechada, o histograma MACD precisa estar acima de zero para compra ou abaixo de zero para venda, além das condições de reversão existentes. As outras famílias de entrada continuam elegíveis. A confirmação está desativada na VPS.

| Cenário | Operações | Ganhos | Líquido | Drawdown máximo da equidade |
| --- | ---: | ---: | ---: | ---: |
| Regra anterior | 250 | 123 | −US$ 575,63 | US$ 706,74 |
| Intervalo corrigido | 120 | 54 | −US$ 467,48 | US$ 519,17 |
| Apenas confirmação de reversões | 116 | 55 | −US$ 336,08 | US$ 388,55 |
| Intervalo corrigido e confirmação | 75 | 36 | −US$ 216,50 | US$ 237,97 |

O cenário combinado reduziu o prejuízo em US$ 359,13 e o drawdown em US$ 468,77. Todos os cenários terminaram com perda. Isoladamente, o filtro reduziu as entradas do tipo `VOL_REVERSAL` de 154 a 5 e mudou a distribuição das demais entradas. A revalidação deve medir separadamente reversão, retomada de tendência e retorno à média, com a mesma exposição em dólares por operação entre os ativos.

| Com custos de estresse | Operações | Ganhos | Líquido | Drawdown máximo da equidade |
| --- | ---: | ---: | ---: | ---: |
| Regra anterior | 52 | 23 | −US$ 221,44 | US$ 256,26 |
| Intervalo corrigido | 40 | 18 | −US$ 116,71 | US$ 167,02 |
| Apenas confirmação de reversões | 28 | 10 | −US$ 148,53 | US$ 162,65 |
| Intervalo corrigido e confirmação | 22 | 8 | −US$ 89,99 | US$ 90,46 |

O spread de estresse ativou o filtro de custo do motor com mais frequência. Por isso, os resultados com spread maior vêm de outro conjunto de entradas no mesmo intervalo. O cenário combinado continuou com a menor perda em cada condição de custo.

## Boom 1000 Index e Volatility 100 Index

| Ativo e cenário | Operações | Ganhos | Líquido | Drawdown máximo da equidade |
| --- | ---: | ---: | ---: | ---: |
| Boom 1000 com regra anterior | 1 | 1 | +US$ 13,93 | US$ 0,00 |
| Boom 1000 com intervalo corrigido | 1 | 1 | +US$ 13,93 | US$ 0,00 |
| Boom 1000 com intervalo corrigido e ajuste de entrada | 1 | 1 | +US$ 13,93 | US$ 0,00 |
| Boom 1000 com ajuste e custos de estresse | 1 | 1 | +US$ 7,85 | US$ 4,96 |
| Volatility 100 com regra anterior | 84 | 45 | −US$ 14,87 | US$ 33,70 |
| Volatility 100 com intervalo corrigido | 50 | 22 | −US$ 28,71 | US$ 37,48 |

O candidato do Boom aceita uma venda quando o estocástico já está em queda e `%K` permanece abaixo de `%D`, além da regra original de cruzamento. Os filtros restantes, incluindo a proteção contra picos, continuam exigidos. O bloqueio do estocástico caiu de 125 para 95 avaliações, mas todas as variantes fizeram a mesma única venda. O risco no stop inicial dessa operação foi de US$ 48,90. Os principais bloqueios foram `TrendShift` (5.460 avaliações) e ADX baixo (1.845). A hipótese para outro período é isolar cada filtro de tendência, comparar a frequência de entradas e medir o impacto dos picos. Um negócio é insuficiente para habilitar o ajuste experimental.

O Volatility 100 perdeu mais com o intervalo corrigido neste recorte. O risco médio no stop inicial ficou próximo de US$ 3 por operação, contra cerca de US$ 27 no Volatility 75. Convém primeiro comparar a perda média em múltiplos do risco inicial e a contribuição de cada família de sinais. As decisões de entrada avaliadas nos sintéticos são de regras técnicas. O treinamento LSTM pelo painel não é o controle que ativa essas variantes.

## Método e reprodução

- A entrada usa o motor de sinais do repositório com M5, M15 e H1 fechadas e decisões avaliadas a cada M1 quando não há posição. A entrada ocorre na abertura M1 seguinte à observação dos dados, e o monitor conserva breakeven, trailing e saídas antecipadas. O replay usa a rota técnica de sinais e deixa de fora a reanálise AIRA que pode ocorrer no motor em execução.
- O spread usa o campo histórico do MT5, com mediana do símbolo quando o dado for zero. O cenário base usa dois pontos de slippage adverso, comissão explícita zero e swap estimado nas posições que cruzam o horário de cobrança. O cenário de estresse usa 1,5 vez o spread, oito pontos de slippage e US$ 6 de comissão por lote no ciclo de abertura e fechamento. São hipóteses de custo. O spread maior também pode bloquear sinais pelo filtro do motor.
- O drawdown é medido pela equidade marcada a cada minuto. Quando alvo e stop são tocados na mesma vela M1, o replay considera o stop primeiro. A sequência real de ticks e o drawdown intraminuto ficaram fora da amostra.
- O conjunto de dados e os resultados completos por operação estão em `D:\trading\oracle-backtest-data\sinteticos-2026-11`. O SHA-256 da entrada `deriv.json.gz` é `80ce150e22421a36e4c0f25ab86269cbc7fb14e3f7460215092237a7cc2c40c6`.

O [replay](replay_synthetics.py) recebe o conjunto exportado da Deriv Demo, o motor e o caminho do resultado. Os parâmetros `--cooldown`, `--vol-confirm`, `--boom-adjust` e `--stress` selecionam os cenários. Exemplo para a regra combinada do Volatility 75, a partir da raiz do repositório.

```powershell
python docs/backtests/replay_synthetics.py --bundle D:/trading/oracle-backtest-data/sinteticos-2026-11/deriv.json.gz --engine deployed/pilot/engine --out v75-combinado.json --symbol 'Volatility 75 Index' --cooldown --vol-confirm
```

A Deriv descreve os índices sintéticos como simulados e alerta que os padrões históricos podem ser coincidências. Uma semana de resultados serve para comparar as regras nesse recorte. [Índices sintéticos da Deriv](https://deriv.com/markets/derived-indices/synthetic-indices)
