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
- Nas posições identificadas pelo comentário e registro próprios do ensaio, a gestão M15 substitui a gestão rápida do motor. O stop e o alvo permanecem no MT5. Compras passam a breakeven a partir de 0,5R, têm revisão de deterioração após três fechamentos e prazo de 24 horas. Vendas usam trailing com ativação em 0,5R, distância de 0,25R e prazo de 12 horas. A marcação, os spreads e as saídas durante indisponibilidade podem divergir da simulação.
- O uso da conta demo, o identificador da conta e a identidade do modelo são verificados. Não registrar credenciais, o banco ou os pesos no Git.

## Operação na VPS

Os arquivos próprios ficam em `/opt/oracle-mt5-wine/pilot/engine/btc-demo/`, com marcador `enabled`, `model.json`, manifesto `sources.sha` e cópia dos scripts de cálculo em `lab/`. O diretório é somente leitura para o motor. O registro `/opt/oracle-mt5-wine/state/btc-f-demo.sqlite3` guarda a hora, o sinal, o motivo, o ticket confirmado e o resultado após a liquidação. Conferir também o histórico do MT5 e as respostas do executor.

Para retirar apenas o BTC, aguardar a liquidação e desmarcar BTCUSD no perfil combinado, mantendo os três pares e o ouro. Para reverter o código, primeiro confirmar ausência de ordens e posições pendentes. A cópia anterior de main.py e risk_manager.py e as preferências da época ficam em `/opt/oracle-btc-adaptive/demo-f-599522b6367a/rollback/`. O nome desse diretório identifica a preparação inicial, não o modelo escolhido. Preservar alterações posteriores, mover o marcador para fora do diretório e recarregar o processo supervisionado da demo. Verificar os logs do Forex e do ouro. Não reiniciar ou modificar o estudo do QuantLab.
