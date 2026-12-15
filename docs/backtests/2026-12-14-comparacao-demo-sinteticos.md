# Teste Standard versus Zero Spread e sessão de sintéticos

## Execuções das duas demos

Em 14 de dezembro de 2026, foram abertos e fechados 0,01 lote em EURUSD e XAUUSD na Standard e nos contratos EURUSD.0 e XAUUSD.0 da Zero Spread. As quatro posições do teste terminaram fechadas. O horário abaixo é de Manaus. Comissão, taxa e swap vêm do histórico do MT5. O spread usa metade da diferença bid–ask registrada antes de cada envio. O desvio usa a diferença entre o preço executado e o lado executável da cotação observada, com sinal negativo quando favorável. As cotações do terminal web são amostras da tela.

| Demo e ativo | Entrada e saída | Preço de compra e venda | Comissão | Spread | Desvio | Custo estimado | Líquido MT5 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Standard, EURUSD | 10h26min51s e 10h26min51s | 1,07646 e 1,07638 | US$ 0,00 | US$ 0,08 | −US$ 0,01 | US$ 0,07 | −US$ 0,08 |
| Zero Spread, EURUSD.0 | 10h20min19s e 10h22min23s | 1,07622 e 1,07622 | US$ 0,20 | US$ 0,00 | US$ 0,00 | US$ 0,20 | −US$ 0,20 |
| Standard, XAUUSD | 10h26min56s e 10h26min56s | 3.699,04 e 3.698,93 | US$ 0,00 | US$ 0,16 | −US$ 0,08 | US$ 0,08 | −US$ 0,11 |
| Zero Spread, XAUUSD.0 | 10h24min53s e 10h25min21s | 3.700,02 e 3.697,71 | US$ 0,34 | US$ 0,00 | −US$ 0,06 | US$ 0,28 | −US$ 2,65 |

Taxas e swap foram zero em todos os testes. A Standard teve menor custo estimado nos dois ativos nesta amostra. O intervalo entre as entradas das contas foi de cerca de 6min32s no EURUSD e 2min04s no ouro. A Zero Spread ficou posicionada por mais tempo. O quadro separa o custo estimado do movimento do mercado no líquido e usa uma única ida e volta por ativo em cada conta. Os registros da Standard estão em `/state/demo-cost-probes-20261214/` na VPS.

## Sessão de sintéticos na Standard

A sessão começou com a reativação às 13h08 de 13 de dezembro. As quatro primeiras posições renderam **US$ 11,57 líquidos**. As nove seguintes somaram **−US$ 29,25**. O resultado final foi **−US$ 17,68**, com 7 ganhos em 13 posições fechadas. A queda de US$ 29,25 é medida no saldo realizado desde o pico observado e exclui oscilações de equidade durante as posições. Comissão, swap e taxas foram zero. A consulta do dia 14 ainda confirmou zero posições abertas em sintéticos.

| Índice | Operações | Ganhos | Líquido |
| --- | ---: | ---: | ---: |
| Volatility 75 | 3 | 1 | −US$ 19,41 |
| Volatility 100 | 10 | 6 | +US$ 1,73 |
| Boom 1000 | 0 | 0 | US$ 0,00 |

- **Volatility 75.** Duas compras `VOL_REVERSAL` perderam US$ 11,76 e US$ 12,72. Os sinais detectaram RSI saindo de um extremo e melhora do MACD enquanto o MACD ainda estava abaixo de zero. O monitor encerrou ambas após cerca de 10 a 11 minutos, com EMA8 abaixo da EMA21 nas duas saídas. São US$ 24,48 de perdas nessa configuração. O único ganho, US$ 5,07, veio de `VOL_TREND_PULLBACK`.
- **Volatility 100.** `VOL_REVERSAL` somou US$ 5,61 e `VOL_TREND_PULLBACK` somou US$ 2,15. `VOL_MEAN_REVERT` perdeu US$ 6,03. A comparação tem amostras de quatro, três e três operações, respectivamente.

O perfil clássico foi confirmado pelo agendamento da VPS após a reabertura. O motor continuou com Automatic Gold em XAUUSD, Forex em EURUSD, GBPUSD e USDJPY, e Cripto em BTCUSD, com entradas de sintéticos suspensas.
