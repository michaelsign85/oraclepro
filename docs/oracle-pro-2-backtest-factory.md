# Oracle Pro 2.0 · Etapa 4 · Backtest Factory

A aba **Desempenho da IA → Backtest Factory** do [painel](https://oraclepro.aeyt54.easypanel.host/#ia) é exclusiva do titular. Os resultados são simulações por ativo, em dólares, independentes da conta e do QuantLab. Nenhuma estratégia é promovida automaticamente.

## Rotina

O timer oracle-backtest-factory.timer chama o serviço às 06h04 UTC, 02h04 em Manaus, com recuperação após indisponibilidade. A data de referência é o último dia UTC concluído. A tarefa usa um ativo por vez. O processo de pesquisa tem cota de CPU de 20%, memória máxima de 112 MiB e prazo de 15 minutos. As leituras no piloto são paginadas e ficam fora dessa cota. A ponte permite à rotina consultar conta, contrato e velas M5 da Deriv Demo. A rotina não solicita ordens, não edita o motor e não depende do PC.

O serviço consulta 18 mil velas encerradas por ativo no primeiro uso, depois confere a sobreposição e busca as novas. Versão de contrato inesperada, revisão de candle ou ausência do ponto de sobreposição suspendem o ativo na rodada. Uma falha parcial identifica o símbolo no painel e marca o serviço com erro. Acima de 26 horas os vereditos ficam desatualizados. Os períodos de 1, 7 e 30 dias das demais abas não se aplicam ao laboratório.

## Seleção

Cada ativo tem 24 configurações. Cruzamos três regras, janelas de 12 e 24 velas, alvos de 1,5R e 2R, compra e venda. O sinal só usa velas anteriores à abertura de entrada.

- Rompimento exige fechamento além da máxima ou mínima anterior.
- Retomada exige cruzamento da média na direção da diferença entre a média rápida e a lenta de janela dupla.
- Reversão exige retorno para dentro da faixa de 1,5 ATR em torno da média.

O stop representa 1,5 vez a média dos 14 últimos true ranges. Cada simulação usa 0,01 lote e uma posição por vez. Entradas das 02h às 19h UTC com saída em até 12 velas. O stop tem prioridade quando alvo e stop são tocados na mesma vela e não é possível determinar a ordem. Aberturas além do stop usam o preço de abertura. Lacunas são tratadas na abertura seguinte. O modelo intradiário não inclui swap nem comissão. Há aproximação do spread pela vela anterior na compra e pela vela de saída na venda. Derrapagem por execução de 3 pontos no Forex, 2 no ouro e 1.000 no BTC. O teste de custo dobrado desconta outra vez o custo estimado sem simular nova trajetória de execução.

## Controle de seleção

1. As 12.600 primeiras velas determinam as seis vagas por ativo. O critério é o maior líquido menos drawdown entre as variantes com ao menos 20 operações de cada família e sentido. O DSR exploratório do Strategy Killer usa os resultados diários da seleção por ativo.
2. As 5.400 últimas velas ficam reservadas para as selecionadas, com aquecimento independente e sem posições herdadas. Uma vaga pode ser ocupada mesmo com seleção negativa para documentar a reprovação.
3. A cada madrugada as 24 configurações fixas são simuladas com os dados posteriores à escolha. A reserva permanece congelada. O sistema recalcula o período novo a partir do início do ciclo sem somar janelas sobrepostas. Os dias sem novas velas não criam operações.
4. O Strategy Killer avalia os fechamentos da reserva e do período novo com os mesmos critérios de estresse, dependência do maior ganho, deterioração, 10 operações novas e DSR mínimo de 95%. A fábrica também exige seleção positiva e reserva positiva com 20 operações e lucro por vela de pelo menos metade do obtido na seleção. O drawdown usa apenas os fechamentos. Cada nova seleção aguarda ao menos 30 dias e uma reserva posterior ao corte anterior. Dados passados podem voltar a fazer parte da janela de pesquisa. Só os negócios após a seleção representam acompanhamento prospectivo.

## Auditoria e recuperação

Em /opt/oracle-model-audit/factory-v1/state ficam as velas, o arquivo base por ciclo com a seleção e a reserva e o relatório por dia UTC com todas as variações, inclusive as perdedoras. Uma nova execução no mesmo dia reaproveita os relatórios concluídos. O publicador grava apenas agregados em /opt/oracle-model-audit/feed/factory.json. O Strategy Killer usado na pesquisa é uma cópia da versão da etapa 3. Atualizações de critérios devem ser validadas em novo ciclo.

Verificar o timer e o resultado do serviço pelo systemctl e os motivos de falha pelo journalctl. Para reverter, desativar apenas oracle-backtest-factory.timer e restaurar o painel oraclepro:killer-20261217. Manter os diários e a auditoria da demo. Os testes estão em tests/test_backtest_factory.py e tests/dashboard-ai.cjs.
