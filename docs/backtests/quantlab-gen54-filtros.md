# QuantLab 5.4 · BTCUSD na Deriv

**Nenhum filtro melhorou o trailing de forma consistente nos dois anos.** A volatilidade trouxe o menor drawdown em 2025. O ADX liderou em 2026, mas a diferença para o trailing sem filtro foi pequena. A tendência por médias móveis não alterou o lucro nem o drawdown. A demo permaneceu inalterada.

## Gestão M15

A estratégia de compra é a original em todas as linhas. As regras de venda são alternativas independentes. Os valores estão em dólares americanos, com US$ 10.000 no início de cada ano. DD é a maior queda do patrimônio desde um pico anterior. O líquido já desconta todas as despesas simuladas. As colunas de ativações contam vendas que de fato moveram o stop.

| Período | Saída da venda | Operações | Ativações | Custos | Líquido | DD | Operações com custos altos | Ativações | Custos altos | Líquido com custos altos | DD com custos altos |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025 | Sem trailing | 192 | 0 | 94,54 | 548,90 | 334,07 | 192 | 0 | 196,15 | 411,66 | 390,47 |
| 2025 | Trailing sem filtro | 193 | 24 | 92,85 | 504,21 | 327,24 | 194 | 24 | 194,38 | 387,85 | 376,82 |
| 2025 | Tendência | 193 | 24 | 92,85 | 504,21 | 327,24 | 194 | 24 | 194,38 | 387,85 | 376,82 |
| 2025 | Volatilidade | 193 | 20 | 93,33 | 529,11 | 319,55 | 194 | 21 | 195,19 | 407,35 | 374,78 |
| 2025 | Força (ADX) | 193 | 22 | 92,85 | 504,21 | 327,24 | 193 | 22 | 194,03 | 372,32 | 376,82 |
| 2026 | Sem trailing | 171 | 0 | 110,21 | 371,84 | 243,93 | 172 | 0 | 237,66 | 174,54 | 282,25 |
| 2026 | Trailing sem filtro | 173 | 23 | 106,31 | 486,28 | 217,66 | 174 | 25 | 240,15 | 273,47 | 243,78 |
| 2026 | Tendência | 173 | 23 | 106,31 | 486,28 | 217,66 | 174 | 25 | 240,15 | 273,47 | 243,78 |
| 2026 | Volatilidade | 173 | 17 | 109,74 | 456,90 | 217,66 | 174 | 18 | 242,26 | 265,91 | 247,17 |
| 2026 | Força (ADX) | 172 | 20 | 106,24 | 492,02 | 217,66 | 173 | 22 | 239,10 | 280,37 | 243,78 |

2025 cobre o ano completo. 2026 vai de 1º de janeiro até 14 de dezembro, inclusive, em UTC. Não há capitalização entre anos.

## O que mudou nas operações

- **Tendência.** O extrato foi idêntico ao do trailing sem filtro em todas as oito comparações de período, frequência e custo. A venda técnica já exige rompimento de uma mínima de 48 horas. Quando as vendas elegíveis alcançaram o gatilho, a EMA20 já estava abaixo da EMA50.
- **Volatilidade.** Na base de 2025, toda a vantagem de US$ 24,90 sobre o trailing sem filtro veio de três entradas em 2 de fevereiro. Houve uma saída mais tardia, uma operação que deixou de ocorrer e uma nova entrada. Em 2026, o filtro custou US$ 29,38 na base, sobretudo nas vendas de 19 de abril e 17 de julho que terminaram por tempo.
- **Força.** Em 2026, toda a vantagem do ADX sobre o trailing sem filtro veio de 23 de junho. Na venda das 08h UTC, o trailing foi ativado às 13h30 em vez das 08h30. A venda rendeu US$ 17,69 em vez de US$ 18,43. A posição ainda aberta impediu a venda das 10h, que perdeu US$ 6,48 no controle. O efeito líquido calculado antes do arredondamento foi +US$ 5,74 na base e +US$ 6,90 com custos altos. Em 2025 sob estresse, a mesma dinâmica deixou de capturar uma venda lucrativa em 10 de outubro e reduziu o resultado em US$ 15,53 frente ao controle.

## Sensibilidade

Valores por célula mostram líquido / DD em USD. No teste H1, a decisão de entrada permanece inalterada, mas a gestão e o simulador passam a usar barras horárias. A tendência repete o resultado do trailing sem filtro em todas as linhas.

| Gestão e cenário | Sem trailing | Sem filtro | Volatilidade | Força |
|---|---:|---:|---:|---:|
| H1 2025 base | 549,10 / 332,93 | 505,72 / 348,30 | 522,19 / 332,93 | 505,72 / 348,30 |
| H1 2025 altos | 412,36 / 388,83 | 388,39 / 394,19 | 412,14 / 388,77 | 388,39 / 394,19 |
| H1 2026 base | 387,91 / 243,93 | 399,31 / 243,93 | 388,43 / 243,93 | 399,31 / 243,93 |
| H1 2026 altos | 190,43 / 264,24 | 209,61 / 265,44 | 189,97 / 264,24 | 209,61 / 265,44 |
| M15 2025 sem lacunas, base | 573,14 / 316,12 | 522,16 / 309,28 | 547,06 / 301,60 | 522,16 / 309,28 |
| M15 2025 sem lacunas, altos | 455,97 / 371,86 | 406,46 / 358,22 | 442,71 / 356,18 | 390,92 / 358,22 |
| M15 2026 sem lacunas, base | 369,09 / 243,93 | 481,60 / 217,66 | 452,22 / 217,66 | 487,34 / 217,66 |
| M15 2026 sem lacunas, altos | 172,01 / 284,78 | 270,94 / 246,31 | 263,38 / 249,69 | 277,84 / 246,31 |

No cenário sem lacunas, retiramos de todas as variantes os horários de entrada de posições afetadas por cotações ausentes em qualquer cenário e recalculamos a carteira até não restarem lacunas durante as posições. Foram três horários em 2025 e um em 2026 no M15. Esse diagnóstico usa informação futura e não pode servir como filtro operacional.

A faixa central de 90% das diferenças pareadas de lucro contra o trailing sem filtro incluiu zero em todos os cenários. Para o ADX em 2026 M15, foi de US$ 0 a US$ 17,23 na base e de US$ 0 a US$ 20,71 sob estresse. As 10 mil reamostragens usam blocos circulares de dois dias de resultados realizados. Não há validação independente porque ambos os anos já haviam sido examinados. Para um novo período, manteria a [Gen 5.3 A](quantlab-gen53-saidas.md) como controle, junto à saída sem trailing.

## Regras fixadas antes do teste

- O BUY continua com o XGBoost de tendência H4, sem mudar o modelo, a calibragem, a saída original ou o limite de 24 horas. SELL continua com rompimento técnico e limite de 12 horas. A carteira usa uma posição por vez. A gestão das vendas pode mudar a disponibilidade de capital para novas compras. Os filtros não impedem entradas diretamente.
- O orçamento de risco é 0,3% do saldo por operação e a exposição máxima é 25%. O stop inicial fica a 2 ATR (1R) e o alvo a 3 ATR (1,5R). A venda é elegível ao trailing quando um fechamento favorável alcança pelo menos 1R. Se a condição falhar, ela é reavaliada a cada novo fechamento elegível. Uma vez ativado, o stop segue o fechamento mais favorável a 0,5R e nunca recua. Os ajustes valem a partir da próxima barra. A posição mantém os limites originais se o trailing não ativar.
- Cada condição consulta apenas o último H1 totalmente fechado até a hora da decisão. Tendência exige EMA20 inferior à EMA50. Volatilidade exige ATR14 de Wilder dividido pelo fechamento acima da mediana das 720 horas anteriores, com ao menos 600 leituras válidas. Força exige ADX14 de Wilder maior ou igual a 25, sem critério direcional adicional. As médias reiniciam após lacunas e indicadores indisponíveis não liberam o trailing. Todos os momentos de ativação do controle tiveram leituras válidas.
- O spread vem da barra anterior. Na base, a simulação aplica derrapagem de US$ 0,002 por BTC a mercado e comissão zero. Sob estresse, aplica spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 por BTC a mercado e comissão de US$ 6 por lote na ida e volta. O swap é estimado em −17,59% ao ano com divisor 360, às 22h UTC e triplo na segunda. DD inclui posições abertas em aberturas, fechamentos e execuções. A ausência de ticks limita a precisão intrabar. Se alvo e stop forem tocados sem ordem conhecida, o stop tem prioridade.
- Conferimos os arquivos de entrada por SHA-256 e reproduzimos as métricas dos dois controles da Gen 5.3. A auditoria conferiu 7.313 posições, contando repetições nas 40 simulações principais. Os 45 testes incluem horários de publicação dos indicadores, reinício após lacunas e manutenção do stop após a ativação.

## Reprodução local

O primeiro comando gera o painel a partir do [JSON agregado](quantlab-gen54-filtros.json). Os demais usam o ambiente Python da Gen 5.1, os arquivos locais da Gen 5.2 e uma pasta nova. No JSON, extra e test indicam 2025 e 2026 em M15. Os nomes validation e hourly indicam os mesmos anos em H1.

```powershell
python -B gen52_report.py docs/backtests/quantlab-gen54-filtros.json ../QuantLab-Gen54.html

$archive = "../oracle-backtest-data/gen5-btcusd-20261215.json.gz"
$model = "../quantlab-results/gen51-btc/24-BUY-XGB.json"
$m15 = "../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz"
$out = "../quantlab-results/gen54-replica"
python -B gen54.py $archive $model $m15 $out
python -B gen52_report.py $out
python -B -m pytest -q tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_robustness.py
```
