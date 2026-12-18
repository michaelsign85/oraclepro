# Oracle Pro 2.0 | Etapa 1

## Escopo da Deriv Demo

Mantemos os perfis, os limites de risco, as regras de execução e os modelos já selecionados. A mudança na autorização de entradas vale apenas para o Automatic Gold com o candidato XGBoost fixado por `demo-trial`. O Forex ganha medições de cortes antecipados. O BTC e as três carteiras do QuantLab seguem independentes.

## Forex

Para os pares em teste, a idade da posição é medida em segundos desde a execução. A primeira emergência elegível no intervalo de 180 até antes de 240 segundos pode registrar uma simulação de 3 minutos. A janela de 5 minutos vai de 300 até antes de 360 segundos. Sem sinal elegível, o motor pode registrar a janela vencida como `unobserved`, sem valor financeiro. Se a posição já tiver encerrado antes de uma leitura, uma janela pode não ter linha. Não imputar zero e não reutilizar uma cotação posterior.

Uma primeira emergência aos 308 segundos registra apenas o corte de 5 minutos. A revisão anterior fica sem preço. A idade real, o resultado flutuante observado e o motivo são registrados em `/state/forex-windows-v2.sqlite3`, tabela `windows`. A chave é ticket e minuto. Apenas registros `simulated` têm uma observação financeira. O dado é uma estimativa antes da execução, sem garantia do preço de saída. Comparar por ticket com o líquido MT5 e manter janelas distintas. No mesmo ticket as simulações são alternativas, nunca ganhos somáveis.

O monitor de prejuízos dos candidatos Forex continua sem enviar o corte antes de 600 segundos. As demais regras de proteção continuam válidas. Logs antigos com janelas sobrepostas ficam fora desta amostra.

## Ouro

No [monitor da IA](https://oraclepro.aeyt54.easypanel.host/#ia), consultar a aba do ouro. A política `candidate-only-v2` permite que somente o candidato `5d039be7-faa61b7e` autorize a entrada entre os dois XGBoost. Um escore não positivo veta a proposta mesmo se a referência `42d7322e-36a55a39` for positiva. O marcador legado `reference-review` não reativa a segunda opinião nesta versão. Os filtros de risco continuam obrigatórios.

Os dois classificadores de entrada recebem o mesmo vetor. O resultado simulado compara as entradas em condições comuns por proposta com SL e TP fixos até 60 minutos, spread observado e derrapagem de 0,02 por unidade na entrada e nas saídas a mercado ou por stop. Vetos não abrem posições simuladas para o modelo que vetou. As observações sem sequência confiável, sem dados ou com virada de swap ficam de fora. A simulação não reproduz o trailing nem disputa por vagas. Para avaliar as saídas, as duas estimativas são registradas na mesma revisão M1 da posição do candidato. A referência de saída não envia ordens. As saídas de proteção do motor continuam possíveis.

O resultado liquidado no MT5 é exibido à parte. A política anterior `second-opinion-v1` aparece como histórico misto, com indicação de qual modelo autorizou cada entrada. As versões anteriores continuam no banco. A comparação prospectiva começa sem amostra. O avaliador publica a cada cinco minutos.

## Verificação e reversão

Os testes de regressão estão em `tests/test_forex_trial.py`, `tests/test_gold_demo_xgb.py` e `tests/test_ai_monitor.py`. O teste de interface `tests/dashboard-ai.cjs` utiliza dados fictícios e confere desktop e celular.

Backup da rodada em `/opt/oracle-mt5-wine/backups/pro20-20261217-1954/original`. Para uma reversão, verificar primeiro as versões e se houve mudanças posteriores. Em janela sem posições, ordens ou liquidações pendentes, pausar pelo supervisor, restaurar `soak.py` em `pilot/engine`, os dois módulos em `pilot/engine/modules` e o avaliador `ai_demo.py` em `/opt/oracle-model-audit`. Preservar as bases e os marcadores. A imagem anterior do painel é `oraclepro:markets-1`. Retomar pelo supervisor e conferir o perfil, o servidor Deriv-Demo e os logs. O código antigo volta a permitir segunda opinião se os marcadores anteriores estiverem presentes.
