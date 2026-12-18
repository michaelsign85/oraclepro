# Ouro Gen 1.14 na Deriv Demo

Ativação em 18/12/2026 às 13h39 de Manaus, em modo clássico com o ouro habilitado. O motor compartilhado foi recarregado sem posições. O MT5 permaneceu aberto. O primeiro ciclo M5 das 13h40 mostrou XAUUSD neutro por falta de tendência conjunta. A versão do Head Trader é `Individual Gen1.14-F30-075`. O [painel](https://oraclepro.aeyt54.easypanel.host/) mostra os dados em Automatic Gold e Monitor de IA. Nos logs, buscar por Gen 1.14, XGBoost ou XAUUSD. Uma proposta aprovada ainda precisa da confirmação do MT5.

## Política

- 1.5 F com XGBoost para entrada e saída em cada família. BUY em rompimento de máxima de 20 M5 com continuidade, volume, ADX crescente e tendência H1 de alta, excluindo ADX H1 de 20 inclusive até 25 exclusive. SELL com tendência de baixa em M15 e H1, sinal técnico e fechamento a mais de 0,75 ATR da mínima de 30 M5. Todas as barras de sinal encerradas.
- Modelos congelados do quarto trimestre de 2026, reconstruídos com rótulos anteriores a outubro. A partir de **01/01/2027 00h UTC** as novas entradas do ouro ficam bloqueadas até nova validação. A gestão das posições existentes continua. Os controles de treino da rede legada não substituem os quatro arquivos.
- Teto da demo de 0,50% sobre o menor valor entre patrimônio e saldo. O orçamento do Head Trader pode ser inferior. Exige conta autorizada, execução demo, spread até US$ 0,45, uma posição de ouro, proteção inicial, intervalo de pelo menos 15 minutos e filtros centrais. O Bull vs Bear, o Head Trader e o Risk Wall podem vetar entradas mesmo quando a simulação aceita.
- Cada posição registrada pela versão usa a primeira avaliação de perda de M1 entre os minutos 3 e 9, saída até a primeira oportunidade após 60 minutos e breakeven só no SELL em 0,75R com reserva de US$ 0,02 por onça. O trailing genérico, o SPM e a reanálise genérica ficam fora dessas posições para evitar dupla gestão. Saltos, spread e latência podem produzir perda. A apuração usa o livro do MT5 e o histórico da versão.
- O histórico e os eventos ficam em `/opt/oracle-mt5-wine/state/gold-xgb.sqlite3`. Conferir a identificação no arquivo `state/head-feed/models.json`, a decisão em `state/dashboard-feed/head-trader.json` e os resultados no painel. Não reinicializar os arquivos de estado.

## Pesquisa reproduzível

Com os históricos e caches locais das gerações anteriores, executar em ordem os scripts em `docs/backtests` com Python 3.11 e os caminhos do motor e do repositório no PYTHONPATH.

1. `gold114.py` gera as 588 carteiras, controles fixos e trajetórias diárias. Compara 126 controles com a Gen 1.13.
2. `gold114_mc.py` executa 10 mil reamostragens de 365 dias por configuração com blocos de 7 e 28 dias. `gold114_cap.py` repete a seleção a 0,50%.
3. `gold114_export.py` verifica os hashes dos modelos e `gold114_parity.py` compara os sinais de 126 entradas do quarto trimestre e testa isolamento da demo, tamanho, breakeven e prazo.
4. `gold114_report.py` concilia os resultados e cria o relatório e o ZIP em `../quantlab-results/gold-114`.

A escolha priorizou lucro líquido no cenário base e benefício direto nos controles de vendas. A 0,50%, US$ 7.082,26 líquidos e 5,52% de queda no contínuo de 2025–2026. Em custos extremos, US$ 2.347,80 e 8,49% contra US$ 2.354,34 e 7,35% na referência. Na Deriv de novembro e dezembro de 2024, perda de US$ 97,68. As janelas já foram usadas durante o desenvolvimento. O teste prospectivo em demo mede o efeito de execução e filtros adicionais.

## Recuperação

A cópia anterior está em `/opt/oracle-mt5-wine/backups/g114/engine.tar`. O manifesto `untouched.sha` contém os hashes das configurações, BTC, Forex, executor e Head Trader. A imagem do painel passou de `oraclepro:quantlab529-1` para `oraclepro:gold114-1`. Para reverter, verificar alterações posteriores, pausar o motor pelo painel quando não houver posições ou ordens pendentes, preservar o estado e retirar a pasta `pilot/engine/xgb-demo/gen114` do caminho ativo. Restaurar o conteúdo do arquivo de backup em `pilot/engine` somente se os arquivos ainda forem os da implantação. Voltar à imagem anterior se necessário e conferir o histórico, os modelos e o próximo ciclo antes de retomar a demo.
