# QuantLab 5.9 · BTCUSD na Deriv · Carteira moderada

**Duas regras aumentaram o lucro líquido e reduziram o drawdown máximo em dólares e em percentual nas quatro comparações com a [Gen 5.8](quantlab-gen58-monte-carlo.md).** Foram o corte após três perdas e a retomada gradual após duas. O filtro de tendência reduziu mais as quedas percentuais, com menor lucro na maioria dos cenários. Não houve alteração na demo.

Cada carteira começa com US$ 10.000. Os períodos são independentes, de 1º de janeiro a 31 de dezembro de 2025 e de 1º de janeiro a 14 de dezembro de 2026, inclusive, em UTC. A amostra de 2026 não foi anualizada.

## Regras testadas isoladamente

| Variante | Regra |
|---|---|
| Gen 5.8 | Moderada original com risco máximo de 2% por entrada, exposição bruta de 50% do saldo e até duas posições. |
| Só risco · 2 | Após duas perdas seguidas, risco de 1% por entrada sem mudar a exposição. |
| Corte · 2 | Após duas perdas seguidas, risco de 1% e teto de 25%. |
| Corte · 3 | Após três perdas seguidas, risco de 1% e teto de 25%. |
| Proteção por DD | Com recuo do saldo realizado de 3% a menos de 6% desde o pico, risco de 1,5% e teto de 37,5%. A partir de 6%, risco de 1% e teto de 25%. |
| Tendência H1 | Exige que o deslocamento absoluto das últimas 24 horas represente ao menos 25% da soma das variações absolutas entre fechamentos H1. Aceita ambas as direções e exige histórico completo. |
| Pausa 12h | Suspende entradas por 12 horas após cada grupo de três perdas consecutivas. |
| Pausa 24h | Suspende entradas por 24 horas após cada grupo de três perdas consecutivas. |
| Pausa 48h | Suspende entradas por 48 horas após cada grupo de três perdas consecutivas. |
| Retomada gradual | Após duas perdas seguidas, risco de 1% e teto de 25%. A primeira vitória leva a 1,5% e 37,5%, a segunda a 2% e 50%. Nova perda durante a recuperação volta a 1% e 25%. Um empate mantém o nível reduzido. |

Cada simulação reinicia com o orçamento da referência. Nos cortes simples, uma saída não negativa restaura o orçamento total. Para isolar a progressão da retomada, o controle direto é o corte após duas perdas. As pausas começam ao fim da vela da terceira saída negativa e zeram o contador. O relógio corre mesmo sem sinais. Não há fechamento forçado de posições em andamento.

Cada decisão considera apenas saídas já concluídas, ordenadas por vela e depois por horário de entrada em caso de empate. A ordem exata dentro da vela é desconhecida. O saldo é atualizado com o resultado líquido de cada saída. A proteção por DD usa o pico de saldo realizado. A medição de DD nos resultados usa o patrimônio com as posições abertas.

## Leitura dos resultados

- **Retomada gradual.** Nos custos de referência, a série de oito perdas continuou existindo, mas o prejuízo dessa série passou de US$ 386,35 para US$ 192,54 em 2025 e de US$ 646,63 para US$ 307,96 em 2026. A carteira teve sete e nove meses positivos, respectivamente, contra seis e oito da referência.
- **Velocidade da retomada.** Com o mesmo corte inicial de duas perdas, a volta gradual teve DD percentual menor nos quatro cenários. Em relação à volta imediata, ela ganhou cerca de US$ 107 a mais em 2025 e US$ 35 a menos em 2026 na base. Com custos altos, a diferença foi de +US$ 181 e −US$ 110. O corte inicial explica parte importante da proteção.
- **Tempo de recuperação.** Mesmo com a retomada gradual, a maior espera na base foi de 280 dias em 2025 e 113 dias em 2026. Em 2026 com custos altos, a queda de maior percentual dessa estratégia se recuperou em 13,75 dias desde o pico, mas outra queda levou 115,67 dias.
- **Concentração.** Ao subtrair os resultados realizados de outubro e novembro de 2025, mantendo os lotes históricos, sobram −US$ 263,25 para a Gen 5.8, −US$ 123,46 para a retomada e −US$ 105,07 para o corte após três. Só o filtro H1 ficou positivo nessa conta na base (+US$ 144,43). Com custos altos, o filtro ficou em −US$ 1,91. Trata-se de uma decomposição contábil.
- **Outros ajustes.** A pausa de 12h teve o maior lucro em 2025, porém perdeu para a referência em 2026. A proteção pelo saldo reduziu o DD em ambos os períodos, mas reduziu o lucro em todas as comparações. Reduzir apenas o risco por ordem deixou o teto de exposição inalterado e piorou o DD de 2025.

## Comparação completa

Custos e líquido em US$. Os custos já foram descontados. As colunas de dias contam do pico e do fundo até recuperar o maior recuo percentual. A maior espera considera todas as quedas. Os maiores recuos em dólares e em percentual podem pertencer a episódios diferentes. Todos os episódios de maior percentual e maior espera foram recuperados dentro dos respectivos períodos. As carteiras ainda podem terminar abaixo de um pico mais recente.

### 2025 · Referência

| Variante | Operações | Custos | Líquido | DD US$ | DD % | Dias pico | Dias fundo | Maior espera | Meses + | Perdas seguidas |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.8 | 217 | 253,23 | 1.447,28 | 959,63 | 9,23 | 283,31 | 83,80 | 283,31 | 6 | 8 |
| Só risco · 2 | 218 | 252,15 | 1.416,92 | 989,99 | 9,52 | 283,63 | 84,12 | 283,63 | 6 | 8 |
| Corte · 2 | 218 | 227,99 | 1.447,13 | 891,13 | 8,57 | 282,17 | 81,39 | 282,17 | 6 | 8 |
| Corte · 3 | 217 | 243,24 | 1.611,35 | 827,71 | 7,96 | 269,88 | 70,38 | 269,88 | 6 | 8 |
| Proteção por DD | 218 | 179,71 | 1.323,04 | 814,12 | 7,83 | 283,84 | 84,33 | 283,84 | 5 | 8 |
| Tendência H1 | 112 | 121,46 | 1.374,84 | 478,06 | 4,62 | 249,68 | 58,47 | 249,68 | 7 | 5 |
| Pausa 12h | 211 | 254,79 | 1.691,51 | 789,51 | 7,59 | 264,06 | 64,55 | 264,06 | 6 | 7 |
| Pausa 24h | 203 | 231,48 | 1.521,38 | 971,66 | 9,34 | 282,15 | 82,64 | 282,15 | 6 | 8 |
| Pausa 48h | 198 | 228,59 | 1.652,71 | 862,39 | 8,29 | 264,19 | 64,68 | 264,19 | 7 | 8 |
| Retomada gradual | 217 | 208,17 | 1.554,28 | 835,71 | 8,03 | 280,37 | 80,85 | 280,37 | 7 | 8 |

### 2026 · Referência

| Variante | Operações | Custos | Líquido | DD US$ | DD % | Dias pico | Dias fundo | Maior espera | Meses + | Perdas seguidas |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.8 | 196 | 279,29 | 1.750,64 | 964,33 | 8,88 | 113,79 | 83,45 | 113,79 | 8 | 8 |
| Só risco · 2 | 200 | 280,04 | 1.841,07 | 897,30 | 8,27 | 113,48 | 83,14 | 113,48 | 8 | 8 |
| Corte · 2 | 200 | 258,07 | 1.938,69 | 637,74 | 5,90 | 113,48 | 83,14 | 113,48 | 8 | 8 |
| Corte · 3 | 199 | 273,77 | 1.890,38 | 741,48 | 6,86 | 113,43 | 83,08 | 113,43 | 8 | 8 |
| Proteção por DD | 196 | 241,21 | 1.353,85 | 793,74 | 7,31 | 116,62 | 86,28 | 116,62 | 8 | 8 |
| Tendência H1 | 118 | 150,17 | 1.607,71 | 599,79 | 5,15 | 13,75 | 0,44 | 104,32 | 7 | 4 |
| Pausa 12h | 194 | 276,36 | 1.650,94 | 964,33 | 8,88 | 113,79 | 83,45 | 115,68 | 8 | 8 |
| Pausa 24h | 188 | 271,80 | 1.732,86 | 964,33 | 8,88 | 114,52 | 84,18 | 114,52 | 8 | 8 |
| Pausa 48h | 176 | 252,84 | 1.328,67 | 936,38 | 9,11 | 114,90 | 84,55 | 114,90 | 8 | 8 |
| Retomada gradual | 197 | 234,48 | 1.904,02 | 653,78 | 5,60 | 113,38 | 83,03 | 113,38 | 9 | 8 |

### 2025 · Custos altos

| Variante | Operações | Custos | Líquido | DD US$ | DD % | Dias pico | Dias fundo | Maior espera | Meses + | Perdas seguidas |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.8 | 218 | 582,40 | 1.296,50 | 1.063,20 | 10,24 | 288,81 | 89,30 | 288,81 | 6 | 8 |
| Só risco · 2 | 220 | 571,27 | 1.230,57 | 1.130,44 | 10,88 | 288,88 | 89,38 | 288,88 | 6 | 8 |
| Corte · 2 | 218 | 511,64 | 1.285,63 | 994,22 | 9,57 | 283,84 | 83,06 | 283,84 | 6 | 8 |
| Corte · 3 | 218 | 554,65 | 1.476,61 | 934,56 | 9,00 | 283,31 | 83,80 | 283,31 | 6 | 8 |
| Proteção por DD | 218 | 408,00 | 1.106,36 | 867,24 | 8,35 | 298,41 | 98,90 | 298,41 | 5 | 8 |
| Tendência H1 | 113 | 286,83 | 1.201,26 | 579,39 | 5,61 | 265,84 | 74,64 | 265,84 | 6 | 5 |
| Pausa 12h | 211 | 576,78 | 1.604,24 | 906,68 | 8,73 | 280,35 | 80,84 | 280,35 | 6 | 7 |
| Pausa 24h | 204 | 541,25 | 1.523,60 | 963,48 | 9,28 | 283,31 | 83,80 | 283,31 | 6 | 8 |
| Pausa 48h | 195 | 523,01 | 1.493,88 | 979,38 | 9,43 | 283,31 | 83,80 | 283,31 | 7 | 8 |
| Retomada gradual | 219 | 470,75 | 1.466,62 | 906,09 | 8,72 | 283,62 | 84,11 | 283,62 | 7 | 8 |

### 2026 · Custos altos

| Variante | Operações | Custos | Líquido | DD US$ | DD % | Dias pico | Dias fundo | Maior espera | Meses + | Perdas seguidas |
|---|---|---|---|---|---|---|---|---|---|---|
| Gen 5.8 | 197 | 703,60 | 1.186,31 | 949,61 | 8,90 | 114,92 | 84,57 | 115,68 | 8 | 8 |
| Só risco · 2 | 198 | 705,65 | 1.275,64 | 898,65 | 8,42 | 114,52 | 84,18 | 115,68 | 8 | 8 |
| Corte · 2 | 196 | 636,82 | 1.482,80 | 635,71 | 6,00 | 113,44 | 83,09 | 115,68 | 7 | 8 |
| Corte · 3 | 197 | 669,09 | 1.361,15 | 746,72 | 7,03 | 113,79 | 83,45 | 116,04 | 7 | 8 |
| Proteção por DD | 198 | 613,83 | 907,04 | 793,23 | 7,44 | 116,62 | 86,28 | 116,62 | 8 | 8 |
| Tendência H1 | 117 | 414,25 | 1.193,53 | 625,30 | 5,59 | 91,03 | 7,60 | 105,25 | 7 | 5 |
| Pausa 12h | 194 | 693,91 | 1.109,04 | 949,61 | 8,90 | 114,92 | 84,57 | 116,04 | 8 | 8 |
| Pausa 24h | 188 | 672,67 | 1.135,71 | 949,61 | 8,90 | 115,30 | 84,96 | 115,69 | 8 | 8 |
| Pausa 48h | 176 | 604,76 | 670,69 | 979,74 | 9,67 | 149,45 | 86,28 | 149,45 | 8 | 8 |
| Retomada gradual | 195 | 584,63 | 1.372,67 | 643,20 | 5,67 | 13,75 | 0,44 | 115,67 | 8 | 8 |

## Estabilidade da comparação

As faixas abaixo mostram os percentis 5 e 95 da diferença de lucro líquido contra a Gen 5.8. Cada cenário usa 10 mil sorteios pareados de blocos circulares de 7 ou 28 dias, com reposição, mesmo horizonte e mesmos dias nas duas carteiras. A unidade é o resultado diário realizado em US$. O cálculo preserva os lotes observados, sem recalcular sinais a cada sorteio. Uma faixa que atravessa zero admite a inversão da vantagem. O último campo repete a diferença após excluir de todas as variantes as entradas afetadas por lacunas de cotação, recalculando posições e orçamentos. Foram três horários em 2025 e um em 2026.

As faixas do corte após três perdas e da retomada gradual cruzaram zero nos dois anos e custos. A vantagem no histórico continuou após a exclusão das lacunas. A amostra já serviu para pesquisas anteriores e a comparação de nove variantes aumenta o risco de seleção por acaso. O próximo teste deve congelar parâmetros e usar datas novas.

### 2025

| Custos | Variante | Δ líquido | Faixa 7 dias | Faixa 28 dias | Δ sem lacunas |
|---|---|---|---|---|---|
| Base | Só risco · 2 | -30,35 | -126,55 a 53,92 | -116,22 a 36,78 | -54,51 |
| Base | Corte · 2 | -0,15 | -361,06 a 384,25 | -397,27 a 458,32 | -35,09 |
| Base | Corte · 3 | 164,07 | -58,22 a 442,24 | -30,97 a 426,69 | 143,11 |
| Base | Proteção por DD | -124,24 | -529,21 a 283,53 | -497,81 a 181,03 | -186,52 |
| Base | Tendência H1 | -72,44 | -996,59 a 844,78 | -949,18 a 856,66 | -133,48 |
| Base | Pausa 12h | 244,23 | 57,77 a 449,68 | 67,79 a 436,95 | 238,64 |
| Base | Pausa 24h | 74,11 | -235,64 a 390,29 | -111,33 a 278,16 | 146,01 |
| Base | Pausa 48h | 205,43 | -139,51 a 560,59 | -20,30 a 443,45 | 231,78 |
| Base | Retomada gradual | 107,01 | -274,74 a 513,23 | -269,61 a 543,43 | 80,12 |
| Altos | Só risco · 2 | -65,93 | -179,72 a 37,67 | -169,72 a 29,50 | -91,37 |
| Altos | Corte · 2 | -10,87 | -369,32 a 370,50 | -381,88 a 417,89 | -0,34 |
| Altos | Corte · 3 | 180,11 | -43,07 a 458,54 | -9,12 a 426,97 | 189,52 |
| Altos | Proteção por DD | -190,14 | -649,25 a 272,61 | -666,04 a 207,24 | -215,62 |
| Altos | Tendência H1 | -95,24 | -1.021,25 a 832,63 | -1.014,66 a 846,18 | -129,44 |
| Altos | Pausa 12h | 307,74 | 108,61 a 522,80 | 141,54 a 493,84 | 288,36 |
| Altos | Pausa 24h | 227,11 | -71,10 a 537,27 | 36,38 a 435,15 | 137,61 |
| Altos | Pausa 48h | 197,38 | -133,69 a 546,41 | -9,85 a 423,69 | 191,83 |
| Altos | Retomada gradual | 170,12 | -213,91 a 572,37 | -195,45 a 584,73 | 183,24 |

### 2026

| Custos | Variante | Δ líquido | Faixa 7 dias | Faixa 28 dias | Δ sem lacunas |
|---|---|---|---|---|---|
| Base | Só risco · 2 | 90,43 | 13,11 a 177,48 | 14,22 a 182,14 | 93,14 |
| Base | Corte · 2 | 188,04 | -217,43 a 626,31 | -272,50 a 715,86 | 191,61 |
| Base | Corte · 3 | 139,73 | -190,27 a 505,66 | -193,36 a 537,74 | 143,30 |
| Base | Proteção por DD | -396,79 | -776,58 a -32,91 | -801,79 a -15,11 | -411,43 |
| Base | Tendência H1 | -142,94 | -1.190,94 a 925,48 | -1.381,43 a 1.181,99 | -133,58 |
| Base | Pausa 12h | -99,71 | -275,30 a 1,50 | -276,73 a 1,31 | -90,35 |
| Base | Pausa 24h | -17,78 | -188,60 a 135,04 | -188,05 a 140,88 | -8,43 |
| Base | Pausa 48h | -421,97 | -1.599,60 a 406,26 | -1.548,48 a 462,92 | -412,62 |
| Base | Retomada gradual | 153,38 | -243,58 a 583,99 | -289,11 a 668,02 | 161,91 |
| Altos | Só risco · 2 | 89,33 | 24,08 a 168,58 | 22,65 a 171,12 | 89,33 |
| Altos | Corte · 2 | 296,49 | -90,84 a 725,91 | -157,94 a 823,28 | 299,30 |
| Altos | Corte · 3 | 174,84 | -180,78 a 573,23 | -196,64 a 614,59 | 177,65 |
| Altos | Proteção por DD | -279,26 | -637,50 a 58,02 | -610,08 a 39,57 | -270,68 |
| Altos | Tendência H1 | 7,23 | -1.012,18 a 1.053,26 | -1.228,01 a 1.310,10 | 13,96 |
| Altos | Pausa 12h | -77,27 | -204,48 a 25,36 | -208,39 a 25,74 | -70,53 |
| Altos | Pausa 24h | -50,59 | -202,18 a 88,73 | -192,06 a 79,92 | -43,86 |
| Altos | Pausa 48h | -515,62 | -1.663,45 a 270,85 | -1.617,38 a 283,49 | -508,88 |
| Altos | Retomada gradual | 186,36 | -191,75 a 604,28 | -253,73 a 688,72 | 193,74 |

## Execução e auditoria

- Mantivemos o XGBoost congelado nas compras de até 24 horas e o rompimento técnico nas vendas de até 12 horas. Os sinais usam H1 fechado. O stop inicial usa 2 ATR e o alvo 3 ATR. O trailing das vendas ativa em 0,50R e segue a 0,25R a partir da próxima barra M15. Sinais conflitantes simultâneos são descartados. As posições compartilham exposição bruta sem compensar sentidos opostos.
- Spread da barra anterior, comissão zero e derrapagem a mercado de US$ 0,002 por BTC na base. No cenário alto, spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 por BTC e comissão total de US$ 6 por lote. Swap estimado de −17,59% ao ano com divisor 360, às 22h UTC, triplo na segunda. As despesas alteram o saldo, o lote e a sequência de operações.
- A queda patrimonial inclui marcações na abertura e no fechamento M15, com execuções sincronizadas. As datas de recuperação são aproximadas e o DD intrabar pode ser maior. A curva do painel usa apenas fechamentos diários.
- Foram 40 simulações principais e 7.783 operações auditadas, contando repetições. Os quatro controles reproduziram as operações da Gen 5.7 e o histórico completo da moderada da Gen 5.8. Os hashes dos extratos coincidiram em duas execuções. Foram aprovados 78 testes e 72 combinações dos seletores do painel.

## Reprodução

O painel pode ser gerado apenas com o [JSON do estudo](quantlab-gen59-moderada.json). Os cálculos exigem os arquivos históricos locais, o modelo e o ambiente Python do QuantLab. Use um novo diretório de saída.

```powershell
python -B gen59_report.py docs/backtests/quantlab-gen59-moderada.json ../QuantLab-Gen59.html
python -B gen59.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen51-btc/24-BUY-XGB.json ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz ../quantlab-results/gen59-replica
python -B -m pytest -q -p no:cacheprovider tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_gen57.py tests/test_gen58.py tests/test_gen59.py tests/test_robustness.py --tb=short
```
