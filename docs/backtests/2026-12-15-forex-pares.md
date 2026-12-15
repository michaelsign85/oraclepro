# Forex por par | 15 de dezembro de 2026

**Decisão** — preservar a demo e continuar a pesquisa por par. O treino individual aumentou a frequência e piorou o desempenho nos três pares. A comparação mais favorável aos modelos individuais ocorreu no EURUSD com margem extra. A perda caiu de US$ 13,10 para US$ 1,00, com apenas oito negócios na versão individual e nenhum sob custos altos.

## Comparação com os mesmos custos e horários

Simulação de 2 a 30 de novembro e 1 a 14 de dezembro de 2026 em UTC. Valores em US$ depois dos custos. O DD máximo mede a queda a partir do pico do patrimônio conjunto a cada minuto. Sem entradas aparece como traço. O [arquivo de métricas](forex-pares-2026.json) detalha cada par e período.

| Variante | Nº | Custos | Líquido | DD | Nº alto | Custos altos | Líquido alto | DD alto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Compartilhado | 113 | 76,44 | −56,68 | 72,53 | 10 | 19,11 | −17,23 | 27,36 |
| Compartilhado com margem | 54 | 32,75 | −18,05 | 33,76 | 0 | — | — | — |
| Individual | 290 | 216,70 | −262,40 | 274,17 | 15 | 28,84 | −20,23 | 33,17 |
| Individual com margem | 121 | 77,81 | −52,80 | 97,70 | 1 | 1,79 | −6,54 | 6,54 |
| Individual só com rompimento | 156 | 101,62 | −73,65 | 112,10 | 12 | 21,52 | −31,95 | 39,46 |
| Individual só com reversão | 35 | 25,07 | −73,15 | 76,74 | 0 | — | — | — |
| Individual só com pullback | 136 | 113,38 | −138,74 | 158,08 | 6 | 12,73 | +20,56 | 5,95 |
| Combinação escolhida em outubro | 20 | 18,45 | −55,50 | 66,60 | 0 | — | — | — |

O individual sem margem perdeu US$ 205,72 a mais que o compartilhado. Os custos estimados aumentaram US$ 140,26. Somando os custos de volta ao líquido de cada lista, o resultado bruto estimado caiu de +US$ 19,76 para −US$ 45,70. A taxa de acerto caiu de 54,9% para 48,3%. A perda média diminuiu de US$ 4,96 para US$ 4,32, mas o ganho médio também diminuiu de US$ 3,17 para US$ 2,75.

## O que vale investigar em cada par

Resultados líquidos com custo calibrado. Cada estratégia isolada conserva o filtro XGBoost individual, com as alternativas restritas antes da seleção. Os cenários não se somam.

| Par | Compartilhado | Individual | Individual com margem | Rompimento | Reversão | Pullback |
|---|---:|---:|---:|---:|---:|---:|
| EURUSD | −25,10 | −39,00 | −1,00 | −5,40 | −10,50 | −7,60 |
| GBPUSD | −7,80 | −102,80 | −4,70 | −5,60 | −47,90 | −70,00 |
| USDJPY | −23,78 | −120,60 | −47,10 | −62,65 | −14,75 | −61,14 |

- **EURUSD** — estudar primeiro os rompimentos em M15. Houve 20 acertos em 33 entradas. O ganho médio foi US$ 3,44 e a perda média US$ 5,70. O resultado passou de +US$ 9,60 em novembro para −US$ 15,00 em dezembro. Vale investigar quanto os rompimentos avançam antes de devolver o ganho, comparando o risco inicial com o movimento disponível.
- **GBPUSD** — estudar a frequência por sessão e o custo do spread. Com margem extra, o modelo individual fez 12 negócios, pagou US$ 13,95 de custos e perdeu US$ 4,70. O compartilhado com margem absteve-se em todo o período. O ponto de comparação é frágil.
- **USDJPY** — reavaliar o M5 e a frequência. O individual fez 179 operações, perdeu US$ 120,60 e teve DD de US$ 147,86. O compartilhado com margem fez 47, perdeu US$ 4,95 e teve DD de US$ 31,37. Uma comparação com M15 deve usar os mesmos filtros, custos e períodos.

### Por que o pullback ganhou com custos altos?

O spread e o custo previsto participam da seleção. O cenário alto abriu seis negócios, todos vencedores. Só quatro coincidiram em par, instante e direção com as 136 entradas do cenário calibrado. Nessas quatro, o líquido caiu de US$ 16,08 para US$ 13,30 quando os custos subiram. O restante da diferença envolve outras entradas e saídas. Em outubro, o mesmo teste de pullback com custos altos perdeu US$ 17,33 em oito negócios.

## Separação temporal e escolha da estratégia

Para outubro, os três modelos individuais usaram agosto e setembro. Para novembro e dezembro, receberam também outubro. As amostras de treino por par foram 624 e 957 para EURUSD, 410 e 629 para GBPUSD, 1.278 e 1.976 para USDJPY. Cada conjunto soma a mesma quantidade de exemplos do [modelo compartilhado](2026-12-15-forex-orquestrador.md). O treino usa os negócios simulados do horário anterior, com exemplos potencialmente sobrepostos. Os modelos individuais conservam os mesmos atributos, hiperparâmetros e critérios de custo. Apenas a seleção de entrada foi individualizada. A gestão e a reanálise permanecem iguais às do [estudo de sessão ampliada](2026-12-15-forex-sessao.md).

Adotei como triagem exploratória ao menos dez negócios em outubro e lucro após excluir o melhor dia de variação patrimonial em UTC. Nenhuma das cinco variantes individuais passou em nenhum par. A escolha do mínimo de dez é uma convenção deste experimento e não demonstra significância estatística.

Para testar a ideia de usar uma regra diferente por par, fiz uma segunda comparação usando a estratégia isolada de maior líquido positivo em outubro, mesmo com pouca evidência. O EURUSD ficou com pullback (+US$ 16,70 em nove negócios), o GBPUSD com reversão (+US$ 11,20 em 13) e o USDJPY sem entradas porque todas perderam. Mantive essa escolha fixa em novembro e dezembro, com os modelos retreinados até outubro. O resultado foi −US$ 7,60 no euro e −US$ 47,90 na libra. Os dois períodos já foram usados em estudos anteriores. É uma checagem retrospectiva e precisa de dados futuros para confirmação.

## Execução e reprodução

As simulações usam US$ 10 mil de saldo inicial, 0,10 lote, entrada em vela fechada M15 no euro e na libra e M5 no iene. Os dois primeiros compartilham limite de exposição na mesma direção. Stops e alvos usam cotações e o acompanhamento M1 pode deixar de capturar oscilações intraminuto. Cada mês começa sem posições. A curva agregada carrega o resultado de novembro. A margem exige previsão bruta acima de duas vezes o custo estimado. A contabilidade deduz os custos uma única vez.

A calibração soma 4 pontos de spread no euro e na libra e 6 no iene a partir de 26 medições de dezembro. Essa estimativa posterior limita a validação histórica. O cenário alto amplia o spread calibrado em 50% com arredondamento para fora, adiciona dois pontos de derrapagem por execução a mercado e US$ 6 por lote de ida e volta. O líquido considera o swap.

Após gerar os dados privados dos estudos anteriores, execute na raiz do projeto. O último comando requer somente Python e o JSON agregado. Os modelos, históricos e ordens individuais ficam fora do Git.

```powershell
python docs/backtests/forex_pairs.py train
python docs/backtests/forex_pairs.py run all reserve
python docs/backtests/forex_pairs.py run breakout reversal pullback
python docs/backtests/forex_pair_choice.py
python docs/backtests/forex_pair_results.py
python docs/backtests/forex_pairs_view.py ../Forex-Pares-2026.html
```
