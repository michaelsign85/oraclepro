# Boom e Crash · Gen 1.0 · Scalping entre picos

**Decisão em 19/12/2026 — manter em pesquisa.** No cenário com spreads observados na Deriv Demo, nenhuma das sete candidatas com resultado positivo repetiu o ganho na amostra separada. A rotina não envia ordens. O teste é independente dos motores da demo e do QuantLab.

A hipótese é vender Boom em queda e comprar Crash em alta, encerrando a posição após poucos dólares. Segundo a [Deriv](https://deriv.com/derived-indices/crash-boom-indices), o número de ticks entre picos é uma média. Não há janela garantida para sair.

## Amostra inicial

Oito fins de semana completos entre 24/10 e 13/12/2026, horário UTC−4. Foram 5.399.090 ticks nos quatro ativos. Comparamos 5 condições de entrada × 3 alvos × 4 ativos × 2 ritmos. Cada uma das 120 configurações foi testada com três hipóteses de custos. Os resultados de configurações alternativas não devem ser somados.

### Tendência M1, alvo de US$ 1, frequência livre com pausas

Valores em dólares para 1 lote fixo por ordem. O drawdown mede a maior queda acumulada do saldo realizado desde um pico, incluindo o saldo inicial. Não incorpora resultados flutuantes.

| Ativo | Operações | Acertos | Ganho médio | Perda média | Pior | Bruto | Custos | Líquido | Drawdown |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Boom 1000 | 1.889 | 84,70% | 1,03 | −16,55 | −49,08 | 139,44 | 3.280,10 | −3.140,66 | 3.146,80 |
| Crash 1000 | 1.525 | 73,97% | 0,99 | −5,82 | −26,89 | −141,11 | 1.048,66 | −1.189,77 | 1.198,15 |
| Boom 500 | 1.798 | 77,31% | 1,02 | −5,86 | −19,20 | 2,60 | 980,01 | −977,41 | 978,43 |
| Crash 500 | 1.409 | 64,58% | 0,99 | −2,77 | −9,33 | −11,13 | 473,37 | −484,50 | 498,88 |

No Boom 1000, 271 operações perderam mais de US$ 2. A pior durou 100 segundos e perdeu o equivalente a 47,84 ganhos médios. Houve salto sem lacuna observada acima de 10 segundos. O corte virtual não limitou o prejuízo ao valor programado. Na versão com limite diário, o mesmo sinal teve 144 operações, 85,42% de acertos e líquido de −US$ 169,19.

## Validação em oito fins de semana anteriores

Selecionamos todas as variantes positivas no cenário de spread da demo. Foram 0 de 60 na frequência livre e 7 de 60 na limitada. Mantivemos parâmetros e custos fixos para repetir as sete entre 29/08 e 18/10/2026, período distinto e anterior à seleção. A validação usou 4.037.921 ticks dos três ativos selecionados. É uma verificação retrospectiva, sem teste futuro em conta.

| Ativo e sinal limitado | Alvo | Líquido inicial | Operações na validação | Custos | Líquido | Drawdown | Líquido em estresse |
|---|---:|---:|---:|---:|---:|---:|---:|
| Boom 500 · última vela | 3 | +35,12 | 62 | 33,67 | −98,02 | 98,02 | −78,37 |
| Crash 1000 · após salto | 3 | +7,48 | 66 | 44,71 | −83,22 | 104,19 | −96,82 |
| Crash 1000 · sem salto recente | 3 | +8,13 | 73 | 49,45 | −38,72 | 58,99 | −62,87 |
| Crash 500 · última vela | 1 | +7,62 | 100 | 33,10 | −13,44 | 32,33 | −39,96 |
| Crash 500 · última vela | 2 | +21,30 | 65 | 21,51 | −25,42 | 33,43 | −33,50 |
| Crash 500 · última vela | 3 | +22,06 | 60 | 19,86 | −17,39 | 27,25 | −26,42 |
| Crash 500 · sem salto recente | 2 | +11,84 | 62 | 20,52 | −40,96 | 48,17 | −44,63 |

Só as duas candidatas Crash 1000 tiveram lucro nas duas metades da amostra inicial. Ambas perderam nas duas metades da validação. No Crash 500 com alvo de US$ 1, o bruto de US$ 19,66 caiu para −US$ 13,44 com custos. Com o spread estreito do arquivo, essa configuração teria indicado +US$ 35,46.

## Regras e limitações

- Compra no Crash e venda no Boom. Usamos a variação favorável entre dois fechamentos M1 como base (`drift`). `trend` acrescenta EMA8 à frente da EMA21 na direção da operação e inclinação favorável da EMA8 em três barras. `aligned` também exige EMA3 e EMA6 alinhadas no M5 fechado. `post` e `quiet` usam a base e exigem que o último salto adverso observado no dia tenha ocorrido há 60 a menos de 180 segundos ou há pelo menos 300 segundos, respectivamente. Salto é uma variação adversa do preço médio superior a 0,02 por tick, uma aproximação operacional.
- Indicadores reiniciados por dia. Aquecimento de 30 minutos, inclusive após lacunas superiores a 10 segundos. Entrada no primeiro tick de 1 a 5 segundos depois do fechamento. Uma posição por simulação. Exige dados até o fim do prazo e um tick extra, descartando entradas no final do dia sem janela completa.
- Alvos de US$ 1, 2 e 3 após spread e desvio, antes do eventual swap, com duração máxima de 5, 7 e 10 minutos. Saída virtual no tick seguinte ao atingir o alvo, corte de US$ 2, salto adverso ou prazo. Stop da corretora simulado respeitando a distância mínima, executado na primeira cotação que o cruzar. Recusa entrada se o custo imediato já consumir US$ 2. Sem aumento de lote ou preço médio.
- Pausa de 3 minutos após ganho, 10 após perda e 60 após três perdas seguidas. Bloqueio diário a partir de US$ 300 de perda realizada. Na variação `cap_`, esperar ao menos uma hora entre saída e nova entrada e encerrar após duas perdas no dia ou dez operações. São hipóteses de laboratório, sem integração com os limites do robô.
- Custos em `history` usam o bid e ask do arquivo. Em `demo`, reconstruímos bid e ask em torno do ponto médio histórico com spread fixo observado em 19/12. Em `stress`, aplicamos 1,5 vez esse spread. Desvio de 2 pontos por lado, ou 8 no estresse. Swap estimado na passagem das 22h UTC, sem comissão adicional. O custo altera a trajetória das saídas e das entradas seguintes. O cenário de estresse pode ter menos perdas se executar menos operações. Boom 1000 no estresse ficou sem entradas pelo custo imediato.
- Conferência no MT5 no mesmo segundo mostrou 0,160 de spread no histórico recente do Boom 1000 e 1,7295 no preço de negociação. As diferenças afetam os quatro índices. O cenário de demo é uma estimativa com amostras pontuais. Faltam spreads negociáveis registrados continuamente, latência e preços efetivos das execuções. A simulação não mede a rentabilidade de outras regras ou lotagens.

| Ativo | Média das medianas diárias do spread histórico inicial | Spread usado na simulação da demo |
|---|---:|---:|
| Boom 1000 | 0,154625 | 1,7285 |
| Crash 1000 | 0,058063 | 0,677 |
| Boom 500 | 0,083125 | 0,539 |
| Crash 500 | 0,040375 | 0,327 |

## Reprodução

[Simulador](boom_crash_gen1.py) · [360 cenários iniciais](2026-12-19-boom-crash-gen1.csv) · [21 cenários de validação](2026-12-19-boom-crash-gen1-validacao.csv) · [testes](../../tests/test_boom_crash_gen1.py)

Executar na raiz do projeto com NumPy, pandas e pytest. Os arquivos privados ficam em `../oracle-backtest-data/boom-crash-gen1/`. Cada linha contém BC, índice do ativo em SPECS, época inicial em segundos, contagem e três vetores int32 little-endian em zlib e base64. Os vetores representam deltas em ms desde o início do dia, deltas de bid e spread absoluto em unidades de 0,0001.

```text
python -B docs/backtests/boom_crash_gen1.py
python -B docs/backtests/boom_crash_gen1.py --validation
python -B -m pytest -q tests/test_boom_crash_gen1.py
```

| Arquivo | SHA-256 |
|---|---|
| ticks.txt | 43A94D987F361F7CD760E312C9CAD98EC43E77B80B0D16DFFAB65031F925DBA1 |
| validation.txt | 9024F84AE1BF4CD28B31193C8FDDADFEB5F7DEF73DBA46B20BEAE5C19BDB0DB6 |
