# Gen 4 — valor esperado líquido, fluxo e funding

**Decisão: CASH.** O seletor local e o auditor `gpt-6.3-astra` escolheram não operar antes da avaliação de 2026. Caixa vale zero por hipótese, sem rendimento ou custo de IA. Não há evidência de lucro, vantagem do LLM sobre a regra local ou transferência para o contrato da Deriv. O estudo não altera o motor ou envia ordens.

## Mercado, cobertura e regras

- BTC/USDT à vista da Binance, long-only, H1. Os 60 [arquivos spot](https://data.binance.vision/?prefix=data/spot/monthly/klines/BTCUSDT/1h/) são os da [Gen 2](quantlab-gen2-spot.md). Usam-se agora também o número de negócios e o volume-base comprado pelo agressor. O desequilíbrio em 1, 6 e 24 horas é `(2 × volume comprador agressor − volume total) / volume total`, com somas por janela. Isso mede negócios executados, não o livro de ordens. Os outros dois atributos são intensidade de negócios e tamanho médio relativo.
- Verificaram-se 60 [arquivos públicos de funding USD-M](https://data.binance.vision/?prefix=data/futures/um/monthly/fundingRate/BTCUSDT/), 5.478 registros, SHA-256 do manifesto `676d664bd88d362fa7bebc2e7c0491ef0f0fa57e79fc325e8913c1e32ff3cd13`. A taxa do perpétuo é uma variável de contexto; não se debita funding em posições spot. Normalização em pontos-base por oito horas. `calc_time` não comprova a hora em que o mercado recebeu o valor, por isso o cenário é somente diagnóstico. Para uma entrada T usa-se a última taxa calculada até T−25 h, respeitando inclusive os milissegundos, com tolerância de 12 h, e a mudança em relação a 24 h antes. Não se preenche com dados futuros.
- As três regras, o atraso de uma hora, a avaliação em trajetórias separadas e os custos são os da [Gen 3](quantlab-gen3-meta.md). Capital inicial de 10.000 USDT por cenário; risco inicial estimado até 0,3%, exposição até 25%, stop a 2 ATR, alvo a 3 ATR, expiração em 48 h. Custos por lado: 0,10% de comissão e 0,02% de derrapagem na base; 0,15% e 0,08% no estresse. Não há benefício automático de acertar a direção. O alvo do modelo é o líquido em USDT de uma oportunidade isolada, com o tamanho calculado sobre o capital de referência e os custos de estresse. A carteira recalcula o lote e permite uma única posição por vez. Descartam-se da **rotulagem** eventos sem horizonte completo de 48 h ou com lacunas antes do desfecho; não se usa o desfecho para filtrar entradas no replay.

## Experimento e trava

Cada regressor usa 80 árvores de profundidade máxima 2, mínimo de 45 amostras por folha, taxa 0,04 e semente 604. Treino 2022–2023 (1.438 rótulos), com pesos para reduzir a repetição de trechos sobrepostos. Calibração em 2024 (812 rótulos): corrige média e restringe a inclinação a [0,1]. As árvores são exportadas para JSON e o cálculo é conferido com o scikit-learn. O modelo é salvo antes da seleção de 2025. A decisão e o hash da seleção são registrados antes do replay janeiro–novembro/2026. Esses dados históricos já foram estudados: a separação evita alimentar a escolha com dados posteriores, não transforma a janela em teste prospectivo inédito.

| Variante | Definição | Pode ser selecionada? |
|---|---|---|
| CONTROL | Sem filtro adicional | Referência |
| SPOT | Preço e volume da Gen 3; EV calibrado ≥ +1 USDT | Sim |
| FLOW | SPOT mais agressão, intensidade e tamanho dos negócios; mesmo corte | Sim |
| FUNDING | FLOW mais taxa defasada e mudança; mesmo corte | Não |
| RANK80 | Escore bruto FLOW acima do percentil 80 da respectiva regra em 2024, inclusive quando negativo | Não |

A seleção exige erro quadrático médio inferior ao da média de 2024 da regra. FLOW precisa também superar SPOT em erro. Nos dois custos: pelo menos 30 operações, nenhuma sobre lacuna, líquido positivo e maior que o controle, queda máxima ≤ 500 USDT, P5 do líquido e P5 da diferença diária pareada positivos. Para o risco da carteira usam-se os blocos de dois dias do [QuantLab](../regimes.md). Entre os elegíveis prevalece o maior resultado no estresse. A auditoria opcional recebe apenas as contagens e métricas financeiras agregadas de 2025 de CONTROL, SPOT e FLOW. Não pode escolher FUNDING nem RANK80, alterar parâmetros ou contornar um veto. Discordância implica CASH. A consulta registrada usou 684 tokens de entrada e 68 de saída; a auditoria posterior reutilizou o voto sem nova chamada.

## Evidência

| Janela | Oportunidades | Rotuladas | Acima do corte RANK80 entre as rotuladas | Média superior | Média restante | Diferença [P5; P95] |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 764 | 760 | 88 | −13,44 | −8,93 | −4,52 [−9,34; +0,24] |
| Jan–nov/2026 | 604 | 600 | 59 | −2,03 | −10,30 | +8,27 [+1,75; +14,48] |

Valores médios por oportunidade hipotética em USDT sob estresse, não uma carteira. O percentil foi fixado em 2024; não se escolhem os 20% melhores do próprio ano. Os intervalos usam 10.000 reamostragens de blocos circulares pareados de sete dias, semente 604, incluindo dias inativos e preservando o agrupamento das regras por dia. Não são ajustados para testes múltiplos. Em 2026 os sinais superiores perderam menos, mas o efeito mudou de sinal entre os anos. Em 2026 acrescentar o fluxo **aumentou** o erro quadrático em 3,45 USDT² [0,07; 6,90]; acrescentar funding mudou-o em +0,27 [−1,38; 1,95]. Ordenação e precisão do resultado monetário são propriedades distintas.

Nenhuma das três estimativas calibradas chegou a zero nas duas janelas. A maior previsão em 2026 foi −1,21 USDT com SPOT, −1,52 com FLOW e −1,02 com FUNDING. Mesmo reduzir o corte para zero não produziria entradas. No diagnóstico RANK80 de 2026, o rompimento fechou 12 operações com −17,34 USDT na base e −47,73 no estresse; a reversão, 12 com −20,60 e −86,40; a tendência H4, 28 com −74,06 e −142,96. Não somar trajetórias como uma carteira. Os 60 replays foram reproduzidos, 1.915 operações de controle e diagnóstico foram conciliadas e os 12 controles coincidiram integralmente com a Gen 3.

## Reproduzir

PowerShell 7 na raiz `oraclepro`, Python 3.11, NumPy, pandas, scikit-learn 1.9.1, requests e python-dotenv. Os diretórios são externos ao Git. Em outra máquina use `--download` para os dois caches e uma pasta nova para o estudo. Não misture versões ou votos em uma pasta.

```powershell
$dados = @('--spot','../quantlab-results/history-btc-spot','--funding','../quantlab-results/funding-btc-usdt')
# Novo estudo inteiramente local (baixa arquivos públicos que estiverem faltando):
python -B gen4.py @dados --download --out ../quantlab-results/ev-local
python -B gen4_report.py @dados --out ../quantlab-results/ev-local
# Reprodução da execução com voto já salvo neste computador:
python -B gen4.py @dados --out ../quantlab-results/ev-v1 --cached-astra
python -B gen4_report.py @dados --out ../quantlab-results/ev-v1 --gen3 ../quantlab-results/meta-v1
python -B -m unittest discover -s tests
```

`--astra` permite uma consulta paga quando não há decisão registrada. `--cached-astra` não faz nova chamada. Saídas: `summary.json`, `evidence.json`, `report.html`, árvores, previsões por ano, extratos e registros das decisões. As verificações são de reprodutibilidade, não assinaturas de terceiros.

## Observação futura de Open Interest

O histórico de posições em aberto não entrou no treino. Há arquivos diários públicos, mas não foi validado o momento de disponibilidade de cada valor. O [observador](../../gen4_watch.py) obtém 240 velas spot fechadas e taxas públicas de funding. Só **depois** da previsão consulta o Open Interest atual, registrando os horários de origem e recepção. Recusa amostra futura, com mais de 120 segundos de atraso ou de outro ativo. O dado não é usado para pontuar essa decisão. Primeira observação em 13/dez/2026 10:35:43 UTC, alvo 11:00 UTC, política CASH, estado NO_SIGNAL; defasagem do Open Interest de 5,439 segundos. A repetição não duplicou o horário. Os próximos desfechos hipotéticos usam o mesmo diário da Gen 3 em arquivo separado.

```powershell
./observe-gen3.ps1 -Generation gen4 -Hours 1
```

Para coleta voluntária em primeiro plano, use `-Hours 24` e deixe o terminal aberto. Não há serviço permanente nem instalação de agendamento. A rotina não recompõe horários perdidos. O próximo teste deve fixar a transformação do Open Interest e os limites de tempo **antes** de avaliar uma janela futura, e separar mudanças de exposição de ganho por operação. Este resultado não justifica habilitar negociação.
