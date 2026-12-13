# Comparação histórica do ouro e do BTC

Este teste compara uma mudança de cada vez com a regra atual. As regras foram definidas a partir do extrato de dezembro e avaliadas em janelas anteriores, sem usar as operações que motivaram as mudanças.

| Ativo | Janela de avaliação em UTC | Mudança experimental |
| --- | --- | --- |
| XAUUSD | 7 a 30 de setembro de 2026 | Exigir confirmação da técnica na direção da ordem somente nas entradas `AI_CONFIRMED`. |
| BTCUSD | 5 a 28 de outubro de 2026 | No gatilho de breakeven atual, tentar travar 10% do risco inicial em lucro. Se faltar distância mínima para o stop, usar o breakeven original naquele gatilho. |

A Deriv Demo retornou cobertura M1 suficiente para ouro em setembro e para BTC em outubro. Cada ativo usa a mesma janela, os mesmos dados, o mesmo modelo e as mesmas regras de custo para comparar controle e candidato. O arquivo dos pesos BTC registra que foi salvo em 1º de abril de 2026. Para o candidato XAUUSD `225c2ef21b37`, o início estimado da janela de 12 mil velas fica em outubro, reconstruído a partir das velas e do início da região de teste do treinamento em 30 de novembro.

## Método

- Saldo inicial separado de US$ 10.000 para cada ativo e corrida. Replay com sinais do motor restaurado, velas fechadas de M5, M15 e H1, dimensões de posição do perfil demo, filtro de spread, limites de posições, resfriamento adaptativo e limite de perda diária por ativo. As variações não reotimizam limiares.
- Controle e proposta usam breakeven, trailing stop, Smart Position Monitor, reavaliação da IA e saídas antecipadas. O replay atualiza a gestão no fechamento de cada M1 e a proteção vale a partir da barra seguinte. O motor da VPS consulta a posição com mais frequência. Quando a mesma M1 toca o stop e o alvo, considera-se o stop primeiro. A máxima queda é calculada pela curva de patrimônio marcada em fechamentos M1, incluindo posições abertas.
- O cenário base usa o spread histórico da barra, dois pontos de derrapagem por execução a mercado ou stop e comissão zero, como no extrato da demo. O cenário de estresse usa spread de ouro 1,5 vez maior e derrapagem de US$ 0,05 no preço, spread mínimo de US$ 25 no preço do BTC e derrapagem de US$ 2 no preço, e US$ 6 de comissão por lote em cada ida e volta. O swap é estimado com os parâmetros atuais do contrato e rollover às 22h00 UTC. O saldo líquido já incorpora o efeito de spread, derrapagem, comissão e swap.
- São testes por ativo, sem compartilhar margem ou patrimônio com Forex. As velas M1 e o spread por barra aproximam a sequência de ticks, os fills e a liquidez. As séries de preços e os pesos de IA ficam no workspace.

## Resultados

| Ativo | Custos | Regra | Operações | Acerto | Lucro líquido | Drawdown máximo | Comissão | Swap |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ouro | Base | Atual | 506 | 54,74% | +US$ 375,08 | US$ 470,55 | US$ 0,00 | +US$ 13,40 |
| Ouro | Base | Com confirmação técnica | 392 | 53,57% | +US$ 214,03 | US$ 637,01 | US$ 0,00 | +US$ 13,20 |
| Ouro | Estresse | Atual | 504 | 54,76% | +US$ 148,34 | US$ 673,41 | US$ 176,46 | +US$ 12,20 |
| Ouro | Estresse | Com confirmação técnica | 396 | 54,80% | −US$ 7,93 | US$ 717,97 | US$ 139,26 | +US$ 13,20 |
| BTC | Base | Atual | 134 | 55,22% | −US$ 32,44 | US$ 150,02 | US$ 0,00 | −US$ 3,97 |
| BTC | Base | Com breakeven em lucro | 136 | 57,35% | −US$ 65,95 | US$ 160,81 | US$ 0,00 | −US$ 3,97 |
| BTC | Estresse | Atual | 126 | 38,89% | −US$ 611,87 | US$ 630,22 | US$ 75,60 | −US$ 3,97 |
| BTC | Estresse | Com breakeven em lucro | 128 | 44,53% | −US$ 546,10 | US$ 564,45 | US$ 76,80 | −US$ 3,97 |

## Leitura do ouro

Com custos base, o filtro reduziu o número de operações de 506 para 392, reduziu o lucro em US$ 161,05 e elevou o drawdown em US$ 166,46. As 224 entradas da estratégia atual que deixaram de aparecer somaram −US$ 21,64. A sequência de posições e resfriamentos mudou e surgiram 110 novas entradas, que somaram −US$ 182,26. Esse efeito explica por que excluir operações de um extrato com as demais fixas pode dar uma conclusão diferente de simular a estratégia inteira. O filtro também piorou o drawdown no estresse e levou o saldo de +US$ 148,34 a −US$ 7,93. O candidato fica em pesquisa.

## Leitura do BTC

Com custos base, o breakeven com lucro elevou o acerto de 55,22% para 57,35%, mas aumentou a perda média de US$ 13,16 para US$ 14,07. Nas 134 entradas comuns, a regra nova reduziu o resultado em US$ 7,29. As duas entradas que surgiram após saídas mais cedo somaram −US$ 26,22. Em duas entradas comuns, saídas pelo trailing original de US$ 6,87 e US$ 16,10 viraram saídas mais cedo de US$ 2,10 e US$ 6,51. Com custos de estresse, o novo stop melhorou o saldo em US$ 65,77, mas a estratégia continuou negativa. O candidato não segue para produção com esses resultados.

## Reproduzir

A partir de `D:\trading`, com Python 3.11, TensorFlow 2.20, NumPy e pandas, aponte o script para a cópia restaurada do motor, o pacote do MT5 com o ouro, os pesos e as configurações, e o pacote de velas do BTC. Usou-se Keras 3.16.0 para carregar o ouro e 3.13.2 para o BTC. O replay usa uma implementação local das consultas MT5 e não se conecta à corretora.

```powershell
python oraclepro/docs/backtests/replay_pair.py `
  --pilot-dir oracle-wine-test `
  --gold-bundle oracle-backtest-data/deriv-mt5-2026-sep.json.gz `
  --btc-bars oracle-backtest-data/deriv-mt5-btc-2026-oct.json.gz `
  --out oracle-backtest-data/BTCUSD-base-candidate.json `
  --symbol BTCUSD --case base candidate
```

As opções de cenário são `base` e `stress`. As opções de regras são `current` e `candidate`. Use `XAUUSD` para a outra comparação.

| Entrada | SHA-256 |
| --- | --- |
| Pacote histórico e pesos | `736790c1ca18d78dbc1431a6cd54427616083f8491a85b177f5ad404307c4fa9` |
| Pacote de velas do BTC | `e6f84ccf6a9657d1271a04d6db262927f102bea700d81bf8fbb2ddb98e3538e1` |
| Modelo XAUUSD | `e1a8af124cefb1bdede4b71dd0bf8815c88e37cf061539393750edb34c2d1cea` |
| Modelo BTCUSD | `da7b0ba088661f0f43186aacf806d9152b91171a8590a394e18a1c244223b66e` |
| Motor restaurado `main.py` | `ff0feca682f0c846426699804eb9462823dd63d69b4e240f348ac90350e2a69d` |
| Gestor de risco restaurado | `256134da2053cdcb8a54d418673f1965509c50752433834f4ff93f6c5696aa85` |
| Módulo Automatic Gold | `73f1cac69ebc156ae03966fb5b5cc08a6afe50b19bdb55e20f4487b5cbb4fa12` |
| Módulo de sinais de IA | `a058e5e34cbef0e0628fd00f63bef7f4b53f2cea80f9f2aae3a31c196813c747` |
