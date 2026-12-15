# EURUSD | Por que novembro se destacou e como os filtros afetaram o resultado

Estudo de 15/12/2026 com cotações arquivadas da Deriv Demo. O teste foi local e não enviou ordens. [Métricas dos cenários](eurusd-filtros-2026.json).

**Decisão** — manter a demo como está. O ADX 25 com alvo de 2,5R merece acompanhamento em dados futuros pela redução do drawdown. O resultado depende de novembro, principalmente de duas vendas longas em duração. Nenhuma das 12 combinações teve lucro ao retirar novembro da janela principal, nos dois cenários de custos.

## Por que novembro foi diferente

Na [referência sem IA](2026-12-15-eurusd-reteste.md) de 2R, o resultado de novembro foi explicado por uma taxa de acerto maior e por ganhos maiores nas operações com maior risco em dólares. A concentração de vendas vencedoras foi decisiva. A análise identifica associações nos registros do bot. Não atribui os movimentos a notícias ou a um evento externo.

| Métrica de 2R com custo calibrado | Novembro | Setembro, outubro e dezembro |
|---|---:|---:|
| Acertos | 12 de 22 (54,5%) | 9 de 50 (18,0%) |
| Líquido em US$ | +183,94 | −166,60 |
| Vendas | +154,84 | −24,20 |
| Compras | +29,10 | −142,40 |
| Ganho médio | 21,51 | 12,69 |
| Perda média | −7,42 | −6,85 |
| Risco inicial médio nas vitórias | 10,80 | 6,34 |
| Mediana de duração | 126,55 min | 35,79 min |
| Mediana do ADX nas entradas | 25,32 | 22,01 |
| Mediana do ATR nas entradas | 5,93 pips | 5,11 pips |

As quatro vendas que passaram pelo horário de rollover somaram US$ 141,34, ou 76,8% do lucro de novembro. As demais posições do mês somaram US$ 42,60. A mediana do ATR era maior em novembro, mas exigir ATR acima da mediana histórica também excluiu operações rentáveis. A comparação de filtros abaixo repete a sequência de ordens e recalcula os intervalos e a exposição.

| Entrada em Manaus | Duração | Risco em US$ | ADX | Tendência H1 | Líquido em US$ |
|---|---:|---:|---:|---|---:|
| 10/11 às 09h31 | 23,97 h | 33,40 | 25,07 | Neutra | +66,54 |
| 10/11 às 11h47 | 16,50 h | 10,90 | 44,02 | Neutra | +21,54 |
| 12/11 às 11h16 | 24,22 h | 13,00 | 23,45 | Baixa | +25,74 |
| 13/11 às 11h46 | 72,09 h | 13,90 | 17,22 | Baixa | +27,54 |

O H1 estrito bloqueou as duas primeiras vendas por tendência neutra e o ADX 25 bloqueou as duas últimas. O maior ganho veio de uma confirmação M1 com movimento amplo. Nessa entrada, a distância entre 1,11839 e o stop de 1,12173 foi de 33,4 pips. O lote fixo dá peso maior em dólares a negócios com stop distante.

## Comparação principal

Setembro a 14 de dezembro de 2026, nos intervalos disponíveis. Custos, líquido e DD em US$. O líquido já desconta os custos. DD mede a maior queda desde um pico do patrimônio a cada cotação, incluindo o valor flutuante das posições.

| Alvo | Filtro | Nº | Custo | Líquido | DD | Nº alto | Custo alto | Líquido alto | DD alto |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,5R | Nenhum | 72 | 60,89 | −33,69 | 157,30 | 54 | 123,49 | −75,99 | 193,70 |
| 1,5R | ADX | 33 | 25,56 | +8,54 | 68,20 | 22 | 47,21 | +16,44 | 66,40 |
| 1,5R | ATR | 44 | 38,58 | −47,13 | 131,10 | 36 | 83,58 | −82,33 | 174,30 |
| 1,5R | H1 | 32 | 30,13 | −53,63 | 70,80 | 26 | 63,93 | −60,23 | 84,20 |
| 2R | Nenhum | 72 | 61,21 | +17,34 | 167,30 | 53 | 122,71 | −61,26 | 220,30 |
| 2R | ADX | 33 | 25,88 | +19,87 | 73,30 | 22 | 48,58 | −4,83 | 104,00 |
| 2R | ATR | 44 | 38,84 | −27,39 | 139,30 | 36 | 84,94 | −97,19 | 199,16 |
| 2R | H1 | 32 | 29,98 | −37,73 | 85,30 | 26 | 64,18 | −63,63 | 118,70 |
| 2,5R | Nenhum | 72 | 61,36 | +63,64 | 170,20 | 53 | 122,66 | +17,64 | 212,30 |
| 2,5R | ADX | 33 | 25,93 | +62,67 | 66,00 | 22 | 48,53 | +31,57 | 99,60 |
| 2,5R | ATR | 44 | 38,89 | +24,41 | 134,80 | 36 | 84,94 | −53,89 | 195,56 |
| 2,5R | H1 | 32 | 29,98 | −22,33 | 96,30 | 26 | 64,18 | −32,03 | 118,70 |

## Sensibilidade do ADX a 2,5R

| Cenário | Líquido calibrado | Líquido com custos altos |
|---|---:|---:|
| ADX 24 | +57,47 | +24,97 |
| ADX 25 | +62,67 | +31,57 |
| ADX 26 | +2,54 | −31,86 |
| ADX 25 só em novembro e dezembro | +100,37 | +88,27 |
| ADX 25 sem novembro | −13,90 | −32,00 |
| ADX 25 sem a maior vitória | −20,56 | −55,06 |
| ADX 25 com saída em até uma hora | −3,10 | −33,20 |

O ADX 25 reduziu o DD em 61,2% comparado ao mesmo alvo sem filtro na base calibrada. Com nove vitórias em 33 operações, o fator de lucro foi 1,42. A soma do resultado em unidades de risco inicial de cada posição foi −1,64R. O lucro em dólares depende da variação do tamanho do risco entre operações. A soma em R é um diagnóstico da lista, não um novo backtest com dimensionamento de lote.

A maior venda contribuiu com US$ 83,24 na variante de 2,5R. Ela é excluída com ADX 26. Os resultados sem a melhor operação são subtrações sobre os valores sem arredondamento, sem recalcular as entradas posteriores. Os limites 24 e 26 foram testados adicionalmente para medir sensibilidade. Com limite de uma hora, apenas o ADX 25 a 1,5R teve resultado positivo na base calibrada (+US$ 4,30), que caiu para −US$ 9,40 sob custos altos.

## Método

- Mesma entrada por rompimento e reteste M15 com confirmação M1, stop estrutural fixo e 0,10 lote. O risco bruto inicial R é a distância entre entrada e stop. Os alvos são múltiplos de R, com frações de ponto arredondadas para fora. Sem IA, trailing ou breakeven. As variantes com limite de duração encerram na primeira cotação disponível após 60 minutos se o stop e o alvo não tiverem sido atingidos.
- Cada filtro usa apenas barras concluídas. ADX de Wilder em 14 barras M15 deve alcançar 25. ATR é a média simples do intervalo verdadeiro de 14 barras M15, acima da mediana dos 1.920 valores anteriores. Os dois são medidos no fechamento do reteste e nunca combinados. No H1, as médias exponenciais de 20 e 50 precisam estar ordenadas a favor da entrada, separadas por mais de 0,015% do preço, com a média de 20 inclinada a favor nas últimas duas horas. O cálculo usa até 100 barras H1 encerradas.
- Histórico em UTC de setembro, outubro até 30/10 às 20h45, 2 a 30 de novembro e 1 a 14 de dezembro. Agosto desde o dia 3 é um período adicional no painel. Cada janela mensal inicia sem posições, com capital de US$ 10 mil. A curva combinada carrega o resultado e o pico entre janelas. O recorte sem novembro concatena os demais períodos.
- A base acrescenta quatro pontos ao spread histórico, estimados retrospectivamente em dezembro. O estresse aumenta esse spread em 50% com arredondamento, adiciona dois pontos de derrapagem por execução a mercado e US$ 6 por lote de ida e volta. O custo inclui metade do spread de cada ponta, comissão, derrapagem e swap líquido. Os custos mudam a elegibilidade e o preço de algumas entradas.
- A referência de 2R foi conferida contra as operações do estudo anterior, inclusive líquido, custos e DD. Os períodos já haviam sido analisados. Testar muitas alternativas no mesmo histórico aumenta o risco de selecionar resultados ocasionais. A próxima validação deve fixar os critérios antes de observar novos dados.

## Reprodução

Após o [preparo da simulação de reteste](2026-12-15-eurusd-reteste.md), executar na raiz do projeto. O último comando requer apenas o JSON agregado e Python.

```powershell
python docs/backtests/eur_filters.py
python docs/backtests/eur_filter_results.py
python docs/backtests/eur_filters_view.py ../EURUSD-Filtros-Alvos.html
```
