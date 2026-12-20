# Registro de avanços do Oracle Pro

Este registro reúne a retomada do projeto, a migração para a Hostinger e os resultados usados para decidir o que roda na Deriv Demo. Os números detalhados e os comandos dos replays estão no [índice dos backtests](README.md). Os horários operacionais usam Manaus, e as janelas dos backtests usam UTC.

## Revisão de 20/12/2026

- [Revisão de desempenho de BTC e sintéticos](revisao-desempenho-2026-12-20.md): 188 posições fechadas entre 13 e 19/12 somaram −US$ 412,33 na Deriv Demo. BTC anterior à Gen 5.29: −US$ 143,44; ouro: −US$ 129,90; sintéticos: −US$ 96,56, concentrados no Volatility 75 (−US$ 93,64 em 10 posições, 1 acerto); V100: −US$ 2,92 em 43 posições.
- A Gen 5.29 completou 48 decisões H1 por carteira sem entradas; o primeiro rompimento foi filtrado pela regra de duas perdas. O estudo prospectivo segue congelado.
- Recomendação registrada: suspender novas entradas sintéticas, manter a 5.29 em observação por 6 a 12 meses e corrigir a paridade de velas e o registro de spread antes de reativar.
- **Ajuste executado em 20/12 às 05h29 UTC:** os sintéticos foram desligados na demo (`mode` alterado de `crypto_synthetic` para `crypto`, com backup em `/state/engine-settings-before-pause-synthetics-20261220T052835Z.json`). O motor confirmou `trading.symbols = ['BTCUSD']`, `automatic_synthetics.enabled = false` e a Gen 5.29 ativa; o estudo prospectivo não foi alterado. A última perda antes do ajuste foi o V75 #4823049384, −US$ 16,60, levando o saldo a US$ 9.667,00. Detalhes na [seção 6.4 da revisão](revisao-desempenho-2026-12-20.md#64-ajuste-operacional-executado-20261220-0529-utc).
- **Paridade de velas no repositório:** as 11 leituras de OHLCV do módulo de sintéticos agora usam `closed_only=True`; teste `tests/test_synthetic_closed_candles.py`. A correção está no repositório, não no arquivo vivo, e deve ser validada em replay antes de reativar os sintéticos.

## Retomada em 19/12/2026

O último estado operacional documentado na Hostinger inclui BTCUSD, Boom 1000, Volatility 75 e Volatility 100 na Deriv Demo. Ouro e Forex ficaram pausados para o fim de semana. A pesquisa de Boom 500 e Crash 500 foi local. Nenhuma dessas candidatas foi ativada na demo ou no QuantLab.

| Frente | Resultado e referência |
|---|---|
| Aprendizado adaptativo | Os cinco supervisores voltaram a usar a mesma imagem local reconstruída. Não foi necessário adicionar swap. [Diagnóstico e verificações na VPS](backtests/2026-12-19-supervisores-adaptativos.md) |
| Proteção de lucro | Após a [sessão dos sintéticos](backtests/2026-12-19-sinteticos-reativacao.md), a demo recebeu a [proteção por risco inicial e ATR](backtests/2026-12-19-protecao-sinteticos.md). O monitor persiste o pico e o piso por posição. A execução pode ultrapassar o piso. |
| Volatility 100 | Mantivemos o veto H1 nas vendas após comparar oito fins de semana. [Gen 1.2](backtests/2026-12-19-v100-gen12.md) |
| Boom e Crash | Na [Gen 1.0](backtests/2026-12-19-boom-crash-gen1.md), as sete candidatas de scalping perderam na validação com spread da demo. Na [Gen 1.1](backtests/2026-12-19-boom-crash-gen11.md), o XGBoost não separou de forma consistente os sinais com e sem salto. |
| Captura de picos | A [Gen 1.2](backtests/2026-12-19-boom-crash-gen12.md) testou seis alternativas em 24 fins de semana e validou em outros 16. Bollinger teve o melhor saldo acumulado, ainda negativo em US$ 47,22 no Boom 500 e US$ 65,14 no Crash 500. Nenhuma alternativa passou na validação. |

**Ao retomar**, consultar a tabela da Gen 1.2 e conferir a diferença entre o spread negociável e o histórico antes de escolher outro experimento. A coleta de cotações executáveis ao longo do tempo permitiria testar a sensibilidade dos resultados ao spread. Nenhum novo experimento foi agendado.

Os relatórios, resultados agregados, simuladores e testes estão no Git. Os ticks históricos e arquivos detalhados de operações ficam localmente em `D:\trading\oracle-backtest-data\boom-crash-gen1`. Cada relatório indica as dependências e os comandos de reprodução. Os 47 testes selecionados de proteção, supervisores, Volatility 100 e Boom/Crash passaram no fechamento desta etapa.

## Retomada e hospedagem

- Encerramos os testes do repositório de trading de terceiros e retomamos o Oracle Pro com os perfis Automatic Gold, Forex, Cripto e Sintéticos e a integração com MetaTrader 5.
- O MT5 dependia de uma sessão Windows no computador do operador ou de uma VM externa. O acesso antigo à VM Windows na Azure usava o checkout `C:\oraclepro`. Depois de considerar uma VM gratuita na Oracle Cloud, usamos a VPS Hostinger que já estava disponível. O MT5, a ponte, o motor e o painel passaram a rodar na VPS.
- Criamos o projeto OraclePro no Supabase para restaurar login e preferências. O painel Flask passou a servir a interface restaurada em HTTPS pelo EasyPanel. O serviço de controle na VPS recebe comandos do painel e publica o estado do MT5 num volume compartilhado.
- O checkpoint `oraclepro-estavel-2026-12-12` preserva o código, os modelos base, os candidatos capturados e referências das imagens. São recursos distintos do volume do Wine, das credenciais, dos logs e dos dados do banco. [Manifesto do checkpoint](../deployed/README.md)
- O [guia de operação](operacao-hostinger.md) lista o painel, o SSH, os caminhos dos arquivos na VPS e o túnel para acesso gráfico ao MT5.

## Motor, painel e treinamento

| Área | Avanço |
| --- | --- |
| Controle | O painel voltou a ler posição, histórico, logs e estado do motor. O estado ativo exige conexão do MT5, processo do bot e permissão de execução demo. Os controles usam o socket local do serviço. |
| Ouro e Forex | O painel oferece seleção de candidatos treinados para Automatic Gold e Forex. O LSTM é combinado com regras técnicas nos perfis que usam IA. |
| Gestão de risco | O limite diário usa o realizado líquido mais o flutuante e bloqueia novas entradas quando o histórico da conta está indisponível. O motor mantém breakeven, trailing e monitoramento de posições, incluindo a gestão entre velas. |
| Sintéticos | A correção do intervalo agrupa negócios por posição fechada, soma lucro, swap, comissões e taxas e conta uma posição uma vez. A regra vigente aguarda dez minutos após uma perda e 30 minutos a partir de três perdas consecutivas. |
| EMA50 após perdas | O bloqueio passa a observar fechamentos de velas antes de validar um sinal. Um cruzamento durante o intervalo pode liberar o bloqueio. Os demais filtros e o intervalo continuam aplicados. |
| Treino do Boom | O painel mostra coleta, treino, falha e gravação do candidato. Diagnosticamos falta de memória na VPS e elevamos o limite do contêiner de 768 para 1.152 MiB. O candidato local do Boom teve acurácia balanceada de 50%, com todas as previsões na mesma classe. A entrada de Sintéticos em uso é técnica. |

O backtest usa velas fechadas para decidir entradas e M1 para estimar execução e drawdown. O motor em execução consulta o MT5 com mais frequência e a coleta ao vivo pode incluir a vela em formação. Os modelos de custos e a prioridade do stop quando alvo e stop aparecem no mesmo M1 estão especificados nos relatórios correspondentes.

## Principais resultados até 13 de dezembro de 2026

| Estudo | Resultado e decisão |
| --- | --- |
| Ouro e BTC em outro período | A confirmação técnica do ouro nas entradas de IA reduziu o líquido e piorou o drawdown naquele recorte. O breakeven com lucro no BTC melhorou a perda sob estresse, com resultado ainda negativo. As mudanças ficaram em pesquisa. [Resultados de ouro e BTC](backtests/2026-12-12-ouro-btc-fora-da-amostra.md) |
| Concentração de vendas do ouro | Houve 22 vendas e uma compra no extrato analisado. O candidato LSTM classificou todas as amostras de validação na mesma classe. O estudo registrou a diferença entre velas fechadas no treino e a coleta ao vivo. [Auditoria do ouro](backtests/2026-12-12-auditoria-vendas-ouro.md) |
| Sintéticos na Deriv Demo | A sessão analisada perdeu US$ 70,53. Volatility 75 concentrou a perda e revelou a falta de intervalo após certos fechamentos. Corrigimos a contagem e a consulta ao histórico por posição. [Auditoria da sessão](backtests/2026-12-12-sessao-sinteticos.md) |
| Volatility 75 e Volatility 100 | O intervalo corrigido e a confirmação de reversões reduziram o prejuízo do Volatility 75 no período testado. O resultado ainda foi negativo. No Volatility 100, o intervalo corrigido piorou o líquido naquele recorte. [Backtest dos sintéticos](backtests/2026-12-12-backtest-sinteticos.md) |
| Boom 1000, TrendShift e ADX | Em 30 dias, os dois ajustes reduziram bloqueios e produziram as mesmas 15 operações da regra atual. O líquido passou de +US$ 93,07 no custo base para +US$ 7,69 no estresse. [Comparação de TrendShift e ADX](backtests/2026-12-13-boom-trendshift-adx-30-dias.md) |
| Boom 1000, M15, H1 e RSI | Relaxar M15 gerou zero entradas adicionais. Relaxar H1 gerou duas vendas com ganho no recorte de 30 dias. O teste do RSI 25 revelou um bloqueio que aguardava o cruzamento da EMA50 apenas depois de validar uma venda. A correção retomou a análise e ficou na VPS. [Teste dos filtros](backtests/2026-12-13-boom-m15-h1-rsi.md) e [reteste da EMA50](backtests/2026-12-13-boom-ema50-rsi.md) |
| Boom 1000, escolha da regra em 60 dias | A combinação RSI 25 e H1 teve maior líquido no custo base. Sob estresse, a regra atual foi a única lucrativa, com +US$ 15,78 e drawdown de US$ 41,81. O RSI 25 sozinho ficou em −US$ 22,62 e a combinação ficou em −US$ 22,30, com drawdown próximo de US$ 146 nas duas variantes. [Comparação de 60 dias](backtests/2026-12-13-boom-rsi25-h1-60-dias.md) |
| Custos e H1 condicional no Boom | Nos últimos 20 dias, US$ 74,74 dos US$ 95,71 de perda do RSI 25 sob estresse vieram de custos simulados. Exigir H1 baixista só quando `25 ≤ RSI < 38` reduziu o drawdown frente ao RSI 25. Na validação de nove dias, o filtro teve líquido de −US$ 0,12 sob estresse, e o RSI 25 sozinho teve +US$ 7,80. [Custos e perdas](backtests/2026-12-13-boom-perdas-ultimos-20-dias.md) e [validação em outro período](backtests/2026-12-13-boom-h1-condicional-validacao.md) |

## Configuração operacional verificada em 13/12/2026

A instância da Hostinger continuou operando na Deriv Demo com novas entradas limitadas ao **Boom 1000 Index**, piso de **RSI 38**, veto de alta do H1 e limite diário de **5%**. O bot foi retomado em 13 de dezembro às 01h52, horário de Manaus. Às 02h18, a leitura registrou 26 avaliações, 17 bloqueios de TrendShift, nove por baixa atividade e zero posições ou negócios de Boom desde a retomada.

As opções alternativas de RSI e H1 estão instaladas no motor como parâmetros desativados e específicos do Boom 1000. O filtro que exige H1 de baixa apenas para RSI abaixo de 38 foi implementado no replay. O histórico de barras e os resultados detalhados de cada simulação ficam em `D:\trading\oracle-backtest-data`. Os relatórios registram as janelas, custos, drawdowns e hashes dos conjuntos usados.
