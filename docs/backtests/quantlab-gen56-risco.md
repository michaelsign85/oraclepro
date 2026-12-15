# QuantLab 5.6 · BTCUSD na Deriv

**O teto de 25% limitou o tamanho das posições.** O risco configurado de 1,50% liderou em lucro em 2026 e empatou na liderança em 2025, mas o benefício de 1,50% frente a 2% em 2026 veio de um único lote diferente. O teto de exposição de 75% com risco de 0,30% aumentou o lucro nos quatro cenários sem mudar os horários de entrada da referência e com menos drawdown que o risco de 1,50%. Não houve alteração na demo.

## Desenho

Cada simulação parte de US$ 10.000. O ano de 2025 é completo e 2026 vai até 14 de dezembro inclusive, em UTC. As datas não são compostas entre anos. A referência é a alternativa 0,50R / 0,25R da [Gen 5.5](quantlab-gen55-trailing.md) com gestão e execução em M15. Mantivemos a compra XGBoost com limite de 24 h e a venda por rompimento técnico com limite de 12 h. Os sinais são H1, o stop inicial é 2 ATR (1R) e o alvo é 1,5R. O trailing da venda só avança depois de uma vela fechada e o ajuste vale a partir da próxima barra.

A referência usa uma posição, risco de 0,30% por entrada e teto de exposição de 25%. Cada linha abaixo muda somente o fator indicado. Os quatro cenários de risco usam o mesmo teto de 25%. Os quatro cenários de exposição mantêm o risco de 0,30%. Ambos os testes com duas posições preservam os dois limites originais. A segunda entrada precisa de um novo sinal elegível. Um sinal de compra e um de venda no mesmo instante são descartados como conflito.

As colunas de risco e exposição médios usam a simulação base e o saldo realizado na entrada. DD é a queda máxima do patrimônio desde o pico anterior. Os valores monetários estão em USD e os custos já estão descontados do lucro. N conta posições abertas e encerradas na janela.

## 2025

| Variação | Risco médio | Exposição média | N | Custos | Líquido | DD | N sob estresse | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Referência | 0,195% | 16,66% | 213 | 87,29 | 526,44 | 297,71 | 214 | 203,11 | 440,39 | 355,88 |
| Risco 0,50% | 0,264% | 20,27% | 217 | 111,81 | 661,59 | 391,96 | 218 | 253,69 | 576,75 | 457,45 |
| Risco 1% | 0,290% | 21,16% | 217 | 115,58 | 741,02 | 378,18 | 218 | 266,47 | 649,49 | 447,43 |
| Risco 1,50% | 0,290% | 21,16% | 217 | 115,58 | 741,02 | 378,18 | 218 | 266,47 | 649,49 | 447,43 |
| Risco 2% | 0,290% | 21,16% | 217 | 115,58 | 741,02 | 378,18 | 218 | 266,47 | 649,49 | 447,43 |
| Teto 10% | 0,138% | 8,99% | 99 | 26,19 | 104,65 | 134,34 | 100 | 59,70 | 103,39 | 132,17 |
| Teto 50% | 0,233% | 22,75% | 213 | 115,95 | 714,91 | 354,07 | 214 | 269,58 | 553,47 | 378,37 |
| Teto 75% | 0,237% | 23,63% | 213 | 119,44 | 738,79 | 330,18 | 214 | 277,73 | 574,99 | 360,12 |
| Teto 100% | 0,237% | 23,83% | 213 | 120,59 | 741,02 | 330,18 | 214 | 280,14 | 576,94 | 360,12 |
| Duas independentes | 0,193% | 17,19% | 239 | 95,57 | 574,99 | 300,72 | 241 | 218,66 | 492,10 | 357,79 |
| Duas no mesmo sentido | 0,193% | 17,15% | 238 | 95,01 | 555,80 | 313,61 | 240 | 217,45 | 474,59 | 375,30 |

## 2026

| Variação | Risco médio | Exposição média | N | Custos | Líquido | DD | N sob estresse | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Referência | 0,219% | 17,03% | 192 | 99,37 | 491,05 | 205,85 | 192 | 246,28 | 304,34 | 234,03 |
| Risco 0,50% | 0,298% | 20,93% | 193 | 123,66 | 534,73 | 392,96 | 193 | 301,86 | 280,77 | 380,04 |
| Risco 1% | 0,338% | 21,94% | 193 | 128,34 | 769,66 | 410,45 | 193 | 327,26 | 498,08 | 414,00 |
| Risco 1,50% | 0,345% | 22,06% | 193 | 129,26 | 831,07 | 410,45 | 193 | 329,09 | 541,32 | 414,00 |
| Risco 2% | 0,348% | 22,10% | 193 | 129,74 | 805,15 | 410,45 | 193 | 330,22 | 514,74 | 414,00 |
| Teto 10% | 0,106% | 7,10% | 192 | 40,03 | 240,89 | 136,82 | 192 | 101,89 | 155,86 | 138,00 |
| Teto 50% | 0,243% | 20,92% | 192 | 117,82 | 608,34 | 248,55 | 192 | 299,63 | 341,39 | 267,30 |
| Teto 75% | 0,246% | 21,64% | 192 | 122,19 | 618,38 | 248,55 | 192 | 308,08 | 353,54 | 256,80 |
| Teto 100% | 0,247% | 21,89% | 192 | 123,65 | 619,49 | 248,55 | 192 | 312,89 | 349,92 | 256,80 |
| Duas independentes | 0,210% | 17,64% | 216 | 104,18 | 511,58 | 245,22 | 217 | 259,92 | 259,55 | 291,44 |
| Duas no mesmo sentido | 0,210% | 17,64% | 216 | 104,18 | 511,58 | 245,22 | 217 | 259,92 | 259,55 | 291,44 |

## O que explica a diferença

### Risco por operação

Os lotes são arredondados para baixo em múltiplos de 0,01. O cálculo usa o menor entre o tamanho permitido pelo risco até o stop, o saldo de exposição disponível e o volume máximo do instrumento. Entradas abaixo de 0,01 são ignoradas. O risco médio planejado considera distância até o stop, derrapagem de saída e comissão. Swap, saltos no preço e execução podem mudar a perda efetiva.

Em 2025, as configurações de 1%, 1,5% e 2% geraram os mesmos lotes e as mesmas entradas em ambos os cenários de custos. Na base, o risco médio ficou em 0,290% do saldo e o máximo em 0,824%. Em 2026, passar de 1% para 1,5% mudou sete lotes na base e quatro sob estresse. Passar de 1,5% para 2% mudou um lote em cada cenário. O resultado caiu US$ 25,92 e US$ 26,58 respectivamente. É pouca evidência para escolher uma dessas duas taxas.

Com 1,50% em 2026, o risco médio da base foi de US$ 35,92 (0,345% do saldo). O limite de exposição foi mais restritivo do que o orçamento de risco em 192 de 193 entradas. O resultado líquido aumentou US$ 340,02 sobre a referência, mas o drawdown passou de US$ 205,85 a US$ 410,45.

### Teto de exposição

O teto limita o valor nominal bruto no momento de entrar, sem comprometer automaticamente todo o capital permitido. O simulador não reduz uma posição existente só porque o preço se alterou. Em 2025, elevar o teto de 25% a 75% mudou o lote em 72 das 213 entradas da base. Em 2026, foram 51 de 192. Os horários de entrada se mantiveram. A exposição média foi de 23,63% e 21,64%, com picos de 70,92% e 74,91% respectivamente. O teto de 100% mudou só dois lotes adicionais em cada ano na base.

Com teto de 75%, os aumentos de lucro sobre a referência foram US$ 212,35 em 2025 e US$ 127,33 em 2026 na base. Sob estresse, foram US$ 134,60 e US$ 49,20. O drawdown foi maior que o da referência nas quatro comparações. Em 2026, por exemplo, o DD sob estresse subiu de US$ 234,03 para US$ 256,80.

### Segunda posição

O cenário com duas posições independentes permite sinais em sentidos opostos sem compensar exposição. A variante de mesmo sentido impede isso. O saldo só recebe resultados encerrados em barras anteriores. O valor bruto da posição em aberto é atualizado na cotação de abertura, reservando a capacidade já ocupada. A soma dos riscos iniciais pode exceder 0,30% porque esse orçamento é por posição.

Em 2025 na base, ocorreram 31 entradas com outra posição em aberto. Uma delas teve direção oposta. O aumento de lucro foi de US$ 48,55. Em 2026, houve 29 sobreposições, todas no mesmo sentido. O lucro aumentou US$ 20,53 na base e caiu US$ 44,79 sob estresse. O DD sob estresse subiu US$ 57,41. Uma segunda entrada pode ocupar espaço para a próxima, então seu impacto na carteira inclui operações que deixaram de acontecer.

## Validação e limites

- O spread é o da barra anterior. A base usa derrapagem a mercado de US$ 0,002 por BTC e comissão zero. O cenário alto usa spread mínimo de US$ 25 por BTC, derrapagem a mercado de US$ 2 por BTC e comissão de US$ 6 por lote na ida e volta. Swap estimado em −17,59% ao ano com divisor 360, às 22h UTC, triplo na segunda. São premissas do estudo.
- O DD usa preços de abertura e fechamento, execuções e perdas ou ganhos flutuantes das posições em conjunto. Quando há duas posições, os valores são sincronizados por barra. Sem ticks, a sequência intrabar é desconhecida e o pior recuo pode ser maior. O simulador prioriza o stop em barras ambíguas.
- A simulação de controle reproduziu os resultados da Gen 5.5. A verificação adicional excluiu três horários de entrada em 2025 e um em 2026 por lacunas de cotação, os mesmos para todas as regras e custos, recalculando a carteira. Com teto de 75%, o líquido base passou a US$ 774,65 e US$ 609,03. Com risco de 1,5%, passou a US$ 758,97 e US$ 826,40. O diagnóstico é retrospectivo.
- Em 10 mil reamostragens pareadas de blocos de dois dias de resultado realizado, as faixas centrais de 90% das diferenças para a referência incluem zero para o teto de 75% e o risco de 1,5% nos dois anos e ambos os custos. Em 2026 sob estresse, o intervalo de 75% foi de −US$ 120,25 a +US$ 231,23, e o de 1,5% foi de −US$ 252,97 a +US$ 802,64. Os períodos já foram usados no desenvolvimento, sem validação independente.
- A auditoria reconstituiu saldo, lotes, custos, exposição e trajetória do patrimônio por barra nas 44 simulações. São 8.935 posições, incluindo repetições entre cenários. Passaram 59 testes automatizados e 96 verificações de seleção do painel.

## Reprodução

O primeiro comando recria o painel com o [JSON agregado](quantlab-gen56-risco.json). Os demais exigem o ambiente Python do QuantLab, os dados locais e um novo caminho de saída.

```powershell
python -B gen56_report.py docs/backtests/quantlab-gen56-risco.json ../QuantLab-Gen56.html

$archive = "../oracle-backtest-data/gen5-btcusd-20261215.json.gz"
$model = "../quantlab-results/gen51-btc/24-BUY-XGB.json"
$m15 = "../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz"
$out = "../quantlab-results/gen56-replica"
python -B gen56.py $archive $model $m15 $out
python -B gen56_audit.py $out $archive $m15
python -B gen56_report.py "$out/report.json" "$out/report.html"
python -B -m pytest -q tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_gen56.py tests/test_robustness.py
```
