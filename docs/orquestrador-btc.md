# Orquestrador de estratégias BTC · versão 1

Abra [QuantLab · BTC](https://oraclepro.aeyt54.easypanel.host/#quantlab). A seleção é uma simulação por regras sobre as carteiras F, SELL e E. Não treina modelos, envia ordens, altera a demo ou muda o estudo de 720 horas. O XGBoost já participa das propostas de compra de F e E. O seletor não chama outro modelo.

## Como conferir as escolhas

- **Comparar por regime e direção** mostra as saídas da carteira original, a média do líquido em unidades de risco inicial (R) e o teto antes de avaliar spread, sinal disponível e vaga. Durante uma pausa, a carteira original segue sendo observada. Operações iguais em carteiras diferentes não são evidências independentes.
- **Decisões por hora e resultados** mostra qual entrada virtual teria sido acompanhada e por quê. A porcentagem é a fração daquela posição simulada. Zero significa que nenhuma nova posição foi selecionada naquela hora. Uma operação anterior pode continuar aberta.
- **Líquido simulado** soma os resultados das posições selecionadas e encerradas, com custos já incluídos. Mostramos o flutuante M15 separadamente. O custo acompanha a mesma fração do spread, derrapagem, comissão e swap da carteira fonte. Os valores não representam uma nova execução a preço de mercado. Não há novo cálculo de lote mínimo, margem ou capitalização.

## Regras experimentais fixadas em 16/12/2026

1. Use a eficiência direcional das 24 horas fechadas calculada pelo QuantLab. A partir de +20% classifique como alta. Até −20%, baixa. Entre elas, lateral. Sem eficiência, sem avaliação. Ignore compras em baixa e vendas em alta.
2. Avalie só entradas virtuais confirmadas pelo QuantLab na hora. Uma posição por vez. Uma saída conta quando a vela M15 de encerramento terminou. Horas anteriores à instalação servem de contexto. Uma leitura perdida ou recebida depois de cinco minutos não recebe entrada retroativa.
3. Para cada carteira, use até 20 saídas anteriores no mesmo regime de entrada e mesma direção. Cada resultado é dividido por seu próprio risco inicial. Com menos de 5 saídas, limite a 25%. Com 5 ou mais e média não positiva, fique fora. Com média positiva, use 50%. Libere 100% somente a partir de 10 saídas com média de pelo menos 0,15 R. Três perdas consecutivas na carteira, considerando todos os regimes e direções, suspendem novas seleções dela por 12 horas desde a última perda. Uma nova série de três perdas atualiza a pausa.
4. Em regime lateral, limite a 25%. Se o spread observado multiplicado pela quantidade atingir 20% do risco inicial, descarte. A partir de 10%, ou se o spread superar o dobro do simulado, limite a 50%. O spread observado é um filtro e não substitui os custos da simulação.
5. Escolha a maior fração elegível. Em empate, prefira a maior média a partir de cinco casos e depois a ordem SELL, F, E. O histórico de cada decisão é conferido antes de publicar o relatório seguinte. A mudança de uma decisão ou de um resultado já liquidado interrompe a atualização.

Estes limites são hipóteses de pesquisa. Uma amostra pequena ou sem entradas não valida o seletor. A janela de observação do seletor é menor que a do estudo original. Compare resultados apenas no mesmo intervalo.

## Operação independente

O temporizador `oracle-btc-selector.timer` chama o leitor a cada minuto no segundo 40. O serviço usa identidade dinâmica, rede privada e acesso somente para leitura à projeção do painel. Não tem acesso à ponte MT5 nem ao estado privado do estudo. O relatório é salvo atomicamente em `/var/lib/oracle-btc-selector/selection.json` e montado para leitura em `/run/selection` no serviço web. A rota autenticada `GET /quantlab/btc` inclui a seleção somente quando a revisão corresponde. Entre a publicação de um M15 e o próximo ciclo do observador, a tela pode aguardar a sincronização. Uma falha do observador não interrompe o QuantLab.

Para diagnóstico, use `systemctl list-timers oracle-btc-selector.timer oracle-btc-shadow.timer` e `journalctl -u oracle-btc-selector.service -n 20 --no-pager`. Para suspender somente o observador, use `systemctl disable --now oracle-btc-selector.timer`. Preserve o relatório para a retomada. Imagem web `oraclepro:btc-selector-1`, anterior `oraclepro:btc-review-1`.

Testes locais em `python -B -m pytest -q tests/test_btc_selector.py tests/test_lab_dashboard.py` e `node tests/dashboard-btc.cjs` com Puppeteer e Chrome.
