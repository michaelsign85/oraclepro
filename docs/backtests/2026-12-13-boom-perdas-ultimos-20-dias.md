# Perdas do Boom 1000 nos últimos 20 dias do backtest

A auditoria cobre as posições encerradas de 23 de novembro de 2026 às 00h até 13 de dezembro às 00h, UTC, com fim exclusivo. Os trades são do [replay contínuo de 60 dias](2026-12-13-boom-rsi25-h1-60-dias.md), com o capital e o estado de risco acumulados desde o início. Os horários das operações nas tabelas são de Manaus.

Em 13 de dezembro, o bot foi retomado na Deriv Demo com RSI mínimo de 38, veto de alta do H1 e novas entradas limitadas ao Boom 1000. O processo, a execução demo e um ciclo de decisão foram confirmados. O limite diário salvo continua em 5%. A posição USDJPY que já estava na conta continuava aberta na conferência.

## Parcela de custos

| Regra | Operações | Líquido base | Custos diretos base | Líquido no estresse | Custos diretos no estresse |
| --- | ---: | ---: | ---: | ---: | ---: |
| Atual | 1 | +US$ 14,07 | US$ 0,16 | +US$ 7,85 | US$ 6,24 |
| RSI 25 | 12 | −US$ 26,02 | US$ 1,94 | −US$ 95,71 | US$ 74,74 |
| RSI 25 e ajuste do H1 | 15 | −US$ 19,83 | US$ 2,42 | −US$ 104,84 | US$ 93,22 |

As 12 vendas do RSI 25 ocorreram nos mesmos minutos no custo base e no estresse. Sob estresse, a comissão simulada somou US$ 71,88, spread e slippage somaram US$ 2,86, e o swap foi zero. A perda de US$ 95,71 inclui US$ 74,74 de custos diretos, cerca de 78%, e US$ 20,97 de perda na decomposição das mesmas execuções antes desses custos. Houve cinco vendas perdedoras, somando −US$ 138,99, e sete ganhadoras, somando +US$ 43,28. Restritos às cinco perdedoras, os custos representaram US$ 31,13.

A passagem do custo base para o estresse piorou o resultado em US$ 69,69. Entraram US$ 71,88 de comissão e o resultado bruto das mesmas entradas, que já inclui spread e slippage, variou +US$ 2,19 pela execução simulada e pelo tamanho das posições. A decomposição usa o spread do minuto de saída da venda, o slippage do replay e o valor efetivamente simulado da comissão e do swap. Ela conserva os instantes de execução, então alterar os custos e rodar toda a estratégia pode mudar quais saídas acontecem.

## Vendas perdedoras do RSI 25 sob custos maiores

| Entrada em Manaus | RSI M5 | M15 / H1 | Líquido | Resultado antes dos custos diretos |
| --- | ---: | --- | ---: | ---: |
| 30/11 03h25 | 33,7 | Neutro / Neutro | −US$ 59,75 | −US$ 53,45 |
| 30/11 10h25 | 35,8 | Neutro / Neutro | −US$ 0,84 | +US$ 5,40 |
| 01/12 18h05 | 27,4 | Baixa / Baixa | −US$ 54,43 | −US$ 48,19 |
| 05/12 23h55 | 26,6 | Neutro / Neutro | −US$ 23,67 | −US$ 17,48 |
| 10/12 15h30 | 25,9 | Baixa / Baixa | −US$ 0,31 | +US$ 5,87 |

O piso atual de RSI 38 bloqueou as cinco perdedoras e seis vendas ganhadoras adicionais do cenário RSI 25. Essas 11 entradas adicionais somaram −US$ 103,56 sob estresse. A única entrada compartilhada rendeu +US$ 7,85 nesse trecho. As duas perdas pequenas vieram de ganhos nos preços que ficaram abaixo do custo de ida e volta.

Aplicar H1 de baixa somente às entradas com RSI abaixo de 38 excluiria três perdas e duas vitórias neste recorte. As ordens que cairiam nesse filtro somaram −US$ 69,40. A venda de 1º de dezembro passou pelo alinhamento de M15 e H1 e ainda perdeu US$ 54,43. Ela entrou por continuação sem reteste da EMA20, como as demais entradas adicionais. Esse recorte mede as ordens excluídas na sequência observada. Uma estratégia que usa o filtro pode ter outro tamanho de posição, outro intervalo após perdas e outra sequência de entradas.

Na combinação de RSI 25 e H1, a retirada do veto de alta também permitiu a venda de 23 de novembro às 16h50, com RSI 25,9, H1 em alta e perda de US$ 18,88 sob estresse. O custo estimado nessa perda foi US$ 6,17. A mesma flexibilização também liberou uma venda vencedora de US$ 9,78 em 6 de dezembro às 21h30 e uma perda de US$ 0,59 em 24 de novembro às 16h50.
