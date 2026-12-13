# Validação de RSI 25 com ajuste do H1 no Boom 1000

Este replay usa 21 dias da Deriv Demo, de 7 de outubro de 2026 às 00h até 28 de outubro às 00h, UTC, com fim exclusivo. O início é anterior e o fim coincide com o começo da [janela de 30 dias usada no último teste](2026-12-13-boom-ema50-rsi.md). O capital inicial é de US$ 10.000 por cenário e a correção de EMA50 após perdas vale em todos eles.

## Regras

- **Atual.** Piso de RSI 38 para venda e veto quando M15 ou H1 apontam claramente para alta.
- **RSI 25 e ajuste do H1.** Piso de RSI 25 para venda. O H1 de alta é tratado como neutro no veto, e o H1 baixista continua somando confiança. O veto de M15, o RSI abaixo de 50 no TrendShift, as proteções contra picos e os limites de risco permanecem iguais aos da regra atual.

O custo base usa spread histórico, dois pontos de slippage e swap estimado. O estresse usa 1,5 vez o spread, oito pontos de slippage, o mesmo cálculo de swap e US$ 6 de comissão por lote por operação completa. O drawdown é a queda máxima da equidade marcada por minuto. Se stop e alvo são tocados na mesma vela M1, o replay considera o stop primeiro. A janela tem 30.237 velas M1 úteis em 30.240 minutos. O replay pula os três minutos ausentes e a primeira oportunidade de entrada após a lacuna.

O histórico foi consultado com o bot pausado, o MT5 conectado e a execução de ordens demo desabilitada. Os ajustes foram aplicados no replay local.

## Resultados

| Regra e custo | Operações | Ganhos / perdas | Líquido | Drawdown máximo |
| --- | ---: | ---: | ---: | ---: |
| Atual, base | 16 | 14 / 2 | +US$ 87,54 | US$ 31,65 |
| RSI 25 e H1, base | 31 | 27 / 4 | +US$ 169,00 | US$ 40,24 |
| Atual, estresse | 15 | 9 / 6 | −US$ 6,89 | US$ 48,99 |
| RSI 25 e H1, estresse | 27 | 15 / 12 | +US$ 23,53 | US$ 41,81 |

No custo base, a combinação acrescentou 15 operações e US$ 81,46 líquidos, com aumento de US$ 8,59 no drawdown. Sob custos maiores, acrescentou 12 operações, melhorou o líquido em US$ 30,42 e reduziu o drawdown em US$ 7,18. A comissão estimada sob estresse foi de US$ 83,94 na regra atual e US$ 155,52 na combinação. O ganho líquido de US$ 23,53 representa 0,24% do saldo inicial simulado.

Em cada cenário de custo, todos os horários de entrada da regra atual também apareceram no replay combinado. As entradas adicionais somaram +US$ 81,29 no custo base e +US$ 30,14 no estresse. O dimensionamento ao longo da sequência também mudou o resultado das entradas que os dois cenários tinham em comum. Nenhuma posição atravessou a lacuna do histórico. O bot continuou pausado após a verificação na VPS.

## Reprodução

O arquivo `deriv.json.gz` e as operações simuladas estão em `D:\trading\oracle-backtest-data\boom-rsi25-h1-validacao-2026-10`. O SHA-256 do conjunto de entrada é `8fcf568e5e7602358b3fd94b798f33cbd6242bd3ebe9fba22e0f8996981b865b`. Os dados M5, M15 e H1 foram coletados com aquecimento a partir de 23 de setembro.

Exemplo do [replay](replay_synthetics.py) para a combinação sob custos de estresse, a partir da raiz do repositório.

```powershell
python docs/backtests/replay_synthetics.py --bundle D:/trading/oracle-backtest-data/boom-rsi25-h1-validacao-2026-10/deriv.json.gz --engine deployed/pilot/engine --out rsi25-h1-estresse.json --symbol 'Boom 1000 Index' --start 2026-10-07 --end 2026-10-28 --allow-m1-gaps --cooldown --boom-relax-entry-rsi --boom-allow-opposing-htf H1 --stress
```
