# OraclePro QuantLab — pesquisa e sombra

[Primeira validação local: 15 simulações de BTC e Boom 1000](backtests/quantlab-primeira-validacao.md).

A partir da raiz `oraclepro`, use Python 3.11. O laboratório é uma CLI separada da VPS e **não inicia o serviço de trading**. Não rode `main.py` para reproduzir esses testes. Os replays registram um MT5 simulado antes de importar o motor; o simulador não dispõe de envio de ordens. Use apenas pacotes históricos e pesos Keras de origem confiável. O diretório `.quantlab/` é privado, ignorado pelo Git; use uma pasta de saída diferente por experimento.

## Primeiro teste sem chave

```powershell
python -B -m unittest discover -s tests -v
python quant.py shadow --input tests/shadow_example.jsonl --out .quantlab/exemplo
```

Abra `report.html` dentro da saída. O exemplo é **artificial**: uma proposta deve alcançar o avaliador e a outra excede o limite de risco. O modo padrão `local` não é uma previsão do Astra. A sombra local usa a biblioteca padrão; as consultas usam `requests`. Para replays e testes utilize também `numpy`, `pandas`, `python-dotenv` e `requests`; para ouro/BTC, `tensorflow` compatível com os pesos. O terminal da corretora não é necessário. No ambiente em que foi criado, o laboratório usou os pacotes históricos irmãos `../oracle-backtest-data`, que não fazem parte do Git.

## Uma consulta real, apenas quando o operador quiser

Não cole a chave em conversas, no código ou em argumentos de linha de comando. Crie uma chave de projeto com limite de custo no provedor. Use **PowerShell 7** em um terminal separado, sem compartilhar o processo com o motor. O acesso no Harness não equivale a saldo ou autorização na API.

```powershell
$env:ORACLE_ASTRA_API_KEY = Read-Host 'Chave do projeto OpenAI' -MaskInput
try {
  python quant.py shadow --input tests/shadow_example.jsonl --mode astra --max-calls 1 --out .quantlab/primeiro-astra
} finally {
  Remove-Item Env:ORACLE_ASTRA_API_KEY -ErrorAction SilentlyContinue
}
```

A combinação `--mode astra` + `--max-calls N` + variável é necessária para novas consultas. O teto vale por processo, não é uma cota global nem um teto em dólares. O padrão é zero: em `astra` só reutiliza cache. As chamadas vão para `https://api.openai.com/v1/responses`, modelo `gpt-6.3-astra`, esforço `high`, `store=false`, sem ferramentas, redirecionamentos ou novas tentativas automáticas. Um resultado HTTP não válido, JSON inválido, recusa, timeout ou resposta incompleta produz espera e interrompe novas chamadas de avaliação no processo. `WAIT` deliberado do modelo é uma abstenção válida. Falhas, reservas pendentes e orçamento insuficiente deixam o relatório incompleto e a CLI retorna 2. Consulte o campo `source`, não somente o voto. O custo e a disponibilidade reais dependem do provedor; tokens reportados contam somente as respostas válidas recebidas na execução, não o faturamento total.

`votes.sqlite3` registra a proposta, origem, voto, justificativa, duração e tokens por consulta. A reserva é criada antes do envio. Repetir o mesmo caso na mesma pasta não deve faturá-lo novamente. Falhas e reservas sem resposta não são automaticamente reenviadas: confira o provedor antes de iniciar outro experimento. `results.json` e `report.html` são substituídos em novas execuções na mesma pasta. Nunca execute dois escritores simultâneos para a mesma saída.

## Teste cronológico do orquestrador

```powershell
$btc = @('--bundle','../oracle-backtest-data/deriv-mt5-2026-sep.json.gz','--btc-bars','../oracle-backtest-data/deriv-mt5-btc-2026-oct.json.gz','--symbol','BTCUSD')
python quant.py replay @btc --start 2026-10-05 --end 2026-10-13 --costs base --out .quantlab/btc8
python quant.py replay @btc --start 2026-10-13 --end 2026-10-21 --plan-from .quantlab/btc8/results.json --out .quantlab/btc-forward
```

Datas em UTC, fim exclusivo. Com `--plan-from`, a janela da referência deve terminar até o início do teste. O plano é escolhido e registrado **antes da abertura do pacote de avaliação**. Acrescente `--mode astra --max-calls 1` ao segundo comando para usar o modelo no planejamento, com a variável definida e uma nova pasta de saída. O modelo recebe o símbolo e apenas contagens, ganhos líquidos, número de vitórias e queda máxima do período anterior. Não recebe chaves, histórico de contas, datas ou operações individuais. Ele escolhe uma única hipótese: `NO_CHANGE` (só proteções), `LOW_FRICTION` (spread até 10% da distância ao stop) ou `CONFIRM_TREND` (impulso direcional positivo em 3 e 12 velas M5). Não pode escrever código nem alterar risco. Plano inválido cancela o teste. Em modo local a escolha é transparente: menos de 30 entradas no controle protegido mantém as regras; prejuízo escolhe menor spread; nos demais casos testa confirmação. O limite de 30 é heurístico, não estatístico.

**Sem `--plan-from`** o terceiro cenário avalia cada proposta. A heurística local veta quando o impulso contrário de 3 velas excede a raiz da média dos retornos quadráticos por vela e a direção de 12 velas também é contrária. Em modo `astra` uma consulta por proposta elegível pode ser cara; o orçamento é compartilhado pelos cenários. A API recebe símbolo, estratégia, direção, relação alvo/stop, spread relativo, percentual de risco e indicadores normalizados de 13 fechamentos M5. Não recebe data, preço bruto, tamanho, patrimônio, ticket ou resultado futuro. Somente `FOLLOW` segue no simulador; `VETO` e `WAIT` não abrem operação. O filtro não pode inverter uma direção.

```powershell
python quant.py replay --bundle ../oracle-backtest-data/boom-h1-condicional-validacao-2026-10/deriv.json.gz --symbol 'Boom 1000 Index' --start 2026-10-05 --end 2026-10-14 --out .quantlab/boom9
```

O replay suporta também Volatility 75/100 e XAUUSD com pacotes apropriados. Ouro e BTC precisam de pelo menos 10 mil velas M1, aquecimento M5 e pesos. No ouro, confirme se o treinamento dos pesos precede o teste antes de interpretar como fora da amostra. Os pesos históricos não são retreinados pela CLI. As datas impedem a sobreposição **dos relatórios**, não provam ausência de contaminação no treinamento, no processo de pesquisa anterior ou na escolha humana das janelas.

## Pesquisa com seis filtros (`--survey`)

O modo exploratório é local e exige os dois regimes de custo. São 16 simulações: duas referências (motor e guard) e seis hipóteses por regime. As hipóteses são avaliadas independentemente; as proteções têm precedência. Para cada lado da operação o sinal do impulso é ajustado à direção proposta. Os horizontes são 3 e 12 velas M5. A volatilidade é a raiz da média dos quadrados dos últimos 12 retornos de uma vela, em pontos-base.

| Regra | Condição adicional |
|---|---|
| `LOW_FRICTION` | Spread até 10% da distância ao stop. |
| `CONFIRM_TREND` | Impulsos curto e longo positivos. |
| `PULLBACK` | Impulso longo positivo e curto não positivo. |
| `REVERSAL` | Impulso longo negativo e curto positivo. |
| `NO_CHASE` | Módulo do impulso curto até duas vezes a volatilidade. |
| `COST_TREND` | Combinação de `LOW_FRICTION` e `CONFIRM_TREND`. |

```powershell
$btc = @('--bundle','../oracle-backtest-data/deriv-mt5-2026-sep.json.gz','--btc-bars','../oracle-backtest-data/deriv-mt5-btc-2026-oct.json.gz','--symbol','BTCUSD')
python quant.py replay @btc --survey --start 2026-10-13 --end 2026-10-21 --out .quantlab/btc-survey-v1
python quant.py replay @btc --plan-from .quantlab/btc-survey-v1/results.json --start 2026-10-21 --end 2026-10-29 --mode astra --max-calls 1 --out .quantlab/btc-survey-forward-v1
```

O segundo comando usa o seletor ampliado somente se o arquivo declarar uma pesquisa completa. O Astra vê apenas o símbolo e resultados agregados (incluindo média líquida por operação). Um filtro sem entradas em algum cenário não é elegível. `NO_CHANGE` conserva o guard, não significa ficar fora do mercado. Cada plano consome no máximo uma requisição, não uma por entrada. É possível reutilizar o plano da mesma pasta sem custo com `--max-calls 0`. O laboratório também aceita `ORACLE_ASTRA_API_KEY` no `.quantlab/.env` local e ignorado pelo Git; a variável do ambiente tem precedência. Não compartilhe a pasta inteira. Para novas janelas use outra pasta de saída.

Não escolha um vencedor a partir do maior resultado exploratório. Verifique custos elevados, número de operações, cobertura das velas, perda máxima e resultado líquido no período posterior. As janelas históricas do projeto não substituem um teste prospectivo com dados novos.

Para escolher a hipótese com o DeepSeek V4 Pro, configure `DEEPSEEK_API_KEY` no `.quantlab/.env` e use `--mode deepseek` com `--plan-from` em uma pasta de saída própria. O mesmo seletor envia apenas o símbolo e as métricas agregadas do período de pesquisa. O limite do planejador é uma consulta e o replay posterior é local, com ambos os custos por padrão.

## Estudo local de saídas do BTC (`--exit-study`)

Este teste mantém o `guard` e a regra de entrada `PULLBACK` já escolhida. São quatro simulações por cenário de custo: a gestão atual e três mudanças isoladas. As condições de entrada são as mesmas, mas uma saída antes do habitual pode mudar o intervalo, o patrimônio e as próximas entradas. A comparação é entre trajetórias inteiras, não uma edição do extrato. O teste não aceita `--mode astra`, `--plan-from`, `--survey` ou um único regime de custos.

- `PULLBACK`: controle, sem intervenção adicional.
- `NET_BE`: após um fechamento favorável de pelo menos 0,35 R, tenta proteger a entrada, incluindo derrapagem de saída, comissão e swap acumulado. Não garante preço de execução em um salto.
- `TRAIL_R`: após um fechamento favorável de pelo menos 0,50 R, tenta trazer o stop a 0,30 R da cotação de saída no fechamento.
- `TIME_15`: no primeiro fechamento M1 a partir de 15 minutos em que o resultado líquido estimado seja negativo, encerra a posição. Pode ocorrer depois do minuto 15.

R é a distância entre o preço simulado de entrada e o stop original. A gestão preexistente tem precedência; novos stops só podem apertar a proteção, respeitam o espaçamento da corretora e só ficam ativos na vela seguinte. As operações a mercado usam a cotação de fechamento e derrapagem, sem latência adicional.

```powershell
$dados = @('--exit-study','--symbol','BTCUSD','--bundle','../oracle-backtest-data/deriv-mt5-2026-sep.json.gz','--btc-bars','../oracle-backtest-data/deriv-mt5-btc-2026-oct.json.gz')
python -B quant.py replay @dados --start 2026-10-13 --end 2026-10-21 --out ../quantlab-results/btc-exits-13
python -B quant.py replay @dados --start 2026-10-21 --end 2026-10-29 --out ../quantlab-results/btc-exits-21
```

`mfe` mede o maior ganho líquido observado e `mae` a magnitude da maior perda líquida observada em dólares, com piso zero. Usam as máximas e mínimas M1 de liquidação (bid na compra, ask estimado na venda) com custos e o encerramento simulado. Se a vela final toca stop ou alvo, contam apenas o valor de saída nessa vela, pois os extremos podem ter ocorrido depois da execução. `censored_exit` identifica essa limitação e `crossed_gap` identifica minutos faltantes durante a posição. O relatório informa medianas, perdas que passaram pelo positivo e contagens de cobertura. Os extremos não são preços garantidos nem alimentam as regras. Os períodos já foram estudados; exija evidência independente antes de promover algo.

## Como interpretar

Cada cenário recomeça com US$ 10.000 e uma sequência própria de posições e intervalos. `motor` é o código local atualizado sem o novo filtro. `guard` veta risco inicial estimado maior que 0,5% do patrimônio, spread acima de 25% do stop ou alvo menor que a distância ao stop. São critérios de pesquisa, não limites garantidos de perda nem uma alteração das configurações da conta. O terceiro cenário acrescenta a política proposta ao `guard`. Compare-o com **ambos**. Um veto libera espaço para sinais posteriores: votos não equivalem à quantidade de trades evitados. Se o guard bloquear tudo, nenhum parecer por entrada é necessário e retorno zero não é evidência de vantagem.

O cenário base inclui spread histórico, derrapagem e swap estimado; estresse agrava custos e acrescenta comissão. O replay marca patrimônio por minuto e prioriza o stop se stop e alvo forem tocados juntos. Não modela fila, ticks intraminuto, latência de IA nem custo de API no P&L. Lucro médio = líquido / entradas encerradas; fator de lucro = soma dos ganhos / valor absoluto das perdas (indefinido sem perdas). Uma amostra ou taxa de acerto não demonstra ganho futuro. Repetir em janelas nunca examinadas, contabilizar todas as tentativas e exigir comparação em demo antes de qualquer decisão. Nenhuma regra é promovida automaticamente.

## Observador opcional no motor

Desativado por padrão. Somente após revisão e implantação separada do motor, `ORACLE_SHADOW_FILE` pode apontar para um arquivo `.jsonl` em uma pasta privada já existente. Use um arquivo por processo e rotacione-o. A captura não desliga a negociação de um motor existente: é um observador **após uma entrada confirmada**, não um interruptor de segurança. Ela não conhece a chave nem retorna votos ao executor. O worker lê velas encerradas até a cotação da ordem e estima a perda ao stop usando o patrimônio disponível na coleta, sem comissão e sem derrapagem futura. A fila limitada descarta observações quando cheia ou sem dados; o registro pode ser incompleto. O relatório em sombra não é contrafactual nem mede lucro.

Copie uma janela do arquivo e use `python quant.py shadow --input CAMINHO --out .quantlab/sombra`. Cada invocação processa um lote, ignora duplicatas idênticas e sinaliza linhas inválidas. Não configure a chave no servidor do bot. O painel HTML da pesquisa é independente do painel Flask/Gemini. O laboratório não inicializa a VPS, não troca o provedor desse painel, não altera o MT5 e não configura agendamento.
