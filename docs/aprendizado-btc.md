# Aprendizado adaptativo no QuantLab BTC

Abra [Alertas · BTC](https://oraclepro.aeyt54.easypanel.host/#alertas). O cartão **Modelos candidatos** mostra os identificadores, amostras, datas, resultados líquidos, custos, drawdown e decisões separadas para F e E. Horários do painel em Manaus. É pesquisa prospectiva sem ordens. Não existe rota de promoção. O treino não altera a demo, o orquestrador, SELL ou os modelos congelados no estudo original.

## Quando treinar

- O supervisor confere o estudo de hora em hora, no minuto 08. A primeira versão foi registrada em 16/12/2026. O próximo ciclo de treino é semanal, ou antecipado por um novo [alerta de deterioração](alertas-btc.md) ainda ativo nas **compras** de F ou E. Os alertas gerais do painel incluem também vendas. Cada episódio de compra só pode antecipar um treino, com intervalo mínimo de 72 horas. SELL usa regras técnicas.
- O modelo de entrada é comum às duas avaliações. A diferença de filtro de volatilidade entre F e E permanece. O candidato atualiza os pesos com histórico expansivo e recalibra o valor esperado nos últimos 180 dias dando peso dobrado a cada 60 dias mais recentes. Essa política e os limites de aprovação são experimentais.
- Só começam ciclos completos se ainda houver 15 dias de coleta. Ao terminar o estudo, o supervisor conserva os resultados. Não prolonga o experimento. Atraso do M15, falta de memória, dados inconsistentes ou erro de integridade impedem a emissão de um novo parecer.

## Treino e comparação

O treino usa o arquivo BTCUSD Deriv da Gen 5 e velas H1 fechadas adicionais. Os exemplos são sinais de compra das famílias originais desde 2022. Os rótulos usam o simulador H1 sob custos de estresse com horizonte de 24 horas. Exemplos cujo horizonte toca a fronteira seguinte são excluídos. O peso corrige sobreposição. São exigidos pelo menos 200 exemplos de treino e 100 de calibração. XGBoost CPU 3.2.0, 80 árvores, profundidade 2, taxa 0,04. A inferência portátil é confrontada com previsões nativas antes de registrar o modelo. O identificador cobre pesos e calibração.

- O teste histórico usou **outro ajuste** congelado em 16/10/2026 UTC e avaliado até 15/12/2026 UTC, sem abrir na última janela de 24 horas. Serve para testar o método. O ajuste efetivo de 16/12 não recebe crédito por esse período.
- A avaliação prospectiva inicia na próxima hora cheia após o registro. Compara as mesmas 336 horas de entradas a partir de carteiras vazias e mais 24 h de saídas. Confere a identidade dos modelos, os dados usados em cada sinal de compra e as previsões originais. Somente a nota de compra é trocada. Mantém valor esperado mínimo de US$ 0,75, filtros e regras de gestão. O resultado desta janela pode diferir do acumulado das carteiras de 30 dias.
- O cálculo usa M15 e o simulador das estratégias em dois cenários. Base com spread anterior, derrapagem de US$ 0,002 por unidade, comissão zero e swap. Estresse com piso de spread de US$ 25, derrapagem de US$ 2 por unidade, comissão de US$ 6 por unidade e swap. Não se descontam custos novamente.
- Exigimos janela completa, sem horas perdidas, nenhuma posição pendente, pelo menos 10 compras encerradas pelo candidato e três horários de compra diferentes entre os livros em cada cenário. Tanto o líquido geral quanto o de compras precisam ser positivos e superar o original. O drawdown não pode exceder 5% nem piorar em relação ao original. A regra apenas encaminha para revisão humana, separadamente por estratégia. Amostra insuficiente não autoriza substituição.

## Primeiro registro

Candidato `599522b6367a`, 3.178 exemplos de treino e 292 de calibração. Início de validação em 16/12/2026 à 01h de Manaus. Encerramento das entradas previsto para 30/12 à 01h e parecer a partir de 31/12 à 01h, condicionado à coleta.

No teste histórico do método, o ajuste anterior teve zero compras e repetiu F. Os números das duas linhas de cada cenário são resultados de carteiras virtuais separadas, sem soma entre elas.

| Cenário | Versão | Compras | Líquido | Custos incluídos | Drawdown |
| --- | --- | ---: | ---: | ---: | ---: |
| Base | F e ajuste anterior, cada | 0 | 779,65 | 24,84 | 4,589% |
| Base | E | 7 | 741,00 | 29,30 | 5,658% |
| Estresse | F e ajuste anterior, cada | 0 | 752,52 | 81,64 | 4,559% |
| Estresse | E | 7 | 694,48 | 99,17 | 5,765% |

## Operação

Arquivos privados na VPS em `/opt/oracle-btc-adaptive`. Preserve `models/`, `registry.json` e os dados originais. Apenas `feed/` é montado em leitura no painel, em `/run/adaptive`. O processo de cálculo roda em contêiner sem rede, com sistema de arquivos somente leitura, 0,35 CPU e 260 MiB. O adaptador consulta exclusivamente velas BTCUSD da ponte em duas páginas de 800 barras. O supervisor reutiliza o módulo de alertas do dashboard. A projeção vence em 90 minutos durante o estudo.

Verifique `systemctl list-timers oracle-btc-adaptive.timer` e `journalctl -u oracle-btc-adaptive.service -n 30 --no-pager`. Para interromper apenas novos ciclos use `systemctl disable --now oracle-btc-adaptive.timer`. Para retomar use `systemctl enable --now oracle-btc-adaptive.timer`. Imagem do painel `oraclepro:btc-adaptive-1`, anterior `oraclepro:btc-alerts-1`. A imagem `oraclepro:btc-trainer-1` deriva da imagem do laboratório com xgboost-cpu 3.2.0 e scipy 1.15.3. Os hashes de imagem e de dados ficam fixos nos módulos. O arquivo privado bars.gz contém H1 e as últimas 6.100 barras M15 de gen5-btcusd-20261215.json.gz. Não há credenciais ou modelos no Git.

Testes em `python -B -m pytest -q tests/test_adaptive.py tests/test_lab_dashboard.py` e `node tests/dashboard-alerts.cjs` com Chrome e Puppeteer.
