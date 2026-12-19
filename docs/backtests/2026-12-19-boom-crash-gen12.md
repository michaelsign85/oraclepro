# Boom 500 e Crash 500 · Gen 1.2 · Captura dos picos

**Decisão de 19/12/2026 — nenhuma candidata para ativação.** Todas perderam na validação, inclusive com desvio de execução zerado. O experimento foi local. A demo e o QuantLab permaneceram sem alterações.

## Desenho

A referência é a regra F da [Gen 1.1](2026-12-19-boom-crash-gen11.md). A compra de Boom exige último M1 em queda. A venda de Crash exige último M1 em alta. A entrada ocorre de 1 a 5 segundos após o fechamento, com uma posição por ativo em cada simulação, lote 1,00, alvo e corte virtual de US$ 2. A saída ocorre no tick seguinte ao primeiro salto favorável acima de 0,02, alvo, corte ou prazo. O stop da corretora respeita a distância mínima e usa a primeira cotação que o cruza. Após cada saída há pausa de uma hora. O dia termina após duas perdas ou dez operações. Indicadores diários com aquecimento mínimo de 30 minutos, inclusive após lacunas maiores que dez segundos.

Cada filtro A–E foi aplicado sozinho à entrada de referência com prazo de sete minutos. A alternativa F preservou a entrada original e alterou apenas o prazo.

| Regra | Boom 500 · BUY | Crash 500 · SELL |
|---|---|---|
| A · suporte ou resistência | Fechamento a até 0,25 ATR da mínima das 20 velas anteriores | A até 0,25 ATR da máxima anterior de 20 velas |
| B · exaustão | RSI(14) ≤ 30 | RSI(14) ≥ 70 |
| C · Bollinger | Fechamento na banda inferior ou abaixo | Fechamento na banda superior ou acima |
| D · distância da EMA50 | Pelo menos 1,5 ATR abaixo | Pelo menos 1,5 ATR acima |
| E · divergência | Novo menor fechamento em relação aos 10 anteriores e momentum de 5 velas maior do que no mínimo anterior | Novo maior fechamento e momentum menor do que no máximo anterior |
| F2 a F10 · prazo | De 2 a 10 minutos, passo de um minuto | Mesma grade |

Bollinger usa média de 20 fechamentos e dois desvios padrão populacionais. ATR e RSI usam suavização exponencial com fator 1/14. A EMA50 exige pelo menos 50 fechamentos. Os sinais usam velas encerradas, sem confirmação por barras futuras.

## Comparação

- Amostra principal de 04/07 a 13/12/2026, com 24 fins de semana já avaliados na Gen 1.1 e 8.089.957 ticks.
- Validação separada de 17/01 a 03/05/2026, com 16 fins de semana inéditos e 5.396.594 ticks. É uma validação retrospectiva em datas anteriores. Os oito fins de semana de maio e junho usados para treinar a IA anterior ficaram de fora. Não houve treino nesta geração.
- Fuso UTC−4. Cada simulação opera separadamente. Não somar as linhas. O drawdown (DD) é a maior queda do saldo realizado desde um pico. O DD total acompanha a série em ordem cronológica nos 40 fins de semana e exclui perdas flutuantes.
- Mantivemos os spreads medianos medidos na demo em 19/12 e o desvio estimado de 0,002 por lado. Custo de ida e volta por lote de US$ 0,543 no Boom e US$ 0,331 no Crash. Comissão separada zero, sem swap nos cenários principais. Faltam preços de execução reais de cada operação histórica. Os resultados são simulações em US$. O arquivo inclui também desvio zero e estresse com spread 1,5 vez maior e desvio de 0,008 por lado.

### Boom 500

| Regra | N principal | Líq. principal | DD principal | N validação | Líq. validação | DD validação | Custos totais | Líq. total | DD total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 123 | −96,51 | 97,96 | 76 | −69,74 | 70,83 | 108,06 | −166,25 | 167,70 |
| B | 122 | −48,98 | 74,07 | 80 | −70,74 | 70,74 | 109,69 | −119,72 | 144,81 |
| C | 124 | 7,49 | 47,72 | 75 | −54,70 | 61,75 | 108,06 | −47,22 | 76,73 |
| D | 126 | −15,47 | 36,00 | 83 | −42,17 | 55,24 | 113,49 | −57,64 | 87,16 |
| E | 124 | −85,38 | 92,28 | 80 | −59,34 | 75,01 | 110,77 | −144,72 | 154,91 |
| F2 | 118 | −31,11 | 57,50 | 74 | −72,76 | 72,76 | 104,26 | −103,87 | 107,80 |
| F3 | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |
| F4 | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |
| F5 | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |
| F6 | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |
| F7 · referência | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |
| F8 | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |
| F9 | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |
| F10 | 123 | −24,36 | 56,63 | 74 | −83,60 | 83,60 | 106,97 | −107,97 | 111,78 |

### Crash 500

| Regra | N principal | Líq. principal | DD principal | N validação | Líq. validação | DD validação | Custos totais | Líq. total | DD total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 146 | −52,47 | 57,98 | 92 | −31,26 | 37,00 | 78,78 | −83,73 | 94,98 |
| B | 132 | −83,68 | 84,93 | 105 | −17,02 | 30,74 | 78,45 | −100,70 | 104,65 |
| C | 131 | −49,99 | 56,35 | 88 | −15,15 | 25,03 | 72,49 | −65,14 | 72,29 |
| D | 142 | −46,54 | 48,59 | 90 | −52,81 | 60,66 | 76,79 | −99,35 | 104,77 |
| E | 132 | −77,95 | 82,85 | 96 | −37,43 | 45,56 | 75,47 | −115,39 | 122,65 |
| F2 | 119 | −31,67 | 37,89 | 80 | −35,78 | 36,26 | 65,87 | −67,45 | 70,93 |
| F3 | 122 | −57,57 | 63,49 | 89 | −24,11 | 32,68 | 69,84 | −81,68 | 95,71 |
| F4 | 125 | −75,24 | 76,00 | 94 | −38,14 | 41,17 | 72,49 | −113,37 | 117,17 |
| F5 | 129 | −77,24 | 82,00 | 97 | −37,72 | 43,81 | 74,81 | −114,96 | 117,58 |
| F6 | 129 | −78,25 | 83,01 | 97 | −37,85 | 43,94 | 74,81 | −116,10 | 118,72 |
| F7 · referência | 129 | −78,25 | 83,01 | 97 | −37,85 | 43,94 | 74,81 | −116,10 | 118,72 |
| F8 | 129 | −78,25 | 83,01 | 97 | −37,85 | 43,94 | 74,81 | −116,10 | 118,72 |
| F9 | 129 | −78,25 | 83,01 | 97 | −37,85 | 43,94 | 74,81 | −116,10 | 118,72 |
| F10 | 129 | −78,25 | 83,01 | 97 | −37,85 | 43,94 | 74,81 | −116,10 | 118,72 |

## Interpretação

- **Bollinger no Boom.** Os três blocos principais de oito fins de semana ganharam US$ 2,94, US$ 3,58 e US$ 0,98, com arredondamento individual. Retirando o melhor fim de semana, o agregado principal cai de +US$ 7,49 para −US$ 14,15. O acerto caiu de 29,0% para 17,3% na validação, que já perdeu US$ 13,98 antes de custos. Na série completa, US$ 60,84 brutos não cobriram US$ 108,06 em custos.
- **Bollinger no Crash.** US$ 7,35 brutos e US$ 72,49 em custos nos 40 fins de semana. Duas operações atravessaram lacunas superiores a dez segundos e perderam juntas US$ 4,03. Mesmo excluindo seus resultados, a perda continuaria acima de US$ 61. Ambas foram preservadas.
- **Prazos.** No Boom, as saídas da referência ocorreram em até 173 segundos e de F3 a F10 os registros foram idênticos. No Crash, o máximo foi 333,02 segundos e de F6 a F10 os registros foram idênticos. No Crash, F2 teve DD menor que C, mas perdeu mais no total.
- **Custos.** A regra C acumulou −US$ 46,66 no Boom e −US$ 64,48 no Crash sem desvio de execução. No estresse, perdeu US$ 84,81 e US$ 104,27 respectivamente. Os custos de entrada e saída afetam os momentos das saídas e as próximas oportunidades.
- F7 reproduziu contagens, custos, resultado, DD e saltos da Gen 1.1 nos três blocos principais, em ambos os índices e nos três cenários de custo. Os prazos repetidos representam as mesmas operações e não são evidências independentes.

## Reprodução

[Simulador](boom_crash_gen12.py) · [504 linhas por cenário e período](2026-12-19-boom-crash-gen12.csv) · [sinais elegíveis por dia](2026-12-19-boom-crash-gen12-signals.csv) · [testes](../../tests/test_boom_crash_gen12.py)

Usar os arquivos da Gen 1.1 e o arquivo privado adicional `../oracle-backtest-data/boom-crash-gen1/holdout-gen12.txt` (SHA-256 `b4547cdf5db5d14d5233ac6e73783eae4d2bcbace935427da0a4bf19795b968a`). O detalhamento por ordem fica em `gen12-trades.csv` na mesma pasta. O CSV agregado inclui três blocos de oito fins de semana da amostra principal, o agregado principal, a validação e o total. Esses recortes se sobrepõem.

```powershell
$env:PYTHONPATH = (Resolve-Path ../oracle-backtest-data/ouro-models-libs).Path
python -B docs/backtests/boom_crash_gen12.py
python -B -m pytest -q tests/test_boom_crash_gen1.py tests/test_boom_crash_gen11.py tests/test_boom_crash_gen12.py
```
