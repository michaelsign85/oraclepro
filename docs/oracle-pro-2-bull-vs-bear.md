# Oracle Pro 2.0 · Etapa 6 · Bull vs Bear

A aba **Desempenho da IA → Bull vs Bear** do [painel](https://oraclepro.aeyt54.easypanel.host/#ia) mostra a leitura de cada ativo, a pontuação, os motivos e as últimas 60 propostas que chegaram ao filtro. Os logs do motor também permitem buscar “Bull vs Bear”. A leitura do mercado não equivale a ordem enviada. Uma proposta pode ser vetada antes de chegar ao filtro.

## Escopo da demo

O supervisor soak.py instala o filtro no executor da Deriv Demo. O mesmo caminho de entrada atende XAUUSD, BTCUSD, EURUSD, GBPUSD e USDJPY. O motor mantém seus próprios modelos e horários. Ordens manuais, sintéticos, saídas, breakeven, trailing e as carteiras independentes do QuantLab ficam fora deste filtro. O filtro não aumenta lotes, não inverte sinais e não envia ordens. O Risk Wall e a pré-validação do MT5 permanecem depois do filtro.

## Análise

As duas análises são determinísticas e independentes na pontuação. Usam a mesma fotografia do mercado e nenhuma recebe o resultado da outra. Não há chamada de API generativa. Os pontos representam critérios técnicos, sem interpretação probabilística.

O avaliador usa 24 velas M5 fechadas e reconstrói a última M15 completa alinhada ao relógio UTC. O ATR corresponde à média das últimas 14 amplitudes verdadeiras. A leitura de cada lado soma os seguintes pontos.

| Evidência no sentido analisado | Pontos |
|---|---:|
| Variação de três velas de pelo menos 0,5 ATR | 2 |
| Distância superior a 0,1 ATR da média dos oito fechamentos anteriores | 1 |
| Corpo superior a 0,25 ATR | 1 |
| Máxima e mínima deslocadas no mesmo sentido | 1 |
| Fechamento além do extremo anterior de oito velas | 2 |
| Rejeição do extremo oposto, com pavio de pelo menos 35% da amplitude e piso de referência de 0,1 ATR | 2 |
| Corpo da última M15 de pelo menos 0,25 ATR do M5 | 1 |

O lado vencedor precisa de pelo menos 5 pontos e vantagem de 2. Um oponente com 4 ou mais pontos, spread acima de 30% do ATR, cotação atrasada mais de 15 segundos, dados inválidos, vela M5 mais recente ausente ou descontinuidade nas últimas seis barras determinam abstenção. São limites experimentais. Não estão calibrados para rentabilidade.

O motor publica uma análise por ciclo e faz nova leitura da proposta usando a cotação que originou a solicitação. Uma divergência ou erro bloqueia a abertura. O registro compartilhado em /state/dashboard-feed/bull-bear.json é substituído atomicamente. O painel só apresenta como atuais leituras da janela M5 corrente.

## Validação e operação

O ensaio com velas da Factory usou o spread anterior como aproximação. Em 89.880 leituras houve 50.954 abstenções. Não foi um backtest de lucro. As propostas das estratégias originais representam apenas uma fração das leituras. Para avaliar o efeito econômico é necessário comparar os desfechos de propostas liberadas com simulações das vetadas, descontando custos.

Os testes em tests/test_bull_bear.py usam um MT5 simulado. Verificam simetria de direção, conflitos, preços inválidos, vetos e passagem dos fechamentos e alterações de SL. A aba é testada em tests/dashboard-ai.cjs.

Os arquivos anteriores do piloto estão em /opt/oracle-mt5-wine/backups/bull-bear-v1/original. Para reverter, conferir se não houve alterações posteriores, aguardar a conta sem posições ou ordens, pausar o motor, restaurar main.py, soak.py e modules/execution.py e voltar ao perfil anterior. A imagem anterior do painel é oraclepro:alpha-20261217. Não reiniciar o terminal ou apagar os registros.
