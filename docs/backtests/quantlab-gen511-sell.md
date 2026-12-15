# QuantLab 5.11 · BTCUSD · Filtro H1 apenas nas vendas

**O corte após três perdas com H1 de 20% foi o mais consistente dos dois métodos neste histórico.** Com os custos de referência, o lucro aumentou em US$ 138,99 em 2025 e US$ 415,30 em 2026 frente ao mesmo corte sem filtro. Com custos altos, os aumentos foram de US$ 160,92 e US$ 244,56. Os quatro cenários tiveram drawdown percentual menor. A retomada gradual com 20% teve o maior lucro de 2026, mas perdeu para sua referência em 2025. O teste foi local, sem alterar a demo.

[Gen 5.10](quantlab-gen510-h1.md) · [Todas as 40 simulações](quantlab-gen511-trials.csv) · [Resultados e curvas](quantlab-gen511-sell.json)

## Como interpretar a comparação

- Cada ano começa com US$ 10.000. Usamos 2025 inteiro e 2026 de 1º de janeiro até 14 de dezembro, inclusive, em UTC. Resultados de 2026 sem anualização. Cada valor líquido já inclui spread, comissão, derrapagem e swap.
- O filtro compara o deslocamento líquido absoluto em 24 horas com a soma das 24 variações horárias absolutas. Uma venda exige que a razão atinja o limiar, com 25 fechamentos H1 disponíveis. O sinal de venda continua sendo o rompimento técnico. O indicador mede persistência e não determina a direção. Um limiar de 20% não exige que o preço do BTC varie 20%.
- Mantivemos as compras com XGBoost congelado e saída original em até 24 horas. As vendas duram até 12 horas, com trailing ativado em 0,50R e distância de 0,25R na próxima barra M15. Stop inicial de 2 ATR e alvo de 3 ATR. O risco máximo por entrada é de 2% e o teto de exposição bruta é de 50%, com até duas posições. O lote mínimo e o passo são de 0,01. As compras executadas podem mudar devido a alterações no saldo, no espaço para novas posições e na sequência de resultados.
- A retomada gradual reduz os limites para 1% e 25% após duas perdas. Depois de um ganho, sobe para 1,5% e 37,5%. Após outro ganho, retorna aos valores iniciais. Perder durante a retomada volta a reduzir os limites. O corte após três perdas reduz para 1% e 25% até uma saída não negativa. Só entram no cálculo resultados de velas concluídas, desempate por ordem de entrada.
- A referência usa spread da barra anterior, comissão zero e derrapagem de US$ 0,002 por BTC a mercado. O estresse usa piso de spread de US$ 25 por BTC, derrapagem de US$ 2 por BTC e comissão de US$ 6 por lote de ida e volta. Ambos simulam swap de −17,59% ao ano, divisor 360, às 22h UTC, triplo na segunda. Os lotes e as entradas são recalculados sob cada cenário.
- O DD inclui posições abertas, com marcações em M15. Máximos em dólares e em percentual podem ocorrer em episódios diferentes. Sem ticks a queda intrabar pode ser maior. Os prazos desde o pico e desde o fundo se referem à maior queda percentual. A espera máxima considera todos os episódios. ≥ significa que o episódio ainda estava aberto no final do teste.

## Resultados completos

Valores monetários em US$. O Δ mede a mudança do líquido em relação à mesma gestão sem filtro.

### 2025 · Custos de referência

| H1 | Gestão | BUY / SELL | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Sem | Gradual | 98 / 119 | 208,17 | 1.554,28 | 0,00 | 835,71 | 8,03 | 280,37 | 80,85 | 280,37 |
| Sem | Corte após 3 | 98 / 119 | 243,24 | 1.611,35 | 0,00 | 827,71 | 7,96 | 269,88 | 70,38 | 269,88 |
| 15% | Gradual | 99 / 109 | 197,42 | 1.511,07 | -43,21 | 836,55 | 8,06 | 282,13 | 82,62 | 282,13 |
| 15% | Corte após 3 | 99 / 109 | 234,75 | 1.698,46 | 87,11 | 760,08 | 7,32 | 264,06 | 64,55 | 264,06 |
| 20% | Gradual | 99 / 102 | 198,55 | 1.517,83 | -36,45 | 781,65 | 7,56 | 280,34 | 80,83 | 280,34 |
| 20% | Corte após 3 | 99 / 103 | 233,83 | 1.750,34 | 138,99 | 672,55 | 6,50 | 264,01 | 195,85 | 264,01 |
| 25% | Gradual | 99 / 87 | 176,45 | 1.188,38 | -365,90 | 951,04 | 9,20 | 287,77 | 88,26 | 287,77 |
| 25% | Corte após 3 | 99 / 88 | 202,42 | 1.378,79 | -232,56 | 850,54 | 8,22 | 280,42 | 80,91 | 280,42 |
| 30% | Gradual | 99 / 76 | 161,36 | 1.073,10 | -481,18 | 1.067,36 | 10,34 | 295,19 | 101,92 | 295,19 |
| 30% | Corte após 3 | 99 / 77 | 186,76 | 1.196,10 | -415,25 | 1.046,31 | 10,14 | 287,77 | 117,26 | 287,77 |

### 2025 · Custos altos

| H1 | Gestão | BUY / SELL | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Sem | Gradual | 99 / 120 | 470,75 | 1.466,62 | 0,00 | 906,09 | 8,72 | 283,62 | 84,11 | 283,62 |
| Sem | Corte após 3 | 99 / 119 | 554,65 | 1.476,61 | 0,00 | 934,56 | 9,00 | 283,31 | 83,80 | 283,31 |
| 15% | Gradual | 100 / 109 | 446,49 | 1.317,85 | -148,77 | 973,81 | 9,39 | 288,79 | 89,28 | 288,79 |
| 15% | Corte após 3 | 100 / 109 | 534,06 | 1.569,31 | 92,70 | 882,48 | 8,51 | 283,31 | 83,80 | 283,31 |
| 20% | Gradual | 100 / 102 | 439,88 | 1.302,45 | -164,17 | 917,21 | 8,88 | 283,70 | 84,19 | 283,70 |
| 20% | Corte após 3 | 100 / 103 | 518,43 | 1.637,53 | 160,92 | 744,84 | 7,21 | 264,19 | 64,68 | 264,19 |
| 25% | Gradual | 100 / 87 | 388,98 | 939,58 | -527,04 | 1.087,79 | 10,53 | 298,41 | 98,90 | 298,41 |
| 25% | Corte após 3 | 100 / 88 | 459,54 | 1.194,09 | -282,52 | 949,37 | 9,19 | 283,85 | 84,34 | 283,85 |
| 30% | Gradual | 100 / 76 | 360,99 | 914,90 | -551,72 | 1.126,02 | 10,92 | 298,66 | 104,30 | 298,66 |
| 30% | Corte após 3 | 101 / 76 | 424,85 | 1.072,55 | -404,06 | 1.077,58 | 10,45 | 289,03 | 95,76 | 289,03 |

### 2026 · Custos de referência

| H1 | Gestão | BUY / SELL | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Sem | Gradual | 75 / 122 | 234,48 | 1.904,02 | 0,00 | 653,78 | 5,60 | 113,38 | 83,03 | 113,38 |
| Sem | Corte após 3 | 75 / 124 | 273,77 | 1.890,38 | 0,00 | 741,48 | 6,86 | 113,43 | 83,08 | 113,43 |
| 15% | Gradual | 75 / 110 | 228,07 | 2.270,89 | 366,87 | 665,91 | 5,47 | 13,75 | 0,44 | 109,94 |
| 15% | Corte após 3 | 75 / 110 | 260,60 | 2.061,81 | 171,43 | 731,50 | 6,77 | 85,06 | 54,72 | 85,06 |
| 20% | Gradual | 76 / 105 | 229,35 | 2.404,41 | 500,39 | 672,40 | 5,46 | 13,75 | 0,44 | 83,32 |
| 20% | Corte após 3 | 76 / 106 | 256,39 | 2.305,68 | 415,30 | 731,50 | 6,72 | 85,34 | 55,00 | 85,34 |
| 25% | Gradual | 76 / 93 | 213,72 | 2.347,29 | 443,27 | 672,40 | 5,46 | 13,77 | 0,46 | 84,68 |
| 25% | Corte após 3 | 76 / 92 | 235,11 | 2.383,18 | 492,80 | 709,51 | 6,42 | 84,56 | 54,22 | 84,66 |
| 30% | Gradual | 76 / 84 | 209,01 | 1.881,05 | -22,97 | 546,11 | 4,81 | 82,74 | 52,40 | 115,69 |
| 30% | Corte após 3 | 76 / 83 | 236,16 | 1.761,75 | -128,63 | 709,51 | 6,42 | 84,56 | 54,22 | 116,04 |

### 2026 · Custos altos

| H1 | Gestão | BUY / SELL | Custos | Líquido | Δ | DD US$ | DD % | Dias pico | Dias fundo | Espera máxima |
|---|---|---|---|---|---|---|---|---|---|---|
| Sem | Gradual | 77 / 118 | 584,63 | 1.372,67 | 0,00 | 643,20 | 5,67 | 13,75 | 0,44 | 115,67 |
| Sem | Corte após 3 | 77 / 120 | 669,09 | 1.361,15 | 0,00 | 746,72 | 7,03 | 113,79 | 83,45 | 116,04 |
| 15% | Gradual | 77 / 108 | 562,45 | 1.586,22 | 213,55 | 679,27 | 5,87 | 13,75 | 0,44 | 110,21 |
| 15% | Corte após 3 | 77 / 107 | 642,14 | 1.561,76 | 200,61 | 727,91 | 6,85 | 113,42 | 83,07 | 113,42 |
| 20% | Gradual | 77 / 103 | 555,59 | 1.722,24 | 349,57 | 668,39 | 5,71 | 13,75 | 0,44 | 85,34 |
| 20% | Corte após 3 | 77 / 103 | 627,54 | 1.605,71 | 244,56 | 727,91 | 6,79 | 113,43 | 83,08 | 113,43 |
| 25% | Gradual | 77 / 90 | 520,79 | 1.691,49 | 318,82 | 668,39 | 5,71 | 13,78 | 0,47 | 85,09 |
| 25% | Corte após 3 | 77 / 90 | 586,77 | 1.648,27 | 287,12 | 707,68 | 6,44 | 113,44 | 83,09 | 113,44 |
| 30% | Gradual | 77 / 82 | 486,40 | 1.366,83 | -5,84 | 544,66 | 4,81 | 84,55 | 54,21 | 116,04 |
| 30% | Corte após 3 | 77 / 83 | 560,27 | 1.205,70 | -155,45 | 712,24 | 6,44 | 113,48 | 83,14 | ≥ 139,88 |

## Onde o filtro atuou

As contagens abaixo representam sinais após descartar propostas conflitantes e aplicar H1, antes dos limites de lote e de exposição. O filtro preservou todos os sinais de compra. Em 2026, ao elevar o limiar de 25% para 30%, o corte após três perdas perdeu US$ 621,43 de lucro na base. O resultado das vendas caiu de US$ 2.137,64 para US$ 1.495,21. O recuo percentual ficou em 6,42% nos dois casos, mas o maior prazo abaixo do pico passou de 84,7 para 116,0 dias.

| Ano | Lado | Sem | 15% | 20% | 25% | 30% |
|---|---|---|---|---|---|---|
| 2025 | BUY | 156 | 156 | 156 | 156 | 156 |
| 2025 | SELL | 174 | 163 | 145 | 125 | 103 |
| 2026 | BUY | 96 | 96 | 96 | 96 | 96 |
| 2026 | SELL | 165 | 154 | 147 | 131 | 115 |

## Recuperação e dependência dos custos com H1 de 20%

| Ano | Custos | Gestão | Pico | Fundo | Recuperação | Dias pico | Dias fundo | Maior espera | BUY líquido | SELL líquido |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | Base | Gradual | 19/01 | 07/08 | 27/10 | 280,34 | 80,83 | 280,34 | 329,33 | 1.188,50 |
| 2025 | Base | Corte após 3 | 19/01 | 29/03 | 10/10 | 264,01 | 195,85 | 264,01 | 464,94 | 1.285,40 |
| 2025 | Altos | Gradual | 19/01 | 07/08 | 30/10 | 283,70 | 84,19 | 283,70 | 208,12 | 1.094,34 |
| 2025 | Altos | Corte após 3 | 19/01 | 07/08 | 11/10 | 264,19 | 64,68 | 264,19 | 407,64 | 1.229,89 |
| 2026 | Base | Gradual | 21/11 | 04/12 | 05/12 | 13,75 | 0,44 | 83,32 | 350,70 | 2.053,71 |
| 2026 | Base | Corte após 3 | 09/02 | 11/03 | 05/05 | 85,34 | 55,00 | 85,34 | 288,59 | 2.017,09 |
| 2026 | Altos | Gradual | 21/11 | 04/12 | 05/12 | 13,75 | 0,44 | 85,34 | 13,36 | 1.708,88 |
| 2026 | Altos | Corte após 3 | 09/02 | 11/03 | 02/06 | 113,43 | 83,08 | 113,43 | -26,60 | 1.632,30 |

A recuperação do corte com 20% em 2025 levou 264 dias desde o pico. O fundo mudou de março para agosto no cenário de custos altos. Por isso o prazo a partir do fundo caiu, embora a recuperação do pico tenha ocorrido um dia depois. A retomada gradual a 20% em 2026 passou 83,32 dias no intervalo mais longo da base, ainda que a maior queda percentual tenha sido recuperada em 13,75 dias.

## Seleção e robustez

- Antes de calcular 2026, o programa salvou a escolha de 2025 para cada gestão. Como na Gen 5.10, maximizou a pior razão lucro líquido / DD em dólares entre os dois custos, exigindo pelo menos 80 operações em cada cenário e preferindo o menor limiar em empates. O controle sem filtro também concorreu. A seleção foi de 20% no corte após três e sem filtro na gradual. A hipótese direcional nasceu após o estudo anterior dos dois anos. Essa separação não torna 2026 uma amostra inédita.
- No corte após três, 15% e 20% melhoraram o lucro e o DD percentual nas quatro comparações contra o controle. O nível de 20% gerou mais lucro que 15% em todas. A vantagem de ambos sobre o controle resistiu ao excluir de todas as variantes três horários de entrada em 2025 e um em 2026, devido a lacunas nas cotações. A 25%, o ganho adicional de US$ 77,50 sobre 20% em 2026 na base veio acompanhado de US$ 371,55 a menos em 2025.
- Repetimos 10 mil sorteios pareados de blocos circulares de 7 e 28 dias. Para o corte a 20%, a faixa central de 90% da diferença de líquido contra o controle de 2026 com blocos semanais foi de +US$ 17,90 a +US$ 828,46 na base, mas de −US$ 136,81 a +US$ 640,62 sob custos altos. Os intervalos em dólares usam resultados realizados por dia e não recalculam posições.
- O CSV contém a triagem de t diário acima de 3 com pelo menos 100 operações. Nenhuma passou e o maior t foi 2,314. O teste unilateral ajustado para oito comparações por ano e custo usa diferenças de retorno diário do patrimônio e o máximo das somas padronizadas e centradas nos sorteios. Nenhuma configuração ficou abaixo de 5% nos dois tamanhos de bloco. Esses diagnósticos não eliminam o viés das pesquisas anteriores. Para uma avaliação independente, preservar a comparação entre o corte sem filtro e a variante de 20% em datas novas.

## Auditoria e reprodução

As 40 simulações somaram 7.524 operações contando repetições. Verificamos a elegibilidade por reconstrução a partir dos preços horários fechados, os limites aplicados, os custos e os saldos. Os controles sem H1 e de 20% em ambas as gestões reproduziram a Gen 5.10 nos dois anos e custos. Duas execuções produziram arquivos idênticos. Os 89 testes automatizados passaram, assim como as 96 combinações do painel. A geração dos 120 registros CSV da Gen 5.10 também foi reconferida.

O primeiro comando gera o painel sem precisar das cotações. Para repetir os cálculos, use os dados e o modelo locais do QuantLab e uma pasta nova de saída.

```powershell
python -B gen511_report.py docs/backtests/quantlab-gen511-sell.json ../QuantLab-Gen511.html
python -B gen511.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen511-replica
python -B gen510_check.py ../quantlab-results/gen511-replica
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_gen510.py tests/test_gen511.py tests/test_robustness.py --tb=short
```
