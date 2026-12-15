# Gen 2 · BTC/USDT à vista — protocolo e validação

**Decisão: ficar em caixa (`CASH`).** O GPT-6.3 Astra e a classificação local independente recusaram as três alternativas. Nenhuma regra foi promovida, nem mesmo à demo. Isto é um experimento histórico separado do motor anterior e não mede o desempenho do BTCUSD da Deriv. Caixa rende zero por hipótese; não foram modelados juros, impostos, risco de contraparte, custo da consulta de IA ou desvalorização da moeda de referência.

## Dados públicos e separação temporal

[Arquivos mensais públicos da Binance](https://data.binance.vision/?prefix=data/spot/monthly/klines/BTCUSDT/1h/) · BTCUSDT, spot, velas H1. Foram verificados 60 arquivos ZIP contra SHA-256 publicado na mesma origem. Isso testa integridade, não validação independente das cotações. A coleta não utiliza conta, token ou SDK. A data de abertura deve coincidir com a hora UTC; a data de fechamento deve corresponder ao último instante da hora no formato original (milissegundos até 2024 e microssegundos desde janeiro de 2025). O coletor rejeita registros duplicados, fora de ordem, preços inválidos, mês excessivamente incompleto e arquivo inesperado; não extrai ZIP no disco.

Número de horas esperadas: 43.824, de dezembro/2021 a novembro/2026 inclusive, contando o aquecimento. Foram usadas 43.821 velas completas. O intervalo iniciado às 04h UTC em 24/dez/2021 foi encurtado e excluído. Faltaram também 12h e 13h UTC de 24/mar/2023. Não se preenchem preços; após lacunas a entrada requer 144 velas consecutivas completas. Uma posição da tendência H4 em cada cenário de 2023 atravessou a interrupção e foi sinalizada. SHA-256 do manifesto com meses, hashes e contagens: `7c9583932eed5ce5ac5a9dd225bb61c829e0924f849d3fba0bbb9929585d8600`.

1. **Descoberta (2022–24):** três anos independentes, base e estresse. O seletor local exige 30 entradas, queda máxima até 500 USDT e nenhuma operação sobre lacuna em cada combinação. Exige lucro líquido em pelo menos dois anos sob estresse e média positiva de líquido menos meia queda máxima nesse cenário. Entre elegíveis vence a melhor média. A consulta opcional ao Astra envia apenas estatísticas agregadas da descoberta, explicitando a alternativa de abstenção. Não inclui dados de conta, preços individuais nem o resultado da classificação local. A decisão é armazenada antes da leitura dos resultados de 2025 e 2026. A coleta em si já havia conferido datas e integridade de todos os arquivos. A separação não demonstra que um modelo de linguagem desconhece os mercados históricos.
2. **Confirmação (2025):** o Astra não pode reverter o veto local. Para manter uma regra válida exigem-se os mesmos critérios de amostra, lacunas e queda em 2025, além de líquido e P5 positivos em ambos os custos. Falha ou abstenção implica caixa. Uma segunda trava é registrada antes do teste final.
3. **Teste final (01/jan a 30/nov/2026 UTC):** não escolhe parâmetros. As demais regras ficam como comparadores, sem substituir a decisão. Os comparadores passivos são caixa e uma compra inicial de até 25% do capital com liquidação ao fim de cada período.

Cada trajetória começa com 10.000 USDT, sem venda a descoberto, sem dívida e com uma posição por vez. Não somar janelas anuais como uma carteira contínua. O intervalo de Wilson para acertos é descritivo e não corrige dependência. O P5 usa o [bootstrap circular de resultados realizados por dia](../regimes.md) com 10.000 trajetórias, incluindo dias inativos; não é um limite garantido para o futuro.

## Regras fixas e execução simulada

- `BREAKOUT`: o último fechamento supera as máximas das 48 horas precedentes, e o ATR de 14 horas supera sua média de 48 horas.
- `REVERSION`: o desvio padronizado em 24 horas volta de abaixo de −2 para o intervalo [−2, −0,5), com fechamento crescente.
- `TREND_4H`: recuperação acima da média móvel de 12 horas com média de seis velas H4 acima da de 30 H4. Cada H4 só se torna disponível quando todas as quatro horas estão encerradas.

Uma compra só pode ocorrer na abertura seguinte. Limite de 25% do saldo incluindo comissão, orçamento de perda inicial de 0,3% incluindo custos estimados no stop. Quantidade arredondada para baixo em 0,00001 BTC e mínimo experimental de 10 USDT. Stop a 2 ATR, alvo a 3 ATR, saída na abertura após 48 horas e fechamento compulsório ao final do período. O simulador trata primeiro lacunas de abertura e depois contatos intrabar; se a sequência for ambígua, considera o stop antes do alvo. Um salto pode ultrapassar o risco estimado. Queda máxima marcada no fechamento H1 e nas liquidações, não em cada tick. As hipóteses por lado são comissão de 0,10% e derrapagem de 0,02% na base; 0,15% e 0,08% no estresse. Não são taxas verificadas para uma conta. A liquidez, a fila e os custos de mudança de moeda não são simulados.

## Resultados

| Alternativa | 2025 base | 2025 estresse | 2026 base | 2026 estresse | 2026 sem fricção¹ |
|---|---:|---:|---:|---:|---:|
| Rompimento | −692,58 | −989,24 | −515,82 | −747,59 | −148,30 |
| Reversão | −993,69 | −1.537,41 | −1.160,48 | −1.868,28 | −512,25 |
| Tendência H4 | −761,64 | −1.562,00 | −1.116,91 | −1.514,09 | −616,03 |
| Compra passiva de 25% | −163,96 | −169,08 | −803,48 | −807,25 | — |
| Caixa | 0 | 0 | 0 | 0 | 0 |

¹ O diagnóstico adicional sem comissão e sem derrapagem foi feito depois da avaliação. Ele recalcula entradas, quantidades e saídas, não apenas soma as taxas de volta ao lucro. Não influenciou o seletor. Em 2026, as alternativas ativas foram negativas até nessa condição idealizada; o problema não se restringe à fricção. Nenhuma conclusão implica que outra estratégia seja rentável ou que o Astra tenha vantagem sobre o filtro local. A decisão de caixa foi a mesma em ambos.

Foram conciliadas 4.294 operações simuladas nos 30 cenários de base e estresse, com outras 15 trajetórias diagnósticas sem custo. Houve uma consulta ao modelo (968 tokens de entrada e 153 de saída). A repetição com o plano salvo não gerou outra chamada.

## Execução a partir de `oraclepro`

Python 3.11, NumPy, pandas, requests e python-dotenv para a chave local opcional. A pasta de saída deve ser exclusiva por protocolo. Para pesquisa sem API:

```powershell
$cache = '../quantlab-results/history-btc-spot'
python -B gen2.py --cache $cache --download --out ../quantlab-results/spot-local
python -B gen2_report.py --cache $cache --out ../quantlab-results/spot-local
```

Para reproduzir a execução já salva nesta máquina, sem cobrança:

```powershell
$cache = '../quantlab-results/history-btc-spot'
python -B gen2.py --cache $cache --out ../quantlab-results/spot-v1 --cached-astra
python -B gen2_report.py --cache $cache --out ../quantlab-results/spot-v1
```

`--astra` habilita uma nova consulta se não houver decisão registrada. `--cached-astra` exige o arquivo anterior, sem fallback pago. O seletor deixa uma reserva antes do envio e a execução não repete automaticamente uma chamada interrompida. Um arquivo com resultado divergente não é sobrescrito. As travas ajudam na reprodução, não constituem assinatura independente nem impedem alterações manuais. Os arquivos de saída incluem decisões, agregados, extratos de simulação, diagnóstico e `report.html`. Mantenha dados e credenciais fora do Git.

## Próxima verificação prospectiva

O histórico até novembro de 2026 já foi estudado. Não o reutilizar para declarar uma nova validação independente. A proposta é manter `CASH` como decisão e observar os três comparadores sem ordens no primeiro trimestre completo de 2027: de 01/jan/2027 UTC a 01/abr/2027 UTC, fim exclusivo, aquecimento em dezembro/2026. Usar apenas meses publicados e encerrados, sem alterar critérios após ver as cotações. Em paralelo, para transferir qualquer ideia ao OraclePro da Deriv serão necessários dados do próprio contrato, spread, swap e slippage observados. Este estudo não agendou serviços nem alterou contas.
