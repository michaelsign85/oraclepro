# QuantLab · regimes e Monte Carlo

[Resultados da primeira validação de BTC, ouro e Volatility 75](backtests/quantlab-regimes-risco.md).

O experimento é independente da VPS. Usa [o replay de pares](backtests/replay_pair.py) e [o simulador de sintéticos](backtests/replay_synthetics.py), com MT5 simulado e uma conta separada de US$ 10.000 por cenário. Não agende o motor real para executar o estudo. As opções de regime exigem `local`, zero consultas e ambos os níveis de custos. Não há ajuste automático do bot.

## Reproduzir

No diretório do OraclePro, use PowerShell 7 e Python 3.11. O ambiente de teste tinha NumPy 2.3, pandas 2.3, TensorFlow 2.20, Keras 3.13.2, Flask 3.1.1, Flask-SocketIO 5.5.1, Jinja2 3.1.6, python-dotenv 1.1 e requests 2.32.4. Não é necessário instalar o terminal MT5. Use apenas os pacotes históricos e pesos Keras locais de confiança. Os arquivos de mercado em `../oracle-backtest-data` são externos ao Git.

```powershell
# Rodar pesquisa e avaliação dos três ativos em sequência; não chama a API.
./run-regimes.ps1
# Com os replays prontos, incluir também o plano BTC já salvo do Astra, sem cobrar nova consulta.
./run-regimes.ps1 -ReportOnly -BtcAstra .quantlab/btc-survey-forward-v1/results.json
# Testes em ambiente sem credenciais
python -B -m unittest discover -s tests
node tests/dashboard-risk.cjs
```

`-Out` define a pasta de experimentos e `-Data` o diretório dos históricos. Reutilizar a mesma saída substitui relatórios. O painel independente fica em `../quantlab-results/risk/risk.html`, e o resumo em `risk.json` na mesma pasta. A montagem compara o hash dos insumos de cada par de janelas, os horários, as entradas com parecer favorável, os resultados líquidos e o hash do relatório de seleção. O plano anterior do Astra é um comparador de BTC, não faz parte da classificação, e só é aceito quando os dois controles coincidem operação a operação.

## Pesquisa e avaliação

| Série | Seleção UTC | Avaliação UTC | Modelo |
|---|---|---|---|
| BTCUSD | 13–21/out/2026 | 21–29/out/2026 | LSTM salvo em 1º/abr/2026 |
| XAUUSD | 07–18/set/2026 | 18/set–01/out/2026 | `lstm_metals.keras` salvo em 1º/abr/2026 |
| Volatility 75 | 27/nov–01/dez/2026 | 01–04/dez/2026 | Regras técnicas |

Os fins são exclusivos. O pacote de setembro traz pesos de ouro datados de dezembro; o estudo usa a base de metais mais antiga. O carimbo de gravação de um modelo não é prova completa sobre o treinamento. O modo de regimes recusa pesos gravados depois do início da janela ou no mesmo dia. O resultado não é um teste prospectivo inédito: parte desses períodos já foi estudada pelo projeto.

O limiar é `k × √12 × RMS` dos retornos de uma vela M5 nos 12 últimos intervalos encerrados. Compara-se o movimento em 12 intervalos, assinado na direção proposta, com esse limiar. As três opções fixas são `REG_075`, `REG_100` e `REG_150`, com `k` de 0,75, 1 e 1,5. Sem movimento ou em tendência contrária há veto. Alinhamento exige que o deslocamento absoluto curto não ultrapasse duas vezes o RMS. No intervalo lateral aceita-se apenas reversão (movimento longo negativo e curto positivo) com spread de até 10% do stop. O guard permanece obrigatório. As regras alteram quais entradas são simuladas, não o volume, a direção proposta, o stop ou a meta. No V75 o mesmo cálculo de sinal é reutilizado somente enquanto o objeto de velas fechadas não muda; o preço e as proteções são recalculados a cada minuto.

Para cada `k`, é necessário ter pelo menos cinco entradas em cada nível de custos no período de seleção. Classificação experimental: maior valor do pior cenário segundo `P5(líquido) − 0,5 × queda máxima M1 − US$100 × máx(0, 1 − número de operações/30)`. A penalização é uma heurística para comparar candidatos, não uma significância estatística. Em caso de empate prevalece o nome em ordem crescente. Sem candidato elegível só se avaliam os controles. A escolha vem do arquivo anterior, antes de abrir os preços da avaliação. A CLI não permite janelas sobrepostas. Cada trajetória reinicia o estado operacional.

## O que o risco mede

A [rotina estatística](../deployed/pilot/engine/quantlab/robustness.py) agrega o lucro/prejuízo realizado no dia UTC do fechamento. Inclui dias sem operações e atribui uma liquidação no limite final ao último dia do teste. Em cada cenário sorteia 10.000 sequências com reposição, em blocos circulares de dois dias, com o mesmo horizonte observado, a mesma semente (49671) e os mesmos índices de dias nos controles e candidatos. O sorteio em blocos preserva parte da dependência temporal. Não reexecuta negociações hipotéticas nem ajusta o lote no caminho reamostrado.

- **P5, mediana e P95**: percentis do líquido acumulado das trajetórias, não do saldo da conta.
- **Perda**: proporção de trajetórias com líquido negativo; **queda ≥ US$ 500**: fração que sofreu queda de pelo menos 5% do capital inicial desde algum pico. Não equivale a probabilidade de ruína. Zero observações não significam risco zero.
- **Queda M1**: máxima queda do patrimônio marcada por minuto no replay. **Queda P95**: percentil da máxima queda em fechamentos diários dos resultados realizados. As duas não são intercambiáveis.
- **Diferença pareada**: líquido do cenário menos o do guard nos mesmos dias sorteados. O intervalo central de 90% não é um teste estatístico corrigido por múltiplas hipóteses.
- Menos de 20 dias ou 30 operações em algum cenário gera alerta de amostra curta. Líquido não positivo, não superar os dois controles ou P5 da diferença não positivo também geram alertas. São diagnósticos, nunca permissões para operar. Sem operações, risco é indisponível.

O número de trajetórias não aumenta a quantidade de informação disponível. Custos, spreads, gaps, slippage, sessões fechadas e a ordem desconhecida dos preços intraminuto limitam a inferência. Os resultados não devem ser somados como uma carteira compartilhada.

## Painel Flask (publicação separada)

A aba **QuantLab · Risco** é somente leitura. Para uma futura publicação, disponibilize apenas o resumo `risk.json` por montagem de leitura, configure `ORACLE_QUANTLAB_REPORT` com o caminho interno do resumo e `ORACLE_MT5_DEMO_OWNER_ID` com o identificador do titular. Não monte a pasta de credenciais nem o banco de votos. O endpoint `GET /quantlab/risk` exige a sessão existente, valida o titular e reconstrói o HTML a partir de campos permitidos. Sem sessão retorna 401; outros usuários recebem 403 e um resumo ausente ou inválido retorna 503. O botão Recarregar da aba não inicia simulações. O relatório não fornece comandos de negociação. Alterar o checkout local não publica a nova interface na VPS.
