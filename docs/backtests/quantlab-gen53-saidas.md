# QuantLab 5.3 · BTCUSD na Deriv

**A compra com saída original e a venda com trailing (A) foi a melhor combinação em 2026. Em 2025 a referência sem ajustes de stop rendeu mais.** A introdução do breakeven nas compras (B) ajudou em apenas um dos quatro cenários M15 e por US$ 1,17. Não houve mudança na demo.

## Comparação principal com gestão M15

Cada ano começa com US$ 10.000. O primeiro período cobre 2025 completo e o segundo vai de 01/01/2026 a 14/12/2026 inclusive, em UTC. Valores em USD. DD é a maior queda em dólares desde um pico do patrimônio. O líquido já desconta os custos.

| Ano | BUY / SELL | Operações | Custos | Líquido | DD | Operações sob estresse | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025 | Original / Original | 192 | 94,54 | 548,90 | 334,07 | 192 | 196,15 | 411,66 | 390,47 |
| 2025 | Trailing / Trailing | 195 | 91,82 | 495,68 | 342,42 | 196 | 194,77 | 370,24 | 381,94 |
| 2025 | A · Original / Trailing | 193 | 92,85 | 504,21 | 327,24 | 194 | 194,38 | 387,85 | 376,82 |
| 2025 | B · Breakeven / Trailing | 194 | 90,82 | 505,38 | 331,69 | 195 | 193,05 | 378,18 | 380,99 |
| 2026 | Original / Original | 171 | 110,21 | 371,84 | 243,93 | 172 | 237,66 | 174,54 | 282,25 |
| 2026 | Trailing / Trailing | 174 | 97,64 | 426,60 | 217,66 | 175 | 231,24 | 244,17 | 245,57 |
| 2026 | A · Original / Trailing | 173 | 106,31 | 486,28 | 217,66 | 174 | 240,15 | 273,47 | 243,78 |
| 2026 | B · Breakeven / Trailing | 174 | 103,87 | 472,45 | 217,66 | 175 | 239,01 | 260,50 | 248,03 |

### O que explica a diferença

- **Compras.** Em 2026 na base, A fez 75 compras com US$ 160,38 líquidos. B fez 76 com US$ 146,55. As vendas renderam US$ 325,90 nas duas carteiras. O breakeven reduziu despesas em US$ 2,44, mas o resultado líquido caiu US$ 13,83. Em 2025 na base, as compras passaram de US$ 217,28 para US$ 218,45. Sob estresse, a mudança custou US$ 9,67 em 2025 e US$ 12,97 em 2026.
- **Vendas.** Em 2025 na base, o trailing nas vendas reduziu o lucro desse lado de US$ 331,62 para US$ 286,93. Em 2026, o lucro das vendas passou de US$ 212,02 para US$ 325,90. Uma posição encerrada antes pode liberar uma nova entrada em qualquer direção.
- **Concentração.** Em 2026, A superou a referência na base em seis meses, empatou em dois e ficou atrás em quatro, pelo mês de saída em UTC. Fevereiro (+US$ 48,58) e novembro (+US$ 42,83) explicaram 79,9% da diferença de US$ 114,44. Dezembro é parcial. Em 2025 houve três meses melhores, seis empates e três piores.
- **Risco.** A reduziu o DD da referência nos quatro cenários M15. Em 2026 com custos altos a queda foi de US$ 282,25 para US$ 243,78. Crescimento do lucro em 2026 e redução de DD não garantem repetição em dados futuros.

## Verificações de sensibilidade

A tabela mostra lucro líquido / DD máximo. A comparação em H1 usa as mesmas entradas candidatas. A frequência muda a gestão e a resolução da simulação. Na segunda verificação foram excluídos de todas as variantes os horários de entrada em que ao menos uma posição atravessou uma lacuna de cotação. Recalculamos saldo, tamanho das posições e novas entradas até não restarem operações afetadas. Foram três horários excluídos em 2025 e um em 2026. Esse diagnóstico usa informação futura e não serve de filtro operacional.

| Período e cenário | Original / Original | A · Original / Trailing | B · Breakeven / Trailing |
|---|---:|---:|---:|
| 2025 H1 base | 549,10 / 332,93 | 505,72 / 348,30 | 515,37 / 332,32 |
| 2025 H1 altos | 412,36 / 388,83 | 388,39 / 394,19 | 399,02 / 378,06 |
| 2026 H1 base | 387,91 / 243,93 | 399,31 / 243,93 | 389,15 / 243,93 |
| 2026 H1 altos | 190,43 / 264,24 | 209,61 / 265,44 | 194,22 / 269,70 |
| 2025 M15 sem lacunas, base | 573,14 / 316,12 | 522,16 / 309,28 | 507,36 / 329,71 |
| 2025 M15 sem lacunas, altos | 455,97 / 371,86 | 406,46 / 358,22 | 380,65 / 378,52 |
| 2026 M15 sem lacunas, base | 369,09 / 243,93 | 481,60 / 217,66 | 472,45 / 217,66 |
| 2026 M15 sem lacunas, altos | 172,01 / 284,78 | 270,94 / 246,31 | 260,50 / 248,03 |

Em 2026, ao passar de M15 a H1, a vantagem de A frente à referência caiu de US$ 114,44 para US$ 11,40 na base. Remover os horários com lacunas preservou a liderança da referência em 2025 e de A em 2026, inclusive sob estresse.

### Incerteza da diferença de lucro

Faixa central de 90% em 10.000 reamostragens pareadas de blocos circulares de dois dias de resultados realizados em M15. Valores negativos indicam que a primeira alternativa ficou atrás da segunda.

| Cenário | A menos referência | B menos A |
|---|---:|---:|
| 2025 base | −147,43 a +43,97 | −48,91 a +48,98 |
| 2025 altos | −131,24 a +72,50 | −55,75 a +34,31 |
| 2026 base | −1,09 a +244,84 | −27,45 a −2,48 |
| 2026 altos | −19,16 a +231,98 | −25,88 a −3,45 |

Os quatro intervalos de A contra a referência incluem zero. Os dois anos já foram examinados na [Gen 5.2](quantlab-gen52-hibrida.md) e usados para formular esta hipótese. A análise é retrospectiva. A é a candidata para uma futura comparação com a referência em dados ainda não examinados.

## Método e reprodução

- Os arquivos de velas e o modelo coincidem por SHA-256 com os da Gen 5.2. O XGBoost de compras continua congelado (treino em 2022–2023 e calibração em 2024). Sinais em velas fechadas H1, compras por tendência H4 com expectativa calibrada de pelo menos US$ 1 sob estresse e limite de 24h. Vendas técnicas por rompimento sem filtro de IA, limite de 12h.
- Uma posição por vez, risco orçado de 0,3% do saldo e exposição máxima de 25%. Stop inicial de 2 ATR (1R) e alvo de 3 ATR (1,5R). A saída original mantém os níveis até o prazo. Depois de um fechamento favorável de pelo menos 1R, o trailing segue o melhor fechamento a 0,5R e o breakeven busca cobrir custos estimados acumulados. Alterações de stop só valem na próxima barra. Sem ticks, a prioridade do stop em barras ambíguas é conservadora. O DD inclui aberturas, fechamentos e execuções, podendo subestimar oscilações intrabar.
- Spread da barra anterior. Na base usamos derrapagem a mercado de US$ 0,002 por BTC e comissão zero. Sob estresse usamos spread mínimo de US$ 25 por BTC, derrapagem a mercado de US$ 2 por BTC e comissão de US$ 6 por lote na ida e volta. Swap aproximado de −17,59% ao ano com divisor 360, às 22h UTC e triplo na segunda. São estimativas do estudo, sem execução na corretora.
- Os dois controles reproduziram as métricas da Gen 5.2 em cada cenário. A auditoria conferiu 5.871 posições nas 32 simulações principais, incluindo repetições entre cenários. Os identificadores internos extra e test correspondem ao M15 de 2025 e 2026. Os identificadores validation e hourly correspondem ao H1 desses anos.

Para reconstruir o painel com o [JSON agregado](quantlab-gen53-saidas.json), basta o primeiro comando. Para refazer os testes, use os dados locais da Gen 5.2 e o ambiente da Gen 5.1 com uma pasta nova de saída.

```powershell
python -B gen52_report.py docs/backtests/quantlab-gen53-saidas.json ../QuantLab-Gen53.html

$archive = "../oracle-backtest-data/gen5-btcusd-20261215.json.gz"
$model = "../quantlab-results/gen51-btc/24-BUY-XGB.json"
$m15 = "../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz"
$out = "../quantlab-results/gen53-replica"
python -B gen53.py $archive $model $m15 $out
python -B gen52_report.py $out
python -B -m pytest -q tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_robustness.py
```
