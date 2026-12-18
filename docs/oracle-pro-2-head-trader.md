# Oracle Pro 2.0 · Etapa 7 · Head Trader

**Desempenho da IA → Head Trader** no [dashboard](https://oraclepro.aeyt54.easypanel.host/#ia) mostra a direção proposta, a leitura do Bull vs Bear, o histórico líquido do modelo, o limite do grupo e as últimas 60 decisões de entrada. O painel é restrito ao titular.

## Política experimental da demo

O coordenador é determinístico. Acompanha os modelos instalados no piloto da Deriv Demo e avalia propostas individualmente na ordem em que o motor as produz. Não disputa vagas entre sinais futuros, não promove candidatas do laboratório e não chama APIs generativas.

- Forex usa o sinal combinado do par, com identificação da CNN-GRU, voto da rede e voto técnico. O veto anterior por divergência continua valendo.
- Automatic Gold precisa da aprovação da política XGBoost. O modelo de referência é observacional. A política de candidato exclusivo fica separada das entradas históricas mistas.
- BTC Gen F usa a decisão original de compra com filtro de valor esperado do XGBoost, ou venda com rompimento técnico. Só há proposta na janela de entrada após a virada da H1.
- O Bull vs Bear tem de confirmar a mesma direção na janela M5 atual. O coordenador não cria, inverte ou redimensiona ordens. Mudança para versão sem histórico identificado mantém as entradas desse ativo bloqueadas até a associação correta. A etapa abrange os cinco ativos clássicos, sem modificar sintéticos, operações manuais ou carteiras do QuantLab.

## Histórico e risco

O serviço oracle-head-history.timer consulta a cada minuto o resumo de até 30 dias do Strategy Killer, que atualiza a cada cinco minutos. O processo confere o vínculo da conta e publica apenas agregados por símbolo e versão em /opt/oracle-mt5-wine/state/head-feed/models.json. Uma avaliação pendente de conciliação, vencida há mais de 12 minutos, sem correspondência única ou reprovada impede a entrada. Uma versão identificada com zero fechamentos é válida e aparece como amostra pequena.

O limite normal é 5 pontos do Bull vs Bear, com os requisitos de margem e conflito da etapa 6. Após 5 fechamentos com saldo acumulado negativo na janela ou virada de soma não negativa para negativa entre os dois últimos blocos de 5 posições, o mínimo sobe para 6 pontos e o teto é multiplicado por 0,75. O ajuste não altera o perfil salvo. Estes valores iniciais são hipóteses de teste.

O orçamento do grupo é o patrimônio atual multiplicado pelo percentual do perfil. O motor aplica a fração do histórico a esse teto e desconta o risco remanescente das posições abertas até o stop. A tela mostra o máximo entre o saldo calculado e zero. Os três pares Forex compartilham o orçamento. Limites exibidos não são cumulativos e não representam margem livre da corretora.

A cada proposta elegível, o coordenador atualiza conta demo, exposição e risco, consulta o cálculo de perda do MT5 e executa novamente as regras do Risk Wall. A ponte mantém as próprias verificações antes do envio. Falha de controle ou de registro prévio impede a entrada. Saídas e alterações de SL permanecem independentes. O risco é estimado e pode mudar por derrapagem ou gaps.

## Observação e reversão

A visão por ciclo M5 é informativa. A autorização depende da proposta concreta. A aba lista vetos, autorizações e retorno do MT5. Uma autorização sem confirmação não deve ser contada como operação executada. Sinais neutros e propostas eliminadas por verificações anteriores não aparecem no contador de ordens. Os logs permitem buscar “Head Trader”.

Testes principais em tests/test_head_trader.py, tests/test_bull_bear.py, tests/test_risk_wall.py e tests/dashboard-ai.cjs. Para reverter, verificar alterações posteriores, aguardar a demo sem posições nem ordens, pausar o motor, restaurar main.py, soak.py e os módulos execution.py e btc_demo.py de /opt/oracle-mt5-wine/backups/head-trader-v1/original, retomar o mesmo perfil e verificar o MT5. A imagem anterior do painel é oraclepro:debate-20261217. Só então desativar o timer específico do Head Trader. Preservar o histórico e os demais serviços.
