# EURUSD | Rompimento M15 e gestão da saída

Estudo de 15/12/2026. Dados históricos da Deriv Demo. Mantive o motor e as ordens da VPS fora dos testes. [Métricas por período e variante](eurusd-2026.json).

**Decisão** — preservar a estratégia da demo. A confirmação pela força da vela junto do XGBoost de entrada teve o melhor líquido de novembro e dezembro entre as alternativas com operações. Ganhou US$ 1,80 em 18 operações, apenas US$ 0,10 por entrada. Sem o melhor dia, perdeu US$ 6,30. O resultado acumulado dessa regra em setembro, outubro, novembro e nos primeiros 14 dias de dezembro foi −US$ 10,20. O acréscimo de custos também eliminou o ganho.

## O que aconteceu nas 33 entradas

O simulador reproduziu os horários, direções, preços de entrada e saída, níveis iniciais, motivos de saída e resultados das 33 operações do [estudo por par](2026-12-15-forex-pares.md). A operação de compra foi marcada pelo bid e a de venda pelo ask. A medição termina no primeiro toque relevante ou na saída a mercado. Os extremos consideram spread e incluem zero como referência inicial. A referência com custos calibrados não tem derrapagem nem comissão explícita. O destaque abaixo considera apenas o caminho observado até a saída.

| Grupo | Nº | Melhor variação média | Pior variação média | Chegou a +0,25 R | Chegou a +0,50 R | Chegou a −0,50 R |
|---|---:|---:|---:|---:|---:|---:|
| Vencedoras | 20 | +5,63 | −2,92 | 18 | 12 | 3 |
| Perdedoras | 13 | +1,09 | −7,02 | 0 | 0 | 9 |

R equivale à perda estimada até o stop inicial. Nove perdedoras chegaram a ficar positivas em algum instante. O fato de nenhuma alcançar 0,25 R só fica conhecido ao terminar a operação. Para testar uma regra executável, usei um único ponto de decisão aos cinco minutos. Saí a mercado se a posição ainda estivesse negativa e o melhor preço até aquele momento não tivesse alcançado 0,25 R. A regra eliminou dez operações que se recuperariam. A perda média no EURUSD isolado caiu de US$ 5,70 para US$ 2,51 e o ganho médio caiu de US$ 3,25 para US$ 2,23. Restaram 12 vitórias em 35 entradas.

O XGBoost específico de saída também reduziu a perda média, para US$ 3,44. Interveio em 13 posições e transformou seis vitórias originais em perdas. Fechar imediatamente ao voltar à faixa de preço anterior eliminou quatro vitórias. Nenhuma dessas três abordagens converteu uma perda das 33 entradas originais em vitória.

## Resultado por regra

De 2 a 30 de novembro e de 1 a 14 de dezembro de 2026 em UTC. Valores em US$. Os custos já foram descontados do líquido. DD é a maior queda do patrimônio desde o pico anterior. A primeira linha inclui o limite de exposição compartilhado com GBPUSD. Retirar esse limite acrescentou duas entradas vencedoras e preservou as demais. Todas as variantes seguintes partem do EURUSD isolado.

| Regra | Nº | Acertos | Custos | Líquido | DD | Nº alto | Custos altos | Líquido alto | DD alto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Histórico com GBPUSD | 33 | 20 | 28,05 | −5,40 | 28,70 | — | — | — | — |
| EURUSD isolado | 35 | 22 | 29,70 | −2,50 | 27,30 | 30 | 69,65 | −80,60 | 84,20 |
| Vela forte e IA | 18 | 11 | 15,40 | +1,80 | 16,40 | 17 | 39,75 | −28,90 | 32,50 |
| Rompimento sem IA de entrada | 205 | 119 | 198,03 | −76,83 | 128,23 | 162 | 395,31 | −349,96 | 369,16 |
| Vela forte sem IA de entrada | 113 | 66 | 102,56 | −16,16 | 69,56 | 88 | 205,60 | −143,10 | 160,70 |
| Confirmação no próximo M15 | 22 | 11 | 19,25 | −16,60 | 42,40 | 18 | 43,20 | −41,00 | 59,50 |
| Stop de 1,2 ATR | 31 | 19 | 26,10 | −7,30 | 31,20 | 25 | 57,30 | −57,70 | 61,30 |
| Alvo de 2 R | 35 | 22 | 29,70 | −2,50 | 27,30 | 30 | 69,65 | −80,60 | 84,20 |
| Londres | 21 | 14 | 17,40 | −5,20 | 34,20 | 20 | 45,90 | −60,70 | 67,20 |
| Nova York | 17 | 10 | 14,15 | −10,90 | 27,80 | 16 | 36,90 | −50,90 | 51,90 |
| Ambas abertas | 15 | 10 | 12,50 | −3,40 | 27,80 | 14 | 32,35 | −40,50 | 47,00 |
| Retorno à faixa M1 | 35 | 18 | 29,95 | −15,50 | 31,50 | 31 | 71,70 | −63,00 | 66,60 |
| XGBoost de saída | 35 | 16 | 29,60 | −25,10 | 38,80 | 31 | 71,45 | −74,00 | 77,60 |
| Corte após cinco minutos | 35 | 12 | 30,10 | −31,00 | 36,10 | 31 | 71,65 | −84,00 | 87,20 |

O ganho de US$ 17,96 ao acrescentar IA de entrada à vela forte coincidiu com US$ 87,16 a menos de custos e 95 entradas a menos. A seleção reduziu a atividade. A vantagem não demonstra que o modelo previa melhor o movimento bruto. Aumentar o alvo não teve efeito. Nenhuma posição da referência isolada saiu no alvo original.

## Comparação mensal com custos calibrados

| Período de 2026 | EURUSD isolado | Vela forte sem IA de entrada | Vela forte com IA | Corte após 5 min |
|---|---:|---:|---:|---:|
| Setembro | −12,60 | −65,80 | +0,30 | −8,90 |
| Outubro até 30/10 às 20h45 UTC | −54,10 | −63,50 | −12,30 | −41,10 |
| Novembro desde 02/11 | +11,10 | −12,96 | +10,20 | −11,10 |
| Dezembro até 14/12 | −13,60 | −3,20 | −8,40 | −19,90 |

## Método e limitações

- O rompimento é o primeiro fechamento além da máxima ou mínima das 20 barras precedentes. Na vela forte, o fechamento fica no terço extremo a favor do movimento e supera o nível por pelo menos 20% da amplitude da vela. Na regra de espera, o fechamento M15 seguinte ainda precisa estar além do mesmo nível. A entrada só ocorre depois desse fechamento.
- Londres e Nova York são janelas experimentais das 8h até antes das 17h no fuso de cada cidade, com horário de verão. A sobreposição exige ambas as janelas. Cada regra foi testada separadamente.
- A referência usa stop de 1,8 ATR e alvo de 2,625 ATR antes dos mínimos e arredondamentos. A variante de alvo usa 3,6 ATR. Mantive lote 0,10, saldo inicial de US$ 10 mil, limite de spread de 20% da distância ao stop, intervalos e gestão originais. O DD usa marcação por minuto, podendo omitir oscilações mais rápidas. O simulador verifica stops e alvos por cotação. Cada mês inicia sem posições e a curva de novembro é encadeada à de dezembro.
- A IA individual de entrada usa exemplos de agosto para setembro, agosto e setembro para outubro e agosto a outubro para novembro e dezembro. O XGBoost de saída usa somente rompimentos EURUSD anteriores. Foram 149 exemplos para outubro e 225 para novembro e dezembro. O modelo estima o benefício líquido de sair em vez de aguardar a gestão de referência, em unidades de risco. Só avalia a primeira leitura M1 negativa entre três e nove minutos, após as proteções existentes. A gestão regular com reanálise M5 foi mantida inclusive nos testes sem IA de entrada.
- Com custos calibrados, o spread histórico recebe quatro pontos adicionais, conforme 26 observações de dezembro. A calibração retrospectiva, a reutilização de períodos e a comparação de várias alternativas limitam a generalização. Setembro foi uma verificação complementar com menos histórico de treino. O corte de cinco minutos foi motivado pelo caminho das próprias operações. Os estudos exigem validação futura.
- No teste de custo alto, congelei as propostas geradas com as condições calibradas e reapliquei as regras de execução com spread 50% maior arredondado para fora, dois pontos de derrapagem por execução a mercado e US$ 6 por lote de ida e volta. Essa simulação isola a sensibilidade ao custo, mas permite que preços, vetos e intervalos mudem os negócios. Como controle, recalculei também a previsão de entrada e a exigência de retorno com custos altos. Nenhuma entrada de rompimento ocorreu de outubro a 14 de dezembro nesse cenário. O líquido inclui swap, spread e custos de execução uma única vez.

## Reprodução

Use os dados privados do estudo anterior. O HTML de diagnóstico contém operações simuladas individuais e fica fora do repositório. O JSON agregado é versionado.

```powershell
python docs/backtests/eur_breakouts.py sep
python docs/backtests/eur_breakouts.py
python docs/backtests/eur_results.py
python docs/backtests/eur_view.py ../EURUSD-Rompimentos.html
```
