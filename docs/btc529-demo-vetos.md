# BTCUSD 5.29 e operações bloqueadas

A Deriv Demo passou para a 5.29 em 18/12/2026 às 15h37 de Manaus. O processo compartilhado do motor foi recarregado entre ciclos sem posições ou ordens pendentes. MT5, configurações de risco, modelos de Forex e ouro e estudo de observação foram preservados.

## BTCUSD

A pasta piloto engine/btc-demo/gen529 seleciona Demo529 em lugar de BitcoinDemo. Contém cópia congelada do laboratório 5.29 identificada por c0d11baf4ce8. A referência privada /state/btc529-reference.json começou com uma cópia da coleta e passa a evoluir na demo usando velas fechadas. A observação do QuantLab segue independente. Os modelos têm históricos separados no Strategy Killer e no Head Trader. O arquivo btc-f-demo.sqlite3 preserva as reservas H1, separa o resultado por versão e guarda o máximo favorável da proteção em stops529.

A 5.29 vende pelo sinal original da 5.24 ou por rompimento complementar habilitado após duas perdas seguidas da referência em 30 dias. Entradas somente nos primeiros cinco minutos da H1, sem repetição após reinício. Uma posição, risco até 0,75% sobre o menor valor entre saldo e patrimônio, máximo de 0,10 BTC e exposição limitada a 50%. Os controles centrais da demo ainda podem vetar a entrada. SL inicial de dois ATR e alvo de três. Avaliações M15 com breakeven em 0,35R, trailing em 0,75R a meio ATR, prazo de 12 horas e gestão restrita ao identificador da 5.29. As cotações, o instante de execução e os vetos podem produzir resultados diferentes dos simulados.

A janela copiada termina em 17/01/2027 às 05h UTC. Revalidar antes da data. A versão bloqueia novas entradas após o corte e mantém a revisão das posições abertas. O ouro Gen 1.14 tem prazo próprio em 01/01/2027 às 00h UTC.

## Painel

[Desempenho da IA](https://oraclepro.aeyt54.easypanel.host/#ia) → Operações bloqueadas. A rota autenticada /ai/monitor filtra os registros dos últimos 1, 7 ou 30 dias. O seletor de prazo permite 15, 30 ou 60 minutos. As estimativas são independentes e podem se sobrepor. O histórico visível é limitado a 200 linhas. Os totais consideram todos os registros filtrados.

oracle-vetos.timer lê o histórico do Head Trader e do Bull vs Bear a cada cinco minutos. O coletor em /opt/oracle-model-audit/vetos consulta apenas velas M1 e publica feed/vetos.json. Ele deduplica por segundo, ativo e direção. SL, TP e lote vêm da proposta. As primeiras 24 foram reconstruídas com os logs. Sinais neutros, descartes sem proposta, rejeições genéricas da corretora e ordens sem confirmação ficam de fora. Se houver mais de 60 propostas entre coletas, o painel de origem pode descartar eventos antigos.

O preço estimado usa a abertura do minuto seguinte, spread anterior e um ponto de deslizamento por execução a mercado. Em empate SL antes do TP. Sem gestão móvel, swap ou comissão adicional. O USDJPY usa conversão aproximada na entrada. Valores em espera ou sem dados não contam como ganho ou perda. Efeito positivo significa perda simulada evitada, efeito negativo significa ganho simulado perdido.

## Recuperação

A imagem anterior do painel é oraclepro:gold114-1 e a nova é oraclepro:demo529-vetos-1. A cópia dos arquivos anteriores do motor e da auditoria está em /opt/oracle-mt5-wine/backups/btc529-20261218/before-1797622626. Antes de reverter, conferir se não há posições, ordens pendentes ou conciliação BTC e preservar o estado atual. Restaurar somente versões compatíveis do motor, executor, Head Trader e auditoria. Remover a seleção gen529 do caminho ativo e recarregar apenas o processo do motor. Não reaplicar um banco antigo nem sobrescrever a observação do QuantLab.
