# QuantLab Gen 5 — BTCUSD da Deriv em compras e vendas

**Decisão de pesquisa em 15/12/2026 — CASH.** Nenhum candidato passou na seleção. O teste independente do processo de escolha mostrou que até o melhor controle técnico de 2026 ficou negativo no estresse. Não houve publicação na VPS, mudança da demo, consulta a um modelo pago ou envio de ordens.

## Teste de janeiro a 14 de dezembro de 2026

Cada linha é uma carteira independente com US$ 10 mil e até uma posição. As direções isoladas não se somam. Na coluna de operações, a primeira contagem é da base e a segunda é do estresse. Os custos estão descontados uma única vez. O drawdown (DD) é a maior queda em dólares desde o pico do patrimônio.

| Regra | Direção | Operações | Custos | Líquido | DD | Custos altos | Líquido sob estresse | DD sob estresse |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Rompimento | Compra | 76 / 76 | 61,91 | −190,95 | 283,00 | 114,34 | −200,02 | 289,44 |
| Rompimento | Venda | 95 / 93 | 72,97 | +4,32 | 446,91 | 138,20 | −135,19 | 582,58 |
| Rompimento | Ambos | 171 / 169 | 132,67 | −151,80 | 526,67 | 251,49 | −307,97 | 658,72 |
| Reversão | Compra | 160 / 161 | 105,15 | −474,61 | 484,57 | 218,25 | −642,72 | 652,06 |
| Reversão | Venda | 152 / 153 | 109,10 | −243,43 | 457,32 | 220,58 | −385,95 | 540,41 |
| Reversão | Ambos | 283 / 286 | 189,45 | −670,86 | 686,51 | 391,31 | −885,33 | 901,11 |
| Tendência H4 | Compra | 128 / 130 | 81,02 | −538,82 | 690,06 | 174,32 | −718,60 | 845,86 |
| Tendência H4 | Venda | 175 / 177 | 86,63 | −527,37 | 820,12 | 216,17 | −727,02 | 993,81 |
| Tendência H4 | Ambos | 289 / 293 | 153,47 | −1.138,48 | 1.295,71 | 354,04 | −1.511,95 | 1.594,62 |

A tabela descreve os controles sem filtro de IA. Nas variantes com filtro houve zero execuções. Um DD zero por inatividade não valida o modelo.

- O rompimento vendido havia gerado +431,76 na base e +332,07 no estresse em 2025. Em 2026, 41 das 95 vendas na base ganharam. Retirar o melhor negócio por subtração simples deixaria −39,24. O percentil 5 do líquido reamostrado ficou em −453,03.
- Dos 72,97 de custo estimado dessas vendas em 2026, 67,75 vieram do swap, 5,21 do spread e 0,01 da derrapagem. O resultado é sensível ao financiamento. Os negócios efetivamente selecionados podem mudar no estresse.
- Os controles combinados de rompimento, reversão e tendência renderam +224,07, +214,15 e +228,17 na base de 2025. Todos perderam em 2026. Somar de volta os custos estimados ainda deixaria os três negativos em 2026.
- Repetir 2026 com saídas H1 em vez de M15 manteve o líquido arredondado em todas as linhas. No rompimento vendido o DD base passou de 446,91 para 420,18. O detalhamento da curva importa.

## Protocolo

1. A consulta de leitura à ponte do MT5 retornou 44.234 barras H1 desde 27/11/2021 e 33.913 M15 desde 26/12/2025. O corte exclusivo foi 15/12/2026 às 00h UTC. Houve 15 horários H1 e 21 M15 ausentes entre os extremos. As 8.478 aberturas em comum coincidiram com tolerância de um ponto. Lacunas ficam explícitas. Exigem-se 144 horas de histórico contínuo antes do sinal. Posições sobre lacunas usam a próxima cotação disponível e são marcadas. Na base de 2026 nenhuma venda por rompimento cruzou lacuna. Nas duas outras carteiras combinadas, três operações em cada uma cruzaram lacunas.
2. Os sinais da [Gen 4](quantlab-gen4-ev.md) usam preços de fechamento H1 e a direção inversa simétrica para venda. Rompimento da faixa das 48 horas anteriores com ATR acima da sua média, retorno de um desvio padronizado extremo ou cruzamento da média de 12 horas na tendência das médias H4 de 6 e 30 períodos. Uma hora inteira separa o fechamento do sinal da entrada. A posição vence após 48 h ou na fronteira da janela. Stop em 2 ATR e alvo em 3 ATR, risco inicial estimado de até 0,3% do saldo, exposição até 25%, lote em passos de 0,01 e distância mínima de US$ 20. Se ambos os limites aparecem na mesma vela, prevalece o stop salvo alvo já cruzado na abertura. Saltos contra a posição podem exceder o risco planejado.
3. O Gradient Boosting da Gen 4 foi retreinado com dados da Deriv, lado da operação e volume de ticks. Não se presumiu acesso ao livro de ordens, ao volume agressor ou ao funding da Binance. Treino em 2022–2023 com 2.779 exemplos e calibração em 2024 com 1.459. O alvo é o líquido em dólares no estresse. Excluem-se rótulos sobre lacunas e horizontes incompletos. Eventos sobrepostos recebem peso menor. A inclinação calibrada, restrita ao intervalo de zero a um, ficou em zero. A previsão ficou constante em −0,14767 dólar para os 1.304 sinais de 2026. A calibração não encontrou relação positiva utilizável. O limite de +1 dólar permaneceu fixo.
4. A decisão em 2025 foi salva e identificada por hash antes de calcular os resultados de 2026. O candidato precisava de pelo menos 30 operações, nenhuma sobre lacuna, DD de até US$ 500 e ganho positivo superior ao controle, com percentis 5 positivos tanto para o resultado como para a diferença pareada nos dois custos. Foram feitas 10 mil reamostragens circulares dos resultados diários em blocos de dois dias, sem correção para comparações múltiplas. Não houve consulta a LLM. O período de teste é posterior à seleção, mas partes do histórico já foram utilizadas no projeto.
5. O [simulador](../../gen5.py) marca o patrimônio na abertura, nos fechamentos com posição e nas saídas. DD não inclui todos os extremos intrabar. Para 2025 e treino usam-se H1. Em 2026 usam-se M15 e uma checagem H1. Barras são bid e o ask é estimado pelo último spread positivo encerrado. A base considera dois pontos de derrapagem a mercado (US$ 0,002 por BTC), sem comissão separada. No estresse o spread tem piso de US$ 25 por BTC, derrapagem de US$ 2 por execução a mercado e comissão de US$ 6 por lote completo. Limites são executados no alvo. O custo atribuído soma meio spread de cada ponta, derrapagem, comissão e financiamento líquido.
6. O swap é uma aproximação seguindo o simulador anterior. O snapshot trouxe taxa anual de −17,59% nos dois lados, modo 5, ano de 360 dias e segunda-feira como dia triplo. Usou-se 22h UTC e fator um nos demais dias, inclusive fins de semana, pois os multiplicadores diários vieram vazios. A taxa atual não recompõe todas as mudanças históricas. Consulte a [referência MQL5](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants) e as [especificações da Deriv](https://deriv.com/trading-specifications). Conferir cobranças realizadas antes de concluir que uma margem pequena é executável.

## Reprodução local

A partir da raiz, com Python 3.11, pandas 2.3, NumPy e scikit-learn, usar uma pasta de saída nova. O arquivo privado contém somente as velas e especificações do BTCUSD. O [resumo agregado](quantlab-gen5-deriv.json) inclui o SHA-256 da entrada, do modelo e da seleção. Modelos, extratos e dados de mercado ficam fora do Git.

```powershell
python -B gen5.py ../oracle-backtest-data/gen5-btcusd-20261215.json.gz ../quantlab-results/gen5-replica
python -B gen5_audit.py ../quantlab-results/gen5-replica
python -B gen5_report.py ../quantlab-results/gen5-replica
python -B -m pytest -q tests/test_gen5.py
```

A auditoria reconcilia 108 cenários e 9.387 registros de operações, incluindo repetições entre cenários. Confere a identidade do modelo, o resultado por operação, a exposição, os custos totais e o limite inferior do DD pelos negócios realizados. O arquivo report.html abre localmente sem acessar a corretora.
