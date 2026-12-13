# H1 baixista para RSI de 25 a 38 no Boom 1000

O teste reutiliza o [histórico de 60 dias](2026-12-13-boom-rsi25-h1-60-dias.md) da Deriv Demo, de 14 de outubro de 2026 às 00h a 13 de dezembro de 2026 às 00h, UTC, com fim exclusivo. O recorte inclui a [janela em que o filtro foi formulado](2026-12-13-boom-perdas-ultimos-20-dias.md). A comparação usa o mesmo capital inicial de US$ 10.000, a proteção de EMA50 corrigida, o intervalo após perdas e a gestão de posições do motor. Os controles reutilizam os replays salvos desse conjunto de dados.

## Regras comparadas

- **Regra atual.** Piso de RSI 38 para venda, com veto quando M15 ou H1 apontam claramente para alta.
- **RSI 25.** Piso de RSI 25, com os vetos de M15 e H1 da regra atual.
- **RSI 25 com H1 condicional.** Entre RSI 25 inclusive e 38 exclusivo, a entrada exige H1 claramente baixista. A partir de 38, vale o veto normal contra H1 de alta. O RSI abaixo de 50 no TrendShift e as proteções de M15 e contra picos continuam valendo.

O custo base usa spread histórico, dois pontos de slippage e swap estimado. Sob estresse, o spread é multiplicado por 1,5, o slippage passa a oito pontos e acrescentam-se US$ 6 de comissão por lote na operação completa. O drawdown é a queda máxima da equidade marcada a cada minuto. O simulador considera o stop primeiro quando stop e alvo são tocados na mesma vela M1.

## Resultado dos 60 dias

| Regra | Operações base | Líquido base | Drawdown base | Operações sob estresse | Líquido sob estresse | Drawdown sob estresse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Atual | 26 | +US$ 169,97 | US$ 31,65 | 25 | +US$ 15,78 | US$ 41,81 |
| RSI 25 | 62 | +US$ 348,14 | US$ 127,11 | 60 | −US$ 22,62 | US$ 146,62 |
| RSI 25 com H1 condicional | 48 | +US$ 294,33 | US$ 51,96 | 46 | +US$ 6,62 | US$ 61,60 |

Contra o RSI 25 sozinho, o H1 condicional reduziu o drawdown em US$ 75,15 no custo base e US$ 85,02 no estresse. O líquido caiu US$ 53,81 no custo base e subiu US$ 29,24 no estresse. A comissão simulada no estresse caiu de US$ 347,88 para US$ 262,68, com 14 operações a menos. A regra atual teve US$ 9,16 a mais de líquido e US$ 19,79 a menos de drawdown do que a variante sob custos maiores.

O replay confirmou que, das operações da variante sob estresse, 21 ocorreram no intervalo de RSI de 25 a menos de 38, todas com H1 baixista. As 25 entradas da regra atual apareceram nos mesmos minutos. O filtro mudou o ritmo e o dimensionamento das posições posteriores. A contagem do filtro foi de 105 avaliações de entrada bloqueadas em cada cenário de custo.

## Onde apareceu a melhora sob estresse

| Regra | 14/10 a 02/11 | 03/11 a 22/11 | 23/11 a 12/12 |
| --- | ---: | ---: | ---: |
| Atual | +US$ 1,87 | +US$ 6,06 | +US$ 7,85 |
| RSI 25 | +US$ 21,05 | +US$ 52,05 | −US$ 95,71 |
| RSI 25 com H1 condicional | −US$ 3,44 | +US$ 36,40 | −US$ 26,35 |

Os trechos agrupam as posições pela data de fechamento UTC no replay contínuo. A melhora em relação ao RSI 25 concentrou-se nos últimos 20 dias, com US$ 69,36 de redução no prejuízo. Nesse trecho, o filtro removeu as perdas de 30 de novembro às 03h25 e 10h25 e de 5 de dezembro às 23h55, em horário de Manaus, além de duas vendas vencedoras. A venda de 1º de dezembro com H1 baixista continuou elegível. As três somas foram arredondadas separadamente.

O bot permaneceu ativo na Deriv Demo, com novas entradas limitadas ao Boom 1000 sob a regra atual. O filtro foi testado apenas no replay. A validação confirmou que nenhuma posição nos cenários analisados atravessou uma lacuna dos dados.

## Reprodução

O conjunto `D:\trading\oracle-backtest-data\boom-60d-2026-12\deriv.json.gz` tem SHA-256 `7004c4a285ee459c49b883c98026cfd6fd8eaaa9457c522f7a0f6ac2b47240d2`. Foram usadas 86.380 velas M1. O replay pula os 20 minutos ausentes e a primeira avaliação de entrada após cada lacuna. As saídas da variante ficaram em `D:\trading\oracle-backtest-data\boom-rsi25-h1-condicional-60d`.

O [replay](replay_synthetics.py) recebe `--boom-relax-entry-rsi` e `--boom-require-bearish-h1-low-rsi`. Exemplo com custos de estresse, a partir da raiz do projeto.

```powershell
python docs/backtests/replay_synthetics.py --bundle D:/trading/oracle-backtest-data/boom-60d-2026-12/deriv.json.gz --engine deployed/pilot/engine --out h1-condicional-estresse.json --symbol 'Boom 1000 Index' --start 2026-10-14 --end 2026-12-13 --allow-m1-gaps --cooldown --boom-relax-entry-rsi --boom-require-bearish-h1-low-rsi --stress
```
