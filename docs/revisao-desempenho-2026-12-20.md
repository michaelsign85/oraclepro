# Revisão de desempenho · BTCUSD e sintéticos · 20/12/2026

**Leitura:** 20/12/2026, 04h40 UTC (00h40 de Manaus). Conta Deriv Demo 41356269, saldo US$ 9.683,60, sem posições abertas. Estudo prospectivo da Gen 5.29 com 48 decisões H1 por carteira e nenhuma entrada. **Atualização operacional às 05h29 UTC:** nova perda sintética de US$ 16,60 e desligamento dos sintéticos na demo; ver seção 6.4.

**Escopo:** revisão do Oracle Pro na semana de 13 a 19/12/2026, com foco em BTCUSD e nos sintéticos Boom 1000, Volatility 75 e Volatility 100. Também foram conferidos os resultados de ouro e Forex porque aparecem na mesma conta e ajudam a explicar o resultado acumulado.

**Método:** leitura dos logs e estados da VPS, dos resultados fechados do MT5 (consulta por ticket e conferência de janelas em `history_deals_get`), dos CSVs da Gen 5.29, dos relatórios de backtest do projeto e de fontes públicas. Até 04h40 UTC nenhuma ordem, configuração ou código de produção havia sido alterado; o ajuste operacional posterior está registrado na seção 6.4. O resultado líquido inclui lucro, swap, comissão e taxa.

## Resumo executivo

- **A conta demo perdeu US$ 412,33 em 188 posições fechadas entre 13 e 19/12.** O maior contribuinte foi o BTC anterior à Gen 5.29 (US$ 143,44), seguido de perto pelo ouro (US$ 129,90) e pelos sintéticos (US$ 96,56).
- **Os sintéticos não estão em uma fase ruim: estão pagando por uma hipótese sem vantagem demonstrada.** O Volatility 75 teve 10 posições, 1 acerto e US$ 93,64 de perda; o Volatility 100 teve 43 posições, 21 acertos e US$ 2,92 de perda; o Boom 1000 não operou. A perda sintética está concentrada no V75.
- **O prejuízo do BTC não é da Gen 5.29.** As 22 posições de BTC (10 acertos, US$ 143,44 de perda) ocorreram entre 13 e 16/12, antes da ativação da 5.29, com a estratégia anterior e lote fixo de 0,10 BTC. A 5.29 está em observação desde 18/12 e ainda não entrou.
- **É cedo para julgar a 5.29, mas também é cedo para promovê-la.** Em 48 decisões H1 não houve nenhum SELL original; o único rompimento de venda apareceu em 20/12 04h UTC e foi corretamente filtrado porque o gatilho de duas perdas (`loss2`) ainda não existia. O desenho prevê cerca de 10 a 11 operações por mês em 2026, sendo apenas 2 a 3 do complemento. Trinta dias servem para verificar execução e telemetria, não para provar lucro.
- **Recomendação imediata:** suspender novas entradas sintéticas (no mínimo desativar o V75 e tratar o V100 como paper) e manter a 5.29 congelada, sem ajustes de parâmetro no meio da janela prospectiva. O esforço de pesquisa deve ir para uma perna comprada de BTC, para a seleção walk-forward e para a qualidade das saídas, não para mais variantes de indicadores em índices gerados por RNG.

## 1. O que a conta demo fez entre 13 e 19/12

| Ativo | Posições | Acertos | Líquido (US$) |
|---|---:|---:|---:|
| BTCUSD (estratégia anterior à 5.29) | 22 | 10 | −143,44 |
| XAUUSD | 56 | 27 | −129,90 |
| Volatility 75 Index | 10 | 1 | −93,64 |
| GBPUSD | 15 | 7 | −21,00 |
| EURUSD | 22 | 10 | −14,70 |
| USDJPY | 20 | 8 | −6,73 |
| Volatility 100 Index | 43 | 21 | −2,92 |
| **Total** | **188** | **84** | **−412,33** |

O total foi corrigido de 187 para 188 posições após conferência direta nos deals do MT5: uma posição V100 aberta em 19/12 às 21h18 (Manaus), com +US$ 0,06, não aparecia na extração inicial dos logs porque a linha de abertura não foi registrada. O magic 202603 e o resultado foram confirmados no MT5.

Os sintéticos somam 53 posições e US$ 96,56 de perda (23,4% do prejuízo da amostra). O ouro e o Forex, que estavam pausados no fim de semana, também terminaram negativos no acumulado; não há uma frente lucrativa compensando as outras.

Por data de abertura (Manaus):

| Data | Posições | Líquido (US$) |
|---|---:|---:|
| 13/12 | 32 | −13,75 |
| 14/12 | 57 | −156,98 |
| 15/12 | 18 | −58,94 |
| 16/12 | 21 | −54,73 |
| 17/12 | 20 | −49,05 |
| 18/12 | 0 | 0,00 |
| 19/12 | 40 | −78,88 |

A amostra é curta e alguns dias foram dominados por uma única posição: 14/12 teve −162,34 de ouro e 16/12 teve −106,79 de BTC. Isso é mais um motivo para não trocar regras com base em poucos dias. O caso dos sintéticos é diferente: a perda ao vivo apenas confirma um resultado que já aparecia nos backtests e na pesquisa independente.

## 2. Sintéticos: o problema é a expectativa, não o parâmetro

### 2.1 Resultado ao vivo

Em 13 e 19/12, os únicos dias com entradas sintéticas na amostra:

| Ativo | Posições | Acertos | Líquido (US$) | Média por posição (US$) |
|---|---:|---:|---:|---:|
| Volatility 75 Index | 10 | 1 | −93,64 | −9,36 |
| Volatility 100 Index | 43 | 21 | −2,92 | −0,07 |
| Boom 1000 Index | 0 | 0 | 0,00 | — |

No dia 19/12, com atribuição por estratégia disponível nos logs:

| Ativo e estratégia | Posições | Acertos | Líquido (US$) |
|---|---:|---:|---:|
| V100 · VOL_MEAN_REVERT | 7 | 3 | +0,98 |
| V100 · VOL_REVERSAL | 12 | 4 | +0,93 |
| V100 · VOL_TREND_PULLBACK | 13 | 7 | −6,62 |
| V100 · não identificada no log | 1 | 1 | +0,06 |
| V75 · VOL_BREAKOUT | 2 | 0 | −14,55 |
| V75 · VOL_MEAN_REVERT | 2 | 0 | −31,80 |
| V75 · VOL_REVERSAL | 2 | 0 | −27,60 |
| V75 · VOL_TREND_PULLBACK | 1 | 0 | −0,28 |

Nenhuma das estratégias do V100 ganhou dinheiro de forma relevante; o melhor saldo foi +US$ 0,98 em 7 operações, indistinguível de zero. O total do V100 no dia é 33 posições, 15 acertos e −US$ 4,65; o V75 soma 7 posições e −US$ 74,23. No V75, todas as famílias perderam e a maior perda individual foi de US$ 24,53.

### 2.2 Por que o V75 concentra a perda

O risco configurado é 0,5% por operação, mas o código aplica limites adicionais:

- O teto de perda para índices de volatilidade é `max(15, 0,30% do saldo)` — cerca de US$ 29 na conta atual (`deployed/pilot/engine/modules/automatic_synthetics.py`, linhas 2391–2399).
- O lote mínimo do V100 é 1,00 e o teto fixo de volume é 1,00 lote (`automatic_synthetics.py`, linhas 2341–2343). Como um lote do V100 arrisca poucos dólares, o V100 opera com cerca de US$ 3 de risco, ou 0,03% do saldo.
- O V75 tem lote mínimo 0,01 e consegue usar o teto de risco, operando com aproximadamente US$ 25 a 35 por posição.

Ou seja: o V75 perde mais porque cada aposta é cerca de oito a nove vezes maior que a do V100, não porque o V100 tenha uma vantagem real. Aumentar o lote do V100 sem mostrar vantagem líquida apenas aumentaria a velocidade da perda.

### 2.3 O que os backtests já diziam

- **Volatility 100, Gen 1.2:** 301 operações, resultado antes dos custos de +US$ 5,67. Spread estimado de US$ 82,11, desvio de US$ 11,94 e swap de US$ 0,26 transformaram isso em −US$ 88,64. A referência e as demais variantes foram negativas na base. A exceção foi a exploração `sellPB10` (20 operações, +US$ 10,04), com spread limitado e que cai para −US$ 3,48 sem os três maiores ganhos; `sellPB` teve +US$ 10,37 apenas no cenário de estresse, mas −US$ 31,75 na base. Ver [Gen 1.2 do V100](backtests/2026-12-19-v100-gen12.md).
- **Boom e Crash, Gen 1.0 a 1.2:** todas as candidatas perderam quando o spread da demo foi usado. A Gen 1.2 testou seis alternativas em 24 fins de semana e validou em outros 16; o melhor saldo acumulado ainda foi negativo em US$ 47,22 no Boom 500 e US$ 65,14 no Crash 500. Ver [Gen 1.0](backtests/2026-12-19-boom-crash-gen1.md), [Gen 1.1](backtests/2026-12-19-boom-crash-gen11.md) e [Gen 1.2](backtests/2026-12-19-boom-crash-gen12.md).
- **Spread:** no Boom 1000, a média das medianas históricas do arquivo era 0,1546, mas o preço negociável observado no MT5 em 19/12 tinha spread de 1,7285. A diferença é grande o bastante para explicar por que candidatas positivas no arquivo histórico não sobrevivem na demo. Ver a seção de custos da [Gen 1.0](backtests/2026-12-19-boom-crash-gen1.md).

### 2.4 Pesquisa externa: três linhas independentes, o mesmo resultado

| Fonte | O que encontrou | Leitura para o Oracle Pro |
|---|---|---|
| [quantum-tick](https://github.com/dtwijesekara/quantum-tick) e [achados](https://github.com/dtwijesekara/quantum-tick/blob/main/docs/research/RESEARCH_FINDINGS.md) | 129.599 velas M1 do R75: autocorrelação de direção abaixo de 0,005 em todos os lags testados, teste de sequências não significativo, continuação de sequências entre 49,6% e 50,4%. Oito famílias de padrões ficaram em 47–51% de acerto contra uma linha de equilíbrio de 54,1% derivada do payout. Testou também martingale e concluiu que não cria vantagem. | O RNG não tem memória direcional detectável. O problema não é o indicador; é a natureza do ativo. |
| [NoEdge-Bench](https://github.com/nexusfinancial-dev/noedge-bench) | Modelos testados em feed sintético sem memória: AUC 0,5008 (regressão logística), 0,4955 (gradient boosting), 0,4981 (momento), 0,4976 (reversão), contra 0,5000 da moeda. Teste de permutação p = 0,83. O primeiro resultado do projeto tinha AUC 0,74 por vazamento de look-ahead; ao remover, caiu para 0,50. | Serve como alerta metodológico: resultados “bons” em sintéticos podem ser vazamento ou sorte. Exige teste de nulidade e causalidade. |
| [Orphy123/deriv-research](https://github.com/Orphy123/deriv-research), [FINDINGS](https://github.com/Orphy123/deriv-research/blob/main/FINDINGS.md) | 90 dias, com cerca de 7,6 milhões de ticks de Boom 1000 e 7,5 milhões de Crash 1000. O intervalo entre picos é compatível com um processo de Poisson sem memória; o drift pós-pico não difere de janelas aleatórias em 50, 100, 300 ou 600 ticks. Custo de ida e volta de cerca de 1.430 pontos, próximo do drift observado em 300–600 ticks. | A hipótese de “capturar o drift depois do pico” foi falsificada. O drift entre picos é compensação pelo risco do pico, não lucro livre; com o spread, fica negativo antes do risco do pico. |
| [deriv-alpha-search](https://github.com/dtwijesekara/deriv-alpha-search), [RESULTS](https://github.com/dtwijesekara/deriv-alpha-search/blob/main/RESULTS.md) | 1.584 hipóteses em 26 símbolos e 7 famílias, todas avaliadas contra o payout real e submetidas a in-sample, fora da amostra, holdout e correção de Benjamini-Hochberg cumulativa. Nenhuma sobreviveu. O maior “edge” bruto (+4,56 p.p.) tinha p = 0,023, mas o corte para 1.584 testes era cerca de p < 0,00003; não chegou ao fora da amostra. O martingale, aplicado às sequências reais, quebrou a conta na maioria dos cenários. | A busca por padrões em sintéticos é uma fábrica de falsos positivos; sem correção cumulativa de múltiplos testes, qualquer resultado positivo é anedota. |
| [Deriv · Synthetic Indices](https://deriv.com/markets/derived-indices/synthetic-indices) e [Crash/Boom](https://deriv.com/derived-indices/crash-boom-indices) | Os índices sintéticos são gerados por RNG criptograficamente seguro, sem ordem de compra e venda real, e não reagem a notícias. A FAQ da Deriv diz que, sem livro de ordens, eles “podem não ser bem adequados a indicadores técnicos” e que padrões históricos e correlações de curto prazo são coincidência. Crash/Boom usam um modelo de probabilidade por tick com número médio de ticks entre picos (150, 300, 600, 1.000 etc.). | Não existe fluxo informado nem book para explorar. Em Crash/Boom, a direção do pico é determinística, mas o instante é probabilístico. |
| [gatiella/otc-predictor](https://github.com/gatiella/otc-predictor) | Repositório que promete “acurácia de 60%+” com reversão, momento e padrões, mas não apresenta backtest com custos, amostra fora de treino nem intervalo de confiança. | Não deve ser usado como evidência. É o tipo de projeto que a própria literatura de overfitting alerta. |

Do lado acadêmico, a literatura de momento de série temporal sustenta que **tendência pode existir em cripto em horizontes longos** — por exemplo, o estudo de [TSMOM em criptomoedas](https://zenodo.org/records/19671502) relata retorno anualizado de 18,03% antes do ETF e 28,58% depois, com Sharpe subindo de 0,82 para 1,22, mas sem diferença estatisticamente significativa entre os períodos (p = 0,5835). Ele reforça uma perna de tendência em BTC em horizonte diário/semanal, não uma vantagem direcional em índices sintéticos de tick.

## 3. BTC: o que está acontecendo de fato

### 3.1 A perda da semana é da estratégia antiga

As 22 posições de BTC da semana foram abertas entre 13 e 16/12, antes da Gen 5.29, com lote fixo de 0,10 BTC e a gestão descrita em [BTCUSD · ensaio da estratégia F](btc-demo-f.md). Foram 10 acertos e 12 perdas, saldo de −US$ 143,44. A pior operação foi uma venda de 16/12 com −US$ 106,79; o relatório de [ensaio da F](btc-demo-f.md) mostra que a regra anterior exigia 0,50R de lucro em fechamento M15, o lucro aberto máximo ficou em cerca de US$ 35,55 (menos de 0,50R) e a operação terminou no stop. O problema não foi só o sinal: foi o tamanho fixo de 0,10 BTC, que com um stop de mais de US$ 1.000 por BTC arriscava mais de 1% do saldo por operação, acima do teto de 0,75% que a nova geração usa.

A Gen 5.29 usa lote calculado pelo risco, teto de 0,75% por entrada, exposição máxima de 50% e 0,10 BTC. O pior resultado simulado em 2025–26 é −US$ 84,92, compatível com o teto; não é o mesmo perfil de risco da estratégia antiga.

### 3.2 A Gen 5.29 ainda não operou — e isso é esperado

O estudo prospectivo começou em 18/12/2026 05h UTC e vai até 17/01/2027 05h UTC, com 720 decisões H1 previstas. Até 20/12 04h UTC:

| Carteira | Decisões H1 | Entradas | Líquido (US$) |
|---|---:|---:|---:|
| 5.24 (SELL original) | 48 | 0 | 0,00 |
| 5.28 (gatilho do Head Trader) | 48 | 0 | 0,00 |
| 5.29 (`loss2`) | 48 | 0 | 0,00 |

Não houve nenhum SELL original nas 48 horas. O primeiro rompimento de venda apareceu na decisão de 20/12 04h UTC, mas foi filtrado porque o `loss2` exige duas perdas anteriores do SELL de referência dentro de 30 dias; com `run = 0`, o complemento ainda não está habilitado. O comportamento está correto em relação ao desenho de [acompanhamento da 5.29](btc-observacao-529.md). O SELL de referência é simulado dentro do próprio estudo (`shadow/observe529/study.py`): mesmo que a 5.24 não opere na demo, as perdas simuladas entram no `run` e podem habilitar o `break_sell`. O gatilho não depende de uma operação real da 5.24; faltaram SELLs e duas perdas na referência.

Em 2026, a 5.29 fez 123 operações na simulação, das quais 31 de `break_sell`, em cerca de 347 dias. A taxa é de aproximadamente 0,35 operação por dia, ou 10 a 11 por mês. Em 30 dias de estudo, o esperado é uma amostra pequena, e apenas 2 a 3 operações do complemento. **48 horas sem trade não são falha da estratégia; são a frequência normal de um sistema que espera confluência.**

### 3.3 O que o backtest da 5.29 realmente mostra

Números da tabela principal do [relatório da Gen 5.29](../../quantlab-results/gen529-btc/BTC-Gen-529.html), 2025–26, capital de US$ 10 mil reiniciado por ano, M15:

| Estratégia | Operações | Custos (US$) | Líquido (US$) | DD % | Líquido sob estresse (US$) | DD estresse % |
|---|---:|---:|---:|---:|---:|---:|
| SELL 5.24 | 196 | 178,23 | 1.241,66 | 3,63 | 909,13 | 3,97 |
| Gen 5.28 · complemento | 268 | 213,59 | 1.531,01 | 5,13 | 1.300,89 | 5,45 |
| **Gen 5.29 · `loss2`** | **259** | **224,88** | **1.889,91** | **4,30** | **1.297,61** | **5,20** |
| Seletor walk-forward | 235 | 202,89 | 1.622,42 | 4,30 | 1.122,46 | 5,20 |
| `d21` fixo | 245 | 198,29 | 1.532,80 | 3,27 | 1.203,96 | 4,58 |

A 5.29 superou as referências nos mesmos dados, e o resultado continua positivo na média mesmo com custos altos, mas com margem menor. Há cinco reservas importantes:

1. **O próprio relatório avisa que os anos já foram explorados em gerações anteriores** e que os resultados “não constituem validação inédita”. O histórico de 2024–26 já foi usado para testar dezenas de variações; isso aumenta o risco de sobreajuste.
2. **O seletor trimestral não usa `loss2` em 2026.** Ele escolheu `loss2` em 2025 e passou a `d21` a partir de outubro de 2025 e a `d14` em julho de 2026. O resultado do seletor, que é a medida mais honesta de uma regra que só usa o passado, é 1.622,42 — menor que os 1.889,91 do `loss2` fixo. A demo está usando a regra fixa que ganhou no melhor caso, não a que o seletor escolheria.
3. **O lucro é concentrado.** Em 2025–26, 26 operações de alvo somam +US$ 2.130,43, enquanto as 36 saídas por tempo somam −US$ 507,17. Sem as 10 maiores operações, o líquido cai de 1.889,91 para 784,22. É uma característica de estratégias de tendência, mas significa que a performance depende de poucos movimentos grandes e pode passar meses sem confirmar a expectativa.
4. **A amostra de 30 dias é insuficiente.** Para 100 operações, no ritmo de 2026, seriam necessários cerca de 9 meses. A avaliação deve ser de 6 a 12 meses, com pelo menos 100 operações, cumprir o critério de encerramento definido antes. O estudo de 30 dias deve ser usado para conferir execução, spread, preenchimento, stops e telemetria — não para promover ou descartar a estratégia.
5. **O spread base é otimista e o P5 do estresse é negativo.** O backtest usa US$ 2,424/BTC (barra M15), mas o tick ao vivo em 20/12 estava US$ 18,424/BTC — 7,6 vezes maior; a mediana de 48h é da mesma ordem. O caso base não representa a demo. O cenário de estresse (spread ≥25, slip 2, taxa 6) é o mais próximo do executável. Nele, 2026 termina em +US$ 773,54 no `loss2` e +US$ 527,77 no SELL; 2025, +US$ 524,07 no `loss2`. O Monte Carlo recente mostra P5 anual do `loss2` de −US$ 131,97 no bloco de 7 dias (−US$ 203,67 em 28 dias), com 9,0–10,6% de anos negativos no estresse, contra P5 base de +US$ 137,39. O resultado continua positivo na média, mas a margem é menor e não é um caminho livre de risco.

Em 2025–26, o `loss2` teve 48,6% de acerto, ganho médio de US$ 41,95, perda média de US$ 45,28 e fator de lucro 1,56. É um perfil de poucos acertos grandes, não de alta taxa de acerto. Meses negativos existem: julho de 2025 (−184,14), agosto de 2025 (−40,83), dezembro de 2025 (−85,73), abril de 2026 (−76,06) e outubro de 2026 (−82,82). O resultado de 1.889,91 em dois anos equivale a uma média simples de cerca de 9,5% ao ano sobre US$ 10 mil (cerca de 6,5% sob estresse), antes de impostos e ainda dentro da amostra. É uma expectativa modesta, não uma promessa de ganho rápido.

## 4. Inconsistências técnicas que precisam ser corrigidas antes de reativar sintéticos

### 4.1 Vela em formação no motor ao vivo

O backtest usa velas fechadas para decidir e executa na abertura seguinte. O motor ao vivo, porém, chama `fetch_ohlcv` sem `closed_only=True`; o padrão da função é `closed_only=False` (`deployed/pilot/engine/modules/data_collector.py`, linhas 155–187). As chamadas em `automatic_synthetics.py` (por exemplo, linhas 2267, 2467–2468, 2503, 2526, 2565–2566, 2698, 2707–2708 e 2819) usam esse padrão. Os filtros de tendência H1/M15 também calculam EMA e preço com `iloc[-1]` das barras retornadas, ou seja, podem incluir a barra aberta (`_check_higher_timeframe_trend` e `_check_vol_htf_trend`, linhas 2458–2520).

Os próprios documentos reconhecem isso: o [registro de avanços](avancos-oraclepro.md) diz que o motor ao vivo “pode incluir a vela em formação”, e a [Gen 1.2 do V100](backtests/2026-12-19-v100-gen12.md) também. Isso não é a causa principal do prejuízo — os backtests com vela fechada já são negativos —, mas é uma quebra de paridade: um sinal pode aparecer e desaparecer durante a vela, e o resultado ao vivo não reproduz o backtest. Antes de qualquer reativação, o certo é decidir entre:

- usar somente velas fechadas no motor de sintéticos (mais aderente à pesquisa), ou
- fazer o replay também decidir com a vela em formação (mais aderente ao ao vivo, porém mais difícil de reproduzir).

A primeira opção é mais simples e deve ser a preferida para pesquisa. A correção precisa de teste de regressão comparando as features ao vivo com o replay no mesmo timestamp.

### 4.2 Risco declarado x risco efetivo

O perfil diz 0,5% por operação, mas o teto de volatilidade é 0,30% do saldo, e o V100, por causa do lote mínimo de 1,00, opera com cerca de 0,03%. Antes de reativar, é preciso escolher explicitamente:

- normalizar o risco entre V75 e V100, ou
- documentar que o V100 é uma posição simbólica e não comparar seus resultados aos do V75.

Não faz sentido “aumentar o lote para o resultado aparecer” enquanto a expectativa líquida for negativa. O teto atual do V100 é uma proteção; o problema é o rótulo de risco, não a falta de alavancagem.

### 4.3 Logs e atribuição

O log do motor passou a incluir o símbolo nas linhas de execução em determinado momento, mas há linhas antigas sem símbolo, o que impede atribuir automaticamente cada ticket à estratégia e ao símbolo. A revisão precisou consultar o MT5 por ticket para reconstruir o resultado. Vale padronizar toda linha de execução com `ticket`, `símbolo`, `estratégia`, `lote`, `preço`, `SL`, `TP` e `magic`; isso é pré-requisito para qualquer painel de desempenho confiável.

### 4.4 Proteção virtual fecha cedo demais

A proteção `deployed/pilot/engine/modules/synthetic_protection.py` usa `TIERS = ((0.10, 0.0), ...)`: quando o pico chega a 0,10R, o piso vai para 0R. Como a entrada já paga spread, o fechamento virtual em 0R frequentemente realiza um pequeno prejuízo e corta o direito de o trade chegar a 1R ou mais. Em 19/12 foram 26 saídas virtuais, 17 delas com piso 0. O V75 #4823020061 entrou a 40.877,74, atingiu pico de 0,161R, piso 0 e saiu a 40.855,95, líquido −US$ 3,07. Isso não é a causa da ausência de vantagem — os custos já tornam a expectativa negativa —, mas transforma sistematicamente pequenos ganhos em perdas pequenas e limita a cauda direita.

Antes de reativar qualquer sintético, o replay deve comparar a proteção atual com: (a) sair apenas no stop/alvo originais; (b) mover para 0R somente após 0,25R ou 0,5R; (c) usar trailing por ATR. A decisão precisa sair desse teste offline, não de um ajuste em produção.

## 5. Plano recomendado

### P0 · Agora, sem alterar código

1. **Suspender novas entradas sintéticas.** No mínimo, desativar o Volatility 75 e reduzir o Volatility 100 a paper. O Boom 1000 já não opera; se for reativado, será com o spread observado, não com o spread histórico. Manter a coleta de cotações e decisões em paper para não perder dados.
2. **Congelar a Gen 5.29 durante a janela prospectiva.** Não trocar `loss2` por `d21`/`d14` no meio do estudo, não mudar stop, alvo, tempo ou risco. A janela de 30 dias deve terminar como está para produzir uma leitura limpa.
3. **Definir antes os critérios de avaliação da 5.29:** pelo menos 100 operações fechadas e 6 a 12 meses; líquido positivo nos cenários base e estressado; drawdown dentro do orçamento; nenhuma promoção por resultado de 30 dias. O teste prospectivo de 30 dias deve ser tratado como validação de execução.
4. **Não promover nenhuma frente com base na semana de 13–19/12.** Ouro e Forex também acumularam perdas; a conta não tem uma estratégia lucrativa para compensar as outras. Antes de qualquer nova ativação, revisar separadamente ouro e Forex com a mesma disciplina.

### P1 · Próximas duas semanas (engenharia e medição)

1. **Corrigir a paridade live/backtest dos sintéticos:** usar velas fechadas nos indicadores e nos filtros H1/M15, ou então documentar e reproduzir a vela em formação no replay. Adicionar teste que compare as features do motor com as do replay no mesmo candle.
2. **Registrar o spread executável.** Salvar bid, ask, spread, latência e preço efetivo de entrada/saída por operação. O caso Boom 1000 (1,73 na demo contra 0,15 no histórico) mostra que o custo é uma variável de primeira ordem; sem isso, qualquer backtest de sintético é uma estimativa frágil.
3. **Auditar o risco efetivo por operação.** Expor no log e no painel o risco em dólares e em porcentagem do saldo, separado por símbolo e estratégia. Alinhar o teto de 0,30% e o lote mínimo de 1,00 do V100 com o que está documentado como 0,5%.
4. **Reconciliar diariamente o resultado por estratégia.** Usar o MT5 por `position_id` e os logs para gerar um fechamento diário por ativo, estratégia e magic. O painel deve mostrar o acumulado desde o início da janela, não só o dia.
5. **Criar um freio por símbolo.** Se uma estratégia não tiver evidência prospectiva e acumular perda acima de um limite predefinido em janela móvel, novas entradas são suspensas até revisão. O freio não substitui a validação, mas evita que um erro de configuração drene a conta.

### P2 · Pesquisa offline, com hipótese registrada antes

1. **Braço `walk` no prospectivo.** O seletor trimestral é a regra que o próprio projeto consideraria em condições reais. Em vez de trocar a 5.29 atual, iniciar uma carteira paper separada que replique a seleção trimestral (incluindo `d21`/`d14`) e comparar com as três carteiras atuais. Isso mede se o seletor realmente agrega valor fora da amostra.
2. **Perna comprada de BTC em H4.** A 5.29 é short-only e depende de quedas; uma perna longa de tendência/rompimento em H4 pode diversificar. Como referência de desenho, o [crypto_systematic_research](https://github.com/EstebanSP23/crypto_systematic_research) descreve uma estratégia Donchian em BTC 4H com +1.107% entre janeiro de 2022 e maio de 2026, 94 operações, 26,6% de acerto, relação ganho/perda de 6,7x e drawdown de −37,5%, validada em walk-forward. É um projeto de portfólio, em perpétuos, com risco diferente da Deriv; serve como hipótese, não como prova. Testar com dados longos de BTC, custos da Deriv e metas de risco compatíveis com a conta. Não substituir a 5.29; começar como sleeve paper com risco menor.
3. **Saídas das operações estagnadas.** Na 5.29, as 36 saídas por tempo de 2025–26 somaram −US$ 507,17 e 26 alvos somaram +US$ 2.130,43. Vale testar no replay uma regra de saída antecipada para operações que não atingiram +0,35R em 6 ou 8 horas, e comparar com o prazo de 12 horas. A pesquisa anterior de saídas em BTC ([estudo de saídas](backtests/quantlab-btc-saidas.md)) mostrou resultados mistos; por isso, a hipótese precisa de janela de validação própria e não pode ser escolhida pelos mesmos meses que a motivaram.
4. **Não continuar a busca de indicadores em sintéticos.** Se o objetivo for insistir neles, o único teste com alguma chance de ser diferente seria baseado em ticks e em tempo até o pico, com spreads executáveis e uma regra de dimensionamento que trate a cauda do pico. A evidência atual (Poisson sem memória, ausência de autocorrelação direcional, spread consumindo o drift) diz que a probabilidade de sucesso é baixa. O esforço tem melhor retorno em BTC.

### P3 · Protocolo de validação para qualquer nova estratégia

1. Escrever a hipótese, o período de treino, o período de teste e o critério de sucesso antes de rodar o backtest.
2. Mudar uma coisa por vez; registrar todas as variantes testadas, inclusive as que falharam.
3. Separar treino, validação e teste final; não reutilizar o mesmo período em gerações sucessivas sem declarar que ele já foi explorado.
4. Avaliar com custos base e estressados, usando o spread executável observado e não apenas o spread histórico.
5. Exigir amostra mínima (idealmente 100 operações) e corrigir para múltiplos testes. O [Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) e o teste de permutação do NoEdge-Bench são ferramentas para isso.
6. Rodar em paper/shadow antes da demo e nunca promover automaticamente. A [análise de look-ahead do Freqtrade](https://www.freqtrade.io/en/develop/lookahead-analysis/) é uma boa referência de como procurar vazamento de dados em estratégias.

## 6. Conferência com a segunda análise (20/12/2026)

A segunda análise foi conferida contra os mesmos logs, estados e deals do MT5. No geral, ela é coerente: chega às mesmas causas e prioridades. Há diferenças de janela e de carteira, uma afirmação logicamente incorreta e alguns números que precisam de correção. Esta seção registra o que confere, o que difere e o que foi incorporado.

### 6.1 O que confere

- **Conta:** saldo US$ 9.683,60, sem posições, −3,16% contra os US$ 10 mil iniciais. O BTC está parado e as perdas do recorte recente são dos sintéticos.
- **Recorte de 19/12 19:26 a 20/12 03:24 UTC:** conferido diretamente em `history_deals_get`, 18 posições V100 com −US$ 1,50 e 2 posições V75 com −US$ 20,61. Um recorte inicial por logs dava 17 V100 e −US$ 1,56 porque uma abertura de 19/12 21h18 (Manaus) não estava na extração; ao conferir o MT5 e a auditoria, a segunda análise está correta nesse ponto. O total semanal corrigido fica em 188 posições e −US$ 412,33.
- **Risk Wall:** às 03:41 UTC (23:41 Manaus) o Risk Wall registrou 4 perdas consecutivas e pausou os sintéticos; confere com o log.
- **5.29:** 48 decisões H1 por carteira, 0 entradas; 47 neutras + 1 filtrada às 04:00 UTC; `run = 0`. O shadow F/E/SELL também confere: 1 short em 16/12 a 42.864,142, stop em 43.932,655, 0,11 BTC, líquido −US$ 117,54 em cada carteira; a demo real fechou o mesmo dia em −US$ 106,79. Nenhum dos dois é a 5.29.
- **Sintéticos:** V100 Gen 1.2 (301 operações, bruto +US$ 5,67, custos US$ 94,31, líquido −US$ 88,64), Boom/Crash 500 negativos na validação, anos 2024–26 reutilizados, sem holdout inédito nem Deflated Sharpe. Confere.
- **Spread do BTC:** o base do backtest usa US$ 2,424/BTC e o tick ao vivo em 20/12 estava US$ 18,424/BTC; a mediana de 48h é da mesma ordem. Confere. O cenário de estresse (spread ≥25, slip 2, taxa 6) é o mais próximo da demo; em 2026, sell +US$ 527,77 e loss2 +US$ 773,54. Confere com os arquivos.
- **Pesquisa externa:** Deriv (FAQ: sem livro de ordens, “podem não ser bem adequados a indicadores técnicos”, padrões históricos e correlações de curto prazo são coincidência), `deriv-alpha-search` (1.584 hipóteses em 26 símbolos, 0 validadas), Flipper-Bot (20% do saldo por trade no README, sem extrato auditado) e Ousnik-Pradhan (Donchian 4H: CAGR 25,55%, DD −22,62%, Sharpe 1,18) conferem, com as ressalvas da seção 6.2.
- **Proteção virtual:** confere e é um acréscimo válido ao meu relatório. `TIERS = ((0.10, 0.0), ...)`: quando o pico atinge 0,10R, o piso vai a 0R. Em 19/12 houve 26 saídas virtuais, 17 com piso 0; o V75 #4823020061 entrou a 40.877,74, pico 0,161R, saiu a 40.855,95, líquido −US$ 3,07. Isso corta a cauda direita e realiza pequenos prejuízos; não é a causa da ausência de vantagem, mas precisa entrar no replay antes de reativar.

### 6.2 O que precisa ser corrigido

1. **O gatilho do loss2 não depende de a 5.24 operar na demo.** O `shadow/observe529/study.py` simula as carteiras 524/528/529 no mesmo laço (`for code in ARMS`) e, para `code == '524'`, faz `ref = book` na linha 73; o `Demo529` importa esse estudo e o `candidate` lê `views['529']`. Portanto, as perdas simuladas do 5.24 entram no `run` e podem habilitar o `break_sell`. A afirmação “como o 5.24 não opera, o gatilho nunca dispara” não procede pelo código do repositório. Conferi também o `study.py` da VPS (`/opt/oracle-mt5-wine/pilot/release-btc529/gen529/study.py`, SHA-256 `92f1e2b4…`): é idêntico ao do repositório e contém o mesmo `ref = book`. O que ocorreu em 48h foi ausência de SELL e de duas perdas na referência, não ausência de gatilho.

2. **Os números de 2026 são da carteira 5.24 SELL, não da 5.29 `loss2`.** 97 vendas/ano (~8/mês), 99/97 operações, +US$ 475,65/+766,01 e top5 92,8%/70,9% são do SELL 5.24. A 5.29 tem 2025: 136 operações, +US$ 691,71 (top5 68,5%, ex-top5 +US$ 218,01) e 2026: 123 operações (92 sell + 31 break_sell), +US$ 1.198,20 (top5 48,4%, ex-top5 +US$ 617,90). A conclusão de concentração continua válida — 26 alvos somam +US$ 2.130,43 e as 36 saídas por tempo −US$ 507,17 em 2025–26 —, mas os números citados são de outra carteira e exageram a concentração do `loss2` em 2026. Frequência: 5.29 ≈ 10,3 operações/mês; 5.24 sell ≈ 8/mês.

3. **O complemento de 360 operações é 2024–26, não 2025–26.** Em 2025–26: complemento 268 operações, +US$ 1.531,01 (estresse +US$ 1.300,89); sell 196, +US$ 1.241,66 (estresse +US$ 909,13). A conclusão de que o complemento supera o sell nos dois cenários se mantém, mas o período está errado e ambos seguem in-sample.

4. **“Todas as variantes do V100 Gen 1.2 negativas” é impreciso.** Na base, `sellPB10` tem +US$ 10,04 (20 operações), cai para −US$ 3,48 sem os três maiores ganhos e não entra no estresse; `sellPB` tem +US$ 10,37 só no estresse, mas −US$ 31,75 na base. O ponto central — nenhuma vantagem robusta — está correto; a generalização “todas” não.

5. **Monte Carlo: o P5 do loss2 é positivo só no base.** Sell P5 −72,56 (7,4% de anos negativos no base, bloco de 7 dias) e Loss2 P5 +137,39 conferem. No estresse, porém, Loss2 P5 fica −131,97 (bloco 7) / −203,67 (bloco 28), com 9,0%/10,6% de anos negativos; Sell P5 fica −200,08 / −239,11, com 13,5%/16,3%. O risco do loss2 é maior do que o número base isolado sugere.

6. **“As perdas recentes são quase todas dos sintéticos” vale para a janela de 8h, não para a semana.** Na janela 19:26–03:24 UTC, só houve sintéticos (V100 −1,50, V75 −20,61). Na semana 13–19/12, os sintéticos são −US$ 96,56 (23,4%); o BTC antigo −US$ 143,44 e o ouro −US$ 129,90. A conta −3,16% desde os 10k e o total de −US$ 412,33 das posições de 13–19/12 têm bases diferentes; a diferença de cerca de US$ 96 é compatível com resultado anterior a 13/12/saldo de partida, não é contradição.

7. **A/B e estado compartilhado:** `_strategy_stats` é compartilhado entre V75/V100 e zerado no restart, mas `record_strategy_result` não tem nenhum chamador no repositório; a penalidade de win rate nunca é aplicada. O defeito é real como código morto, mas não é um bug ativo que altera decisões. `_current_symbol` é reatribuído em `evaluate`/`calculate_sl_tp`; não encontrei condição de corrida no fluxo single-thread. Ainda assim, o estado global deve ser removido.

8. **Drift repo × VPS:** o hash de `automatic_synthetics.py` difere, mas o diff é apenas a remoção de `record_open` (4 linhas) e a gravação no ponto de abertura; não muda a lógica de decisão. O arquivo vivo tem 2.972 linhas e não usa `closed_only` em nenhum ponto; a conclusão do bug de vela em formação vale para a VPS. `modules/` na raiz está defasado. Os números de linha do meu relatório podem variar até 4 linhas na região intermediária do arquivo vivo; as conclusões foram conferidas no arquivo vivo.

9. **Sleeve H4:** o Ousnik-Pradhan confere com os números citados (2020–26, CAGR 25,55%, DD −22,62%, Sharpe 1,18, taxa 0,1%/lado), mas o próprio README diz que não é walk-forward, preenche no fechamento e assume zero slippage; 2025 foi −11,35% e 2026 −0,23%, e o buy-and-hold rendeu mais. Usar como hipótese de pesquisa, não como candidata pronta. O trade de 16/12 foi da estratégia antiga, não da 5.29; não serve como validação de filtro H4 para a 5.29 sem teste próprio. A referência de Ousnik pode entrar ao lado da EstebanSP23, com essas ressalvas.

10. **Comunidade:** o Flipper-Bot confirma no README o risco de 20% do saldo por trade; os demais bots de comunidade citados não foram auditados individualmente nesta revisão e não devem ser tratados como evidência. O ponto sobre carry/funding de BTC — não disponível no MT5 da Deriv, que oferece CFD — está correto.

### 6.3 Veredito

A segunda análise é, no geral, coerente e chega às mesmas prioridades: pausar sintéticos, congelar a 5.29, corrigir vela/risco/spread, testar o BTC com spread ao vivo e validar com dados fora da amostra. Ela acrescenta dois pontos procedentes que eu não havia registrado — a proteção virtual que fecha em 0R e a subestimação do spread base do BTC — e reforça a evidência externa.

As divergências são de escopo e de números (janela de 8h versus semana, carteira 5.24 versus 5.29, período 2024–26 versus 2025–26), não de conclusão: (a) sintéticos sem vantagem líquida; (b) 5.29 ainda não operou e precisa de 6–12 meses; (c) risco, custos e execução precisam ser corrigidos antes de qualquer reativação. A única afirmação que considero logicamente incorreta é “como o 5.24 não opera, o gatilho nunca dispara”: o `study.py` da VPS é idêntico ao do repositório e usa `ref = book` para simular a referência. As citações de 5.29/2026, o período do complemento e o “todas as variantes negativas” precisam de correção de fonte/período.

### 6.4 Ajuste operacional executado (20/12/2026, 05h29 UTC)

- **Última perda antes do ajuste:** o V75 #4823049384 (BUY 0,09 @ 41.180,44) fechou a 40.995,97 em 20/12 às 01h10 de Manaus (05h10 UTC), líquido **−US$ 16,60**. O saldo da demo passou de US$ 9.683,60 para **US$ 9.667,00**, sem posições abertas.
- **Sintéticos desligados na demo:** o `mode` de `/state/engine-settings.json` foi alterado de `crypto_synthetic` para `crypto`, mantendo a lista de sintéticos no arquivo para permitir reversão. O backup está em `/state/engine-settings-before-pause-synthetics-20261220T052835Z.json`; a configuração foi validada por `oracle_runtime.validate`.
- **Reinício e verificação:** o worker foi reiniciado às 05h29 UTC. O `/state/engine-effective.json` passou a mostrar `trading.symbols = ['BTCUSD']`, `automatic_synthetics.enabled = false`, `enable_synthetics = false` e `automatic_gold.enabled = false`. O log confirmou “Gen 5.29 ativa” e o BTCUSD como único símbolo; o estudo prospectivo e o arquivo `btc529-reference.json` não foram alterados.
- **Escopo:** a medida pausa as novas entradas sintéticas e mantém a 5.29 em observação. Não altera parâmetros da 5.29, não fecha posições e não muda o Risk Wall. A rentabilidade continua dependendo da validação da 5.29 e de uma perna de BTC comprada; pausar os sintéticos apenas interrompe a sangria.
- **Correção de paridade no repositório:** as 11 leituras de OHLCV do módulo de sintéticos passaram a usar `closed_only=True`, eliminando a vela em formação das decisões. Foi adicionado o teste de regressão `tests/test_synthetic_closed_candles.py`; a suíte relacionada passou (22 testes) e a suíte completa teve 497 aprovações e 27 falhas preexistentes de configuração/ambiente, sem relação com a mudança. A correção ainda não foi aplicada ao arquivo vivo; como os sintéticos estão desligados, ela deve passar por replay antes de qualquer reativação.

## 7. Fontes consultadas

**Internas**

- [Avanços e situação atual do Oracle Pro](avancos-oraclepro.md)
- [Gen 5.29 · BTCUSD](btc-observacao-529.md)
- [BTCUSD · ensaio da estratégia F](btc-demo-f.md)
- [Gen 1.0 Boom/Crash](backtests/2026-12-19-boom-crash-gen1.md), [Gen 1.1](backtests/2026-12-19-boom-crash-gen11.md), [Gen 1.2](backtests/2026-12-19-boom-crash-gen12.md)
- [Volatility 100 · Gen 1.2](backtests/2026-12-19-v100-gen12.md)
- [BTCUSD · estudo de saídas](backtests/quantlab-btc-saidas.md)
- [Relatório Gen 5.29](../../quantlab-results/gen529-btc/BTC-Gen-529.html) e arquivos `summary.csv`, `trades.csv`, `selection.csv` em `quantlab-results/gen529-btc/`
- Logs e estado da VPS: `/opt/oracle-mt5-wine/state/oracle-engine.log`, `.log.1`; conta Deriv Demo 41356269; `/opt/oracle-btc-529/state/study.json`

**Externas**

- Deriv: [Synthetic Indices](https://deriv.com/markets/derived-indices/synthetic-indices), [Crash/Boom Indices](https://deriv.com/derived-indices/crash-boom-indices)
- [quantum-tick](https://github.com/dtwijesekara/quantum-tick) e [Research Findings](https://github.com/dtwijesekara/quantum-tick/blob/main/docs/research/RESEARCH_FINDINGS.md)
- [deriv-alpha-search](https://github.com/dtwijesekara/deriv-alpha-search), [RESULTS](https://github.com/dtwijesekara/deriv-alpha-search/blob/main/RESULTS.md) e [RESEARCH_FINDINGS](https://github.com/dtwijesekara/deriv-alpha-search/blob/main/RESEARCH_FINDINGS.md)
- [NoEdge-Bench](https://github.com/nexusfinancial-dev/noedge-bench)
- [Orphy123/deriv-research](https://github.com/Orphy123/deriv-research) e [FINDINGS](https://github.com/Orphy123/deriv-research/blob/main/FINDINGS.md)
- [EstebanSP23/crypto_systematic_research](https://github.com/EstebanSP23/crypto_systematic_research)
- [Ousnik-Pradhan/btc-donchian-breakout-strategy](https://github.com/Ousnik-Pradhan/btc-donchian-breakout-strategy)
- [Antz1886/Flipper-Bot](https://github.com/Antz1886/Flipper-Bot)
- [crypto-trading-bot-postmortem](https://github.com/francisx1999/crypto-trading-bot-postmortem)
- [Time-Series Momentum in Cryptocurrency Markets](https://zenodo.org/records/19671502) e [Moskowitz, Ooi e Pedersen (2012)](https://doi.org/10.1016/j.jfineco.2011.11.003)
- [A Century of Evidence on Trend-Following Investing](https://www.aqr.com/Insights/Research/Journal-Article/A-Century-of-Evidence-on-Trend-Following-Investing)
- [Freqtrade · Lookahead analysis](https://www.freqtrade.io/en/develop/lookahead-analysis/)
- [Bailey e López de Prado · Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf)
