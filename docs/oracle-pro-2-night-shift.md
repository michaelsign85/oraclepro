# Oracle Pro 2.0 · Etapa 8 · Night Shift

## Onde ler

Abra [Desempenho da IA](https://oraclepro.aeyt54.easypanel.host/#ia) e selecione **Night Shift**. A aba do titular mostra a última revisão. A publicação ocorre às 07h30 de Manaus (11h30 UTC) e fica disponível no painel, sem envio externo. O primeiro processamento foi feito manualmente.

## Critérios

- Dia civil de Manaus (UTC−4), pela hora de encerramento. A parcial desde a meia-noite é uma foto da última auditoria usada para gerar o relatório. O seletor de 1, 7 e 30 dias das outras abas não muda a revisão.
- A fonte é o histórico conciliado do Strategy Killer da Deriv Demo. Só entram posições integralmente fechadas com entradas do robô. O líquido inclui comissões, taxas e swap registrados. Os preços já refletem o spread. O drawdown mede a queda desde o maior saldo realizado dentro do dia. Um resultado zero mantém a sequência de perdas.
- A comparação separa ativo e versão. Uma virada negativa significa que as cinco últimas posições somaram prejuízo após cinco com saldo não negativo. Sem dez registros atribuídos à mesma versão, o sinal fica indisponível. É uma hipótese de revisão, sem veto ou promoção automática.
- A análise de perdas cruza a posição com o log de entrada e as velas M5 da Factory. A distância entre preço de entrada e stop inicial define 1R. Para vendas, soma-se o spread estimado ao mínimo da vela. Só contam velas completas dentro da posição. A série pode faltar, sobretudo em operações curtas, na virada de sessão ou após a última coleta. Um avanço de 0,5R não prova que uma saída teria sido possível.
- Os testes do Backtest Factory e do Alpha Hunter aparecem separados, com as classificações das finalistas. A data da execução do laboratório pode diferir do dia avaliado. As simulações não entram no total da demo.

## Operação na VPS

O serviço `oracle-night-shift.service` roda sem rede, a partir de `/opt/oracle-model-audit/night-v1`. O timer persistente `oracle-night-shift.timer` dispara o processo. O serviço publica `../feed/night.json` e arquiva `state/AAAA-MM-DD.json` por dia avaliado. Reprocessar no mesmo dia substitui o arquivo daquele fechamento. Não há ordens, chamadas ao MT5 nem gravação de configurações do robô.

Se houver pendências, conta divergente ou auditoria com mais de 12 minutos, o processo falha e preserva a última publicação. Há até seis tentativas por hora, com intervalo de cinco minutos. O painel sinaliza relatórios com mais de 26 horas. Verifique o timer e o histórico antes de reprocessar.

```sh
systemctl list-timers oracle-night-shift.timer
journalctl -u oracle-night-shift.service -n 30
systemctl start oracle-night-shift.service
```

Para suspender somente o agendamento, use `systemctl disable --now oracle-night-shift.timer`. Imagem anterior do painel na implantação inicial `oraclepro:head-20261217`. Imagem desta etapa `oraclepro:night-20261217`.

## Validação inicial

O fechamento de 16/12/2026 teve 21 posições, 10 ganhos e 11 perdas, resultado de −US$ 54,73 e drawdown realizado de US$ 127,58. Houve uma perda de US$ 106,79 no BTCUSD. Seis das onze perdas puderam ser avaliadas com velas inteiras. A amostra antecede a implantação do Head Trader.

Testes em `tests/test_night_shift.py` e `tests/dashboard-ai.cjs`, com verificação adicional da API autenticada em imagem isolada.
