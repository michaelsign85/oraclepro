# EURUSD | Reteste no M15, confirmação no M1 e alvo de 2R

Simulação feita em 15/12/2026 com históricos da Deriv Demo. O teste não acessa a VPS e não envia ordens. [Métricas agregadas por período](eurusd-reteste-2026.json).

**Decisão** — manter em pesquisa. A regra sem IA teve o maior lucro entre 2 de novembro e 14 de dezembro, mas quatro operações que atravessaram o horário de rollover responderam por US$ 141,34 de US$ 177,84. A duração mediana foi de 82 minutos e a mais longa chegou a 72 horas e cinco minutos. O resultado não demonstra consistência no scalping. A queda no desempenho ao incluir setembro e outubro e a escassez de operações com IA impedem escolher um vencedor.

## Resultado com custos calibrados

Em US$, 0,10 lote e capital inicial de US$ 10.000. DD é a maior queda desde o pico, incluindo posições abertas a cada cotação. O líquido já desconta os custos.

| Período | Regra | Operações | Acertos | Custos | Líquido | DD |
|---|---|---:|---:|---:|---:|---:|
| Nov–dez | Sem IA | 29 | 14 | 25,26 | +177,84 | 57,50 |
| Nov–dez | XGBoost de rompimento | 4 | 3 | 3,63 | +65,37 | 27,36 |
| Nov–dez | XGBoost de reteste | 1 | 1 | 1,06 | +21,54 | 25,06 |
| Nov–dez | Sem IA, saída em até 60 min | 29 | 15 | 24,60 | +55,90 | 45,80 |
| Set–dez | Sem IA | 72 | 21 | 61,21 | +17,34 | 167,30 |
| Set–dez | XGBoost de rompimento | 19 | 4 | 14,38 | −13,33 | 97,26 |
| Set–dez | XGBoost de reteste | 6 | 3 | 4,71 | +32,64 | 25,06 |
| Set–dez | Sem IA, saída em até 60 min | 72 | 28 | 60,45 | −42,10 | 121,90 |

Nos 29 negócios recentes sem IA, o resultado bruto estimado foi +US$ 203,10. Foram US$ 24,20 de spread e US$ 1,06 de swap líquido pago. Os 14 ganhos atingiram o alvo e as 15 perdas atingiram o stop. O risco em dólares varia com a estrutura porque o lote foi mantido fixo. O resultado sem os quatro negócios com rollover seria +US$ 36,50 nesta lista e −US$ 124,00 na lista ampliada. Essa subtração é descritiva. O teste de uma hora simula uma regra de saída executável, incluindo as mudanças de ocupação e intervalo entre negócios.

### Distribuição do líquido por janela

| Janela de 2026 em UTC | Sem IA | XGBoost de rompimento | XGBoost de reteste | Sem IA até 60 min |
|---|---:|---:|---:|---:|
| Setembro | −91,10 | −69,40 | −1,70 | −59,90 |
| 1–30 out, até 20h45 | −69,40 | −9,30 | +12,80 | −38,10 |
| 2–30 nov | +183,94 | +46,37 | +21,54 | +38,30 |
| 1–14 dez | −6,10 | +19,00 | Sem entradas | +17,60 |

Os totais ampliados combinam os quatro intervalos disponíveis. As janelas começam sem posições, os controles são reiniciados e o patrimônio é encadeado para calcular o drawdown. Não há histórico simulado entre o fim da janela de outubro e o começo da janela de novembro.

## Custos altos

O cenário aumenta o spread calibrado em 50% com arredondamento para fora, adiciona dois pontos por execução a mercado e US$ 6 por lote de ida e volta. O alvo é tratado como ordem limitada e o stop usa a primeira cotação que dispara o nível com derrapagem adversa. Os dois modelos recalculados sob custo alto ficaram sem entradas em todos os períodos. Não há amostra para estimar o DD dos modelos nessa condição.

| Janela | Variante | Operações | Custos | Líquido | DD |
|---|---|---:|---:|---:|---:|
| Nov–dez | Sem IA | 23 | 51,71 | +151,04 | 65,10 |
| Nov–dez | Sem IA até 60 min | 24 | 54,95 | +27,60 | 51,30 |
| Set–dez | Sem IA | 53 | 122,71 | −61,26 | 220,30 |
| Set–dez | Sem IA até 60 min | 54 | 125,90 | −119,10 | 169,80 |

Como diagnóstico, preservei os sinais dos modelos calibrados e reapliquei a execução com custos altos. Na janela ampliada o filtro de rompimento fez 16 entradas, com custo de US$ 34,63, líquido de −US$ 30,13 e DD de US$ 116,46. O de reteste fez cinco entradas, com custo de US$ 10,76, líquido de +US$ 17,44 e DD de US$ 39,40. A execução pode mudar preço de entrada, extremo estrutural, tamanho de R e elegibilidade da ordem.

## Regras fixadas para o teste

1. A primeira vela M15 que fecha além da máxima ou mínima das 20 anteriores gera uma proposta. Aguardo até quatro velas M15 fechadas pelo primeiro toque no nível. O fechamento deve permanecer do lado do rompimento. Retorno para o lado oposto ou lacuna nas barras de espera cancela o sinal.
2. Depois de fechar o reteste, aguardo até cinco velas M1. A compra exige uma vela de alta fechando acima da máxima da anterior. A venda exige a condição inversa. Um fechamento de volta à faixa cancela o sinal. A entrada usa a primeira cotação do minuto seguinte. Sinais simultâneos dão prioridade ao rompimento mais recente.
3. Stop um ponto além do menor bid da compra ou do maior ask da venda, desde o início do reteste até o fechamento da confirmação. O alvo fica a duas vezes a distância entre o preço de execução e o stop. A relação 1:2 é bruta. Não há trailing, breakeven ou saída por IA. O cenário de uma hora é uma comparação adicional que encerra na primeira cotação a partir de 60 minutos, se a posição continuar aberta.
4. Horário ampliado, spread de até 20% do risco em preço, limites de distância da corretora, risco máximo de 1,5% por entrada, bloqueio por perda diária realizada de 5% em Manaus e até duas posições simultâneas do mesmo lado se a primeira estiver sem prejuízo. Intervalo de 15 minutos entre entradas, 30 após perda e 60 após três perdas consecutivas. Apenas EURUSD.
5. De 2 de novembro a 14 de dezembro houve 230 rompimentos, 44 confirmações e 15 vetos por spread na base calibrada. Com custos altos houve 20 vetos por spread e uma invalidação adicional na execução.
6. O spread histórico foi acrescido de quatro pontos conforme a calibração retrospectiva de dezembro da [análise anterior](2026-12-15-eurusd-rompimentos.md). Na base, comissão explícita e derrapagem são zero. O custo soma metade do spread de cada ponta, derrapagem e comissão, menos o swap assinado. O rollover é uma aproximação às 22h UTC em dias úteis, com cobrança tripla conforme a especificação do ativo. O bruto estimado repõe esses custos ao líquido. O teste confirmou a primeira e a última cotação bid de cada minuto contra as velas M1 disponíveis e os fechamentos M15 usados nos retestes confirmados.

## Comparação dos modelos

O filtro de rompimento é o [XGBoost individual anterior](2026-12-15-forex-pares.md), aplicado na primeira vela de rompimento. Ele foi treinado para a gestão anterior. O modelo de reteste foi treinado especificamente nos sinais confirmados, incluindo força da confirmação, distância ao nível, tempo de espera, spread e volatilidade. Ele estima o retorno bruto em unidades de risco e só permite entradas que superam o custo previsto. Os rótulos vêm das operações elegíveis simuladas individualmente e podem se sobrepor. O replay final aplica os limites de exposição.

A validação usa somente treino anterior à avaliação. O modelo novo recebeu 22 exemplos de agosto para setembro, 44 de agosto e setembro para outubro e 65 de agosto a outubro para novembro e dezembro. Usei 40 árvores de profundidade máxima dois, sem escolher parâmetros a partir dos resultados. As amostras são pequenas, os períodos já haviam sido estudados e a calibração posterior de custos limita a interpretação. O modelo de reteste só fez seis entradas no conjunto ampliado.

## Reprodução

A partir da raiz do projeto, com os históricos privados e modelos por par preparados. O painel HTML inclui operações simuladas e permanece fora do Git.

```powershell
python docs/backtests/eur_retest.py prepare
python docs/backtests/eur_retest.py run
python docs/backtests/eur_retest_view.py ../EURUSD-Reteste-M15-M1.html
python -m pytest -q tests/test_eur_retest.py
```
