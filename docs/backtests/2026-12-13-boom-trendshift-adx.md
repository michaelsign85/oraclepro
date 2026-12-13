# Backtest de TrendShift e ADX no Boom 1000

A amostra principal usa 10.080 minutos da Deriv Demo, de 4 de dezembro de 2026 às 00h até 11 de dezembro de 2026 às 00h, UTC, com limite final exclusivo. As velas M5, M15 e H1 anteriores ao início aquecem os indicadores. Esse recorte é posterior à [semana usada no teste de estocástico](2026-12-12-backtest-sinteticos.md). A semana anterior também serve de controle para comparar a frequência dos sinais.

## Regras comparadas

- **Atual.** Inclui o intervalo corrigido após perdas e exige as quatro confirmações baixistas do TrendShift, com ADX mínimo de 14 no início do filtro.
- **TrendShift com três de quatro.** Preço abaixo da EMA20 e RSI abaixo de 50 continuam obrigatórios. Basta uma das duas confirmações restantes, EMA20 abaixo da EMA50 ou inclinação negativa da EMA20. O ADX mínimo continua em 14.
- **ADX 10.** O mínimo inicial de ADX cai de 14 para 10. O TrendShift continua exigindo as quatro confirmações, e o mínimo de 16 no caminho de continuação permanece igual.

As três simulações partiram de US$ 10.000 e usaram a mesma configuração de risco, regras de saída, bloqueios M15/H1 e proteção contra picos. O candidato de estocástico continuou desativado. Os filtros experimentais rodaram somente no replay local.

## Resultados

| Regra | Entradas no custo base | Líquido no custo base | Drawdown no custo base | Entradas no estresse | Líquido no estresse | Drawdown no estresse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Atual | 0 | US$ 0,00 | US$ 0,00 | 0 | US$ 0,00 | US$ 0,00 |
| TrendShift com três de quatro | 1 | −US$ 7,66 | US$ 14,41 | 1 | −US$ 12,28 | US$ 14,41 |
| ADX 10 | 0 | US$ 0,00 | US$ 0,00 | 0 | US$ 0,00 | US$ 0,00 |

A única entrada nova foi uma venda em 8 de dezembro às 22h, horário de Manaus, encerrada dez minutos depois pelo monitor de posições. A EMA20 estava ligeiramente ascendente, a condição que a regra atual teria bloqueado. O ADX era 15,86, o M15 e o H1 apontavam para baixo e o regime local estava lateral. A posição tinha 0,76 lote e risco inicial no stop de US$ 34,90. No estresse, a comissão da operação foi de US$ 4,56.

Reduzir o ADX inicial de 14 para 10 derrubou os bloqueios do próprio ADX de 1.075 para 285 avaliações. Os demais filtros bloquearam todas as entradas. O TrendShift com três de quatro reduziu seus bloqueios de 5.990 para 5.055 avaliações e liberou uma venda com perda. As contagens se referem a avaliações por minuto que chegaram ao respectivo filtro.

No controle de 27 de novembro até 4 de dezembro, UTC, as três regras executaram a mesma única venda, com +US$ 13,93 líquidos e drawdown de US$ 0,00 no custo base. No conjunto dos dois recortes, nenhuma variante aumentou as entradas e preservou o resultado líquido e o drawdown. A evidência nas amostras ficou restrita a uma operação adicional. Os ajustes permanecem fora da VPS.

## Custos, dados e reprodução

O cenário base inclui o spread histórico, dois pontos de slippage adverso e swap estimado quando aplicável. O cenário de estresse multiplica o spread por 1,5, usa oito pontos de slippage e acrescenta US$ 6 por lote por operação completa. O spread usado pelo filtro de entrada também sobe no estresse. O drawdown usa a equidade marcada por minuto, com o stop executado primeiro quando a vela M1 toca stop e alvo. As estimativas de execução usam velas fechadas, sem a sequência de ticks.

O arquivo `deriv.json.gz` da amostra principal e os resultados individuais estão em `D:\trading\oracle-backtest-data\boom-trend-adx-2026-12`. SHA-256 do arquivo de entrada `8c660a55b7d29b0bd1e3019adf6317eaf93e8d9cd6b3138890714f6fca51098f`. A VPS foi consultada apenas para histórico e estado do bot. O terminal permaneceu conectado à Deriv Demo, com o bot pausado e a execução desabilitada.

O [script de replay](replay_synthetics.py) usa os parâmetros `--boom-trend-3-of-4` e `--boom-trend-adx-min 10` para os dois cenários isolados. Adicione `--stress` para custos maiores. Exemplo para TrendShift, a partir da raiz do repositório.

```powershell
python docs/backtests/replay_synthetics.py --bundle D:/trading/oracle-backtest-data/boom-trend-adx-2026-12/deriv.json.gz --engine deployed/pilot/engine --out trendshift.json --symbol 'Boom 1000 Index' --start 2026-12-04 --end 2026-12-11 --cooldown --boom-trend-3-of-4
```
