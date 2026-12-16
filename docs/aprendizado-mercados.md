# Ouro e Forex · aprendizado adaptativo em observação

Em 16/12/2026 começamos a acompanhar cinco modelos em quatro ativos no [painel de candidatos](https://oraclepro.aeyt54.easypanel.host/#modelos). A demo continuou com EURUSD, GBPUSD e USDJPY. O ouro ficou desligado. O QuantLab BTC tem coleta, histórico e avaliação próprios.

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
