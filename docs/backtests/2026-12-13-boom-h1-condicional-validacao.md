# Validação do H1 condicional no Boom 1000

O teste aplica as mesmas regras do [replay de 60 dias do H1 condicional](2026-12-13-boom-rsi25-h1-condicional.md) a nove dias completos, de 5 de outubro de 2026 às 00h até 14 de outubro de 2026 às 00h, UTC, com fim exclusivo. A janela termina no início daqueles 60 dias. Sete desses dias já integraram o [teste de outro ajuste de H1](2026-12-13-boom-rsi25-h1-validacao.md), que retirava o veto de alta. O MT5 remoto tinha limite de 100.000 velas e forneceu M1 completo nesta janela. A partir de 4 de outubro às 23h há uma hora de aquecimento M1, e os dados de M5, M15 e H1 começam em 21 de setembro.

## Regras comparadas

- **Regra atual.** RSI mínimo 38 e veto de alta no H1 e M15.
- **RSI 25 sozinho.** RSI mínimo 25 com os mesmos vetos.
- **RSI 25 com H1 condicional.** H1 baixista obrigatório para `25 ≤ RSI < 38`. A partir de RSI 38, valem os vetos da regra atual.

Cada simulação parte de US$ 10.000 e usa a correção da EMA50 após perdas, o mesmo intervalo, as proteções contra picos e a mesma gestão de posições. O cenário base inclui spread histórico, dois pontos de slippage e swap estimado. No estresse, o spread é multiplicado por 1,5, o slippage sobe para oito pontos e acrescentam-se US$ 6 de comissão por lote na operação completa. O drawdown é a queda máxima da equidade marcada por minuto. As entradas usam indicadores de velas fechadas. O simulador prioriza o stop se alvo e stop forem tocados no mesmo minuto.

## Resultados

| Regra | Operações base | Líquido base | Drawdown base | Operações sob estresse | Líquido sob estresse | Drawdown sob estresse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Atual | 7 | +US$ 27,88 | US$ 17,04 | 7 | −US$ 10,46 | US$ 22,76 |
| RSI 25 sozinho | 13 | +US$ 44,26 | US$ 40,24 | 11 | +US$ 7,80 | US$ 23,79 |
| RSI 25 com H1 condicional | 10 | +US$ 64,15 | US$ 17,04 | 9 | −US$ 0,12 | US$ 22,76 |

No custo base, o filtro melhorou o líquido do RSI 25 em US$ 19,89 e reduziu o drawdown em US$ 23,20. Uma das entradas barradas foi a venda de 7 de outubro às 07h45, horário de Manaus, com RSI 33,63 e H1 neutro, que perdeu US$ 39,37 no RSI 25 sozinho.

Sob estresse, o filtro reduziu o drawdown em US$ 1,03 e diminuiu o líquido em US$ 7,92 frente ao RSI 25 sozinho, a única regra com líquido positivo nessa condição. A comissão simulada foi de US$ 37,92 na regra atual, US$ 61,50 no RSI 25 e US$ 49,80 no H1 condicional. Comparada à regra atual sob estresse, a variante melhorou o líquido em US$ 10,34 com o mesmo drawdown. O filtro reduziu o número de operações e o drawdown frente ao RSI 25 nos dois modelos de custo. Nos 60 dias o filtro elevou o líquido sob estresse frente ao RSI 25. Nesta janela, o RSI 25 sozinho teve o maior líquido sob estresse.

## Dados e reprodução

O arquivo `D:\trading\oracle-backtest-data\boom-h1-condicional-validacao-2026-10\deriv.json.gz` contém 12.960 velas M1 no período sem minutos ausentes. Seu SHA-256 é `05895852883877f592a5405478566f482e0a1148d6f23f311b06081919f57f78`. A Deriv Demo estava conectada, com o bot ativo e execução habilitada, antes e depois da leitura do histórico. A estratégia de produção continuou com RSI 38 e veto de alta do H1. O filtro foi executado apenas no replay local.

Exemplo do [replay](replay_synthetics.py) com H1 condicional e custos maiores.

```powershell
python docs/backtests/replay_synthetics.py --bundle D:/trading/oracle-backtest-data/boom-h1-condicional-validacao-2026-10/deriv.json.gz --engine deployed/pilot/engine --out h1-condicional-estresse.json --symbol 'Boom 1000 Index' --start 2026-10-05 --end 2026-10-14 --cooldown --boom-relax-entry-rsi --boom-require-bearish-h1-low-rsi --stress
```
