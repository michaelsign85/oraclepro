# Oracle Pro · Recuperação dos supervisores e vetos de entrada

18/12/2026 · Horários de Manaus (UTC−4)

## Ponto de recuperação

A tag [recuperacao/oraclepro-20261218-887505c](https://github.com/michaelsign85/oraclepro/tree/recuperacao/oraclepro-20261218-887505c) identifica o commit 887505c na branch ajustes/ouro-ia-20261215 antes da manutenção. Ela preserva o código, os testes e a documentação do repositório. Os estados mutáveis, modelos privados, históricos externos, credenciais e bancos da VPS têm ciclo de vida próprio.

## Recuperação

A imagem que os dois executores usavam por ID estava ausente. Os cinco serviços falhavam com código 125 do Docker. A VPS possui limpeza diária de imagens sem referência com mais de 24 horas. O horário é compatível com a perda da imagem, sem registro que prove qual processo a removeu. O erro de escrita em /var/crash era secundário.

A reconstrução preservou a base local oraclepro:research-base-518 (ID iniciado em d4e2b27bb112), XGBoost CPU 3.2.0 e SciPy 1.15.3. A verificação de importação usou usuário sem privilégios, sistema de arquivos somente leitura e rede desligada. Os dois executores apontam para o mesmo ID imutável. O contêiner oracle-adaptive-trainer-pin está criado e parado, com entrada /bin/true. Ele mantém uma referência para a limpeza de imagens sem consumir CPU ou memória de execução. Uma limpeza de contêineres parados pode remover essa proteção.

A coleta de ouro e Forex passou a calcular a quantidade de páginas a partir do último sucesso, incluindo aquecimento, sobreposição de dez velas e limite de dez páginas. A detecção de lacunas permanece ativa. Os cinco serviços terminaram com sucesso entre 15h24 e 15h25 e os cinco arquivos de publicação mostraram ok. Candidatos ainda em coleta. Sem indicação de lacuna nos quatro mercados ou hora ausente na validação BTC. Não houve promoção, alteração de risco, reinício do MT5 ou mudança de agenda. O estudo BTC 5.24/5.28/5.29 continuou independente.

Os dados privados e o código anterior à intervenção foram copiados na VPS em /opt/oracle-btc-adaptive/pre-repair-1797621801. A cópia dos estados é parcial e serve para diagnóstico. Não regravar o registro ou os estados sobre coletas mais recentes. Para desfazer o ajuste de janelas mantendo o serviço operacional, restaurar apenas a função de paginação anterior e preservar o ID da imagem funcional. O código original integral requer a imagem anterior, que não está disponível.

## Verificação e manutenção

Consultar na VPS em modo leitura.

```sh
systemctl list-units --failed --no-pager 'oracle-*'
systemctl list-timers --all --no-pager 'oracle-*adaptive*'
docker inspect oracle-adaptive-trainer-pin --format '{{.State.Status}} {{.Image}}'
docker image inspect oraclepro:btc-trainer-recovery-20261218 --format '{{.Id}}'
journalctl -u oracle-btc-adaptive.service -n 12
journalctl -u oracle-market-adaptive@XAUUSD.service -n 12
free -m
```

O supervisor BTC exige ao menos 330 MiB disponíveis e os de mercado exigem 305 MiB. A margem na VPS oscilou perto desses valores. Conferir a hora do último sucesso e o campo status em /opt/oracle-btc-adaptive/feed/status.json e em /opt/oracle-market-adaptive/feed para cada símbolo. Os serviços são disparados por temporizadores. O estado inativo após conclusão é esperado. Os executores limitam CPU e memória e preservam a validação de identidade dos modelos.

Em nova reconstrução, usar o Dockerfile versionado com a mesma imagem base local conferida e um contexto vazio. Verificar bibliotecas e o novo ID, atualizar os dois executores e validar os hashes antes da troca. Manter uma referência de contêiner para a imagem nova antes de aposentar a anterior. Fazer cópia dos arquivos de execução e estado, aguardar os serviços ociosos e validar um mercado por vez. Não desativar a limpeza global ou os limites de memória para resolver falhas individuais.

## Auditoria das entradas

Entre 17/12 às 15h15 e 18/12 às 15h15, o BTC teve 24 leituras H1 neutras. Desde a ativação até 15h25, houve 22 leituras neutras da Gen 1.14 de ouro por ausência de alta H1 ou baixa conjunta M15/H1. A comparação adaptativa do ouro usa os controles de referência anteriores. Para avaliar a versão 1.14, usar os registros dela no motor e no Strategy Killer. O último prazo documentado para revalidar essa versão é 01/01/2027 às 00h UTC.

No Forex, 22 bloqueios do EURUSD ocorreram por tendência superior sem reversão de RSI. Houve nove bloqueios por MACD e nove por relação retorno/risco no GBPUSD. O USDJPY teve onze por MACD e cinco por retorno/risco. Esses filtros precedem o Head Trader. Nos logs também constam duas falhas temporárias de reconexão às 00h16 e 00h18. O terminal voltou a responder.

As 24 propostas registradas no Head Trader entre 17/12 às 23h40 e 18/12 às 13h40 foram todas vetadas antes da validação de orçamento. Cruzamos os horários, símbolos e direções com Bull vs Bear e os níveis de SL/TP registrados pelo motor.

| Principal motivo | Propostas | Positivas em 30 min | Negativas em 30 min |
|---|---:|---:|---:|
| Nenhum lado alcançou 5 pontos | 15 | 4 | 11 |
| Spread acima de 30% do ATR | 4 | 2 | 2 |
| Desempenho fraco exigiu 6 pontos | 5 | 1 | 4 |

Usamos docs/backtests/audit_demo_veto.py na VPS via entrada padrão. O script só lê os arquivos e as últimas 1.590 velas M1 disponíveis pela ponte. Uma repetição posterior usa uma janela diferente. O CSV local da medição está em quantlab-results/auditoria-vetos-20261218.csv, fora do repositório.

Simulação independente por proposta a partir da abertura do minuto seguinte, spread da M1 anterior, deslizamento de 0,1 pip na entrada e saídas a mercado e SL/TP iniciais fixos. Em ambiguidade intrabarra, o stop precede o alvo. Os prazos de 15, 30 e 60 minutos deram respectivamente 7, 7 e 8 resultados positivos em 24. Em 30 minutos a soma por par foi −4,3 pips no EURUSD, −19,2 no GBPUSD e −11,6 no USDJPY. Os sinais podem se sobrepor. As saídas dinâmicas, limites simultâneos, bloqueios posteriores e preços exatos de execução não foram reproduzidos. Não atribuir esses valores ao saldo. Manter os limiares atuais até uma validação mais ampla.
