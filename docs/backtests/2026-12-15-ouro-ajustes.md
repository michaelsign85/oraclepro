# Automatic Gold | Correções e modelos experimentais em 15 de dezembro

O ponto de retorno no GitHub é a tag `checkpoint/oracle-20261215-pre-ajustes`, [commit 26a17b2](https://github.com/michaelsign85/oraclepro/commit/26a17b244909146256cddc43ff89498c769917f3). O arquivo do modelo `153b208aff36` em uso na demo foi incluído. A seleção do modelo na VPS é mantida em estado separado. O snapshot antigo de seleção no repositório aponta para outro candidato. Não substituir o diretório de estado da VPS ao restaurar o código.

## Resultado principal

Simulação contínua do XGBoost para entrada e saída, com rede direcional neutra. Saldo inicial de US$ 10.000 de 1º de outubro até 15 de dezembro de 2026 às 05h40 UTC, sem reiniciar saldo, limites ou intervalos nas viradas de mês.

| Cenário | Operações | Líquido em US$ | Drawdown em US$ | Fator de lucro | Cortes pelo modelo |
|---|---:|---:|---:|---:|---:|
| Base | 245 | +290,02 | 344,94 | 1,144 | 68 |
| Estresse | 233 | +11,03 | 434,07 | 1,005 | 71 |

Com estresse, a margem líquida foi de menos de cinco centavos por operação. A maior vencedora foi de US$ 84,58. O resultado é sensível a custos e à sequência de operações. As alterações ficaram na branch de pesquisa. A VPS da demo permaneceu inalterada.

## Alterações no código

- O Automatic Gold usa o último M5 encerrado, incluindo o último registro na janela neural. A técnica recebe as mesmas barras e o H1 deve ter o último fechamento esperado. Os dados de preço para stops permanecem atuais. A guarda de horário pressupõe a Deriv Demo em UTC. Uma lacuna no H1 pode impedir novas entradas na reabertura até a primeira hora completa.
- RSI sem quedas e com alta vale 100, sem altas e com queda vale 0, preço constante vale 50. O log separa voto bruto da rede, técnica, direção combinada, regra do ouro e aceitação pelo MT5. O identificador novo é `COMBINED`. Os relatórios anteriores usam `AI_CONFIRMED`.
- A reanálise de uma posição de ouro negativa com três a dez minutos registra apenas observações quando é chamada no ciclo M5. A gestão técnica de emergência e os stops continuam independentes. O motor confere rejeições antes de registrar a execução ou a alteração do stop. Os avisos do microtrailing consideram o volume.
- O campo opcional `automatic_gold.highImpactCalendar` aceita o caminho de um JSON com `as_of`, `valid_until` e uma lista `high_impact_usd` de instantes UTC no formato ISO com segundos e sufixo Z. Quando configurado com o filtro ativo, o motor bloqueia entradas em caso de arquivo vencido, inválido ou indisponível, bem como durante as janelas antes e depois dos eventos. Sem fonte configurada, fica apenas a restrição de rollover. Nenhuma assinatura ou fonte automática de notícias foi ativada.

## Teste de entrada e de saída

Os dados da Deriv foram separados por tempo. O treino usou o replay com a rede direcional neutra, sob estresse, em 10 a 21 de agosto e 7 a 30 de setembro. Foram 307 exemplos para estimar o resultado líquido em unidades do risco inicial e 227 para estimar quanto se ganharia ou perderia encerrando na primeira observação negativa entre os minutos 3 e 9. Os modelos de saída veem somente velas M1 já encerradas naquele instante e o estado da posição. Os de entrada recebem doze barras M5 e o contexto. O sinal positivo autoriza a operação no primeiro caso de uso de entrada e indica encerrar no de saída. Nenhum deles está ligado ao envio de ordens.

Primeiro, a avaliação manteve as operações originais fixas. A tabela mostra o líquido em dólares da triagem conjunta de entrada e saída para outubro, novembro e dezembro com a rede direcional neutra.

| Modelo | Base | Estresse |
|---|---:|---:|
| Controle | −914,29 | −1.811,34 |
| LightGBM | −356,32 | −647,71 |
| CNN | −387,36 | −295,75 |
| XGBoost | +57,62 | −242,91 |

O XGBoost foi selecionado após essa comparação. Repetimos a simulação com as entradas, saídas, lotes, patrimônio e intervalos recalculados a cada decisão. A rede direcional foi mantida neutra para evitar testar em outubro e novembro o candidato que foi treinado nesses meses. Em dezembro repetimos também com a rede ativa, obtendo os mesmos resultados do filtro XGBoost. O candidato sozinho, com as correções, teve −US$ 237,65 na base e −US$ 423,13 no estresse, ante −US$ 180,76 e −US$ 370,09 no [replay anterior](2026-12-15-auditoria-ia-estrategias.md).

| Janela com XGBoost | Operações base / estresse | Líquido base / estresse | Drawdown base / estresse |
|---|---:|---:|---:|
| Outubro | 97 / 94 | −186,27 / −314,86 | 306,90 / 360,11 |
| Novembro | 107 / 99 | +375,58 / +270,60 | 201,42 / 219,89 |
| Dezembro até dia 15 às 05h40 UTC | 41 / 40 | +133,13 / +87,92 | 127,02 / 129,95 |

Os valores estão em US$. Cada janela começou com US$ 10.000. A soma é +US$ 322,44 na base e +US$ 43,66 sob estresse. Novembro responde por mais que o ganho total. Como as três janelas também serviram para comparar modelos, não constituem validação independente da escolha.

O teste adicional de 2 de setembro às 08h até 4 de setembro às 20h45 UTC ficou fora dos exemplos de treinamento e da seleção. O histórico M1 acessível na VPS começou em 2 de setembro e não cobriu julho. Foram sete entradas, +US$ 4,57 na base e −US$ 3,20 sob estresse. O período é anterior a parte do treino, portanto é uma verificação retrospectiva curta.

O cenário base considera spread histórico, derrapagem de dois pontos por execução e swap estimado. O estresse usa spread multiplicado por 1,5, derrapagem de 0,05 no preço por execução e comissão de US$ 6 por lote na ida e volta. A gestão é aproximada em M1. O replay não reproduz cada tick nem os outros mercados da conta. A amostra de treino é pequena. Uma validação prospectiva independente deve manter parâmetros congelados e registrar também as operações vetadas.

## Reprodução

No ambiente de pesquisa foram usados Python 3.11, Keras 3.16, TensorFlow 2.20, LightGBM 4.7 e XGBoost 3.2. Os históricos e resultados por operação ficam fora do Git, em `D:\trading\oracle-backtest-data`. A saída desta etapa fica em `ouro-ajustes-20261215`. A pasta [xgb-20261215](xgb-20261215) preserva os dois modelos XGBoost e os indicadores dos replays. Executar a partir da raiz do projeto com as dependências e históricos disponíveis. O treinamento sobrescreve os modelos de pesquisa locais.

```powershell
python docs/backtests/gold_shadow_data.py
python docs/backtests/gold_shadow_models.py
python docs/backtests/gold_shadow_data.py --verify-xgb
python docs/backtests/gold_shadow_data.py --extra
python docs/backtests/gold_shadow_data.py --continuous
```
