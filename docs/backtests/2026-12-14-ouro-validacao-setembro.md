# Decisão sobre o ouro após a validação de setembro

O backtest repetiu a estratégia atual do Automatic Gold, a confirmação por EMA8/EMA21 no M15 e uma variante com risco de 0,25% por entrada. A janela foi de 7 a 30 de setembro de 2026, em UTC. As três simulações partiram de US$ 10.000 e usaram o mesmo modelo candidato, as mesmas velas fechadas e o mesmo histórico de execução M1 da Deriv. O cenário base inclui spread observado, derrapagem e swap estimado. O cenário de estresse multiplica o spread por 1,5, usa derrapagem de US$ 0,05 no preço e adiciona US$ 6 por lote em comissão de ida e volta.

| Variante | Operações base / estresse | Líquido base / estresse (US$) | Drawdown base / estresse (US$) |
| --- | ---: | ---: | ---: |
| M5 atual, risco de 0,50% | 509 / 505 | +452,42 / +160,40 | 540,82 / 675,87 |
| M5 com confirmação M15, risco de 0,50% | 357 / 354 | +101,02 / −49,34 | 722,96 / 774,75 |
| M5 atual, risco de 0,25% | 514 / 512 | +83,71 / −110,05 | 474,55 / 572,09 |

O filtro de confirmação, promissor em agosto, reduziu as entradas em setembro e piorou as duas medidas de desempenho. Nas 26 entradas já fechadas do dia 14 de dezembro até 21h56 de Manaus, ele teria barrado duas vendas vencedoras que somaram US$ 47,36 e teria mantido as perdas observadas. A triagem das operações executadas serve como diagnóstico e o replay histórico é a comparação completa, pois o bloqueio altera quais operações seguintes podem ocorrer.

O risco de 0,25% reduziu a perda média por operação e o drawdown em setembro, com resultado líquido inferior à estratégia atual e negativo sob estresse. Em agosto, essa mesma variante entregou −US$ 190,69 no cenário base e −US$ 115,59 com estresse, ante +US$ 159,01 e −US$ 9,19 do controle. Os parâmetros de lote interferem também nas saídas gerenciadas. A redução do risco por entrada permanece como variante de pesquisa.

## Limite diário do Automatic Gold

O Automatic Gold passa a aplicar seu limite diário de 3% antes da abertura de uma posição, em conjunto com o limite de 5% da conta. A trava usa o saldo de referência do começo do dia após ajuste pelos movimentos de caixa e soma o líquido realizado e o flutuante das posições de ouro identificadas como do bot. O dia vira no fuso configurado na VPS, America/Manaus. A gestão das posições continua processando stops e saídas. O timeframe permanece M5, o modelo continua sendo o candidato `225c2ef21b37` e o risco por entrada permanece 0,50%.

O motor recarregou o candidato e voltou a emitir sinais às 22h03 de Manaus. A recarga também leu a configuração de fim de semana preparada anteriormente. O perfil dos sintéticos continuou desligado. O backup na VPS está em `/opt/oracle-mt5-wine/backups/limite-diario-ouro-20261215-020052`. Os JSON das simulações de setembro estão em `D:\trading\oracle-backtest-data\ouro-validacao-2026-09\estudo-temporalidade`.

[Comparação de temporalidade em agosto](2026-12-14-ouro-temporalidade.md)
