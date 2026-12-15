# Forex | Comparação de M5, M15 e M30

Estudo local de 15/12/2026. A Deriv Demo continuou com as regras em uso. Nenhum teste enviou ordens.

## Decisão

Manter M5 como referência para a próxima pesquisa. O conjunto de filtros em M5 reduziu a perda de US$ 701,33 para US$ 144,11 (79,5%) e o drawdown máximo de US$ 714,13 para US$ 161,10 (77,4%). O número de operações caiu de 637 para 212. O resultado líquido continuou negativo em cada par. Os dados ainda não justificam substituir a regra da demo por uma destas variantes.

A redução de custos estimados explica US$ 403,87 da diferença de US$ 557,22 entre a referência e o M5 filtrado. No M5, somar os custos estimados ao líquido dá apenas US$ 14,78 antes desses custos, cerca de US$ 0,07 por operação. Esse cálculo mantém as mesmas entradas e saídas e não simula ordens sem spread.

- No EURUSD, M15 perdeu menos que M5 nos dois meses com custos calibrados. Essa vantagem desapareceu no estresse.
- No GBPUSD, M15 ganhou US$ 34,90 em agosto e perdeu US$ 63,60 em setembro. O drawdown de US$ 78,70 foi maior que os US$ 62,00 do M5.
- No USDJPY, M5 teve a menor perda acumulada. O ganho de US$ 10,72 de agosto deu lugar à perda de US$ 27,05 em setembro.

Escolher a melhor vela de cada par depois de ver os resultados exigiria outro período de validação e uma nova simulação conjunta da exposição.

## Custos calibrados pela demo

Todas as cifras estão em dólares americanos. O líquido já desconta os custos. O drawdown mede a maior queda desde um pico anterior do patrimônio marcado a mercado por minuto. A carteira soma as curvas dos pares no mesmo relógio, preservando as diferenças de horário entre os picos.

| Regra | Par | Operações | Custos | Líq. ago. | Líq. set. | Líquido total | Drawdown máx. |
|---|---|---:|---:|---:|---:|---:|---:|
| Atual | EURUSD | 186 | 163,01 | −163,54 | −96,13 | −259,66 | 278,54 |
| Atual | GBPUSD | 182 | 185,95 | −142,68 | −118,38 | −261,05 | 280,75 |
| Atual | USDJPY | 269 | 213,79 | −96,79 | −83,82 | −180,62 | 184,30 |
| Atual | **Carteira** | 637 | 562,76 | −403,01 | −298,33 | −701,33 | 714,13 |
| M5 | EURUSD | 43 | 31,80 | −40,20 | −37,60 | −77,80 | 94,40 |
| M5 | GBPUSD | 60 | 54,23 | −9,80 | −40,18 | −49,98 | 62,00 |
| M5 | USDJPY | 109 | 72,86 | 10,72 | −27,05 | −16,33 | 45,25 |
| M5 | **Carteira** | 212 | 158,89 | −39,28 | −104,82 | −144,11 | 161,10 |
| M15 | EURUSD | 52 | 39,35 | −32,20 | −28,60 | −60,80 | 69,50 |
| M15 | GBPUSD | 46 | 42,75 | 34,90 | −63,60 | −28,70 | 78,70 |
| M15 | USDJPY | 95 | 63,97 | −58,56 | −51,69 | −110,25 | 111,33 |
| M15 | **Carteira** | 193 | 146,07 | −55,86 | −143,89 | −199,75 | 212,75 |
| M30 | EURUSD | 51 | 40,60 | −14,90 | −52,50 | −67,40 | 67,40 |
| M30 | GBPUSD | 45 | 46,95 | −52,10 | −37,90 | −90,00 | 109,90 |
| M30 | USDJPY | 67 | 54,83 | −4,55 | −72,36 | −76,92 | 93,97 |
| M30 | **Carteira** | 163 | 142,38 | −71,55 | −162,76 | −234,32 | 248,68 |

## Estresse de execução

| Regra | Par | Operações | Custos | Líq. ago. | Líq. set. | Líquido total | Drawdown máx. |
|---|---|---:|---:|---:|---:|---:|---:|
| Atual | EURUSD | 178 | 408,46 | −284,14 | −209,03 | −493,16 | 500,76 |
| Atual | GBPUSD | 172 | 432,08 | −291,70 | −227,88 | −519,58 | 540,98 |
| Atual | USDJPY | 255 | 517,47 | −251,65 | −226,41 | −478,06 | 478,06 |
| Atual | **Carteira** | 605 | 1358,01 | −827,49 | −663,31 | −1490,80 | 1490,80 |
| M5 | EURUSD | 22 | 46,90 | −19,10 | −29,10 | −48,20 | 62,00 |
| M5 | GBPUSD | 29 | 65,20 | −40,40 | −58,20 | −98,60 | 103,80 |
| M5 | USDJPY | 68 | 128,48 | −3,16 | −71,69 | −74,85 | 86,43 |
| M5 | **Carteira** | 119 | 240,58 | −62,66 | −158,99 | −221,65 | 236,53 |
| M15 | EURUSD | 35 | 74,95 | −48,10 | −33,40 | −81,50 | 89,30 |
| M15 | GBPUSD | 38 | 93,50 | 16,50 | −75,90 | −59,40 | 88,10 |
| M15 | USDJPY | 81 | 154,07 | −135,95 | −63,91 | −199,85 | 200,55 |
| M15 | **Carteira** | 154 | 322,52 | −167,55 | −173,21 | −340,75 | 352,45 |
| M30 | EURUSD | 47 | 102,70 | −51,40 | −83,10 | −134,50 | 134,50 |
| M30 | GBPUSD | 42 | 94,80 | −64,80 | −59,10 | −123,90 | 133,80 |
| M30 | USDJPY | 61 | 124,03 | −66,48 | −86,34 | −152,82 | 164,22 |
| M30 | **Carteira** | 150 | 321,53 | −182,68 | −228,54 | −411,22 | 418,82 |

## Método e limites

- Períodos UTC de 03 a 31 de agosto e de 01 a 30 de setembro de 2026. Duas simulações independentes com saldo inicial de US$ 10.000 e ordens de 0,10 lote. Cada mês inicia sem posições nem intervalos pendentes. A curva dos dois meses carrega o resultado financeiro de agosto para setembro. Arredondamentos podem produzir diferenças de um centavo.
- A referência reproduz a estratégia atual aproximando a barra em formação pelo primeiro preço, sem usar os extremos futuros. A simulação de agosto é a [validação anterior](2026-12-15-forex-validacao-agosto.md). Setembro usa os mesmos pesos e a mesma calibração.
- As alternativas usam barras fechadas para a entrada e as confirmações M15 e H1. A vela escolhida altera o momento do sinal, os indicadores, o horizonte observado pela rede e o ATR para o stop e o alvo iniciais. Os pesos da rede Forex são fixos, sem retreino específico por temporalidade. O teste não determina o que aconteceria com modelos especializados em M15 ou M30.
- Voto contrário da rede veta a entrada. O spread máximo é de 20% da distância ao stop inicial. EURUSD e GBPUSD compartilham o limite de uma posição por direção, com prioridade do EURUSD em empate. O XGBoost de saída do USDJPY, treinado em junho e julho, avalia a primeira observação negativa entre os minutos 3 e 9. Setembro já apareceu no treinamento de outro experimento, cujos pesos não entram aqui.
- Foram usados 28.252.556 ticks da Deriv para verificar stops e alvos na ordem em que os preços ocorreram. A gestão de risco, incluindo breakeven e trailing, foi reavaliada a cada minuto. A reanálise neural das posições manteve o M5. Quedas intraminuto podem escapar do drawdown. O teste não reproduz toda a latência e as rejeições da VPS.
- M30 construído a partir de dois quartos de hora completos. Os preços de abertura, máxima, mínima e fechamento das 3.024 velas de agosto coincidiram com o M30 direto do MT5.
- Cenário base com bid e ask históricos ajustados por 4 pontos de spread em EURUSD e GBPUSD e 6 pontos em USDJPY, a partir de 26 observações de dezembro. A calibração é retrospectiva. Comissão e derrapagem explícitas iguais a zero na base. No estresse, o spread calibrado aumenta 50% com arredondamento para fora. Somam-se dois pontos de derrapagem por execução a mercado e US$ 6 por lote de ida e volta. O filtro de spread pode mudar as entradas entre cenários.
- Os custos somam metade do spread de cada ponta, comissão e derrapagem, menos o swap líquido estimado com virada às 22h UTC. O resultado do USDJPY é convertido em dólares na simulação.

## Reprodução

[Métricas por período e por ativo](forex-temporalidades-20261215.json). Os históricos, os modelos e o ambiente de cálculo ficam fora do Git. Usar os insumos privados em `../oracle-backtest-data/forex-validacao-agosto` e `../oracle-backtest-data/forex-validacao-setembro`. Primeiro reproduzir o teste de agosto conforme o documento anterior, incluindo a referência e o M5 combinado. A seguir executar na raiz do projeto.

```powershell
python docs/backtests/forex_timeframes.py predict aug
python docs/backtests/forex_timeframes.py predict sep
python docs/backtests/forex_timeframes.py test aug
python docs/backtests/forex_timeframes.py test sep
python docs/backtests/forex_timeframes.py baseline sep
python docs/backtests/forex_timeframe_results.py
python docs/backtests/forex_timeframe_report.py
```

A pasta `../oracle-backtest-data/forex-temporalidades-20261215` recebe as curvas diárias, o resumo em JSON e o painel local `Forex-M5-M15-M30.html`.
