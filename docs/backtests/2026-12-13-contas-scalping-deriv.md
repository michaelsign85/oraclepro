# Contas Deriv MT5 para scalping

13 de dezembro de 2026, horário de Manaus. A conta Deriv Demo Standard é a referência operacional do Oracle Pro. A Zero Spread é a primeira candidata à comparação, principalmente em Forex e Ouro. Uma decisão por ativo depende da comissão de abertura e fechamento aplicável ao cliente, do spread residual e dos preços que a conta realmente executa. [Tipos de conta do MT5](https://deriv.com/trading-platforms/deriv-mt5) · [Spreads e modelos de cobrança](https://deriv.com/academy/trading-guides/spreads-in-forex-and-what-influences-them)

| Conta | O que comparar |
| --- | --- |
| Standard / CFDs | Spread variável e comissão zero conforme a oferta Standard publicada. Cobre os ativos que o Oracle Pro usa hoje. |
| Zero Spread | Comissão por operação e eventual spread residual. A Deriv descreve spread zero na maior parte do tempo em certos ativos financeiros, com possibilidade de abertura do spread quando a liquidez diminui. |
| Financial, Gold e Crypto | Comparações específicas se as condições do instrumento forem melhores. São modalidades com cobertura distinta. |
| Swap-Free | Relevante para posições que passam pela virada. A Deriv informa que pode haver taxa administrativa depois do período de carência. |

[Tipos de conta e cobertura](https://deriv.com/help-centre-question/what-types-of-mt5-trading-accounts-does-deriv-offer) · [Glossário de cobranças](https://deriv.com/trading-terms-glossary)

## Primeira amostra da Standard

Nas 24 horas consultadas, o MT5 registrou 72 execuções geridas pelo Oracle Pro e 36 saídas, todas em Volatility 75 ou Volatility 100. Comissão, swap e taxas somaram zero nessa amostra. Os resultados do MT5 já incorporam os preços bid e ask das execuções. Uma compra feita no ask começa avaliada no bid. A diferença corresponde ao spread, que já afeta o resultado financeiro. [Termos de negociação da Deriv](https://deriv.com/terms-and-conditions/trading-terms)

A tabela usa 240 velas M1 fechadas de cada ativo. As de Forex e Ouro são da tarde de 11 de dezembro. As de BTC e índices vão de 09h19 a 13h18 de 13 de dezembro. O spread registrado pela vela foi convertido para dólares no lote mínimo via `order_calc_profit`, usando a cotação disponível na consulta. Os números são estimativas de spread e excluem slippage.

| Ativo | Lote mínimo | Mediana do spread M1 em US$ | P90 do spread M1 em US$ |
| --- | ---: | ---: | ---: |
| EURUSD | 0,01 | 0,04 | 0,06 |
| GBPUSD | 0,01 | 0,04 | 0,06 |
| USDJPY | 0,01 | 0,02 | 0,02 |
| XAUUSD | 0,01 | 0,15 | 0,16 |
| BTCUSD | 0,01 | 0,02 | 0,02 |
| Boom 1000 | 0,20 | 0,03 | 0,03 |
| Volatility 75 | 0,01 | 0,15 | 0,15 |
| Volatility 100 | 1,00 | 0,27 | 0,27 |

### Bid e ask em tempo real

Foram coletadas 12 cotações recentes de cada ativo entre 13h19min53s e 13h20min27s de 13 de dezembro. A conversão usa os lotes mínimos da tabela acima.

| Ativo | Mediana em pontos | P90 em pontos | Mediana em US$ | P90 em US$ |
| --- | ---: | ---: | ---: | ---: |
| BTCUSD | 18.424 | 19.317 | 0,18 | 0,19 |
| Boom 1000 | 17.305 | 17.315 | 0,35 | 0,35 |
| Volatility 75 | 1.472 | 1.472 | 0,15 | 0,15 |
| Volatility 100 | 27 | 27 | 0,27 | 0,27 |

O spread registrado nas velas M1 de BTC e Boom foi bem menor que o bid/ask da amostra instantânea. As duas janelas diferem em horário e a amostra de ticks é curta. Priorize cotação bid/ask e execução registrada no mesmo instante para estimar o custo de cada entrada. Trate resultados anteriores baseados no spread M1 desses ativos como sensíveis a essa hipótese.

## Critério de comparação

Compare o mesmo símbolo, volume, estratégia e horário em duas demos. Meça comissão e taxas de ambos os lados, spread em bid e ask, diferença entre preço solicitado e executado, volume mínimo, distância mínima de stop e taxas de rejeição. Use custo mediano, percentil 90, líquido por operação e drawdown. Registre swap se a posição passar pela virada. A tabela de remuneração do programa de parceiros se refere a pagamentos a parceiros e fica fora da estimativa de comissão do cliente. [Programa de parceiros da Deriv](https://docs.deriv.com/partners/ib-cfds-commissions-table.pdf)

Com volume e execução equivalentes, uma ida e volta de EURUSD a 0,01 lote na Zero Spread precisa custar menos que cerca de US$ 0,04 para superar a mediana desta amostra da Standard. No XAUUSD com 0,01 lote, o ponto de equilíbrio da amostra é cerca de US$ 0,15. Especificações e preenchimentos da Zero Spread ainda precisam de verificação na conta elegível. Para Boom, os termos da Deriv informam que a entrada e a saída usam o tick seguinte ao processamento no servidor. Isso torna o preço executado parte central do comparativo. [Termos de negociação da Deriv](https://deriv.com/terms-and-conditions/trading-terms)
