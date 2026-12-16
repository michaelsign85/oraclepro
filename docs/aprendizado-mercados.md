# Ouro e Forex · aprendizado adaptativo em observação

Em 16/12/2026 começamos a acompanhar cinco modelos em quatro ativos no [painel de candidatos](https://oraclepro.aeyt54.easypanel.host/#modelos). A demo continuou com EURUSD, GBPUSD e USDJPY. O ouro ficou desligado. O QuantLab BTC tem coleta, histórico e avaliação próprios.

## Teste manual do ouro na Deriv Demo em 16/12/2026

Às 01h17 de Manaus o Automatic Gold foi ligado com o par de referência `42d7322e-36a55a39`. Às 01h22min38s o motor carregou os dois regressores do candidato `d2b24e3d265c` para o teste solicitado na demo. A nova versão aparece nos logs e na auditoria por versão como `5d039be7-faa61b7e`. A entrada é avaliada no M5 após os filtros de sinal e a saída na primeira revisão negativa elegível de M1 entre os minutos três e nove. O risco de ouro continua em 0,5%. Os três pares conservam a rede de Forex anterior. O BTC permanece no QuantLab.

O teste começou antes de completar os 14 dias. A primeira linha `ready` registra a carga dos modelos. Só eventos `entry` e `review` com desfecho disponível podem contar para a avaliação. Conferimos os 1.891 vetores de entrada e 1.333 de saída do histórico contra o XGBoost nativo sem divergência numérica. Essa conferência mede compatibilidade de execução, sem estimar rentabilidade.

O [monitor de IA](https://oraclepro.aeyt54.easypanel.host/#ia) separa os resultados do motor por versão. O painel de candidatos continua usando os pesos originais como controle fixo e compara decisões sobre os casos observados. As saídas dependem de quais entradas foram autorizadas na demo. Um veto elimina a possibilidade de observar a revisão daquela posição. Por isso o comparativo de saídas é condicional e não equivale a duas contas operando em paralelo.

### Reversão na VPS

1. Conferir a conta Deriv Demo, ausência de posições e ordens pendentes e ausência de registros em aberto em `fills`. Anotar a seleção de ativos, o perfil e o modelo Forex.
2. Em `/opt/oracle-mt5-wine/pilot/engine/xgb-demo/`, mover o marcador `demo-trial` para uma cópia de segurança fora desse diretório. O marcador fixa o identificador completo de uma única rodada. Os arquivos originais `entry.json` e `exit.json` permanecem intactos. Nenhum retreinamento altera o marcador.
3. Usar o supervisor para recarregar apenas o processo `soak.py` da demo entre ciclos. Confirmar o registro `42d7322e-36a55a39`, os três pares Forex, as configurações de risco e o estado do MT5. O validador reconhece as duas versões mesmo após a reversão.

O código anterior foi preservado em `/opt/oracle-market-adaptive/test-d2b24e3d265c/rollback/`. Para restaurar somente os pesos originais basta o procedimento do marcador e a recarga. Os pesos do teste ficam em subdiretório com o identificador completo, com verificação de hash por tarefa. O motor só lê esses arquivos. Não usar a opção de modelo de rede do painel para alternar este par de XGBoost.

## Teste manual dos três pares Forex em 16/12/2026

Às 01h32min56s de Manaus o motor da Deriv Demo carregou os três candidatos identificados na tabela abaixo. Não havia posições nem ordens pendentes. O perfil, os parâmetros de risco e o XGBoost do ouro permaneceram iguais. O QuantLab continua em processo independente.

O modelo conjunto `aed484bfa8d8` fornece a representação CNN-GRU de 32 valores. A camada que decide a direção é diferente para cada par. O identificador conjunto continua visível nos controles de Forex. Nos logs, procurar `Candidato Forex` na linha de cada sinal para identificar os pesos usados. Em caso de arquivo trocado ou corrompido, o sinal daquele par fica bloqueado. Se a base compartilhada mudar, o teste não aceita outro modelo automaticamente.

O teste aplica os pesos às entradas e às reavaliações de posições. A consulta traz até 800 velas M5 fechadas, calcula os indicadores e normaliza as últimas 60 observações pela janela de 481. A preparação anterior incluía a vela em formação. A estratégia continua combinando o voto com a técnica, o regime de mercado, os filtros de execução e os limites de risco do bot. Um voto direcional por si só não garante uma ordem.

Antes de ativar, comparamos 120 janelas por par, usando velas da Deriv. Os 360 votos coincidiram com o validador, com diferença absoluta máxima de escore inferior a 0,0000001. O ensaio na demo começa antes de terminar a validação de 14 dias. Para analisar o desempenho desde a troca, considerar apenas os sinais e as operações posteriores à ativação. Os totais de rede por ativo no painel podem incluir votos anteriores. Em **Modelos candidatos**, a comparação continua simulando a direção da próxima vela em paralelo.

O diretório de pesos é `/opt/oracle-mt5-wine/pilot/engine/forex-demo/`. O marcador `demo-trial` contém `fx-20261216`. Cada arquivo de par corresponde ao conteúdo canônico verificado pelo identificador SHA-256 do treino. A troca não acompanha os retreinamentos futuros. Para retornar à decisão conjunta, conferir ausência de posições, ordens e liquidações pendentes, mover somente o marcador de Forex para uma cópia externa e recarregar o motor supervisionado entre ciclos M5. Conferir os três pares e o XGBoost do ouro no log. Preservar o marcador próprio do ouro. A cópia do código anterior está em `/opt/oracle-market-adaptive/test-fx-20261216/rollback/pilot-before-fx.tar.gz`.

## O que muda a cada treino

| Ativo | Parâmetros treinados | Exemplos iniciais | Identificador inicial |
| --- | --- | ---: | --- |
| XAUUSD | XGBoost de entrada | 950 | d2b24e3d265c |
| XAUUSD | XGBoost de saída | 678 | d2b24e3d265c |
| EURUSD | Camada final da CNN-GRU | 6.348 | 137cf7639253 |
| GBPUSD | Camada final da CNN-GRU | 6.380 | 4954085ee495 |
| USDJPY | Camada final da CNN-GRU | 6.387 | aa34d6cae78c |

Cada par tem um histórico, pesos, gatilhos e aprovação próprios. Os dois modelos do ouro compartilham o identificador da rodada e recebem decisões separadas. Treinar novamente preserva a janela de validação dos candidatos anteriores. Uma aprovação só encaminha o candidato para revisão humana. O serviço não envia ordens, não ativa símbolos e não altera o modelo do motor.

- O verificador consulta cada ativo a cada hora. Treina novamente após sete dias com exemplos novos. Pode antecipar após 72 h se os três resultados mais recentes da referência forem negativos ou se a média dos últimos cinco for negativa e inferior à dos dez anteriores. No Forex são simulações direcionais. No ouro, o gatilho de perdas usa entradas autorizadas com resultado de referência disponível.
- Cada janela começa na próxima fronteira de cinco minutos depois de gravar o treino. Dura 14 dias corridos e espera mais uma hora pelos desfechos. A primeira começou em 16/12 às 00h55 de Manaus. A primeira conclusão é possível depois de 30/12 às 01h55, conforme o horário de verificação.
- Exigimos em cada cenário 500 casos por par ou 20 por tarefa do ouro, cinco ações do candidato e três decisões diferentes da referência. Para chegar à revisão, o resultado líquido deve ser positivo e superior ao original e o drawdown não pode aumentar, tanto com custo base quanto sob estresse. Uma lacuna detectada entre coletas bloqueia a revisão. Amostras insuficientes encerram sem aprovação.
- A comparação deve ser repetida com as regras completas, controles de risco e custos de execução antes de considerar qualquer substituição. Não selecionar um vencedor apenas pela melhor de várias janelas sobrepostas.

## Como interpretar os testes

**Forex.** A rede comum permanece congelada até a representação com 32 valores. A exportação NumPy foi conferida com o TensorFlow em 11 sequências de teste. Cada regressão logística usa até 8.000 observações recentes, ignora alvos sem movimento e pondera classes e recência. Os indicadores usam preços fechados, escala móvel de 481 velas e sequências M5 de 60 velas. Acima de 0,53 compra, abaixo de 0,47 vende. No intervalo fica neutra.

A simulação mede a direção da abertura ao fechamento da vela seguinte com 0,01 lote e conversão de USDJPY pelo fechamento. Desconta o spread da vela anterior mais seis pontos. O estresse multiplica esse custo por 1,5 e adiciona quatro pontos e US$ 0,06. Exclui transições sem continuidade, spread inválido e a vela que termina às 22h UTC. Esse teste não reproduz o filtro técnico, o dimensionamento nem a gestão da posição do bot.

**Ouro.** Os dois regressores usam 43 características e 60 árvores de profundidade dois, com meia-vida de 60 dias para o peso dos exemplos. O treino inicial usa os estudos de agosto a dezembro e casos recentes com desfecho. Entrada estima o líquido em unidades de risco. Saída estima a vantagem de fechar na primeira revisão negativa entre os minutos três e nove. São amostras diferentes. Não somar os resultados.

As avaliações futuras dependem das propostas e revisões registradas pelo Automatic Gold. Sem atividade, a amostra não cresce. A referência usa M1 por até 60 minutos com stop e alvo estáticos, spread observado e derrapagem de 0,02 quando aplicável. Exclui caminhos incompletos, ambíguos e com passagem pelo horário de swap. O estresse prospectivo adiciona meio spread, 0,06 no preço e US$ 6 por lote no mesmo percurso. O histórico usa os cenários originais dos replays. O drawdown mede a queda acumulada dos resultados simulados por ordem de sinal, em dólares, sem marcação a mercado.

## Diagnóstico histórico do método em 16/12

Valores em US$. Cada coluna de líquido mostra original → candidato. O DD é o do candidato. Não são resultados da conta nem das versões em validação futura.

| Teste | Casos base / estresse | Líquido base | DD base | Líquido estresse | DD estresse |
| --- | ---: | ---: | ---: | ---: | ---: |
| EURUSD | 1.316 / 1.316 | −12,96 → −79,16 | 79,62 | −36,13 → −201,45 | 201,62 |
| GBPUSD | 1.316 / 1.316 | +0,71 → −48,10 | 49,31 | −2,71 → −131,87 | 131,93 |
| USDJPY | 1.316 / 1.316 | −18,92 → −31,28 | 31,39 | −48,05 → −86,99 | 86,99 |
| Ouro, entrada | 125 / 125 | −74,61 → −107,37 | 151,65 | −115,29 → −195,02 | 220,12 |
| Ouro, saída | 84 / 87 | −642,42 → −633,40 | 661,09 | −780,94 → −887,95 | 912,88 |

No Forex o treino de diagnóstico termina 510 velas antes dos últimos 20% da série. O histórico de treinamento da rede congelada pode se sobrepor ao teste. No ouro treinamos com desfechos anteriores a dezembro e avaliamos exemplos de dezembro anteriores a 15/12 UTC. Apenas a saída do ouro melhorou no cenário base e perdeu a vantagem sob estresse. Esses testes não aprovam modelos.

## Operação na Hostinger

- Diretório `/opt/oracle-market-adaptive`. Preparação local com `python -B shadow/market_seed.py`, mantendo históricos e pesos fora do Git. O supervisor verifica as referências por SHA-256 e lê o MT5 e o registro de ouro. O processo de treino roda sem rede, com entradas somente leitura, 0,35 CPU e 238 MiB. Se houver menos de 305 MiB disponíveis no início, o trabalho aguarda nova tentativa.
- Serviço `shadow/oracle-market-adaptive@.service` e uma unidade por ativo gerada de `shadow/market.timer.in`. Minutos UTC 12 para XAUUSD, 24 para EURUSD, 39 para GBPUSD e 54 para USDJPY. Conferir com `systemctl list-timers 'oracle-market-adaptive@*'` e `journalctl -u oracle-market-adaptive@EURUSD.service -n 20`.
- `private/` preserva pesos, observações e estado. O painel recebe apenas `feed/` em `/run/market-models` somente leitura. A consulta autenticada `GET /research/candidates` é restrita ao titular. Mostra até oito rodadas por ativo e oculta relatórios com mais de 90 minutos.
- Para interromper um único agendamento, usar por exemplo `systemctl disable --now oracle-market-adaptive@EURUSD.timer`. Para retomar, usar `systemctl enable --now oracle-market-adaptive@EURUSD.timer`. Isso não reinicia o MT5 nem modifica o QuantLab. A imagem do painel foi de `oraclepro:btc-adaptive-1` para `oraclepro:markets-1`.
