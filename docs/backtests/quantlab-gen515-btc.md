# QuantLab 5.15 · BTCUSD · Proteção das compras

[28 carteiras em CSV](quantlab-gen515-trials.csv) · [Operações da referência e BE 0,5R](quantlab-gen515-be50.csv) · [Resultados mensais e curvas](quantlab-gen515-btc.json) · [Gen 5.14](quantlab-gen514-btc.md)

**O breakeven em 0,5R aumentou o líquido das compras nas quatro comparações.** Melhorou o lucro da carteira em três delas e reduziu o drawdown nas duas de 2025. Em 2026 a queda máxima aumentou com ambos os custos. Nenhuma variação melhorou lucro e drawdown da carteira nos quatro cenários. A demo permanece inalterada.

## O que mudou em cada teste

- A referência usa o XGBoost congelado para BUY de tendência H4, EV mínimo de US$ 0,75, redução por volatilidade com intensidade de 25% e prazo de 24 horas. O SELL mantém rompimento técnico, eficiência H1 absoluta de 20% ou mais, trailing de 0,25R a partir de 0,5R e prazo de 12 horas. Cada carteira parte de US$ 10.000 em janeiro. Usamos 2025 completo e 2026 até 14 de dezembro inclusive, em UTC.
- R representa a distância da entrada ao stop original. O stop inicial fica a 2 ATR e o alvo a 3 ATR. Cada variação altera um único elemento do BUY.
- **Breakeven.** Em testes distintos, o fechamento M15 precisa atingir 0,5R, 0,75R ou 1R de avanço. O novo stop cobre a entrada executada, comissão, derrapagem prevista na saída e swap acumulado, respeitando a distância mínima. O bot simulado pode atualizar a cobertura do swap nos fechamentos seguintes. Gaps e custos posteriores ainda podem gerar perdas.
- **Trailing.** Usamos a regra de compra da Gen 5.2. A partir do fechamento M15 em 1R, o stop acompanha o fechamento mais favorável à distância de 0,5R. O stop nunca recua. Todas as mudanças de stop passam a valer na barra seguinte.
- **Volatilidade alta.** Mantemos o ajuste de lote de 25% e só aceitamos a compra se a volatilidade dos últimos 24 retornos logarítmicos H1 fechados superar a mediana das 720 janelas anteriores ao bloco atual. Exigimos 648 observações válidas. Este filtro testa a hipótese levantada na Gen 5.14.
- **Saída antecipada.** Exigimos três fechamentos M15 consecutivos desde a entrada, cada um dos dois últimos inferior ao anterior, e recuo de pelo menos 0,5R em relação à entrada. Encerramos na próxima abertura disponível, com prioridade do stop ou alvo em gaps. A vaga só pode ser reutilizada após a barra da saída, como nas demais regras.
- Todas as simulações compartilham até duas posições, limite de risco por entrada de 2% e exposição bruta máxima de 50%. Três perdas consecutivas reduzem os dois limites à metade até uma saída não negativa. A redução por volatilidade só afeta compras e incide sobre esses limites.
- Na referência usamos o spread da barra anterior, derrapagem a mercado de US$ 0,002 por BTC e comissão zero. No cenário alto, spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 e comissão de US$ 6 por lote de ida e volta. Swap estimado de −17,59% ao ano com divisor 360, às 22h UTC e triplo na segunda-feira. Os dados M15 não observam cada tick. Em caso de stop e alvo na mesma barra, priorizamos o stop após verificar a abertura.

## Comparação das carteiras

Valores em US$ realizados após custos. Δ mede a diferença de líquido contra a Gen 5.14. DD é a maior queda do patrimônio incluindo posições abertas nas marcações M15. Os máximos em US$ e % podem ocorrer em datas diferentes. Pode haver diferenças de centavos por arredondamento.

### 2025 · Custos · Referência

| Regra | BUY | Perdas BUY | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.14 | 115 | 63 | 500,31 | 1.273,59 | 238,32 | 1.773,90 | 0,00 | 601,37 | 5,85 | 9 |
| BE 0,5R | 118 | 42 | 697,75 | 1.359,09 | 240,64 | 2.056,85 | 282,95 | 411,38 | 4,01 | 9 |
| BE 0,75R | 116 | 49 | 475,74 | 1.327,52 | 235,54 | 1.803,26 | 29,36 | 628,36 | 6,13 | 7 |
| BE 1R | 114 | 56 | 564,14 | 1.323,04 | 237,26 | 1.887,18 | 113,28 | 563,82 | 5,50 | 8 |
| Trailing | 118 | 59 | 521,16 | 1.236,12 | 238,14 | 1.757,28 | -16,62 | 610,02 | 5,96 | 8 |
| Vol. alta | 35 | 16 | 476,01 | 1.292,26 | 175,57 | 1.768,26 | -5,64 | 445,18 | 4,28 | 8 |
| Antecipada | 124 | 72 | 748,31 | 1.288,51 | 234,63 | 2.036,82 | 262,92 | 486,33 | 4,67 | 9 |

### 2026 · Custos · Referência

| Regra | BUY | Perdas BUY | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.14 | 83 | 43 | 310,77 | 2.132,44 | 260,84 | 2.443,21 | 0,00 | 653,07 | 5,56 | 8 |
| BE 0,5R | 87 | 30 | 405,18 | 1.936,68 | 259,63 | 2.341,87 | -101,34 | 765,12 | 7,04 | 8 |
| BE 0,75R | 85 | 37 | 240,96 | 2.104,78 | 250,59 | 2.345,74 | -97,47 | 692,94 | 6,36 | 9 |
| BE 1R | 83 | 41 | 275,86 | 2.019,34 | 258,84 | 2.295,20 | -148,01 | 716,15 | 6,59 | 7 |
| Trailing | 84 | 42 | 106,88 | 2.030,95 | 238,00 | 2.137,83 | -305,38 | 697,69 | 6,42 | 9 |
| Vol. alta | 40 | 18 | 200,09 | 2.094,10 | 214,82 | 2.294,19 | -149,02 | 616,28 | 5,42 | 7 |
| Antecipada | 85 | 53 | 206,54 | 2.075,35 | 227,90 | 2.281,89 | -161,32 | 666,89 | 5,48 | 8 |

### 2025 · Custos · Altos

| Regra | BUY | Perdas BUY | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.14 | 117 | 64 | 439,69 | 1.239,22 | 532,56 | 1.678,91 | 0,00 | 678,57 | 6,61 | 8 |
| BE 0,5R | 119 | 46 | 573,57 | 1.226,61 | 562,10 | 1.800,18 | 121,27 | 406,56 | 3,98 | 7 |
| BE 0,75R | 117 | 52 | 529,13 | 1.262,37 | 539,76 | 1.791,50 | 112,59 | 644,91 | 6,30 | 8 |
| BE 1R | 117 | 60 | 487,73 | 1.208,39 | 539,79 | 1.696,12 | 17,21 | 673,80 | 6,57 | 8 |
| Trailing | 118 | 61 | 490,87 | 1.192,86 | 543,46 | 1.683,73 | 4,82 | 668,00 | 6,51 | 8 |
| Vol. alta | 35 | 16 | 469,50 | 1.227,36 | 377,97 | 1.696,86 | 17,95 | 449,58 | 4,33 | 8 |
| Antecipada | 125 | 73 | 658,82 | 1.186,75 | 555,02 | 1.845,57 | 166,66 | 500,49 | 4,81 | 9 |

### 2026 · Custos · Altos

| Regra | BUY | Perdas BUY | Líq. BUY | Líq. SELL | Custos | Líquido | Δ | DD US$ | DD % | Meses positivos |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.14 | 82 | 44 | -44,57 | 1.676,49 | 638,30 | 1.631,91 | 0,00 | 700,86 | 6,02 | 8 |
| BE 0,5R | 87 | 33 | 168,91 | 1.564,12 | 640,32 | 1.733,03 | 101,12 | 742,49 | 6,95 | 8 |
| BE 0,75R | 86 | 42 | -203,99 | 1.586,63 | 623,23 | 1.382,64 | -249,27 | 667,40 | 6,24 | 8 |
| BE 1R | 84 | 44 | -127,34 | 1.621,40 | 628,92 | 1.494,06 | -137,85 | 736,52 | 6,89 | 7 |
| Trailing | 84 | 43 | -188,40 | 1.610,23 | 613,54 | 1.421,84 | -210,07 | 719,04 | 6,73 | 7 |
| Vol. alta | 39 | 19 | 12,97 | 1.667,75 | 502,58 | 1.680,72 | 48,81 | 630,05 | 5,46 | 6 |
| Antecipada | 85 | 55 | 36,19 | 1.665,09 | 593,27 | 1.701,29 | 69,38 | 682,28 | 5,85 | 8 |

## O que explica o resultado do breakeven em 0,5R

Com custos de referência e somando as duas carteiras anuais, as compras encerradas em perda passaram de 106 em 198 para 72 em 205. A soma das perdas caiu de US$ 4.463,50 para US$ 3.353,87 e o líquido das compras subiu de US$ 811,08 para US$ 1.102,93. O aumento no lucro das duas carteiras foi de US$ 181,61. A soma anual não representa uma única trajetória composta.

Em 2026 com custos de referência, o BUY melhorou US$ 94,41, mas o SELL caiu US$ 195,76. A estratégia de venda ficou fixa. Entre os sinais de venda executados em ambas as carteiras, 14 tiveram lotes diferentes. A variação líquida nas vendas em comum foi de −US$ 185,04. As três vendas removidas e uma venda adicional explicam os outros −US$ 10,72.

- Em 09/02/2026 às 00h UTC, uma compra que teria perdido US$ 87,90 saiu no zero. Com isso, a compra de 10/02 às 21h ainda não tinha três perdas anteriores. Entrou com 0,07 lote em vez de 0,03 e perdeu US$ 110,27 em vez de US$ 47,26.
- Em 16/02 às 02h, a compra que teria perdido US$ 31,87 saiu no zero. O limite de risco da venda de 18/02 às 20h subiu de 1% para 2%. O lote passou de 0,03 para 0,07 e a perda de US$ 35,52 para US$ 82,87.
- A maior queda percentual das duas carteiras ocorreu entre 09/02 às 04h e 11/03 às 12h15 UTC. A referência caiu 5,56% e a variante 7,04%. O arquivo de operações permite conferir entradas, lotes e limites de ambos os cenários.

## Efeito direto sobre as mesmas compras

Repetimos as compras da referência com as entradas e os lotes originais, sem realimentar as operações seguintes. Quando o filtro exclui uma compra, atribuímos resultado zero. Recuperado é a variação líquida entre as antigas perdedoras. Cedido é a redução líquida entre as antigas vencedoras. O efeito direto difere da variação da carteira, que recalcula saldo, vagas, lotes e sequência de perdas. As duas últimas colunas somam as variações das carteiras anuais, sem composição.

### Efeito direto · Referência

| Regra | Perdas reduzidas | Ganhos reduzidos | Recuperado | Cedido | Direto | Δ BUY recalculado | Δ carteira |
|---|---|---|---|---|---|---|---|
| BE 0,5R | 37 | 24 | 1.568,60 | 1.045,57 | 523,03 | 291,85 | 181,61 |
| BE 0,75R | 21 | 15 | 795,72 | 629,84 | 165,88 | -94,38 | -68,11 |
| BE 1R | 7 | 6 | 165,30 | 137,35 | 27,95 | 28,92 | -34,73 |
| Trailing | 7 | 14 | 332,60 | 367,43 | -34,83 | -183,04 | -322,00 |
| Vol. alta | 71 | 52 | 2.386,68 | 2.417,54 | -30,86 | -134,98 | -154,66 |
| Antecipada | 75 | 17 | 1.264,36 | 1.363,72 | -99,37 | 143,77 | 101,60 |

### Efeito direto · Altos

| Regra | Perdas reduzidas | Ganhos reduzidos | Recuperado | Cedido | Direto | Δ BUY recalculado | Δ carteira |
|---|---|---|---|---|---|---|---|
| BE 0,5R | 34 | 24 | 1.486,70 | 945,91 | 540,79 | 347,36 | 222,39 |
| BE 0,75R | 17 | 14 | 600,27 | 485,05 | 115,21 | -69,98 | -136,68 |
| BE 1R | 5 | 7 | 139,77 | 123,30 | 16,47 | -34,73 | -120,64 |
| Trailing | 5 | 11 | 273,23 | 270,17 | 3,06 | -92,65 | -205,25 |
| Vol. alta | 73 | 52 | 2.444,50 | 2.319,29 | 125,21 | 87,35 | 66,76 |
| Antecipada | 73 | 17 | 1.231,78 | 1.184,08 | 47,69 | 299,89 | 236,04 |

## Estabilidade e limitações

O filtro de volatilidade reduziu o drawdown nos quatro casos e reduziu os custos. Em 2026 com custos de referência retirou US$ 149,02 de lucro. A saída antecipada teve o melhor líquido com custos altos em 2025, mas ao preservar entradas e lotes originais ela sacrificou mais ganhos do que recuperou perdas naquele ano. O trailing reduziu o lucro de 2026 nos dois cenários.

Recalculamos as carteiras excluindo, para todas as variantes, as entradas que atravessaram lacunas em qualquer teste. Foram três horários em 2025 e um em 2026. O sinal da diferença de lucro e de DD do BE 0,5R frente à referência permanece nos quatro casos. As faixas a seguir representam os percentis 5 e 95 da diferença de lucro realizado com 10.000 reamostragens pareadas em blocos circulares de dias.

| Ano | Custos | Δ BE 0,5R | P5 7d | P95 7d | P5 28d | P95 28d | Δ sem lacunas | Δ DD sem lacunas (p.p.) |
|---|---|---|---|---|---|---|---|---|
| 2025 | Referência | 282,95 | -161,78 | 722,52 | -114,24 | 686,82 | 158,70 | -1,59 |
| 2025 | Altos | 121,27 | -325,19 | 569,71 | -292,23 | 536,48 | 102,95 | -2,37 |
| 2026 | Referência | -101,34 | -534,02 | 327,55 | -507,15 | 274,13 | -99,90 | 1,48 |
| 2026 | Altos | 101,12 | -298,88 | 495,21 | -272,31 | 446,23 | 105,04 | 0,93 |

Nenhuma das seis alterações apresentou superioridade estatística a 5% no teste unilateral corrigido para o máximo das seis diferenças padronizadas de retorno diário por ano e custo. A correção não abrange as gerações anteriores. Os dois anos já participaram da pesquisa. O próximo teste sugerido é manter o breakeven em 0,5R e verificar isoladamente o efeito de saídas próximas de zero sobre o contador de perdas. O objetivo é evitar restaurar o risco cheio antes de uma recuperação efetiva.

## Reprodução

Os quatro controles reproduziram a Gen 5.13 usada na 5.14. Uma auditoria separada verificou 5.467 saídas e limites de risco contando repetições. Duas execuções geraram os mesmos registros, agregados e tabelas. Passaram 114 testes do QuantLab e 24 combinações de seletores do painel. A renderização requer apenas o JSON e Python. O cálculo usa as cotações e o modelo local, com uma nova pasta de saída.

```powershell
python -B gen515_report.py docs/backtests/quantlab-gen515-btc.json ../QuantLab-Gen515.html
python -B gen515.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen515-replica
python -B gen515_audit.py ../quantlab-results/gen515-replica ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_gen512.py tests/test_gen513.py tests/test_gen514.py tests/test_gen515.py tests/test_robustness.py --tb=short
```
