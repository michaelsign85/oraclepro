# Backtest de 30 dias do Boom 1000

O replay vai de 28 de outubro de 2026 às 00h até 27 de novembro de 2026 às 00h, UTC, com limite final exclusivo. São 30 dias anteriores às duas janelas do [teste semanal de TrendShift e ADX](2026-12-13-boom-trendshift-adx.md). As regras e o capital inicial de US$ 10.000 foram iguais aos do teste semanal. A VPS foi usada para consultar o histórico e o estado da Deriv Demo. O bot permaneceu pausado e com as ordens desabilitadas.

## Cenários

- **Regra atual.** Quatro condições baixistas no TrendShift e ADX mínimo de 14 no primeiro filtro.
- **Apenas TrendShift.** Três das quatro condições. Preço abaixo da EMA20 e RSI inferior a 50 seguem obrigatórios. Das duas confirmações restantes, basta EMA20 abaixo da EMA50 ou inclinação negativa da EMA20. ADX mínimo de 14.
- **Apenas ADX.** ADX inicial mínimo de 10, com as quatro condições de TrendShift e o ADX mínimo de 16 na rota de continuação preservados.

O intervalo após perdas, os filtros de M15/H1, as proteções contra picos, a gestão de posições e a configuração de risco são comuns aos seis cenários. Cada regra foi testada com spread histórico e dois pontos de slippage, e sob estresse com 1,5 vez o spread, oito pontos de slippage e US$ 6 por lote de comissão de ida e volta. O replay estima o swap quando aplicável e mede o drawdown máximo pela equidade marcada por minuto. Se stop e alvo aparecem na mesma vela M1, considera-se o stop primeiro.

## Resultados

| Regra | Operações | Líquido no custo base | Drawdown no custo base | Líquido no estresse | Drawdown no estresse |
| --- | ---: | ---: | ---: | ---: | ---: |
| Atual | 15 | +US$ 93,07 | US$ 28,59 | +US$ 7,69 | US$ 38,90 |
| Apenas TrendShift | 15 | +US$ 93,07 | US$ 28,59 | +US$ 7,69 | US$ 38,90 |
| Apenas ADX | 15 | +US$ 93,07 | US$ 28,59 | +US$ 7,69 | US$ 38,90 |

As três regras executaram as mesmas 15 vendas em cada cenário de custo. No custo base foram 13 ganhos e duas perdas. No estresse foram dez ganhos e cinco perdas, com US$ 84,48 de comissão total. As entradas e saídas ocorreram nos mesmos minutos nas duas condições de custo. O lucro líquido caiu US$ 85,38 no estresse e o drawdown aumentou US$ 10,31.

No custo base, o TrendShift de três condições reduziu os bloqueios no próprio filtro de 24.072 para 20.743 avaliações por minuto. Os bloqueios relatados em etapas seguintes, especialmente no M15, no H1 e na faixa de RSI da venda, aumentaram. A redução do ADX inicial diminuiu seus bloqueios de 6.806 para 1.795, com 3.250 bloqueios adicionais no TrendShift. O relaxamento de cada filtro mudou a etapa de rejeição e gerou zero entradas adicionais. A amostra de 15 operações e a queda do resultado sob custos maiores sustentam manter as duas variantes fora da VPS.

## Dados e reprodução

O MT5 retornou 43.183 velas M1 para 43.200 minutos, com 17 minutos ausentes em cinco lacunas. O replay pulou os minutos sem cotação e bloqueou a entrada na primeira vela após cada lacuna. A validação confirmou que nenhuma posição atravessou uma lacuna. Há também uma vela M5 ausente no histórico. Foram usados M5, M15 e H1 fechados, com aquecimento a partir de 14 de outubro. A sequência real de ticks ficou fora da simulação.

O arquivo de entrada `deriv.json.gz` e os resultados por operação estão em `D:\trading\oracle-backtest-data\boom-trend-adx-30d-2026-12`. O SHA-256 do conjunto é `21f2231714b50002c577dcfa5d780175682c7a093188bcb54377536cd297295e`.

O [replay](replay_synthetics.py) usa `--boom-trend-3-of-4` para TrendShift, `--boom-trend-adx-min 10` para ADX e `--stress` para custos maiores. Exemplo para TrendShift com custos base, a partir da raiz do projeto.

```powershell
python docs/backtests/replay_synthetics.py --bundle D:/trading/oracle-backtest-data/boom-trend-adx-30d-2026-12/deriv.json.gz --engine deployed/pilot/engine --out trendshift.json --symbol 'Boom 1000 Index' --start 2026-10-28 --end 2026-11-27 --cooldown --allow-m1-gaps --boom-trend-3-of-4
```
