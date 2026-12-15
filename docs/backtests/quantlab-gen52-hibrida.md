# QuantLab 5.2 · BTCUSD na Deriv

**Conclusão** — Em 2026, com gestão M15, o trailing foi o melhor dos quatro em lucro líquido nos dois cenários de custos. Na gestão H1 do mesmo período, ficou em último e a parcial liderou. A seleção formal com dados de 2025 H1 ficou em **CASH**. O estudo é retrospectivo e a conta demo permaneceu como estava.

## Carteira híbrida em 2026

De 1º de janeiro a 14 de dezembro, inclusive, em UTC. Capital inicial de US$ 10.000 por simulação. O drawdown (DD) é o maior recuo do patrimônio a partir de um pico anterior. Todos os valores monetários estão em USD. As despesas já foram deduzidas do resultado.

| Saída M15 | Operações | Custos | Líquido | DD | Operações sob estresse | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 171 | 110,21 | 371,84 | 243,93 | 172 | 237,66 | 174,54 | 282,25 |
| Breakeven | 172 | 106,61 | 395,48 | 217,66 | 173 | 235,36 | 189,71 | 269,29 |
| Trailing | 174 | 97,64 | 426,60 | 217,66 | 175 | 231,24 | 244,17 | 245,57 |
| Parcial | 171 | 98,63 | 390,33 | 246,96 | 172 | 227,86 | 208,01 | 249,54 |

O swap pago caiu de US$ 99,65 para US$ 86,84 com o trailing. O trailing acrescentou US$ 54,76 e reduziu o DD em US$ 26,27 no cenário base. Sob estresse, o ganho relativo foi US$ 69,63 e a queda do DD foi US$ 36,68. O breakeven empatou em DD no cenário base. A parcial aumentou o DD base em US$ 3,03.

### De onde veio a diferença

- Com o trailing, 98 vendas somaram US$ 325,90, contra US$ 212,02 em 96 vendas originais. As 76 compras somaram US$ 100,71, contra US$ 159,82 em 75 compras originais. Totais arredondados separadamente.
- Nas 170 entradas comuns, a diferença foi de +US$ 61,52, já incluindo o efeito do tamanho de posição. Quatro operações adicionais e uma que deixou de ocorrer tiveram efeito líquido de −US$ 6,76. A saída libera capital e pode alterar as entradas seguintes.
- Tanto o breakeven como o trailing moveram o stop em 46 operações. O novo stop encerrou 10 e 21 posições, respectivamente. A parcial dividiu 74 posições. Outras sete chegaram a 1R com o lote mínimo indivisível.
- A faixa central de 90% da diferença de lucro do trailing contra a original, reamostrando os mesmos blocos de dias, foi de −US$ 96,31 a +US$ 211,47 na base e −US$ 78,47 a +US$ 223,80 sob estresse. Ambas admitem piora.

## Quanto o ano e a frequência mudam o resultado

Cada célula mostra **lucro líquido / DD máximo**, em USD. A frequência muda tanto a atualização do stop quanto a precisão com que a simulação identifica as execuções. Os sinais permanecem os mesmos.

| Período e custos | Original | Breakeven | Trailing | Parcial |
|---|---:|---:|---:|---:|
| 2025 M15 base | 548,90 / 334,07 | 571,57 / 338,52 | 495,68 / 342,42 | 532,63 / 309,14 |
| 2025 M15 altos | 411,66 / 390,47 | 414,21 / 398,28 | 370,24 / 381,94 | 397,46 / 379,42 |
| 2025 H1 base | 549,10 / 332,93 | 558,76 / 316,96 | 494,99 / 342,45 | 532,84 / 308,00 |
| 2025 H1 altos | 412,36 / 388,83 | 448,70 / 372,70 | 375,79 / 388,99 | 398,16 / 377,79 |
| 2026 H1 base | 387,91 / 243,93 | 364,25 / 243,93 | 356,23 / 243,93 | 404,61 / 219,94 |
| 2026 H1 altos | 190,43 / 264,24 | 172,13 / 268,49 | 161,94 / 274,28 | 222,11 / 222,52 |

Em M15, o breakeven foi a única mudança que aumentou o lucro nos dois anos e nos dois cenários de custos. Em 2025 sob estresse, o ganho adicional foi de apenas US$ 2,55 e o DD aumentou US$ 7,81. O trailing perdeu US$ 53,22 frente à original em 2025 na base. Uma hipótese para um próximo período é testar o trailing apenas nas vendas, preservando as compras originais.

A série M15 de 2025 foi obtida depois do estudo principal para conferir a frequência, sem refazer a seleção. Inclui 31/12/2024 como aquecimento. Todas as 8.781 aberturas horárias em comum e as 526 velas M15 sobrepostas coincidiram com o arquivo anterior. A grade adicional tem 17 intervalos ausentes.

### Sensibilidade às lacunas

Em 2025 M15, uma a duas posições por variante atravessaram lacunas. Em 2026 M15, isso ocorreu com uma posição da original e da parcial. Sem cotações nesses intervalos, não é possível verificar toques de stop ou alvo. Em H1, nenhuma posição atravessou lacunas.

Para verificar o impacto, retirei de todos os extratos as entradas cujo horário coincidiu com uma operação afetada em qualquer variante do mesmo ano, mantendo os outros lotes e horários. É uma verificação contábil, sem simular novas entradas nesses horários.

- **2026** — Excluindo um horário, o trailing ainda liderou na base (US$ 415,79 contra US$ 367,16 da original) e sob estresse (US$ 237,03 contra US$ 172,01).
- **2025** — Excluindo três horários, o breakeven ficou acima da original na base (US$ 584,52 contra US$ 577,81), mas abaixo sob estresse (US$ 427,80 contra US$ 441,39). A vantagem observada com custos altos é frágil.

## Como foi feito

- Sinais em H1 com velas fechadas e execução com a defasagem de uma hora da [Gen 5.1](quantlab-gen51-deriv.md). BUY por tendência H4 com XGBoost congelado, expectativa calibrada sob estresse de pelo menos US$ 1 e limite de 24 horas. SELL por rompimento técnico sem filtro de IA e limite de 12 horas. O modelo foi treinado em 2022–2023 e calibrado em 2024.
- Uma posição por vez, saldo compartilhado e descarte de sinais simultâneos conflitantes. Risco orçado de 0,3% do saldo com exposição limitada a 25%. O stop inicial fica a 2 ATR da entrada (1R) e o alvo a 3 ATR (1,5R). A referência mantém stop e alvo até o limite de tempo.
- Cada alternativa modifica apenas a saída original. Breakeven e trailing exigem fechamento favorável de pelo menos 1R. O novo stop só vale na barra seguinte e nunca recua. O breakeven inclui comissão, derrapagem estimada de saída e swap já acumulado. Um salto de preço ainda pode causar prejuízo. O trailing acompanha o fechamento mais favorável a 0,5R.
- Na parcial, uma ordem limite realiza até 50% ao tocar 1R, arredondando o volume para baixo em passos de 0,01. O restante preserva o stop, o alvo e o prazo. Se a ordem dos toques for desconhecida, o simulador prioriza o stop, respeitando níveis já cruzados na abertura.
- Spread da barra fechada anterior. Na base a derrapagem a mercado é US$ 0,002 por BTC e não há comissão. Sob estresse o spread mínimo é US$ 25 por BTC, a derrapagem a mercado é US$ 2 por BTC e a comissão é US$ 6 por lote completo de ida e volta. Swap aproximado de −17,59% ao ano, divisor 360, às 22h UTC, triplo na segunda. Os custos simulados podem alterar o lote e as operações seguintes.
- O DD considera aberturas, fechamentos e execuções, incluindo lucro ou perda flutuante. Sem ticks, o pior recuo intrabar pode ser maior. O gráfico diário utiliza apenas realizações.
- A validação H1 de 2025 exigiu 30 operações, ausência de lacunas durante as posições, DD até US$ 500, lucro e percentil 5 positivos nos dois cenários. As alternativas também precisaram superar a original no percentil 5 da diferença pareada. Foram 10 mil reamostragens por blocos de dois dias. Nenhuma passou. Os anos já haviam sido examinados na escolha das entradas. Uma confirmação independente exige dados novos.

## Reprodução local

O [JSON agregado](quantlab-gen52-hibrida.json) permite recriar o painel sem as velas, o modelo ou os extratos. Os arquivos de entrada e os extratos ficam fora do Git. Para executar o estudo completo, use o ambiente Python da Gen 5.1 e uma pasta de saída nova.

```powershell
python -B gen52_report.py docs/backtests/quantlab-gen52-hibrida.json ../QuantLab-Gen52.html

$archive = "../oracle-backtest-data/gen5-btcusd-20261215.json.gz"
$model = "../quantlab-results/gen51-btc/24-BUY-XGB.json"
$out = "../quantlab-results/gen52-replica"
python -B gen52.py $archive $model $out
python -B gen52.py $archive $model ../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz $out
python -B gen52_report.py $out
python -B -m pytest -q tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_robustness.py
```
