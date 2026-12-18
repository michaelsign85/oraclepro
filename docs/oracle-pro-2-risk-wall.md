# Oracle Pro 2.0 | Etapa 2 · Risk Wall

## Regras da Deriv Demo

A versão `risk-wall-v1` é uma verificação determinística da ponte do MT5. Avalia novas entradas do Oracle na pré-validação e de novo antes do envio. Consulta o estado da conta em cada tentativa, mesmo quando o modelo já autorizou a operação. Não aumenta ou reduz o lote solicitado. Não tem controle sobre ordens enviadas diretamente pelo usuário na corretora.

### Exposição em dólar

Uma exposição em USD por sentido, incluindo posições manuais e entradas adicionais no mesmo ativo. Uma posição oposta em outro ativo não libera uma segunda exposição no mesmo sentido. Os limites anteriores por símbolo e de posições totais permanecem ativos.

| Exposição | Exemplos |
|---|---|
| Vendida em USD | BUY EURUSD, BUY GBPUSD, SELL USDJPY, BUY XAUUSD, BUY BTCUSD |
| Comprada em USD | SELL EURUSD, SELL GBPUSD, BUY USDJPY, SELL XAUUSD, SELL BTCUSD |

Essa classificação usa o lado nominal do contrato. Não estima correlações estatísticas. O ouro e o BTC podem ter comportamentos diferentes mesmo com a mesma moeda de cotação. Nos sintéticos não há esse bloqueio cambial. Por precaução, ordens pendentes na mesma estratégia ou em USD quando a entrada também tem perna em USD bloqueiam uma nova entrada até a conciliação.

### Perdas seguidas

Cada grupo tem sua própria contagem, reconstruída a partir das últimas 24 horas do MT5. Três prejuízos consecutivos suspendem novas entradas do grupo por 60 minutos desde o último fechamento negativo. Nova perda na sequência renova o intervalo. Um ganho reinicia a contagem. Um fechamento líquido neutro não altera a sequência. O período não reinicia à meia-noite nem quando o serviço reinicia.

Agrupamos as execuções por posição e ordenamos pelo fechamento. Contam apenas posições integralmente encerradas abertas pelo Oracle, mesmo quando fechadas manualmente. Lucro, comissão, swap e taxas compõem o líquido. Uma posição aberta antes da janela exige consulta adicional pelo identificador. Histórico incompleto ou indisponível impede a entrada. Os controles globais de perda diária do motor permanecem ativos.

### Orçamento agregado até o stop

| Grupo | Ativos | Campo do perfil | Limite na ativação |
|---|---|---|---:|
| Forex | EURUSD, GBPUSD, USDJPY | risk | 1,5% |
| Ouro | XAUUSD | gold_risk | 0,5% |
| BTC | BTCUSD | risk | 1,5% |
| Sintéticos | Boom, Crash e Volatility configurados | synthetic_risk | 0,5% |

Cada grupo tem orçamento próprio sobre o patrimônio atual, mesmo quando dois grupos compartilham o campo do perfil. O motor soma a perda adicional das posições do grupo do preço corrente até os stops e o risco da proposta usando o pior preço entre o solicitado e a cotação executável. Usa o cálculo do MT5 em moeda da conta. A soma acima do teto bloqueia a proposta. Não credita ganhos flutuantes como compensação de outra posição. Um stop que já protege lucro ainda pode devolver parte do valor corrente.

É risco estimado. Deslizamentos, gaps, comissões futuras e swap futuro podem elevar a perda. O bloqueio atua sobre entradas novas. Ajustes válidos de SL, fechamentos e as proteções da etapa 1 seguem pelos caminhos próprios. As carteiras simuladas do QuantLab não são ordens do MT5.

## Operação e auditoria

No [painel](https://oraclepro.aeyt54.easypanel.host/#logs), abra **Logs**, selecione todos os registros e pesquise **Risk Wall** para conferir recusas. Na VPS, `/opt/oracle-mt5-wine/state/risk-wall.jsonl` registra avaliações da barreira, com horário Unix, estratégia, lado, etapa e motivo. Avaliações positivas não significam ordem executada. A mesma proposta pode gerar várias verificações. Conferir execuções no MT5. O retorno interno de status da ponte contém `risk_wall`.

Testes locais em `tests/test_risk_wall.py`. Na VPS, verificar a versão, o estado do supervisor, conta Deriv-Demo e os ativos selecionados. Usar apenas `order_check` para validar exemplos sem enviar ordens. Manter o diretório de estado e os bancos intactos.

Backup da etapa em `/opt/oracle-mt5-wine/backups/risk-wall-20261217-2010/original`. Para reverter, verificar se houve mudanças posteriores, aguardar janela sem posições ou ordens, pausar o motor e restaurar a ponte `pilot/win_bridge.py` e o executor `pilot/engine/modules/execution.py` a partir da cópia. Recarregar apenas o processo supervisionado da ponte, verificar a conexão e retomar o motor. Não reiniciar o terminal nem alterar a seleção de modelos para reverter a barreira.
