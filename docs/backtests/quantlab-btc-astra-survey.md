# BTCUSD — Astra como seletor de hipóteses

**Resultado: não promover `PULLBACK`.** O critério definido pelo modelo antes da avaliação exigia maior líquido médio por operação e menor queda máxima que o controle `guard` tanto em base quanto em estresse. A média no cenário base falhou. O teste é histórico, com capital de US$ 10.000 por simulação, sem ordens. Não é validação prospectiva: o projeto já utilizou estes dados em outros estudos.

## Exploração: 13 a 20 de outubro de 2026, UTC

O motor local reprocessou todas as entradas e saídas para cada regra, sem eliminar operações a posteriori. Valores em US$; custos simulados de negociação incluídos, custo da API e latência excluídos.

| Filtro | Entradas base | Líquido base | Entradas estresse | Líquido estresse |
|---|---:|---:|---:|---:|
| Motor | 42 | −59,69 | 41 | −278,75 |
| Guard | 35 | −84,11 | 33 | −268,74 |
| LOW_FRICTION | 35 | −84,11 | 22 | −235,63 |
| CONFIRM_TREND | 23 | −97,69 | 21 | −185,48 |
| PULLBACK | 15 | +5,33 | 15 | −72,30 |
| REVERSAL | 4 | +11,82 | 4 | −17,57 |
| NO_CHASE | 31 | −67,05 | 30 | −264,57 |
| COST_TREND | 23 | −97,69 | 13 | −173,91 |

## Avaliação: 21 a 28 de outubro de 2026, UTC

A escolha registrada de `gpt-6.3-astra` foi exigir impulso positivo na direção proposta em 12 velas M5, com recuo ou estabilidade nas últimas três. O Astra recebeu métricas agregadas anteriores, não a sequência de preços nem os resultados seguintes. O motor conduziu a simulação sem consultas por entrada.

| Custo | Regra | Operações | Líquido | Média por operação | Queda máxima |
|---|---|---:|---:|---:|---:|
| Base | Motor | 53 | +76,02 | +1,434 | 106,39 |
| Base | Guard | 43 | +27,91 | +0,649 | 101,46 |
| Base | PULLBACK | 19 | −4,39 | −0,231 | 67,33 |
| Estresse | Motor | 51 | −161,16 | −3,160 | 183,70 |
| Estresse | Guard | 41 | −156,96 | −3,828 | 180,30 |
| Estresse | PULLBACK | 19 | −23,98 | −1,262 | 75,04 |

Em base, 12 ganhos em 19 entradas (63,2%) não bastaram: o ganho médio foi US$ 8,84 e a perda média US$ 15,78. O filtro reduziu a queda máxima nos dois cenários, mas não foi rentável em nenhum deles. Não selecionar outra regra usando a avaliação como se ainda fosse inédita.

## Auditoria e reprodução

- [Comandos e fórmulas do laboratório](../quantlab.md). SHA-256 da referência registrada: `691a214bf736c6eb2a349dd9e3d741a62c434137acd466c976d72b30f4750e2f`.
- 22 simulações reconciliadas: entradas, votos, ganhos e soma do resultado líquido. Mesmos hashes de dados e pesos, períodos distintos. A pesquisa tinha 51 minutos ausentes e a avaliação 48. Na avaliação uma posição do motor e uma do guard atravessaram lacunas por cenário; nenhuma do PULLBACK. Não há reconstrução de ticks nos intervalos ausentes.
- A primeira tentativa não gerou plano válido e o consumo não foi determinado. Após revisão do protocolo, uma consulta bem-sucedida registrou 920 tokens de entrada e 284 de saída. Não confundir isso com o total faturado. Nenhuma configuração de execução foi promovida.
