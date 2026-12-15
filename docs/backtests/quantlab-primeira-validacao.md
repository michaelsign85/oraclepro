# QuantLab — primeira validação do pipeline local

Resultado de engenharia, **não** de GPT e **não** de execução na corretora. Referência Git antes das mudanças: `358991b`. Foram 15 simulações do motor local em três janelas, com US$ 10.000 iniciais por rodada. Os comandos estão no [guia do laboratório](../quantlab.md). As janelas já eram conhecidas pelo projeto. Os números não representam evidência prospectiva independente.

Em cada célula: **número de entradas / resultado líquido em US$ / queda máxima em US$**. Datas UTC de 2026 com fim exclusivo.

| Série | Custo | Motor | Proteções | Proteções + hipótese |
|---|---|---:|---:|---:|
| Boom 1000, 05–14/out | Base | 7 / +27,88 / 17,04 | 0 / 0 / 0 | 0 / 0 / 0 |
| Boom 1000, 05–14/out | Estresse | 7 / −10,46 / 22,76 | 0 / 0 / 0 | 0 / 0 / 0 |
| BTCUSD, 05–13/out | Base | 39 / −48,77 / 94,14 | 35 / −18,42 / 53,31 | 35 / −39,12 / 53,67 |
| BTCUSD, 13–21/out | Base | 42 / −59,69 / 112,94 | 35 / −84,11 / 134,47 | 35 / −84,11 / 134,47 |
| BTCUSD, 13–21/out | Estresse | 41 / −278,75 / 318,36 | 33 / −268,74 / 302,49 | 22 / −235,63 / 265,21 |

## Interpretação

- **Boom:** o motor sem o novo filtro reproduziu as sete operações, o líquido e a queda máxima da referência base anterior. Os limites experimentais barraram as 37 propostas em cada cenário de custo, principalmente pela relação alvo/stop inferior a um. Não há teste do valor incremental do avaliador quando nenhum sinal passa. Não afrouxar limites usando a própria janela de avaliação.
- **BTC, referência:** o filtro local de impulso perdeu US$ 20,70 a mais do que as proteções isoladas. Não há motivo para promovê-lo.
- **BTC, janela seguinte:** antes de abrir a avaliação o planejador local registrou `LOW_FRICTION` a partir do resultado anterior. Em custos normais não houve benefício adicional. Sob estresse a perda total foi menor, mas a perda média por operação aumentou de US$ 8,14 para US$ 10,71 frente às proteções. Operar menos não equivale a melhorar a qualidade das entradas.
- **Decisão:** nenhuma hipótese aprovada. A próxima comparação com Astra deve preservar controles, registrar o custo da API e usar novos dados para uma avaliação independente. A integração com a Responses API foi verificada com respostas simuladas, não com cobrança real.

## Rastreabilidade

Os votos `FOLLOW` de todos os braços filtrados foram conciliados por instante com cada entrada simulada. A soma líquida das operações, contagens e vitórias foram conferidas nas 15 rodadas. As saídas locais guardam os hashes de entrada e os detalhes. O relatório de referência BTC usado no plano tinha SHA-256 `473ad2652f50a237ae51e49082945aa0c51eb53679936adca5b4782a69884f4e`. O pacote de Boom tinha `05895852883877f592a5405478566f482e0a1148d6f23f311b06081919f57f78`; as velas de BTC, `e6f84ccf6a9657d1271a04d6db262927f102bea700d81bf8fbb2ddb98e3538e1`.
