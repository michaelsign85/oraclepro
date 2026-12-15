# Ouro na Deriv Demo, modelos e filtro M5

Janela de 10 de agosto de 2026 às 00h00 a 21 de agosto às 19h00 UTC, anterior à janela de treino estimada do candidato. Foram simulados quatro cenários, com saldo inicial de US$ 10.000 em cada corrida. O motor atual da VPS usa o candidato `225c2ef21b37`. A intervenção foi somente no replay local. A consulta à VPS confirmou o mesmo processo ativo com Ouro, Forex e BTC e sintéticos desligados.

## Resultados líquidos

| Cenário | Operações base | Líquido base (US$) | Drawdown base (US$) | Operações estresse | Líquido estresse (US$) | Drawdown estresse (US$) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Modelo atual | 199 | +159,01 | 310,30 | 187 | −9,19 | 311,10 |
| Modelo original | 79 | −142,99 | 393,32 | 77 | −226,96 | 435,53 |
| Técnica pura | 187 | −82,47 | 653,80 | 183 | −273,91 | 753,99 |
| Modelo atual + filtro M5 | 176 | −263,55 | 471,15 | 164 | −491,92 | 551,16 |

O modelo atual teve o maior líquido e o menor drawdown nos dois cenários de custos. Foi a versão com maior número de operações. No custo base, 163 de suas 199 entradas foram vendas. O modelo original teve 38 vendas entre 79 entradas e a técnica pura, 45 entre 187. Sob estresse, nenhuma versão terminou positiva.

O filtro M5 reduziu 23 operações em cada cenário de custos. Com ele, o resultado líquido caiu US$ 422,56 no base e US$ 482,73 no estresse. O drawdown aumentou US$ 160,85 e US$ 240,06, respectivamente. Foram registrados 76 e 82 vetos de sinal, incluindo reavaliações. O filtro permanece fora da VPS.

## Método

- Cada corrida usa os mesmos parâmetros de risco, janelas de negociação e gestão técnica do perfil demo. Os dois modelos usam o mesmo fluxo híbrido de entradas e a reavaliação de posições do motor. Na técnica pura, o Automatic Gold recebe direção de IA nula, o limiar de confiança deixa de depender do modelo e a reavaliação por IA fica desligada. Breakeven, trailing stop, monitor de posições e as demais regras de saída seguem no replay.
- O teste separado do filtro preserva o modelo atual. O veto atua apenas em `AI_CONFIRMED`. Para vendas, bloqueia se o histograma MACD (8, 21, 5) M5 já estiver positivo e tiver subido em relação à vela fechada anterior. Para compras, aplica a condição simétrica de histograma negativo em queda.
- O custo base usa o spread observado e derrapagem de dois pontos em ordens a mercado e stops. O estresse usa 1,5 vez o spread, derrapagem de US$ 0,05 no preço e comissão simulada de US$ 6 por lote por operação completa. Ambos incluem o swap estimado pelo simulador. A equidade é marcada no fechamento de cada M1 para calcular o drawdown. Quando stop e alvo são tocados dentro da mesma barra, o stop tem prioridade.
- O replay é isolado no ouro, sem competição por margem com os demais ativos. Os sinais usam apenas velas fechadas. O simulador segue o histórico M1, mesmo que o motor ao vivo consiga consultar posições com maior frequência. O M1 de agosto foi reconstruído de 3.275.244 ticks da Deriv. Foram usadas 13.487 velas M1 na janela, que reproduziram os preços de abertura, máxima, mínima e fechamento das 2.699 velas M5 de referência. Oito barras M5 tinham cotação em quatro de seus cinco minutos.

## Reprodução

Execute de `D:\trading\oraclepro` com TensorFlow 2.20 e Keras 3.16. Os JSON por operação ficam em `D:\trading\oracle-backtest-data\ouro-modelos-2026-08\resultados-verificados`.

```powershell
$replayData = 'D:/trading/oracle-backtest-data/ouro-modelos-2026-08'
$env:PYTHONPATH = 'D:/trading/oracle-backtest-data/keras316'
python -B docs/backtests/replay_gold_models.py `
  --bundle "$replayData/deriv-xau-2026-08-verificado.json.gz" `
  --start '2026-08-10T00:00:00' --end '2026-08-21T19:00:00' `
  --current 'deployed/state/training/candidate-225c2ef21b37.keras' `
  --original 'deployed/pilot/engine/models/lstm_metals.keras' `
  --out "$replayData/resultados-verificados" --jobs 3
```

| Entrada | SHA-256 |
| --- | --- |
| Histórico reconstruído | `64aeca05777b05060d5727f22e2c7ae4dff44c90ee71fb03a04be1cd6c164d46` |
| Modelo atual | `e1a8af124cefb1bdede4b71dd0bf8815c88e37cf061539393750edb34c2d1cea` |
| Modelo original | `ca20ac9d185a4a921424bd5ed4a6a8431882d6df273065466f78fc7c0e9332e0` |
