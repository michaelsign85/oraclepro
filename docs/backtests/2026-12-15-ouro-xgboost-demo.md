# Automatic Gold com XGBoost na Deriv Demo

O piloto entrou em execução na Hostinger em 15/12/2026 às 02h27min58 de Manaus (06h27min58 UTC). Usa cotações em tempo real com saldo virtual e pode enviar ordens de XAUUSD. O MT5 permaneceu conectado durante a troca do processo do bot. Não havia ouro aberto. EURUSD e GBPUSD mantiveram seus stops e alvos, e USDJPY e BTCUSD também continuaram habilitados.

Às 02h30min05, o primeiro ciclo registrou `filtered` com sinal técnico neutro e força combinada 0,00 abaixo do mínimo de 0,20. Nenhuma proposta chegou ao regressor nesse ciclo e não houve ordem de ouro.

## O que mudou

- A técnica em M5 e o contexto H1 usam velas fechadas. A rede direcional fica neutra no Automatic Gold. O primeiro regressor XGBoost só libera uma proposta técnica válida se estimar resultado líquido positivo em unidades de risco inicial. Ainda se aplicam as verificações de conta, cotação, risco e execução do MT5.
- O segundo regressor avalia uma vez cada posição do piloto na primeira observação negativa elegível do terceiro ao nono minuto. Usa velas M1 fechadas e o resultado corrente. Se estimar vantagem em sair, confere novamente a posição e pede fechamento caso ainda esteja negativa. As proteções técnicas, o breakeven e o trailing continuam independentes.
- O risco configurado no ouro permaneceu em 0,5% por operação, com teto de 0,10 lote e limites diários de 3% no ouro e 5% global. O calendário de notícias está sem fonte configurada. O filtro de horário de rollover continua ativo.
- O identificador dos dois modelos é `42d7322e-36a55a39`. A opção `automatic_gold.xgbDemo` é desativada por padrão no repositório e está ligada em `/opt/oracle-mt5-wine/pilot/engine/settings-demo.json` na VPS. O seletor e o botão de treino do painel continuam vinculados à rede neural anterior. Consultar os logs do motor para identificar o modelo em uso.

## Treino e conferência

O [estudo anterior](2026-12-15-ouro-ajustes.md) explica as limitações e a sensibilidade aos custos. Para reproduzir os pesos com o histórico privado e as dependências de pesquisa instaladas, executar `python docs/backtests/train_gold_demo.py` na raiz. Foram usados 307 exemplos de entrada e 227 de saída do replay sob estresse em agosto e setembro. Cada regressor tem 60 árvores com profundidade máxima 2. O código confere os arquivos byte a byte com [os pesos versionados](xgb-20261215/) e compara a inferência em float32 com a biblioteca XGBoost. As 2.690 previsões de conferência coincidiram, incluindo amostras de treino. Essa verificação mede fidelidade de execução. O desempenho futuro precisa ser medido separadamente.

## Como conferir os resultados

Em Logs, selecionar Todos e procurar por XGBoost ou XAUUSD. Uma proposta barrada antes da pontuação aparece como bloqueio do Auto Gold. A base persistente do piloto fica em `/opt/oracle-mt5-wine/state/gold-xgb.sqlite3`. Para consultar no host com SQLite em modo de leitura, usar as consultas abaixo. Os horários da tabela estão em segundos Unix.

```sql
SELECT datetime(ts, 'unixepoch') AS utc, event, detail
FROM audit ORDER BY id DESC LIMIT 15;

SELECT version, count(*) AS entradas, count(net) AS encerradas,
       sum(CASE WHEN net > 0 THEN 1 ELSE 0 END) AS ganhos,
       round(sum(net), 2) AS liquido_usd
FROM fills GROUP BY version;
```

O evento `filtered` identifica um bloqueio técnico e `entry` registra o parecer do modelo. Somente `fill` confirma uma entrada executada. Uma solicitação de saída é distinta da liquidação. O valor de `settled` inclui resultado, comissão, swap e taxas informadas pelo MT5. O spread já aparece nos preços de execução. O saldo global inclui outros ativos e não mede o resultado do piloto.

## Retorno

Antes de trocar o motor, conferir as posições e aguardar o encerramento das operações do piloto para preservar a gestão de saída. Fazer cópia da configuração atual. Para voltar ao candidato neural salvo, desativar `automatic_gold.xgbDemo` no arquivo da VPS e reiniciar somente o processo `soak.py` pelo supervisor. Conferir a seleção, o modo demo e os logs após a troca.

Para restaurar também o código imediatamente anterior, a cópia está em `/opt/oracle-mt5-wine/backups/pre-xgb-f76d44db`. Comparar os arquivos instalados com `new-hashes.json` antes de restaurar para preservar mudanças posteriores. Manter intactos o estado, o banco de auditoria e a sessão do MT5. A tag Git `checkpoint/oracle-20261215-pre-ajustes` preserva a referência anterior aos ajustes de pesquisa.
