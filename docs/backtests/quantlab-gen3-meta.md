# OraclePro Gen 3 — o volume ajuda a escolher as entradas?

**Decisão congelada após 2025: CASH (não operar).** Os dois filtros foram praticamente inativos. Em 2026 nenhum dos 604 sinais passou pelo corte de qualquer modelo. Não há amostra suficiente de execuções filtradas para demonstrar retorno ou vantagem. Evitar perdas não é sinônimo de prever bem. Não foram enviadas ordens e não há chamadas ao GPT no treino, na comparação ou no observador.

## Escopo e cronologia

O teste usa as [velas BTC/USDT à vista da Gen 2](quantlab-gen2-spot.md). Não são cotações do BTCUSD da Deriv. Os dados históricos já foram examinados, portanto a avaliação é retrospectiva. Os meses de aquecimento anteriores a cada divisão alimentam apenas indicadores, sem atribuir novos resultados a janelas anteriores.

1. **2022–23:** treino de dois classificadores logísticos com regularização L2 e `C=0,25`. 1.438 eventos rotulados. Normalização ajustada exclusivamente no treino, valores padronizados limitados a ±5. As regras são reunidas em um modelo por conjunto de atributos. Eventos sobrepostos são ponderados pela média da participação inversa em cada hora do intervalo do rótulo. Isso reduz a influência repetida, não torna os dados independentes.
2. **2024:** 812 eventos usados para calibração sigmoidal de cada modelo (`C=1`); se a inclinação for não positiva, usa-se uma constante, sem inverter o sinal após o fato. A referência de Brier é a frequência positiva por regra nesse mesmo ano.
3. **2025:** as três regras são simuladas com dois custos e três versões: sem filtro, preço e preço + volume. A política é gravada antes de ler a janela seguinte. Uma candidata precisa de Brier menor que o da referência e do modelo sem volume, pelo menos 30 trades e nenhum trade atravessando lacunas, lucro acima de zero e de ambos os controles, queda máxima de até 500 USDT e percentil 5 positivo tanto no líquido quanto na diferença pareada para o controle sem filtro. As últimas condições valem em ambos os regimes de custo. Se mais de uma passar, prevalece o maior resultado no estresse. Sem elegíveis, mantém-se o caixa. O filtro de preço sem volume serve como controle, não como candidato à aprovação.
4. **Janeiro–novembro/2026:** o teste não reescolhe parâmetros. O registro de previsões e os extratos são separados por regra, modelo e custo. O relatório verifica o modelo recalculado, as decisões, os hashes, os 36 replays e o livro de resultados.

## Como interpretar os sinais

As entradas de rompimento, reversão e tendência H4 usam as fórmulas anteriores. Uma observação feita durante uma hora UTC só usa preços até o fim da hora anterior e tem como alvo a abertura da próxima hora. Esse atraso de uma hora foi imposto também ao controle. Não compare estes saldos diretamente com a Gen 2 sem levar o atraso em conta.

Por oportunidade, o rótulo vale 1 se a operação isolada com capital inicial de 10.000 USDT fechar com ganho líquido no estresse. Usa-se stop de 2 ATR, alvo de 3 ATR, limite de 48 horas e os custos e regras conservadoras da Gen 2. A posição ilustrativa serve para a probabilidade, não para construir uma carteira de operações sobrepostas. O replay de P&L aceita uma posição por vez, recalcula o tamanho segundo o saldo e simula as consequências do veto. As últimas 48 horas de cada divisão são expurgadas da rotulagem **mesmo quando o resultado seria conhecido antes**, evitando a seleção de eventos rápidos. Uma lacuna antes do desfecho também invalida o rótulo. O replay não usa os rótulos futuros para escolher quais sinais filtrar.

O primeiro modelo usa retornos relativos à volatilidade em 3, 12 e 48 horas, relação entre volatilidades, eficiência do movimento, posição no intervalo, distância à máxima, ATR relativo e identidade da regra. O segundo acrescenta surpresa de volume, volume de curto prazo relativo e pressão de volume assinada pelo sentido dos retornos. Este último é um indicador aproximado, não mede fluxo real do livro de ordens.

O corte exige no mínimo 50% e cinco pontos percentuais acima da probabilidade de equilíbrio estimada para stop e alvo líquidos no estresse, calculada com a última cotação fechada conhecida. O equilíbrio é uma aproximação de dois desfechos, não uma previsão do valor esperado com encerramentos por tempo. A regra não foi relaxada após a avaliação.

## Evidências

| Período | Sinais | Rótulos válidos | Brier da referência | Preço | Preço + volume | Diferença de erro, P5 a P95 |
|---|---:|---:|---:|---:|---:|---|
| 2025 | 764 | 760 | 0,236322 | 0,237871 | 0,237781 | −0,000492 a +0,000318 |
| 2026 até novembro | 604 | 600 | 0,232634 | 0,230315 | 0,230265 | −0,000425 a +0,000333 |

Brier é a média de `(probabilidade − resultado binário)²`, menor é melhor. A diferença é medida por evento e reamostrada com os mesmos blocos circulares de sete dias, 10.000 réplicas, usando os dias de entrada em UTC. Ambos os intervalos incluem zero. Esse diagnóstico não comprova ganho incremental do volume. Na avaliação, as probabilidades máximas com volume foram 49,12% (rompimento), 47,55% (reversão) e 49,58% (tendência), todas abaixo do piso de 50%.

Em 2025 o filtro com volume aceitou duas propostas das 764, ambas perdedoras na simulação. Em 2026 as três regras **sem filtro** perderam, respectivamente, 441,49, 1.172,17 e 1.239,02 USDT no cenário base. Cada regra parte de um capital independente. Não se devem somar esses saldos. Com os filtros não houve operações em 2026; o resultado de caixa é zero por definição. O relatório completo também mostra o estresse.

## Reproduzir e observar

Python 3.11, pandas 2.3, NumPy 2.3, scikit-learn 1.9.1 e requests. Execute da raiz do OraclePro. O cache é o mesmo da Gen 2. Para repetir o experimento com outra versão das bibliotecas, use uma nova pasta; resultados históricos divergentes não são sobrescritos.

```powershell
$cache = '../quantlab-results/history-btc-spot'
$dest = '../quantlab-results/meta-v1'
python -B gen3.py --cache $cache --out $dest
python -B gen3_report.py --cache $cache --out $dest
python -B -m unittest discover -s tests
```

Para uma observação pontual e atualização da fotografia do diário no HTML:

```powershell
./observe-gen3.ps1 -Hours 1
python -B gen3_report.py --cache $cache --out $dest --ledger "$dest/paper.sqlite3"
```

O parâmetro `-Hours` permite de 1 a 168 observações em primeiro plano. Por exemplo, `./observe-gen3.ps1 -Hours 24` começa imediatamente e tenta mais 23 observações, uma por nova hora no minuto 03. Deixe o terminal aberto; `Ctrl+C` interrompe. Não há instalação de serviço, execução perpétua nem recuperação artificial das horas perdidas. Uma falha encerra a rotina. Cada observação usa apenas o relógio e as últimas 240 velas completas de [dados públicos da Binance](https://data-api.binance.vision/api/v3/time), sem credenciais. A rotina recusa divergências de relógio acima de 90 segundos, históricos incompletos e registros no último minuto antes do alvo. O arquivo SQLite registra até uma observação por abertura futura, mesmo quando não há sinal. Os hashes encadeados ajudam a detectar alterações acidentais, mas não substituem uma testemunha externa ou prova criptográfica independente de horário.

O resultado de cada proposta hipotética é conferido por uma execução posterior, quando tiverem fechado 49 velas desde a abertura-alvo. Se a coleta for interrompida por tempo suficiente para o intervalo sair da janela de 240 horas, o resultado é marcado como indisponível. Os estados `NO_SIGNAL`, `ABSTAIN` e `PAPER_ONLY` descrevem somente a pesquisa; nenhum deles envia ordens. Na verificação inicial, o registro de 13/dez/2026 às 10:22:05 UTC, alvo 11:00 UTC, foi `NO_SIGNAL`. Uma segunda consulta na mesma hora manteve o registro original.

## Próxima decisão

Não escolher um novo corte para gerar trades em um histórico já examinado. Para mudar o filtro, versionar a hipótese antes de coletar outra janela independente. Uma próxima avaliação útil deve distinguir se o modelo consegue **ordenar** os sinais por qualidade, mesmo quando todos ficam abaixo do piso; medir a distribuição de ganho e perda condicionada à previsão, em vez de presumir que a chance de acerto descreve sozinha o retorno. Até lá, manter apenas a observação simulada.
