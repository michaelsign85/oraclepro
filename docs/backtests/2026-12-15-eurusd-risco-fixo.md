# EURUSD · Risco financeiro por operação, força da tendência e parcial

Estudo local de 15/12/2026. Demo, VPS, modelos e regras de execução preservados. Os números são de simulação e estão em dólares. O [estudo anterior](2026-12-15-eurusd-filtros.md) usava lote fixo.

**A parcial reduziu o drawdown nas vendas. Exigir ADX crescente descartou vendas lucrativas.** Nas oito combinações principais com compras e vendas habilitadas, o resultado líquido foi negativo com os dois níveis de custo. A hipótese para validar em histórico novo é vender com ADX ≥ 25, comparar saída integral e parcial e manter as compras sob investigação.

## Efeito do risco por operação

ADX ≥ 25, ambas as direções e alvo integral em 2,5R, nas mesmas 33 entradas com custos calibrados.

| Dimensionamento | Risco médio | Custo | Líquido | DD máximo |
|---|---:|---:|---:|---:|
| 0,10 lote | 7,11 | 25,93 | +62,67 | 66,00 |
| US$ 10 exatos, lote fracionário teórico | 10,00 | 43,24 | −16,43 | 117,70 |
| US$ 10, lote em passos de 0,01 | 9,63 | 41,99 | −22,28 | 114,84 |

Com 0,10 lote, a exposição planejada variou de US$ 3,50 a US$ 33,40. A melhor venda rendeu US$ 83,24 e, sem ela, o saldo teria sido −US$ 20,56. Ao igualar os riscos, essa venda perdeu peso e operações de stop curto ganharam peso. A diferença de US$ 5,85 entre o risco teórico e o executável mostra o efeito adicional do arredondamento.

## Compras, vendas e estratégia conjunta

Cada célula contém **operações / custos / líquido / drawdown máximo**. Os custos já estão descontados. Cada coluna é uma simulação independente porque o intervalo entre entradas depende das perdas e das posições abertas. O conjunto pode diferir da soma dos lados isolados. O arquivo agregado também registra a contribuição de cada direção dentro da simulação conjunta em `joint_n` e `joint_net`.

### Custos calibrados

| Filtro e saída | Só compras | Só vendas | Ambas |
|---|---:|---:|---:|
| Livre, integral | 35 / 50,48 / −119,67 / 175,89 | 36 / 42,37 / +48,06 / 125,49 | 72 / 93,93 / −81,57 / 248,31 |
| Livre, parcial | 35 / 50,44 / −120,98 / 154,80 | 36 / 42,00 / +33,14 / 95,93 | 72 / 93,50 / −87,84 / 200,85 |
| Crescente, integral | 30 / 43,48 / −105,60 / 161,82 | 26 / 30,89 / +10,17 / 129,62 | 56 / 74,37 / −95,43 / 252,99 |
| Crescente, parcial | 30 / 43,44 / −108,74 / 142,56 | 26 / 30,69 / +7,14 / 89,36 | 56 / 74,13 / −101,60 / 197,04 |
| ≥ 25, integral | 14 / 18,26 / −68,41 / 87,73 | 18 / 22,77 / +55,73 / 67,18 | 33 / 41,99 / −22,28 / 114,84 |
| ≥ 25, parcial | 15 / 19,21 / −73,24 / 78,20 | 18 / 22,53 / +45,85 / 47,95 | 33 / 41,75 / −27,39 / 95,61 |
| ≥ 25 e crescente, integral | 11 / 13,34 / −73,50 / 92,82 | 12 / 15,39 / +11,52 / 60,85 | 24 / 29,69 / −71,58 / 119,76 |
| ≥ 25 e crescente, parcial | 12 / 14,29 / −70,92 / 75,88 | 12 / 15,27 / +15,35 / 49,01 | 24 / 29,57 / −55,57 / 99,99 |

### Custos altos

| Filtro e saída | Só compras | Só vendas | Ambas |
|---|---:|---:|---:|
| Livre, integral | 27 / 76,03 / −152,52 / 174,71 | 27 / 60,17 / +18,76 / 106,22 | 53 / 134,00 / −124,36 / 247,99 |
| Livre, parcial | 27 / 75,81 / −160,36 / 165,61 | 27 / 59,02 / +12,72 / 82,59 | 53 / 132,62 / −138,24 / 219,04 |
| Crescente, integral | 24 / 68,16 / −124,02 / 146,21 | 18 / 39,92 / +10,38 / 93,74 | 42 / 108,08 / −113,64 / 208,63 |
| Crescente, parcial | 24 / 67,94 / −131,86 / 137,11 | 18 / 39,00 / +5,62 / 60,22 | 42 / 106,93 / −126,24 / 175,51 |
| ≥ 25, integral | 11 / 28,57 / −74,87 / 89,95 | 11 / 23,44 / +16,52 / 42,50 | 22 / 52,00 / −58,35 / 105,14 |
| ≥ 25, parcial | 11 / 28,29 / −72,75 / 75,29 | 11 / 22,91 / +17,57 / 32,98 | 22 / 51,20 / −55,18 / 94,89 |
| ≥ 25 e crescente, integral | 10 / 25,63 / −65,35 / 80,43 | 6 / 12,66 / +1,07 / 54,60 | 16 / 38,29 / −64,28 / 98,36 |
| ≥ 25 e crescente, parcial | 10 / 25,35 / −63,23 / 65,77 | 6 / 12,22 / +5,84 / 38,48 | 16 / 37,56 / −57,39 / 81,51 |

## Onde a parcial ajudou

Das 18 vendas com ADX ≥ 25, 11 chegaram a 1R. Nas quatro que depois tocaram o stop, realizar parte do ganho preservou US$ 37,45. Nas sete que chegaram a 2,5R, reduziu o ganho em US$ 47,33. Assim, o lucro caiu US$ 9,88 e o drawdown recuou 28,6%. A primeira saída encerrou, em média, 48,42% do volume. Houve sete vendas positivas, dez negativas e uma no zero.

No cenário caro, a parcial preservou US$ 25,81 em três reversões e abriu mão de US$ 24,76 nas quatro vencedoras. O saldo aumentou US$ 1,05. As 11 vendas custaram US$ 22,91, dos quais US$ 12,84 de spread, US$ 6,48 de comissão, US$ 3,46 de derrapagem e US$ 0,13 de swap líquido debitado.

### Sensibilidade das vendas com parcial

| Recorte | Líquido calibrado | Líquido sob custos altos |
|---|---:|---:|
| ADX ≥ 24 | +45,85 | +17,57 |
| ADX ≥ 25 | +45,85 | +17,57 |
| ADX ≥ 26 | +43,87 | +5,46 |
| ADX ≥ 25 sem novembro | +19,37 | +0,37 |
| ADX ≥ 25 sem a melhor operação | +27,97 | +1,42 |
| ADX ≥ 25 com saída em até 60 minutos | +20,64 | −1,14 |
| ADX ≥ 25 incluindo agosto | +32,95 | +21,43 |

Em agosto, setembro, outubro, novembro e dezembro, os líquidos calibrados foram −12,90, −29,41, +32,13, +26,48 e +16,65. A retirada da melhor operação é uma subtração sem refazer entradas posteriores. Os limites 24 e 26 são diagnósticos adicionais. O resultado combinado com ADX ≥ 26 e saída integral foi +0,37, caindo a −46,56 com custos altos. A seleção por direção é exploratória. Os poucos negócios, a dependência de novembro e o reuso dos mesmos meses para muitas variantes impedem concluir que existe vantagem persistente.

## Como foi simulado

- Histórico EURUSD em UTC de setembro de 2026, outubro até dia 30 às 20h45, 2 a 30 de novembro e 1 a 14 de dezembro. Agosto desde o dia 3 é adicional. Cada mês inicia sem posições, com US$ 10 mil. O drawdown acompanha o patrimônio a cada cotação, inclusive saldos parciais e posições simultâneas, carregando o pico e o resultado entre janelas.
- Mesmo [rompimento e reteste M15 com confirmação M1](2026-12-15-eurusd-reteste.md) em barras fechadas, stop estrutural, sem IA. ADX de Wilder de 14 barras M15 na vela encerrada do reteste. Crescente exige valor estritamente maior que na anterior. Livre remove apenas o filtro ADX.
- O orçamento fixo escolhido é US$ 10 por posição, 0,1% do capital inicial. Calcula-se o lote pela distância do preço executado ao stop, incluindo comissão de ida e volta e derrapagem prevista no stop. O spread já integra os preços de compra e venda. O volume é arredondado para baixo em passos de 0,01. Com ADX ≥ 25, o risco inicial conjunto variou de US$ 6,68 a US$ 10. Um salto no stop produziu perda de US$ 10,40. O orçamento exclui swaps futuros e saltos imprevistos.
- 1R é a distância de preço da entrada ao stop. A primeira saída é uma ordem limite em 1R para 50% do lote, arredondada para baixo. O restante conserva o stop original e o alvo de 2,5R arredondado para fora. Sem breakeven ou trailing. Com divisão exata, atingir os dois alvos rende cerca de 1,75R bruto. A saída usa bid em compras e ask em vendas. Custos e swaps são proporcionais ao volume e ao tempo em aberto.
- Spread histórico acrescido de quatro pontos estimados retrospectivamente em dezembro. No cenário alto, esse spread sobe 50%, com arredondamento, dois pontos por execução a mercado e comissão de US$ 6 por lote de ida e volta. O custo informado agrega metade do spread de cada ponta, comissão, derrapagem e swap líquido, sem novo desconto no resultado. Como o spread máximo é 20% da distância do stop, o conjunto de entradas muda entre cenários.
- Os intervalos entre entradas são 15 minutos normalmente, 30 após perda e 60 após três perdas seguidas. Até duas posições simultâneas na mesma direção, exigindo que a anterior não esteja negativa. Limite diário de 5% realizado. A parcial conta no saldo quando executada e a sequência de perdas usa a operação encerrada por completo.

## Reprodução

Após gerar os arquivos locais do [estudo de filtros](2026-12-15-eurusd-filtros.md), executar na raiz do projeto. A simulação verifica as entradas e o líquido do lote fixo contra aquele estudo. A agregação valida também os custos e o DD. O painel pode ser reconstruído somente com Python e o [JSON agregado](eurusd-risco-fixo-2026.json).

```powershell
python docs/backtests/eur_fixed_risk.py
python docs/backtests/eur_fixed_results.py
python docs/backtests/eur_fixed_view.py ../EURUSD-Risco-Fixo.html
python -m pytest -q tests/test_eur_fixed_risk.py
```
