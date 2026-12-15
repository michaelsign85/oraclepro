# Volatility 75 aos fins de semana

Em 14 de dezembro de 2026, a configuração da Deriv Demo na Hostinger ficou pronta para aceitar novas entradas de sintéticos aos sábados e domingos, no fuso `America/Manaus`. A ativação é manual, pela seção **Sintéticos** do painel. A restrição é conferida antes do envio da ordem. Se houver uma posição aberta na virada para segunda, a gestão continua enquanto o motor estiver operando. No momento da implantação, o mesmo processo continuou executando Ouro, Forex e BTC.

Para a próxima ativação, o Volatility 75 exige histograma MACD positivo para comprar numa reversão e negativo para vender. A exigência vale apenas para `VOL_REVERSAL` desse índice. As duas compras em 13 de dezembro que motivaram o teste registraram histogramas negativos e perdas de US$ 11,76 e US$ 12,72. O filtro barraria as duas entradas pelos valores registrados no motor.

## Replay A/B

Cada recorte começa com US$ 10.000 e usa o mesmo simulador, parâmetros de risco e histórico Deriv nas duas condições. O replay consulta apenas velas de sinal fechadas e simula a execução com M1. O cenário base inclui spread observado e slippage de 2 pontos. O cenário de estresse usa 1,5 vez o spread, slippage de 8 pontos e comissão simulada de US$ 6 por lote no ciclo completo. O swap simulado foi zero nos recortes. Entre 21h36 e 21h38 de 12/12, o histórico ficou sem velas e sem ticks. Para não presumir como uma posição teria se comportado nesse intervalo, o replay reiniciou o saldo e as posições às 21h39. Os horários da tabela são de Manaus. O trecho de novembro já havia sido analisado em estudo anterior.

| Recorte | Custo | Regra | Operações | Líquido (US$) | Drawdown (US$) |
| --- | --- | --- | ---: | ---: | ---: |
| 28–29/11 | Base | Atual | 43 | −141,79 | 160,69 |
| 28–29/11 | Base | MACD | 21 | −59,22 | 90,70 |
| 28–29/11 | Estresse | Atual | 13 | −55,00 | 80,83 |
| 28–29/11 | Estresse | MACD | 6 | −3,83 | 23,41 |
| 05–06/12 | Base | Atual | 39 | +21,49 | 151,00 |
| 05–06/12 | Base | MACD | 26 | −22,87 | 113,23 |
| 05–06/12 | Estresse | Atual | 11 | −33,46 | 93,84 |
| 05–06/12 | Estresse | MACD | 9 | −20,08 | 75,77 |
| 12/12 até 21h36 | Base | Atual | 21 | −148,61 | 155,43 |
| 12/12 até 21h36 | Base | MACD | 9 | −58,67 | 94,37 |
| 12/12 até 21h36 | Estresse | Atual | 10 | −108,66 | 114,51 |
| 12/12 até 21h36 | Estresse | MACD | 4 | −49,52 | 49,83 |
| 12/12 21h39–13/12 | Base | Atual | 31 | +10,32 | 74,91 |
| 12/12 21h39–13/12 | Base | MACD | 22 | −9,01 | 58,38 |
| 12/12 21h39–13/12 | Estresse | Atual | 18 | +21,89 | 58,20 |
| 12/12 21h39–13/12 | Estresse | MACD | 13 | −13,98 | 50,06 |

No cenário base, a soma dos resultados dos recortes passou de −US$ 258,59 para −US$ 149,77, com 134 e 78 operações. Sob estresse, passou de −US$ 175,23 para −US$ 87,41, com 52 e 32 operações. O drawdown caiu em todos os pares. O filtro também eliminou entradas lucrativas e piorou o líquido em três das oito comparações. O teste na demo é para medir redução de perdas e de drawdown fora da amostra. Na próxima sessão, vale conferir no painel as reversões barradas, o número de entradas, o líquido e o drawdown do Volatility 75.

Para voltar à regra anterior de reversão na VPS, ajuste `automatic_synthetics.volatility_strategy.vol75_confirm_reversal_macd_sign` para `false` em `/opt/oracle-mt5-wine/pilot/engine/settings-demo.json`. O motor lê essa configuração na próxima inicialização do perfil. O backup dos três arquivos alterados está em `/opt/oracle-mt5-wine/backups/sinteticos-fim-de-semana-20261214-144930`.
