# BTCUSD · validação prospectiva de 30 dias na Hostinger

Etapa posterior à [Gen 5.18](backtests/quantlab-gen518-btc.md). A coleta foi instalada em 15/12/2026, separada do painel e da execução de ordens. O computador pessoal pode ficar desligado. A análise depende da VPS, do MT5, da ponte e da disponibilidade das cotações. Nenhuma das três carteiras transmite ordens ou interfere nas posições da conta.

## Plano fixado antes da coleta

São três carteiras virtuais de US$ 10.000, independentes. A janela contém 720 horários consecutivos de decisão em UTC. O primeiro horário elegível é o início da hora da primeira leitura válida se ela chegar nos primeiros cinco minutos, ou a hora seguinte. Encerrada a janela, continuam somente as saídas até zerar as posições. O agendador fica ocioso depois disso.

| Carteira | Compra | Venda |
| --- | --- | --- |
| F, principal | Tendência H4, XGBoost do trimestre iniciado em outubro de 2026, EV mínimo de US$ 0,75 e volatilidade acima da referência | Rompimento com eficiência absoluta H1 de pelo menos 20% |
| SELL, controle | Nenhuma | Mesma regra |
| E, referência | Tendência H4, XGBoost original da Gen 5.1 e EV mínimo de US$ 0,75 | Mesma regra |

Os parâmetros e modelos ficam fixos por toda a janela, inclusive na virada de trimestre. Isso mede a versão inicialmente instalada de F, sem o retreino de janeiro do protocolo trimestral. O modelo original E também usa outra regra de volatilidade. Portanto, comparar E e F não isola um efeito exclusivo da calibração.

O risco máximo teórico é de 2% por entrada com exposição bruta máxima de 50% e até duas posições. Após três perdas, o orçamento cai pela metade até uma vitória efetiva. Nas compras, o ajuste de volatilidade tem intensidade de 25%, com breakeven a 0,5R, saída antecipada por deterioração e prazo de 24 horas. Vendas usam trailing a partir de 0,5R com distância de 0,25R e prazo de 12 horas. O monitor reaproveita os módulos de risco e execução das simulações. A marcação da barra atual mantém posições abertas sem registrar a saída artificial de fim de série.

## Operação

A cada 15 minutos o serviço do systemd tenta a leitura a 1min15s e tenta de novo a 4min15s se necessário. Lê somente dados de BTCUSD pelo processo de coleta com escopo fixo. O cálculo roda em contêiner descartável, sem rede, com montagem do código em leitura, pasta de estudo separada, limite de 224 MiB e 0,40 CPU. Não há porta pública. O estado privado fica em `/opt/oracle-btc-shadow/state/study.json`, atualizado por substituição atômica. `health.json` registra a leitura ou a espera por dados. Não copie credenciais ou dados de conta para esse diretório.

Os sinais usam H1 concluído, com contexto de 800 velas. Avaliações por hora só aceitam novas entradas nos primeiros cinco minutos. Sinais perdidos por atraso são registrados sem inventar entradas. As saídas usam M15 concluído. Se faltar uma vela inteira entre duas leituras, ou se houver indisponibilidade além das 160 velas M15 consultadas, a coleta bloqueia o avanço até reconciliação dos dados. Uma mudança nas especificações do contrato ou na identidade do modelo também bloqueia o avanço. Não apague o histórico para contornar uma falha.

A simulação usa a abertura M15 e o último spread positivo anterior, com slippage de US$ 0,002 por unidade em execuções de mercado, swap estimado pelo contrato e comissão zero. Registra também bid e ask observados no momento da decisão. A abertura histórica pode não ter estado disponível no instante em que a leitura chegou. Os resultados são de simulação prospectiva com barras, não comprovam a execução da corretora. O drawdown usa as marcações da simulação. O painel distingue o realizado do flutuante e os custos já descontados das posições encerradas.

### Monitor no Oracle Pro

Entre em [QuantLab · BTC](https://oraclepro.aeyt54.easypanel.host/#quantlab) com a conta titular. A aba fica no menu principal. Se o painel já estiver aberto numa versão antiga, recarregue a página no navegador. A tela separa a simulação das posições da conta e não contém ações de negociação.

O navegador consulta `GET /quantlab/btc` a cada 15 segundos enquanto a aba está visível. O parâmetro `since` permite receber só a cotação e a saúde da coleta quando o estudo está inalterado. Os horários usam Manaus. A publicação na VPS e a consulta do navegador são independentes, então a cotação pode demorar dois ciclos para aparecer. Após 60 segundos sem cotação recente a estimativa ao vivo desaparece. Após 25 minutos sem atualização do coletor M15, o painel indica atraso. Os últimos resultados confirmados ficam disponíveis se a coleta estiver em espera. Uma falha de comunicação com a API oculta os dados até a próxima leitura.

- **Abertas** mostra os stops e o histórico de ajustes. A estimativa flutuante usa bid para compras e ask para vendas, com swap já contabilizado. Mesmo se o preço atravessar o stop, o laboratório precisa confirmar a saída na próxima avaliação M15.
- **Decisões** traz o sinal técnico, a eficiência H1, o valor esperado quando calculado, a decisão por estratégia e os spreads observado e simulado. A ausência de avaliação do XGBoost é esperada fora das propostas de compra.
- **Encerradas** exibe a hora de abertura da vela M15 de saída, o motivo, os custos e o líquido. Selecione uma carteira para filtrar o histórico. A soma de carteiras com posições coincidentes não representa uma conta única.

O publicador `shadow/panel_feed.py` lê o estudo e usa somente `symbol_info_tick` para BTCUSD. A unidade independente `oracle-quantlab-panel.timer` grava a projeção sem credenciais e sem barras brutas em `/opt/oracle-quantlab-panel/feed`. O serviço web recebe essa pasta em `/run/quantlab` com montagem somente leitura. O endpoint exige o token da sessão e o titular configurado em `ORACLE_MT5_DEMO_OWNER_ID`. Nenhuma chave deve ser colocada em URLs.

Na VPS, verifique `systemctl list-timers oracle-quantlab-panel.timer oracle-btc-shadow.timer` e `journalctl -u oracle-quantlab-panel.service -n 15 --no-pager`. Para suspender apenas a publicação das cotações, use `systemctl disable --now oracle-quantlab-panel.timer`. Para reativar, use `systemctl enable --now oracle-quantlab-panel.timer`. Essas ações preservam a coleta principal. A imagem web em 15/12/2026 é `oraclepro:quantlab-btc-518`. A anterior é `oraclepro:20261213-expanded-logs`. Use o rollback do serviço web somente após confirmar que nenhuma mudança posterior seria perdida.

### Validação das três carteiras no painel

Abra [QuantLab · BTC](https://oraclepro.aeyt54.easypanel.host/#quantlab) e role até **Validação · 30 dias**. A comparação usa o histórico completo do estudo, independentemente dos filtros do diário. É parcial durante a coleta. Ao final das 720 horas, aguarda o encerramento das posições. O relatório não seleciona uma vencedora nem muda a execução. Se faltarem compras encerradas em F ou E, a contribuição das compras nessa carteira ainda não pode ser avaliada.

- **Qualidade da coleta** mostra quantas horas registradas têm leitura válida. Uma hora perdida entra no total, mas fica fora dos sinais, da média de spreads e do atraso máximo entre a abertura H1 e a observação. Os spreads são em dólares por BTC nas horas observadas, inclusive sem entrada. Não representam custos adicionais a deduzir.
- **Diferença para SELL** considera apenas operações encerradas. Para F e E, some o líquido de compras, a diferença de líquido das vendas encerradas nas duas carteiras com a mesma hora de entrada e a diferença das demais vendas encerradas. Essa soma reproduz o diferencial da carteira contra SELL, salvo arredondamento. Uma venda ainda aberta em uma das carteiras só forma um par quando ambas terminarem. O efeito inclui diferenças de lote e ocupação das vagas.
- **Concentração** retira até 1, 5 ou 10 ganhos positivos já líquidos de cada carteira separadamente. Um aviso aparece se o lucro desaparecer. Se houver menos ganhos, a tela mostra quantos foram retirados. É um teste de sensibilidade contábil. O drawdown permanece o original e não se recalculam saldos intermediários, lotes e novas entradas.
- **Resultado diário** agrupa pelo dia da abertura da vela M15 de saída em Manaus. Considera apenas dias com saídas em pelo menos uma carteira. O CSV inclui o período, a qualidade da coleta, os resultados por carteira, a quantidade selecionada de ganhos, as diferenças, os dias e os alertas. A exportação exige pelo menos uma hora registrada e coleta em estado normal ou finalizado.

O cálculo roda no navegador sobre a projeção autenticada existente. O relatório é suspenso se houver inconsistência de horários, contagem de entradas, decisões ou líquido. As demais telas continuam independentes. Os testes estão em `node --test tests/btc-review.cjs` e `node tests/dashboard-btc.cjs`. Imagem web desta etapa `oraclepro:btc-review-1`, anterior `oraclepro:ai-eval-1`.

### Consulta local

A partir da raiz do projeto, com a chave SSH autorizada, execute no PowerShell

```powershell
.\shadow\Atualizar-BTC.ps1
```

O script lê a VPS e abre uma cópia privada em `../quantlab-results/BTC-30-dias.html`. Repita a consulta para atualizar. Também é possível executar `python -B shadow/report.py ../quantlab-results/BTC-30-dias.html` sem abrir o navegador. O arquivo JSON irmão é salvo quando há uma leitura válida.

### Diagnóstico na VPS

```bash
systemctl list-timers oracle-btc-shadow.timer
journalctl -u oracle-btc-shadow.service -n 30 --no-pager
cat /opt/oracle-btc-shadow/health.json
```

Para interromper somente o estudo, use `systemctl disable --now oracle-btc-shadow.timer` e aguarde o fim da leitura em curso. Preserve o estado. Para retomar, use `systemctl enable --now oracle-btc-shadow.timer`. O tempo da interrupção conta na janela.

### Reprodução local

No ambiente do QuantLab com os arquivos históricos e modelos originais, execute

```powershell
python -B shadow/audit.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results
python -B shadow/package.py ../quantlab-results/btc-shadow-518.tar.gz ../quantlab-results
python -B -m pytest -q -p no:cacheprovider tests/test_btc_shadow.py
```

A auditoria comparou 1.759 previsões por modelo com o XGBoost nativo, sem divergência. Em 2026 foram reproduzidas as 103 saídas de F, 103 de SELL e 195 de E anteriores à última barra, com os mesmos horários de entrada e resultados. A posição ainda ativa ao final ficou aberta em cada carteira. Isso verifica a implementação no histórico, não mede o desempenho prospectivo.

## Decisão após a janela

Conferir primeiro horas perdidas, lacunas e estabilidade. Comparar lucro líquido, custos, drawdown, concentração nas maiores operações, contribuição de BUY e diferença de F sobre SELL. Essa diferença inclui vagas e orçamentos alterados pelas compras. Separar as operações que coincidem entre carteiras. Revisar a diferença entre spreads observados e simulados. Se F não comprar, o período não testa sua seleção de BUY. Se os resultados dependerem de poucas entradas ou o período tiver falhas, ampliar a observação antes de concluir. Não há promoção automática de estratégia.
