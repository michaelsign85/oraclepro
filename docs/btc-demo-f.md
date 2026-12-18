# BTCUSD · ensaio da estratégia F na Deriv Demo

Em 16/12/2026 às 01h48 de Manaus o motor passou a executar BTCUSD com uma cópia independente da estratégia F da Gen 5.18. EURUSD, GBPUSD, USDJPY e XAUUSD continuaram com suas versões anteriores. A ativação ocorreu sem posições e sem ordens pendentes. Apenas BTCUSD está disponível na lista de criptomoedas da integração atual. O [estudo prospectivo](btc-shadow.md) continua isolado e não envia ordens. Não somar suas carteiras ao resultado da demo.

## Escolha da versão

O [candidato adaptativo](aprendizado-btc.md) `599522b6367a` não pode atingir o limite de compra de US$ 0,75. A previsão bruta é o valor inicial mais as contribuições das 80 árvores. Mesmo escolhendo a maior folha de cada árvore, o limite superior após aplicar a calibração positiva é −0,8497. O limite real pode ser ainda menor porque os máximos de árvores diferentes podem exigir condições incompatíveis. O candidato continua em observação, sem mudar o corte nem a coleta.

Usamos a F original do estudo, com o modelo de compra do trimestre de outubro de 2026. O arquivo do XGBoost tem hash iniciado por `a88a5cfd6b69`. O identificador dos pesos com calibração é `cc4b124e5d9a`. Procurar **QuantLab F** ou **BTCUSD** nos logs. O painel de alertas do BTC continua exibindo o treino adaptativo separado.

Nas 800 velas H1 consultadas às 01h44, nenhuma das 12 propostas de compra por tendência alcançou o limite na F. O maior valor foi 0,5996. Na E, 6 passaram pelo critério de valor esperado. Dos 22 rompimentos de venda, 21 passaram pelo critério de eficiência. São contagens por filtro, antes de combinar conflitos, janelas, exposição e demais condições. Não representam execuções nem retorno esperado da conta.

## Regras e limites

- O ciclo principal continua em M5. O BTC usa a primeira leitura elegível nos cinco primeiros minutos de cada hora, com H1 encerrado. Ao ser ligado tarde, registra a leitura e espera a próxima hora. A chave única no SQLite reserva a hora antes do envio para evitar repetição após reinício. Uma tentativa sem confirmação exige conferência no MT5.
- Compra por tendência H4, valor esperado estimado pelo XGBoost de pelo menos 0,75 e volatilidade superior à referência. Venda técnica por rompimento e eficiência H1 absoluta de pelo menos 20%. Um conflito cancela o sinal. O motor não substitui um erro de leitura pela rede antiga.
- O preço de negociação vem da cotação do MT5. Stop inicial a 2 ATR e alvo a 3 ATR. A exposição bruta máxima do BTC é 50% com até duas vagas, reduzida pela regra de perdas e pelo ajuste de volatilidade das compras. Na ativação a demo tinha limite por operação de 1,5%, lote máximo de 0,10 e limite diário de 5%. Continuam as restrições da conta, o intervalo após operações, o bloqueio de posição oposta e a exigência de resultado não negativo para adicionar posição. A execução não é uma reprodução exata da carteira virtual.
- Nas posições identificadas pelo comentário e registro próprios da estratégia F, a demo verifica a cotação de saída a cada ciclo de monitoramento, aproximadamente dez segundos, sujeito ao tempo das demais rotinas. A entrada continua em H1. A revisão de deterioração das compras após três fechamentos e os prazos de 24h nas compras e 12h nas vendas continuam em M15. A carteira virtual de referência permanece independente.

## Proteção da demo em 16/12/2026

Em compras o motor usa o bid e em vendas o ask. O risco inicial R é a distância da execução ao primeiro stop. A partir de 0,10R o motor tenta levar o SL à entrada, com ajuste de 0,002 por unidade e compensação de swap negativo. A partir de 0,15R tenta proteger metade do movimento favorável ou deixar distância de 0,25R, o que for mais protetor. Se a cotação saltar diretamente para a segunda faixa, o primeiro ajuste já pode proteger lucro. As restrições de distância e congelamento da corretora prevalecem. A posição recebida do MT5 determina o próximo ajuste e o SL nunca recua. Procurar por `breakeven`, `trailing` e `confirmado=True` nos logs. O resultado executado pode divergir do SL em razão de saltos de preço, atraso ou rejeição.

O histórico da venda 4820193981 contém 99.663 cotações entre 13h00 e 16h04 de Manaus. O preço de entrada foi 42.847,900, o SL inicial 43.912,935 e o volume 0,10. A regra anterior exigia 0,50R, cerca de US$ 53,25 de lucro em fechamento M15. O menor ask foi 42.492,436 às 14h18min12s, equivalente a US$ 35,55 de lucro aberto. A execução final a 43.915,828 resultou em −US$ 106,79.

O [replay por cotação](backtests/replay_btc_protection.py) lê o arquivo local de ticks exportado do MT5, sem enviar ordens. Aplica a regra do motor ao primeiro tick de cada intervalo e simula o disparo do SL no primeiro ask que o alcançar. Varia o instante inicial em passos de um segundo. O spread já está no ask. Os cenários são da mesma operação, sem comissão ou swap registrado.

| Intervalo | Atraso no ajuste | Deslizamento adicional no preço | Resultados simulados em US$ |
|---|---|---|---|
| 10 s | 300 ms | 0 | +11,73 a +12,07 |
| 12 s | 1 s | 3 | +11,12 a +11,77 |
| 20 s | 1,5 s | 5 | +9,95 a +11,57 |

Na primeira simulação o SL passou para 42.847,898 às 13h55min39s e para 42.722,978 às 14h02min49s. A saída às 14h04 ocorreu antes do pico observado. O caso serve para testar a mecânica. A rentabilidade da estratégia com a nova gestão precisa de validação em mais operações.

O backup específico desta alteração fica em `/opt/oracle-mt5-wine/backups/btc-stop-20261216-1902/original/`. Para reverter somente os stops do BTC, comparar `main.py` e `modules/btc_demo.py` com as respectivas cópias, preservar alterações posteriores e recarregar apenas o processo supervisionado da demo numa janela sem posições nem ordens.
- O uso da conta demo, o identificador da conta e a identidade do modelo são verificados. Não registrar credenciais, o banco ou os pesos no Git.

## Operação na VPS

Os arquivos próprios ficam em `/opt/oracle-mt5-wine/pilot/engine/btc-demo/`, com marcador `enabled`, `model.json`, manifesto `sources.sha` e cópia dos scripts de cálculo em `lab/`. O diretório é somente leitura para o motor. O registro `/opt/oracle-mt5-wine/state/btc-f-demo.sqlite3` guarda a hora, o sinal, o motivo, o ticket confirmado e o resultado após a liquidação. Conferir também o histórico do MT5 e as respostas do executor.

Para retirar apenas o BTC, aguardar a liquidação e desmarcar BTCUSD no perfil combinado, mantendo os três pares e o ouro. Para reverter o código, primeiro confirmar ausência de ordens e posições pendentes. A cópia anterior de main.py e risk_manager.py e as preferências da época ficam em `/opt/oracle-btc-adaptive/demo-f-599522b6367a/rollback/`. O nome desse diretório identifica a preparação inicial, não o modelo escolhido. Preservar alterações posteriores, mover o marcador para fora do diretório e recarregar o processo supervisionado da demo. Verificar os logs do Forex e do ouro. Não reiniciar ou modificar o estudo do QuantLab.
