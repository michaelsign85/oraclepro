# Operações iniciais na Deriv Demo

Extrato de 10 a 12 de dezembro de 2026, até 10h22 de sábado no horário de Manaus. Apenas operações fechadas pelo bot. A conta iniciou com US$ 10.000.

| Ativo | Encerradas | Ganhos | Perdas | Resultado realizado |
| --- | ---: | ---: | ---: | ---: |
| Ouro | 23 | 12 | 11 | +US$ 55,79 |
| Bitcoin | 11 | 6 | 5 | +US$ 5,90 |
| USDJPY | 7 | 7 | 0 | +US$ 21,88 |
| EURUSD | 1 | 1 | 0 | +US$ 2,00 |
| GBPUSD | 0 | 0 | 0 | US$ 0,00 |
| Total | 42 | 26 | 16 | +US$ 85,57 |

A queda máxima medida a partir dos fechamentos foi de US$ 68,56. As operações fechadas não registraram comissão, taxa ou swap. Os preços executados já incluem o efeito do spread. Uma compra de USDJPY ficou aberta e foi excluída do resultado realizado.

## Hipóteses para outro período

- **Ouro.** Exigir confirmação da técnica na direção da ordem somente no ramo `AI_CONFIRMED`. As nove entradas desse ramo com técnica neutra somaram −US$ 23,65. O subconjunto inclui cinco perdas de US$ 79,80 e quatro ganhos de US$ 56,15. A projeção de excluir entradas do extrato preserva as demais operações e serve para formular a hipótese.
- **BTC.** No gatilho de breakeven existente, tentar colocar o stop em lucro equivalente a 10% do risco inicial da posição, respeitando a distância mínima do broker. A reprodução das cotações dos trades observados elevou o resultado de US$ 5,90 para US$ 11,09. Em ouro, a mesma regra reduziu o resultado de US$ 55,79 para US$ 47,63.

As regras acima foram fixadas antes de rodar a comparação em outro período. As operações de 10 a 12 de dezembro serviram para formular as hipóteses.
