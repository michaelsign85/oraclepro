# QuantLab 5.5 · BTCUSD na Deriv

**A configuração mais consistente no M15 foi ativar o trailing das vendas em 0,50R e seguir o melhor fechamento a 0,25R.** Foi a única alternativa que aumentou o líquido e reduziu o drawdown da referência de 1R / 0,50R nos dois anos e nos dois cenários de custos em M15. Ela foi identificada depois de examinar os dois anos. A combinação selecionada usando só 2025, 0,75R / 0,25R, perdeu a vantagem em 2026. A demo ficou inalterada.

## Escolha com dados de 2025 e conferência em 2026

Valores em USD para um capital inicial de US$ 10.000 em cada janela. O líquido já desconta os custos. DD é a maior queda desde um pico do patrimônio, em dólares. Os pares de números indicam **ativação / distância** em unidades R, a distância da entrada ao stop inicial. Todas as linhas usam cotações e gestão M15 para reproduzir a [Gen 5.4](quantlab-gen54-filtros.md).

| Ano | Venda | Operações | Custos | Líquido | DD | Operações sob estresse | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025 | Sem trailing | 192 | 94,54 | 548,90 | 334,07 | 192 | 196,15 | 411,66 | 390,47 |
| 2025 | Referência 1 / 0,50 | 193 | 92,85 | 504,21 | 327,24 | 194 | 194,38 | 387,85 | 376,82 |
| 2025 | Seleção 0,75 / 0,25 | 202 | 95,26 | 689,39 | 313,17 | 203 | 201,35 | 538,30 | 343,01 |
| 2025 | Alternativa 0,50 / 0,25 | 213 | 87,29 | 526,44 | 297,71 | 214 | 203,11 | 440,39 | 355,88 |
| 2026 | Sem trailing | 171 | 110,21 | 371,84 | 243,93 | 172 | 237,66 | 174,54 | 282,25 |
| 2026 | Referência 1 / 0,50 | 173 | 106,31 | 486,28 | 217,66 | 174 | 240,15 | 273,47 | 243,78 |
| 2026 | Seleção 0,75 / 0,25 | 185 | 106,35 | 391,85 | 231,80 | 184 | 243,47 | 158,84 | 283,39 |
| 2026 | Alternativa 0,50 / 0,25 | 192 | 99,37 | 491,05 | 205,85 | 192 | 246,28 | 304,34 | 234,03 |

O processo escolheu em 2025 o maior líquido sob estresse entre as combinações com lucro pelo menos igual ao da referência e DD no máximo igual ao dela em ambos os cenários. A escolha foi gravada antes da simulação de 2026. O líquido sob estresse dessa escolha ficou US$ 150,45 acima da referência em 2025 e US$ 114,63 abaixo em 2026. Como os dois anos já foram estudados anteriormente, ainda é preciso testar em período independente.

A alternativa 0,50 / 0,25 superou a referência em US$ 22,23 e US$ 4,77 na base e US$ 52,54 e US$ 30,87 sob estresse, respectivamente. Em 2025 na base, manter a saída sem trailing ainda rendeu US$ 22,46 a mais do que essa alternativa. As faixas centrais de 90% das diferenças de líquido da alternativa em relação à referência incluem zero em todos os quatro casos. Em 2026 sob estresse, a faixa foi de −US$ 168,56 a +US$ 234,71. Foram 10 mil reamostragens pareadas em blocos circulares de dois dias, sem correção pela exploração de 16 combinações.

## Quanto muda ao monitorar com mais frequência?

Mantivemos os mesmos preços e spreads dentro de cada grupo e mudamos apenas a frequência de atualização do stop. Os extratos sem trailing ficaram idênticos entre frequências dentro de cada grupo. A primeira tabela anual acima usa velas de execução M15 para preservar a comparação com os estudos anteriores. As tabelas abaixo usam velas de execução menores, que identificam toques de stop e alvo com maior resolução e podem alterar os resultados mesmo na gestão M15.

### De 1º de janeiro a 14 de dezembro de 2026, execução M5

| Gestão | Ativação / distância | Custos | Líquido | DD | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---|---:|---:|---:|---:|---:|---:|
| M15 | 1 / 0,50 | 106,21 | 518,27 | 218,32 | 239,08 | 310,19 | 240,29 |
| M5 | 1 / 0,50 | 104,23 | 493,07 | 228,40 | 239,08 | 277,13 | 258,03 |
| M15 | 0,75 / 0,25 | 106,25 | 443,34 | 228,67 | 242,34 | 184,03 | 272,68 |
| M5 | 0,75 / 0,25 | 109,25 | 418,83 | 240,38 | 250,65 | 120,53 | 328,20 |
| M15 | 0,50 / 0,25 | 99,27 | 542,54 | 203,37 | 245,85 | 330,72 | 236,88 |
| M5 | 0,50 / 0,25 | 103,86 | 372,98 | 203,37 | 252,10 | 159,35 | 242,39 |
| M15 | 0,50 / 0,50 | 98,24 | 475,56 | 210,14 | 239,12 | 278,09 | 237,27 |
| M5 | 0,50 / 0,50 | 95,50 | 521,89 | 229,88 | 238,71 | 304,04 | 269,60 |

Na gestão M5, o maior líquido ocorreu com 0,50R / 0,50R. Na M15, com 0,50R / 0,25R. Ao passar de M15 a M5, apenas 2 das 16 combinações melhoraram simultaneamente o lucro e o DD na base e 3 sob estresse. Na alternativa 0,50R / 0,25R, essa mudança reduziu o líquido em US$ 169,56 na base e US$ 171,37 com custos altos.

### De 3 de outubro a 14 de dezembro de 2026, execução M1

São 73 dias completos em UTC. Os três cenários abaixo mantêm a mesma regra de 0,50R / 0,25R em um capital inicial novo por simulação. Esta janela está incluída em 2026 e não deve ser somada ao ano.

| Gestão | Operações | Custos | Líquido | DD | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---:|---:|---:|---:|---:|---:|---:|
| M15 | 45 | 14,84 | 7,23 | 148,26 | 44,75 | −21,21 | 156,38 |
| M5 | 45 | 14,87 | −22,67 | 146,97 | 44,32 | −50,10 | 155,04 |
| M1 | 47 | 14,94 | −89,26 | 202,23 | 45,78 | −106,08 | 211,78 |

Mesmo escolhendo retrospectivamente o melhor líquido sob estresse em cada frequência, os três resultados foram negativos. M15 chegou a −US$ 21,21 com 0,50R / 0,25R, M5 a −US$ 34,46 com 0,50R / 1R e M1 a −US$ 44,38 com 1R / 0,25R. Em M1, a melhor combinação na base foi 0,50R / 0,50R com −US$ 29,57.

## Cobertura e verificação de lacunas

- **2025.** M15 teve 35.023 velas e 17 intervalos ausentes. Não havia cobertura de M5 ou M1 para esse ano nos arquivos disponíveis nem na consulta ao terminal remoto. Não foram usadas velas sintéticas ou dados de outra corretora.
- **2026.** M15 teve 33.387 velas e 21 intervalos ausentes. M5 teve 99.778 velas e 446 intervalos ausentes, dos quais 211 às 21h05 UTC. O M1 teve 104.452 velas com 668 intervalos ausentes na janela comum. A causa das interrupções não foi confirmada.
- Conferimos a igualdade exata das 4.246 velas M1 sobrepostas entre o arquivo anterior e a extração em modo leitura. Também conferimos os preços de abertura nos horários coincidentes de M1/M5 e M5/M15. Os arquivos de entrada e o modelo estão identificados por SHA-256 no JSON.
- O cenário principal pula barras ausentes e retoma a avaliação na próxima cotação disponível. Para estimar a sensibilidade, excluímos em comum os horários de entrada que atravessaram lacunas em qualquer variante ou custo. A carteira foi recalculada até não restarem posições nessas condições. As listas coincidiram entre frequências de gestão para cada série de execução. Esse diagnóstico usa informação futura e altera a amostra.
- Para 0,50R / 0,25R, o líquido de 2026 na base com execução M5 e gestão M15 passou de US$ 542,54 para US$ 426,32, com 106 das 191 operações após o recálculo. Com gestão M5, passou de US$ 372,98 para US$ 309,52. A grande redução da amostra recomenda cautela. Na janela curta com execução M1, a mesma regra sob custos altos apresentou −US$ 18,22 em M15, −US$ 18,03 em M5 e −US$ 78,00 em M1 após as exclusões. A diferença entre M15 e M5 praticamente desapareceu e a ordem se inverteu.

## Método

- Mantivemos o BUY XGBoost original de até 24 horas e o SELL por rompimento técnico de até 12 horas. Os sinais continuam em H1. Uma posição por vez, com risco orçado de 0,3% do saldo e exposição máxima de 25%. O stop inicial fica a 2 ATR e o alvo a 1,5R. A gestão de vendas pode liberar capital para uma nova compra. O modelo não foi retreinado.
- Cruzamos ativações de 0,50R, 0,75R, 1R e 1,25R com distâncias de 0,25R, 0,50R, 0,75R e 1R. Os ajustes usam fechamentos completos, entram em vigor na barra de execução seguinte e nunca afastam o stop. Quando a distância excede o gatilho, o primeiro ajuste pode deixar uma perda. Sem ticks, o DD usa abertura, fechamento e execuções, incluindo posições abertas. Quando a sequência de toques é ambígua, o stop tem prioridade.
- Spread da barra de execução anterior. A base usa derrapagem de US$ 0,002 por BTC a mercado e comissão zero. O cenário alto usa spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 por BTC a mercado e comissão de US$ 6 por lote na ida e volta. Swap estimado em −17,59% ao ano com divisor 360, às 22h UTC, triplo na segunda. São premissas do backtest.
- As 238 simulações principais cobrem sete janelas e frequências, 16 combinações e um controle sem trailing, com dois cenários de custo. A auditoria reconciliou 28.957 posições contando repetições entre cenários. As 53 verificações automatizadas passaram. O painel foi testado nas 896 combinações de visualização.

## Reprodução

O [JSON agregado](quantlab-gen55-trailing.json) contém os 238 resultados e permite reconstruir o painel com o primeiro comando. Os demais requerem o ambiente Python do QuantLab, os arquivos locais da Deriv e uma pasta de saída nova.

```powershell
python -B gen55_report.py docs/backtests/quantlab-gen55-trailing.json ../QuantLab-Gen55.html

$archive = "../oracle-backtest-data/gen5-btcusd-20261215.json.gz"
$model = "../quantlab-results/gen51-btc/24-BUY-XGB.json"
$m15 = "../oracle-backtest-data/gen52-btcusd-m15-2025.json.gz"
$m1 = "../oracle-wine-test/backtest-btc/deriv-btc-m1.json.gz"
$recent = "../oracle-backtest-data/gen55-deriv-m1-m5.json.gz"
$out = "../quantlab-results/gen55-replica"
python -B gen55.py $archive $model $m15 $m1 $recent $out
python -B gen55_report.py $out
python -B -m pytest -q tests/test_gen5.py tests/test_gen51.py tests/test_gen52.py tests/test_gen53.py tests/test_gen54.py tests/test_gen55.py tests/test_robustness.py
```
