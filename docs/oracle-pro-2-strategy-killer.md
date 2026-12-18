# Oracle Pro 2.0 · Etapa 3 · Strategy Killer

O titular acessa **Desempenho IA → Strategy Killer** em [Oracle Pro](https://oraclepro.aeyt54.easypanel.host/#ia). A atualização segue o temporizador de cinco minutos. Os resultados são diagnósticos. O monitor não envia, altera ou cancela ordens, não desativa modelos e não substitui o Risk Wall.

## Contabilidade da Deriv Demo

- O coletor consulta conta demo USD, posições abertas e histórico. O identificador da conta fica vinculado ao estado por hash. Uma mudança de conta impede reutilizar o histórico.
- Consulta móvel de 24 horas e resgate de posições mais antigas pelos identificadores nos logs, auditorias e bases de ouro e BTC. Até 60 consultas de posições por rodada, com limite de tempo. A janela de 30 dias pode conter menos histórico. A data exibida é a do primeiro fechamento recuperado. Não é uma garantia de cobertura integral do extrato.
- Uma posição encerrada por completo conta uma vez na janela do último fechamento. A abertura precisa ser do bot (magic 202603). O encerramento pode ser manual. Saídas parciais, enquanto houver saldo, ficam fora. Reversões ou volumes inconsistentes ficam pendentes. O líquido inclui o resultado dos preços executados, comissões, taxas e swap. O drawdown em dólares usa apenas a curva acumulada dos fechamentos da janela, partindo de zero.
- Forex associa ativo, direção, sinal com versão e execução em até 60 segundos. Ouro usa versão, barra, política de entrada e ticket. BTC F usa a versão gravada em signals. Uma linha desconhecida por ativo mantém o histórico que não pode ser atribuído. Pode conter diferentes estratégias e nunca recebe um veredito definitivo. As simulações E, F e SELL do QuantLab têm calendário e saldos próprios.
- O estresse acrescenta um spread da cotação de entrada ao custo, mais a repetição dos débitos explícitos. Estimativa com 100 unidades por lote de XAUUSD, 1 de BTCUSD e 100 mil no Forex, com conversão pela entrada no USDJPY. Sem cotação ou multiplicador conhecido a coluna fica sem valor. Não é uma reprodução da execução em alta volatilidade.

## Critérios iniciais de pesquisa

Os limiares são uma escolha inicial para testar na demo. Todos os valores negativos são destacados imediatamente. Com versão identificada, conciliação concluída e pelo menos 20 posições, o resultado não positivo no agregado, sem o melhor ganho ou no estresse disponível reprova a estratégia naquela janela. Também reprova se houver pelo menos 10 novas posições com soma não positiva desde a implantação, respeitando a janela selecionada.

A aprovação exige os quatro resultados positivos, nenhuma virada de soma não negativa para negativa entre as duas últimas séries de cinco e DSR exploratório de pelo menos 95%. Os demais casos ficam em observação. Leituras acima de 12 minutos suspendem o veredito. Uma interrupção de coleta superior a 24 horas reinicia a observação prospectiva. Ela não é um teste independente se alguém alterar a lógica sem atualizar a versão.

O [Deflated Sharpe Ratio de Bailey e López de Prado](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) inspira a triagem. Usamos P&L diário em dólares com capital de referência constante, intervalos completos de 24 horas, zeros sem fechamentos, assimetria e curtose. Exigimos 14 intervalos, pelo menos duas séries identificadas elegíveis e variância não nula. A dispersão e a quantidade de Sharpe vêm apenas das séries visíveis na demo. Correlações, amostras pequenas e testes anteriores fora do painel limitam a interpretação. Não é uma probabilidade de lucro futuro ou uma validação de todos os backtests.

## Operação

O serviço oracle-model-audit.service chama shadow/ai_publish.py e executa shadow/strategy_killer.py em leitura no piloto. O arquivo killer.json é publicado por troca atômica no feed. Apenas os agregados da janela pedida vão para o endpoint do titular. Em falhas, conferir o timer, a data da leitura e a conciliação antes de interpretar o painel.

Para reverter esta implantação, restaurar a imagem oraclepro:phase1-20261217 do painel e o publicador salvo em /opt/oracle-model-audit/killer-20261217/original. Preservar o histórico para investigação. Não reiniciar o MT5 nem o QuantLab.

Testes locais com python -m pytest tests/test_strategy_killer.py tests/test_ai_monitor.py tests/test_risk_wall.py -q e node tests/dashboard-ai.cjs com Puppeteer.
