# Desempenho da IA no Oracle Pro

[Abrir o monitor](https://oraclepro.aeyt54.easypanel.host/#ia) com a conta titular. A tela é somente leitura. Os modelos, regras de negociação, carteiras e arquivos do QuantLab permanecem independentes. O avaliador produz novos relatórios a cada cinco minutos. O navegador verifica atualizações a cada minuto com a página visível. O botão de recarga consulta o último relatório.

## O que cada medida significa

### Ouro · XGBoost

Selecione as últimas 24 horas, 7 ou 30 dias. Os períodos de ouro selecionam as propostas pelo horário de entrada, separando versões. O resultado líquido da demo vem do evento de liquidação associado à execução, com custos registrados no MT5. Uma aprovação sem execução ou uma proposta barrada por uma regra anterior fica fora do cálculo dos vetos da IA. As propostas aparecem com a hora, direção e o escore em unidades de risco inicial.

Para estimar vetos, reconstruímos cada compra ou venda rejeitada no evento de entrada usando o lote, a cotação e os níveis de stop e alvo registrados. A simulação estática termina ao tocar uma dessas barreiras ou no fechamento do 60º minuto desde a abertura da vela da proposta. Nas vendas, o preço de saída é aproximado pelo bid da vela mais o spread da proposta. Nas compras é usado o bid. Consideramos derrapagem de US$ 0,02 por unidade contra a posição nas entradas e saídas a mercado ou por stop e contrato de 100 unidades por lote, como no piloto. A comissão do cenário é zero. Se o preço abrir além do stop, usamos o preço pior. Os alvos são liquidados no nível do alvo.

- **Perdas evitadas** somam o valor absoluto das simulações negativas dos vetos avaliáveis.
- **Ganhos não capturados** somam as positivas. O efeito estimado é a primeira soma menos a segunda.
- **Efeito da saída** compara o líquido efetivamente registrado na demo com manter o lote e o preço de entrada executados sob os níveis originais até o mesmo prazo. Exige revisão positiva, pedido de encerramento confirmado e liquidação. Não some esse valor ao efeito dos vetos.

São cenários isolados. A referência não reproduz trailing, breakeven, outras saídas, slippage variável, concorrência por vagas ou o caminho intraminuto. Excluímos velas faltantes, trocas de dia de swap, toques na primeira vela parcial e velas com stop e alvo atingidos sem sequência identificável. Os casos em andamento não são ganhos nem perdas. Casos recentes concluídos são preservados entre leituras. A coleta busca até 1.599 velas M1 do ouro e não consegue preencher indisponibilidades prolongadas. A indicação de poucos casos abaixo de dez desfechos é um aviso descritivo, sem inferência estatística.

### BTC · QuantLab

A janela é o estudo prospectivo inteiro, independentemente do seletor das outras abas. O avaliador relê a série M15 imutável do [QuantLab](btc-shadow.md) em contêiner sem rede e confere o livro e o resumo originais antes de calcular alternativas. Para F e E, desativa somente o limiar de US$ 0,75 de valor esperado nas propostas de compra já observadas. Repete a gestão, o dimensionamento e os custos do estudo, inclusive a regra de volatilidade de F. SELL continua como controle técnico independente. O custo já integra o resultado.

A primeira comparação mede a diferença entre o realizado com o modelo e o realizado na carteira sem esse filtro. As duas trajetórias podem ter quantidades de entradas, posições abertas e saldos diferentes. A segunda simula um veto de cada vez e atribui a ele somente o resultado da compra extra se a entrada seria possível. Mantém as demais regras, por isso uma recusa também bloqueada pela volatilidade, falta de vaga, lote ou limite de exposição não vira economia. As duas comparações não são aditivas. Os modelos podem avaliar os mesmos sinais e nenhuma carteira representa dinheiro da demo.

### Redes · Forex e cripto

Para EURUSD, GBPUSD, USDJPY e BTCUSD, o leitor conserva o primeiro voto de rede registrado em cada intervalo de cinco minutos e mede a direção da próxima vela M5 inteira. Só conta alta ou baixa após o fechamento. Neutros, velas sem variação e dados ausentes não entram no denominador de acertos. A avaliação de rede e técnica nas mesmas oportunidades exclui os casos em que um dos dois se absteve. A evolução compara as últimas 24 horas com as 24 anteriores, fixa mesmo se outro período for escolhido.

Os logs não identificam todas as versões de pesos. Os dados estão agrupados por ativo, podem começar depois do início do intervalo escolhido e não atribuem risco em dólares a votos. A série de preços usa as últimas 800 velas M5 por ativo. O observador conserva os desfechos já medidos por até 30 dias. Mudanças de modelo ou regime podem tornar períodos incomparáveis.

## Operação na VPS

O serviço independente `oracle-model-audit.timer` chama `shadow/ai_publish.py` a cada cinco minutos. Ele lê o arquivo de auditoria do ouro no SQLite em modo de leitura, o log do motor, velas fechadas e o histórico do QuantLab. Não envia ordens nem grava nas fontes. A projeção fica em `/opt/oracle-model-audit/feed`, montada em `/run/oracle-model-audit` somente para leitura no painel. A rota `GET /ai/monitor?days=30` exige sessão do titular e desabilita o cache. As leituras da demo geram um aviso se ultrapassarem 12 minutos. O estudo BTC em andamento sinaliza atraso depois de 30 minutos.

A imagem do painel é `oraclepro:ai-eval-1`. A anterior é `oraclepro:capital-observer-1`. Consulte `systemctl list-timers oracle-model-audit.timer oracle-btc-shadow.timer` e `journalctl -u oracle-model-audit.service -n 20 --no-pager`. Para interromper somente a avaliação, use `systemctl disable --now oracle-model-audit.timer`. Para retomar, use `systemctl enable --now oracle-model-audit.timer`. Confira se há versões posteriores antes de reverter a interface.

Para testar no ambiente de pesquisa, execute `python -B -m pytest -q tests/test_ai_monitor.py tests/test_lab_dashboard.py`. O teste de interface usa `node tests/dashboard-ai.cjs` com Puppeteer e Chrome em ambiente temporário e respostas simuladas.
