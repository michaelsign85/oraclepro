# Proteção de lucro dos sintéticos na Deriv Demo

Em 19/12 às 01h40 de Manaus, o motor da VPS foi recarregado após duas consultas consecutivas sem posições abertas ou ordens pendentes. O terminal MT5 continuou conectado. A configuração permanece em BTCUSD, Boom 1000, Volatility 75 e Volatility 100. A mudança é restrita à gestão dos sintéticos do bot na demo.

## Funcionamento

O monitor usa o preço executável de saída (bid na compra e ask na venda), com intervalo alvo de três segundos entre verificações durante a espera entre velas. A latência do MT5 e outros cálculos podem aumentar o intervalo. A proteção virtual exige o motor, o MT5 e as cotações em funcionamento. A proteção física permanece na corretora. O SL pode avançar até a entrada assim que permitido e depois acompanhar o lucro, respeitando a distância mínima, congelamento e grade de preço. O TP permanece inalterado.

O risco R corresponde à distância entre o preço de abertura e o SL inicial. O pico observado por posição aciona a seguinte tabela. Vale o maior piso entre a tabela e as faixas de ATR do índice.

| Pico em R | Fração do pico a preservar |
|---:|---:|
| 0,10 | 0% (entrada) |
| 0,20 | 30% |
| 0,25 | 50% |
| 0,75 | 60% |
| 1,25 | 70% |
| 2,00 | 75% |

O monitor salva o pico e o piso em `/state/synthetic-protection.json`. Ao atingir o piso, solicita saída a mercado sem aguardar os 600 segundos da avaliação de prejuízo. Uma rejeição mantém a intenção de fechamento para nova tentativa com cotação recente. A execução pode ocorrer abaixo do piso. Sem ativação, a gestão de perdas anterior continua válida.

No Boom a rotina anterior consultava campos de micro-scalping ausentes em BoomCrashStrategyConfig. O monitor da demo agora usa os parâmetros de ATR existentes e mantém o SL e o TP da corretora. As entradas, modelos, limites de risco e a gestão de BTC permanecem iguais.

## Validação

54 testes locais passaram, incluindo cenários BUY e SELL, distâncias mínimas, recusa de alteração e fechamento, recuperação de pico e integração dos três índices com a configuração do motor. O replay de amostras do monitor na VPS gerou sinal de saída às 01h09min50s no V75 com US$ 1,25 flutuante. O V100 ficou abaixo do gatilho. O replay usa amostras discretas de lucro, sem simular os preços de execução das novas ordens. Ver [sessão original](2026-12-19-sinteticos-reativacao.md).

Backup do arquivo anterior na VPS em `/opt/oracle-mt5-wine/synth-guard-v1/main.py.before`. Para auditar a versão, procurar no log do motor por `Proteção sintética v1`, `BREAKEVEN virtual`, `TRAILING físico` e `TRAILING virtual`. Conferir os negócios efetivos no MT5.
