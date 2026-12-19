# Gen 1.1 · Boom 500 e Crash 500

**Decisão de 19/12/2026 — manter em pesquisa.** Nenhuma das seis alternativas teve lucro agregado com o spread da demo, inclusive ao zerar o desvio de execução. Nenhuma mudança na demo ou no QuantLab. Cada linha é uma simulação isolada.

## Períodos e custos

Usamos fins de semana em UTC−4. De 09/05 a 28/06/2026, separamos seis fins de semana para treino e dois para definir o limite do XGBoost por ativo. Os 24 fins de semana seguintes somaram 8.089.957 ticks em 48 dias por ativo. A primeira janela de avaliação contém datas inéditas para a Gen 1.0. As duas seguintes já tinham sido estudadas na geração anterior. Todas ficaram fora do treinamento.

- J1 · 04/07 a 23/08, validação adicional
- J2 · 29/08 a 18/10, replicação
- J3 · 24/10 a 13/12, replicação mais recente

Na Deriv Demo em 19/12, a partir de 06:44 UTC, observamos 61 cotações distintas por horário no Boom e 56 no Crash durante cerca de um minuto. Medianas de spread de 0,539 e 0,327, contra 0,090 e 0,042 na série de ticks da hora anterior. Reconstruímos bid e ask em torno do preço médio histórico com as medianas ao vivo. A [conta Standard da Deriv](https://deriv.com/trading-platforms/deriv-mt5) informa comissão zero. Não houve execuções nesses dois ativos nos 60 dias consultados para estimar o desvio real. Por isso os resultados modelam os custos, sem alegar que reproduzem os preços de execução passados.

O cenário principal considera 0,002 por lado de desvio, totalizando US$ 0,543 no Boom e US$ 0,331 no Crash por lote completo de ida e volta. O cenário sem desvio preserva o spread. No estresse, usamos 1,5 vez o spread e 0,008 por lado. Todas as simulações terminaram sem cobrança de swap na convenção das 22h UTC. Custos diferentes podem alterar entradas posteriores por causa da pausa diária.

## Regras isoladas

Referência da Gen 1.0 com última vela M1 fechada favorável, venda no Boom e compra no Crash. Um lote, alvo e corte virtual de US$ 2, sete minutos de prazo, uma posição por vez. Aguardar uma hora após a saída e parar após duas perdas no dia ou dez entradas. A janela de aquecimento é de 30 minutos após o início diário e lacunas superiores a dez segundos. Cada alternativa altera apenas a dimensão descrita.

| Código | Regra |
|---|---|
| A15 / A30 / A60 | Encurtar o prazo para 15, 30 ou 60 segundos. |
| B | Trocar a entrada M1 por um salto seguido por dois ticks na direção habitual. Entrar no terceiro tick após o salto em até cinco segundos. |
| C | Exigir avanço favorável nos últimos dez ticks superior ao dos dez anteriores. |
| D | Usar lote mínimo de 0,20 com alvo e corte de US$ 0,40. |
| E | Aceitar somente sinais M1 que o XGBoost classifica abaixo do limite de risco de salto. |
| F | Inverter a direção nas mesmas oportunidades M1, comprando Boom e vendendo Crash para capturar o salto. |

Tratamos como salto o movimento de mais de 0,02 contra a direção habitual em um tick. A saída virtual ocorre no tick seguinte ao primeiro evento entre salto, alvo, corte e prazo. O stop simulado executa na primeira cotação que o cruza e respeita a distância mínima de 1,173 no Boom e 0,927 no Crash. Um salto pode ultrapassar o stop. A contagem diária de perdas é independente por variante e ativo.

## Resultados em US$

J1 a J3 mostram o lucro líquido em cada janela. Custos, líquido e drawdown máximo (DD) se referem à série concatenada de 24 fins de semana, com saldo realizado desde o início. O DD exclui prejuízos flutuantes. As colunas são arredondadas separadamente.

| Ativo | Regra | Ordens | J1 | J2 | J3 | Custos | Líquido | DD |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Boom | Referência | 265 | −26,64 | −81,07 | −0,48 | 143,90 | −108,19 | 129,67 |
| Boom | A15 | 96 | −23,64 | −23,53 | −11,06 | 52,13 | −58,22 | 58,22 |
| Boom | A30 | 96 | −29,38 | −38,57 | −16,92 | 52,13 | −84,87 | 84,87 |
| Boom | A60 | 321 | −69,44 | −87,74 | −94,47 | 174,30 | −251,64 | 252,71 |
| Boom | B | 260 | −34,65 | −23,05 | −60,43 | 141,18 | −118,14 | 133,79 |
| Boom | C | 298 | +2,92 | −69,65 | +33,48 | 161,81 | −33,24 | 97,91 |
| Boom | D | 265 | −5,33 | −16,21 | −0,10 | 28,78 | −21,64 | 25,93 |
| Boom | E | 252 | −39,75 | −65,49 | −96,41 | 136,84 | −201,65 | 213,96 |
| Boom | F | 123 | +9,46 | +2,24 | −36,07 | 66,79 | −24,36 | 56,63 |
| Crash | Referência | 230 | −9,80 | −25,42 | +21,30 | 76,13 | −13,93 | 65,71 |
| Crash | A15 | 96 | −7,47 | −7,53 | −7,61 | 31,78 | −22,62 | 22,62 |
| Crash | A30 | 96 | −5,94 | −4,56 | −10,64 | 31,78 | −21,14 | 21,14 |
| Crash | A60 | 342 | −24,52 | −68,73 | −44,26 | 113,20 | −137,51 | 137,78 |
| Crash | B | 199 | −18,93 | −40,41 | −13,58 | 65,87 | −72,93 | 101,00 |
| Crash | C | 197 | −24,14 | −42,73 | −7,64 | 65,21 | −74,51 | 82,77 |
| Crash | D | 230 | −1,96 | −5,08 | +4,26 | 15,23 | −2,79 | 13,14 |
| Crash | E | 198 | −2,91 | −52,37 | −0,45 | 65,54 | −55,73 | 73,44 |
| Crash | F | 129 | −12,14 | −36,38 | −29,74 | 42,70 | −78,25 | 83,01 |

## Por que a estratégia falhou

Em uma análise separada, consideramos o melhor preço observado até o prazo em cada um de 119.042 sinais M1, incluindo os descartados pelas pausas, com janelas completas e sem intervalos superiores a dez segundos. Esse cálculo conhece o futuro e serve apenas como limite superior. Em 15 segundos nenhum sinal cobriu os custos. Em 30 segundos só três cobriram. Em 60 segundos 84.755 poderiam pagar os custos, mas nenhum atingiu US$ 2 líquidos com um lote. No teste executável A60 o ganho médio foi US$ 0,14 contra perda média de US$ 3,65 no Boom e US$ 0,05 contra US$ 1,85 no Crash.

O XGBoost por ativo estimou o risco de salto nos 420 segundos seguintes. Usou idade e tamanho do último salto e variação, soma dos quadrados e número de saltos em janelas de 5 a 500 ticks anteriores. O limite ficou congelado no primeiro quartil das previsões da calibração. Nas seis avaliações, AUC de 0,491 a 0,513, próxima do acaso. Os rótulos de sinais próximos se sobrepõem. A contagem não representa observações independentes.

## Arquivos e reprodução

[Simulador](boom_crash_gen11.py) · [comparações por período e custo](2026-12-19-boom-crash-gen11.csv) · [XGBoost](2026-12-19-boom-crash-gen11-xgb.csv) · [janelas curtas](2026-12-19-boom-crash-gen11-scan.csv) · [testes](../../tests/test_boom_crash_gen11.py)

Com os dois arquivos privados da [Gen 1.0](2026-12-19-boom-crash-gen1.md) e `pre-gen11.txt` em `../oracle-backtest-data/boom-crash-gen1/`, executar na raiz do projeto. SHA-256 do arquivo adicional `2baf402d2e799ad1490b8572d49fca8a642f39bb237358367696c314a7469c1e`. XGBoost 3.2.0, scikit-learn 1.9.1. O simulador grava os detalhes de cada operação em `gen11-trades.csv` na pasta privada.

```powershell
$env:PYTHONPATH = (Resolve-Path ../oracle-backtest-data/ouro-models-libs).Path
python -B docs/backtests/boom_crash_gen11.py
python -B -m pytest -q tests/test_boom_crash_gen1.py tests/test_boom_crash_gen11.py
```
