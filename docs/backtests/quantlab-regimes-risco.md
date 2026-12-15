# Validação de regimes em três mercados

**Decisão: nenhuma promoção.** A queda máxima observada diminuiu frente ao motor em todos os seis cenários de avaliação, mas nenhum filtro gerou lucro líquido sob estresse. Os períodos já foram usados em pesquisas do projeto. Os resultados são históricos e não garantem replicação.

O [protocolo reproduzível](../regimes.md) descreve os filtros, custos e a simulação. Foram 30 trajetórias de seleção e 18 de avaliação, com US$ 10.000 iniciais por trajetória, sem compartilhar capital. A comparação adicional reaproveitou dois cenários do plano anterior do Astra para BTC. Não houve novas chamadas pagas, negociação ou implantação. O critério de escolha desta rodada é local e determinístico, não o GPT.

## Resultado no período seguinte

Os valores financeiros estão em US$. Queda M1 é a queda máxima da equidade por minuto. Perda MC é a fração negativa na reamostragem dos dias de **cada** período de avaliação, não uma probabilidade real de perda futura.

| Mercado / custo | Escolha | Entradas | Motor líquido | Guard líquido | Regra líquida | Queda M1 motor → regra | Perda MC da regra |
|---|---|---:|---:|---:|---:|---:|---:|
| BTC, base | REG_100 | 14 | +76,02 | +27,91 | +10,52 | 106,39 → 54,67 | 41,22% |
| BTC, estresse | REG_100 | 8 | −161,16 | −156,96 | −43,11 | 183,70 → 72,09 | 92,99% |
| Ouro, base | REG_100 | 19 | −154,29 | −97,45 | −29,02 | 261,00 → 129,86 | 57,43% |
| Ouro, estresse | REG_100 | 15 | −338,86 | −193,12 | −31,19 | 438,03 → 143,00 | 55,79% |
| Volatility 75, base | REG_150 | 29 | −254,00 | −271,68 | −127,69 | 257,00 → 134,29 | 100% |
| Volatility 75, estresse | REG_150 | 5 | −37,35 | −54,91 | −18,09 | 56,33 → 23,29 | 100% |

- **BTC:** avaliação de 21 a 28/out/2026. Em base o ganho caiu US$ 65,50 frente ao motor. Em estresse a perda média por entrada foi US$ 5,39, contra US$ 3,16 no motor; a perda total menor também reflete o menor número de entradas. O [PULLBACK selecionado pelo Astra](quantlab-btc-astra-survey.md) teve −US$ 4,39 e −US$ 23,98. A regra de regime ganhou na base e perdeu na comparação sob estresse. Uma posição do filtro atravessou minutos ausentes em cada cenário. Os dois controles do estudo anterior foram conferidos operação por operação.
- **Ouro:** avaliação de 18 a 30/set/2026. REG_100 teve +US$ 114,64 na seleção em base e +US$ 96,38 na seleção com estresse. As duas janelas posteriores correspondentes foram negativas. Os pesos do pacote de setembro eram posteriores à avaliação e foram substituídos, somente neste estudo, pela base salva em abril. Hash SHA-256 dos pesos usados: `ca20ac9d185a4a921424bd5ed4a6a8431882d6df273065466f78fc7c0e9332e0`.
- **Volatility 75:** avaliação de 1 a 3/dez/2026, amostra insuficiente para inferência. O spread simulado mais largo bloqueou muitas entradas. O menor prejuízo em estresse não indica que pagar mais ajude. Em base a perda média foi US$ 4,40 contra US$ 4,03 no motor. O percentual de 100% reflete a pequena coleção de dias reamostrados, não uma certeza sobre o próximo negócio.

## Limitações e próxima coleta

As janelas de 8, 13 e 3 dias não atingiram o critério de 20 dias, e nenhum candidato atingiu 30 entradas em cada nível de custos na avaliação. O bootstrap circular de dois dias não modela choques inéditos, liquidez, alterações de dimensionamento ao trocar a ordem dos dias ou risco de ruína. Para um teste prospectivo, preservar a regra atual sem recalibrar com os resultados acima e coletar novos dias com spreads, preenchimentos e latência registrados. Manter o modo de observação sem autorizar ordens pelo laboratório.
