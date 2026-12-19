# Recuperação do aprendizado adaptativo em 19/12/2026

Os cinco supervisores compartilhavam uma imagem local que deixou de existir. O Docker retornou código 125 e o contêiner de referência criado em 18/12 também estava ausente. Os registros consultados não identificam quem removeu os recursos. O erro de gravação em `/var/crash` ocorreu durante o tratamento da falha.

## Imagem de cálculo

Reconstrução com a base local `oraclepro:research-base-518`, XGBoost CPU 3.2.0 e SciPy 1.15.3. O teste de importação ocorreu sem rede e sem privilégios, com sistema de arquivos somente leitura. A imagem `oraclepro:btc-trainer-recovery-20261219` tem ID `sha256:0d4441d34a714579ff786c06e4231dfbed6ab54b4e812363e9263572d0d081a0`. Os dois executores usam esse ID com `--pull=never`. As cópias anteriores dos executores ficam em `/opt/oracle-btc-adaptive/pre-repair-1797656207`. Elas apontam para a imagem ausente.

O contêiner `oracle-adaptive-trainer-pin` mantém uma referência ativa para evitar a remoção pela limpeza de contêineres parados e de imagens sem uso. Executa apenas `sleep infinity`, sem rede ou volumes, com limite de 8 MiB e reinício `unless-stopped`. A limpeza global permanece inalterada.

## Validação

Os 17 testes locais passaram. Os cinco ciclos acionados em sequência terminaram com código zero e publicação `ok` entre 04h58 e 05h01 UTC. Os cinco agendamentos estavam ativos e habilitados. Nenhuma lacuna sinalizada em ouro ou Forex, nenhuma janela perdida reportada pelo candidato BTC. A coleta continua sem promoção de modelos. O motor da demo manteve o mesmo processo com BTCUSD, Boom 1000, Volatility 75 e Volatility 100.

A memória disponível oscilou perto dos limites de admissão. Foi suficiente aguardar entre os ciclos, sem criar swap nem alterar as reservas. Reavaliar se houver erros de memória em execuções agendadas.

## Verificação na VPS

```sh
docker inspect oracle-adaptive-trainer-pin --format '{{.State.Status}} {{.Image}} {{.HostConfig.RestartPolicy.Name}}'
systemctl list-timers --all --no-pager 'oracle-*adaptive*'
systemctl show oracle-btc-adaptive.service oracle-market-adaptive@{XAUUSD,EURUSD,GBPUSD,USDJPY}.service -p Id -p Result -p ExecMainStatus -p ExecMainExitTimestamp
free -m
```

Os serviços são do tipo `oneshot`. Conferir o resultado da última execução, os agendamentos e os campos `at` e `status` das publicações em `/opt/oracle-btc-adaptive/feed/status.json` e `/opt/oracle-market-adaptive/feed/<ativo>.json`. Após uma reconstrução, aguardar a recuperação de memória e testar um serviço por vez. Manter as reservas de 330 MiB para BTC e 305 MiB para ouro e Forex. O BTC precisa de uma observação do estudo de até 30 minutos enquanto o estudo estiver em andamento.
