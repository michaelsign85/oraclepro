# Risco e capital no Oracle Pro

[Abrir o painel](https://oraclepro.aeyt54.easypanel.host/#capital) com a conta titular. A primeira versão centraliza os cálculos em modo de observação. Nenhum botão desta página envia, cancela ou altera ordens, modifica lotes ou persiste preferências. O motor da demo continua usando suas regras existentes. O [QuantLab](btc-shadow.md) mantém três carteiras virtuais, separadas da conta e entre si.

## O que acompanhar

A tela mostra saldo, patrimônio, margem, resultado líquido do dia, exposição bruta e perda adicional até os stops. O horário vem da VPS em Manaus. O serviço lê a conta a cada 30 segundos. A página consulta o serviço a cada 15 segundos quando visível. A coleta da conta expira em 75 segundos ou na virada do dia. Uma indisponibilidade do QuantLab afeta apenas o quadro virtual. Sua referência é a última leitura M15 e o risco inicial das posições ainda abertas.

1. Em **Simular entradas simultâneas**, defina a quantidade de novas operações para cada símbolo ativo. O preenchimento inicial usa as vagas na ordem dos ativos do perfil. A capacidade total e por ativo considera inclusive posições externas ao Oracle.
2. Ajuste a reserva em dólares para custos e derrapagem. O padrão zero é uma hipótese para comparação. A reserva reduz o orçamento da simulação.
3. Use **Simular cenário**. A tela compara o risco nominal, o teto por entrada e o total distribuído. Depois de editar, os valores por entrada reaparecem no novo cálculo. **Usar vagas disponíveis** retorna ao cenário inicial.
4. Para cada posição aberta, confira origem, preço do stop, resultado flutuante e risco residual. A exposição bruta soma os valores absolutos dos contratos, sem compensar compras com vendas. Ativos com conversão para dólares indisponível deixam esse total indeterminado.

## Regras de cálculo

- Dia entre meia-noite de Manaus e a coleta. O realizado soma lucro, comissão, swap e taxas, excluindo saldo, crédito, correção e bônus. O resultado do dia soma realizado e flutuante da conta. O saldo de referência é o saldo atual menos o realizado. O limite global usa o percentual configurado sobre a referência.
- Do limite, o simulador deduz a parte negativa do resultado diário, a perda adicional somada até os stops das posições atuais e a reserva. O lucro do dia não amplia o orçamento original. A conta inclui operações externas ao bot. O risco residual usa o cálculo de resultado do MT5 entre preço atual e stop. Ele não conta outra vez a perda flutuante. Um gap pode exceder essa estimativa.
- O cenário calcula o pedido nominal a partir do saldo e do percentual do perfil. Em Automatic Gold aplica ainda o limite diário do ouro ao resultado do robô no símbolo. Sintéticos utilizam a referência configurada, antes de ajustes adaptativos. O simulador distribui a verba proporcionalmente aos pedidos já limitados e arredonda para baixo em centavos. O restante permanece sem alocação.
- Um pedido acima das vagas, ordens pendentes ainda sem reserva, falta de saldo, patrimônio ou margem livre, perda diária atingida ou stop não mensurável suspendem a distribuição. Dados inválidos ou antigos não produzem um resultado utilizável. O simulador não calcula lote executável nem valida a margem necessária de uma nova ordem, liquidez, correlação ou horários.
- O cenário não cria uma reserva transacional no motor. Para bloquear ordens de fato seria necessária uma integração futura com todas as rotas de execução. A versão de observação não altera a autorização da demo.

## Exemplo de validação em 15/12/2026

O perfil Forex tinha duas vagas por símbolo, oito no total e três pares selecionados. Com saldo de US$ 9.865,83 e realizado de US$ 20,96, a referência de US$ 9.844,87 gerou teto de US$ 492,24 a 5%. Sem posições ou reserva, seis pedidos nominais de US$ 147,98 totalizaram US$ 887,88. A distribuição conjunta foi US$ 82,04 por pedido. Trata-se de um cenário calculado com a configuração daquela leitura.

## Implantação e verificação

- O serviço separado `oracle-capital.timer` executa `shadow/capital_publish.py` e o leitor `shadow/capital_read.py`. A ponte opera com uma lista fixa de métodos de consulta da Deriv Demo. O leitor confere a moeda, o dia, o saldo e as posições. Não exporta login, token, senha ou tickets.
- A pasta privada `/opt/oracle-capital/feed` é montada somente para leitura em `/run/oracle-capital` no serviço web. A rota `GET /risk/capital` exige o titular da conta, desabilita o cache e aceita parâmetros de cenário `n.EURUSD=1` e `buffer=5000` (centavos), por exemplo. Os cálculos estão em `deployed/dashboard/backend/capital.py`.
- Verifique na VPS com `systemctl list-timers oracle-capital.timer oracle-btc-shadow.timer oracle-quantlab-panel.timer` e `journalctl -u oracle-capital.service -n 20 --no-pager`. Para suspender apenas o leitor de risco, use `systemctl disable --now oracle-capital.timer`. Para reativar, use `systemctl enable --now oracle-capital.timer`.
- Imagem do painel nesta versão `oraclepro:capital-observer-1`. Versão anterior `oraclepro:quantlab-btc-518`. Antes de qualquer reversão da interface, confira se existem atualizações posteriores no serviço web.
- Valide localmente com `python -B -m pytest -q tests/test_capital.py tests/test_lab_dashboard.py`. Com Puppeteer e Chrome disponíveis, use `node tests/dashboard-capital.cjs` e `node tests/dashboard-btc.cjs`. Os testes de navegador interceptam as solicitações e usam dados fictícios.
