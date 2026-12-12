# Validação do ajuste de direção no Automatic Gold

O candidato `843cafde3231` usa velas fechadas nas entradas e na reavaliação do ouro. O treinamento rotula compra e venda pela diferença entre os preços executáveis de duas velas M5 consecutivas após spread, derrapagem e comissão, com uma classe neutra quando os custos consomem o movimento. A nova camada de saída foi treinada com pesos inversos à frequência das três classes. O encoder existente permaneceu congelado e o intervalo de 481 velas separou as janelas de treino, validação e teste.

Foi testada separadamente a confirmação pelo sinal do histograma MACD da última vela M5 fechada nas entradas `AI_CONFIRMED`. Essa regra vetaria a segunda venda da auditoria. O bot continua podendo usar preços atuais para a gestão da posição. O filtro experimental fica desativado por padrão.

## Qualidade do modelo

O corte do teste foi fixado em 01/12/2026 às 00h00 UTC. A avaliação com 2.187 amostras conta as classes na ordem venda, neutro, compra.

| Modelo | Acerto de vendas | Acerto de neutros | Acerto de compras | Acurácia balanceada |
| --- | ---: | ---: | ---: | ---: |
| Selecionado na VPS, `225c2ef21b37` | 1.009/1.009 | 0/171 | 0/1.007 | 33,33% |
| Candidato, `843cafde3231` | 108/1.009 | 121/171 | 216/1.007 | 34,30% |

O candidato previu 229 vendas, 1.497 sinais neutros e 461 compras. O reconhecimento de altas voltou, mas a taxa de acerto de compras foi de 21,45% e de vendas de 10,70% entre os exemplos de cada classe.

## Resultado das operações

De 1º a 10 de dezembro de 2026 em UTC. Os quatro controles usam sinais M5 e H1 fechados e gestão de stop em M1. O controle com modelo atual também usa velas fechadas para isolar o efeito do modelo e do filtro. A janela, o dimensionamento, a lógica de saída e os custos seguem o [replay de ouro e BTC](2026-12-12-ouro-btc-fora-da-amostra.md). O custo base usa spread histórico, dois pontos de derrapagem e comissão zero. O estresse aplica 1,5 vez o spread, US$ 0,05 de derrapagem no preço e US$ 6 de comissão por lote na ida e volta.

| Regra | Operações base | Compras base | Líquido base | Drawdown base | Líquido com estresse | Drawdown com estresse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Modelo atual | 154 | 28 | −US$ 66,87 | US$ 382,00 | −US$ 388,64 | US$ 677,25 |
| Modelo atual + filtro MACD | 101 | 27 | −US$ 786,86 | US$ 936,05 | −US$ 866,94 | US$ 1.011,95 |
| Modelo triclasse | 89 | 52 | −US$ 291,25 | US$ 421,73 | −US$ 385,48 | US$ 481,28 |
| Modelo triclasse + filtro MACD | 70 | 44 | −US$ 231,82 | US$ 449,74 | −US$ 375,03 | US$ 584,19 |

As três variações tiveram perda e drawdown maiores no cenário base. A combinação reduziu a perda e o drawdown no estresse, com saldo ainda negativo. O ajuste ficou na branch de pesquisa. O bot na VPS continua pausado na Deriv Demo com o checkpoint estável.

## Artefatos locais

- Histórico causal M1, M5, M15 e H1 em `oracle-backtest-data/xau-ajuste-2026-dez.json.gz`, SHA-256 `33305c85d731f5c8c99e9ef02fe28f99c0f1671763bd3fe731b34a9f7cee4df2`.
- Candidato em `oracle-backtest-data/ouro-alvo-simetrico/candidate-843cafde3231.keras`, SHA-256 `6fff461d6a326d93e98419dff2327a94cb79885a026d8927995961afe9eb26f0`.
- Ledgers e comparação por classe em `oracle-backtest-data/replay-ouro`. O replay usou a cópia de `deployed/pilot/engine` da branch de pesquisa. Os controles `--gold-bars`, `--gold-model`, `--gold-macd` e `--period` reproduzem os cenários.
