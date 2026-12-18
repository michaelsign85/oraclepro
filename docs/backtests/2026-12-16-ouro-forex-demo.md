# Deriv Demo · Segunda avaliação do ouro e conflitos no Forex

## XAUUSD

Na manhã de 16/12/2026 (Manaus), foram avaliadas 12 propostas de venda registradas pelo motor entre 01h30 e 09h50. O candidato XGBoost aprovou só a operação das 06h15, que rendeu US$ 34,30 na demo. A referência aprovou outras quatro. O estudo aplica ambas as árvores aos mesmos vetores registrados antes das ordens.

| Regra de entrada | Operações | Líquido em US$ | Queda máxima realizada em US$ | Líquido com custo maior em US$ |
|---|---:|---:|---:|---:|
| Candidato | 1 | 33,25 | 0,00 | 32,45 |
| Referência | 4 | 82,56 | 3,05 | 78,40 |
| Candidato ou referência | 4 | 82,56 | 3,05 | 78,40 |
| Sem veto XGBoost | 5 | −4,57 | 27,81 | −9,21 |

Com a segunda avaliação, as entradas ocorreram às 01h30 (+23,24), 05h50 (−3,05), 07h40 (+34,02) e 08h55 (+28,35). A perda das 05h50 bloqueou a proposta das 06h15 pelo intervalo de 30 minutos. O ganho adicional simulado foi de US$ 49,31 frente à simulação do candidato. A referência isolada empatou com a combinação. Uma única manhã de vendas é insuficiente para validar a regra em compras ou em outros regimes.

### Método e limites

Reprodução local das propostas observadas com lote, preço, alvo e stop registrados. Velas M1 da demo, spread histórico, deslizamento adverso de 0,02 por unidade na entrada e em saídas a mercado ou stop, repetido com 0,10. Prioridade para o stop em velas ambíguas. A gestão usa M5 parcial reconstruída até cada fechamento M1, as rotinas de breakeven, trailing, monitor de posição e a primeira revisão elegível do XGBoost de saída do candidato. Intervalos de 15/30/60 minutos desde a abertura conforme as perdas, uma posição de ouro por vez.

A ordem dos ticks é desconhecida. O motor ao vivo observa aproximadamente a cada dez segundos. A primeira vela pode incluir extremos anteriores à execução. As oportunidades são condicionadas às propostas efetivamente registradas. O estudo não regenera sinais suprimidos pelo estado da carteira, nem reproduz todas as interações com outros pares. A queda é sobre fechamentos. Os resultados não se somam ao saldo da conta.

### Regras operacionais

- Com o candidato selecionado e o marcador `xgb-demo/reference-review`, manter a entrada por estimativa positiva do candidato. Somente sem posição em XAUUSD, admitir também uma estimativa positiva da referência quando o candidato vetar. A referência usa os pesos originais com SHA-256 verificado. A revisão de saída continua no candidato. As restrições de risco e execução continuam em vigor.
- A auditoria mantém a versão dos pesos do candidato para acompanhamento das saídas. Separar os registros pelo campo `policy` igual a `second-opinion-v1` e por `reference_used`. O campo `score` representa o modelo que decidiu. Os campos `candidate_score` e `reference_score` preservam os votos individuais.
- No Forex com os modelos por par, vetar novas entradas contrárias ao voto explícito da rede. Voto neutro mantém a regra técnica. As saídas permanecem independentes. Para ajustes de SL, respeitar o maior nível entre stops e congelamento com mais três pontos de cotação.
- A venda de GBPUSD (−9,50) e a compra de USDJPY das 10h10 (−3,83) contrariaram a rede. Excluir essas duas operações retrospectivamente não prova melhoria futura.
- Reproduzindo as três perdas do Forex em M1, a emergência aos 3 ou 5 minutos manteve −9,50 e −3,83, enquanto a compra de USDJPY das 04h30 passou de −1,60 para −2,84 simulados. A saída efetiva dessa compra foi −2,22. Manter a execução do monitor de perdas aos 10 minutos. Registrar apenas a primeira oportunidade simulada após 3 e 5 minutos por posição, exigindo perda de 70% do ATR e dois sinais de deterioração. Os stops no MT5 continuam ativos.

## Ativação e reversão

O motor da VPS carregou as alterações às 10h27 de Manaus em 16/12/2026, após conferência do saldo de US$ 9.892,93 e ausência de posições e ordens. A estratégia F do BTC e a coleta independente do QuantLab permaneceram com as configurações anteriores. O resultado de +US$ 27,10 acumulado desde a ativação inicial do ouro pertence à etapa anterior.

Para retirar apenas a segunda avaliação, aguardar uma janela sem posições nem ordens pendentes, mover o marcador `/opt/oracle-mt5-wine/pilot/engine/xgb-demo/reference-review` para fora da pasta e recarregar somente o processo supervisionado `soak.py`. Preservar `demo-trial` para manter o candidato. Para reversão completa, também comparar os quatro arquivos com o backup em `/opt/oracle-mt5-wine/backups/gold-forex-20261216-1025/original/` e preservar eventuais alterações posteriores. A cópia de `main.py` corresponde à raiz do motor e os outros três arquivos pertencem a `modules/`. Confirmar a reconexão à Deriv Demo e as versões no log após recarregar.
