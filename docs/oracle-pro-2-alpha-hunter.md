# Oracle Pro 2.0 · Etapa 5 · Alpha Hunter

O titular pode abrir **Desempenho da IA → Alpha Hunter** no [painel](https://oraclepro.aeyt54.easypanel.host/#ia). Escolha o ativo e a temporalidade para ver as candidatas. A tabela expansível inclui as variações eliminadas.

## Escopo

A pesquisa é determinística e offline. Usa as 18 mil velas M5 por ativo da Backtest Factory. O serviço roda com rede isolada, sem acesso ao socket Docker ou aos arquivos do piloto. Nenhuma indicação altera a conta, os controles de risco ou os modelos implantados.

A cada dia às 02h21 em Manaus, após a Factory das 02h04, a rotina confere o arquivo de cada ativo contra o SHA-256 do diário do mesmo corte UTC. Dados incompletos ou divergentes retiram aquele ativo da rodada e sinalizam falha. A rotina reaproveita o resultado do mesmo corte e suspende vereditos no painel após 26 horas sem atualização. O primeiro agendamento após a implantação pode repetir o dia já processado.

## Universo de pesquisa

Para cada um de EURUSD, GBPUSD, USDJPY, XAUUSD e BTCUSD cruzamos três famílias, M5, M15 e H1, BUY e SELL, janelas de 8 e 16 barras e alvos de 1,5 e 2 vezes o risco. São 72 variações por ativo.

- Tendência procura impulso com corpo acima de 60% da amplitude verdadeira média anterior. A diferença entre duas médias consecutivas deve superar 35% dessa amplitude na direção da operação e o fechamento deve estar no quarto superior ou inferior da vela.
- Liquidez identifica a ultrapassagem de um extremo anterior com retorno para dentro da faixa e pavio de rejeição de pelo menos 35% da vela. Descarta rompimentos dos dois extremos na mesma barra. É uma aproximação por preço. Não observa ordens ou liquidez do livro.
- Volatilidade exige compressão nas quatro barras anteriores abaixo de 85% da amplitude média, seguida de expansão acima de 130% com fechamento além da faixa.

M15 e H1 usam apenas blocos completos de 3 e 12 velas M5 alinhados em UTC. Não há preenchimento de lacunas. O sinal só é usado na abertura M5 seguinte. A simulação herda da Factory 0,01 lote, stop de 1,5 ATR de 14 barras da temporalidade do sinal, entradas das 02h às 19h UTC e duração máxima de 12 velas M5. A simulação inclui spread aproximado e derrapagem, sem comissão nem swap. Em caso de toque ambíguo, o stop tem prioridade. A janela de execução comum evita comparar uma saída de uma hora com uma de doze horas.

## Validação

1. A seleção usa 12.600 velas por ativo. Uma vaga por família, temporalidade e sentido vai para a variação com maior líquido menos drawdown entre aquelas com pelo menos 20 posições. Pode haver vagas vazias ou candidatas de seleção negativa. O DSR exploratório usa as séries diárias elegíveis das variações do ativo.
2. Apenas as finalistas recebem os resultados das 5.400 velas reservadas, com aquecimento independente. A reserva é histórica e foi usada também na pesquisa anterior da Factory. A comparação entre muitas estratégias pode produzir resultados ocasionais.
3. As candidatas e parâmetros permanecem fixos por pelo menos 30 dias. Cada noite o programa simula também todas as variações nas velas posteriores à seleção. Cinco dias anteriores servem exclusivamente para aquecer os indicadores. As janelas são recalculadas sem somar resultados repetidos.
4. O Strategy Killer e a Factory aplicam os critérios da [etapa 4](oracle-pro-2-backtest-factory.md). Líquido e drawdown das finalistas referem-se à reserva e ao acompanhamento posterior, com a seleção em coluna separada. Uma linha em observação pode estar abaixo do limite de DSR de 95%. O DSR de seleção fica fixo no ciclo. A coleta de 10 operações novas por si só não qualifica a candidata. Os resultados não representam uma carteira combinada.

## Operação na VPS

A unidade oracle-alpha-hunter.service processa um ativo por vez com limite de CPU de 20%, memória de 112 MiB e prazo de 12 minutos. O timer é oracle-alpha-hunter.timer. Os arquivos ficam em /opt/oracle-model-audit/alpha-v1. A pasta state guarda a seleção, a reserva, a origem e os diários. O painel lê somente os agregados de /opt/oracle-model-audit/feed/alpha.json. O código da Factory e do Strategy Killer foi fixado na versão validada da etapa 4.

Para diagnóstico, conferir o timer, o journal do serviço e o corte da Backtest Factory. Em caso de reversão, desativar apenas o timer do Alpha Hunter e restaurar a imagem oraclepro:factory-20261217 do painel. Preservar os diários.

A suíte inclui tests/test_alpha_hunter.py e tests/dashboard-ai.cjs. O ensaio inicial teve 360 variações, 73 finalistas, 63 reprovações e 10 em observação. Nenhuma aprovação.
