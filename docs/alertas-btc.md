# Alertas de estratégias do BTC

Abra [Alertas · BTC](https://oraclepro.aeyt54.easypanel.host/#alertas) como titular do Oracle Pro. Um aviso no topo das demais páginas e o contador no menu mostram condições ativas e problemas de leitura. A tela separa F, SELL, E e o orquestrador. As carteiras podem repetir entradas. Não some os resultados.

## Como ler

- Os alertas são experimentais e descritivos. A página é somente leitura. Não pausa uma estratégia, não modifica o orquestrador e não envia notificações externas.
- A primeira leitura é feita no login. A página consulta o servidor a cada 60 segundos enquanto visível e ao retornar para a janela. Recarregar permite consultar antes disso. Uma operação só entra no cálculo depois da confirmação da saída em M15.
- A API reconstrói o histórico sob demanda usando as saídas desde o início do estudo. Enquanto uma condição persiste há um único alerta por critério e carteira. A gravidade pode mudar. O histórico mostra início, fim, maior gravidade e última leitura em alerta. A recuperação é registrada na primeira saída confirmada fora do critério. Incidentes técnicos indicam o estado da coleta na consulta, sem histórico de indisponibilidades.
- Em caso de atraso do coletor ou M15 antigo, os números são ocultados até a recuperação. Uma nova revisão tem até três minutos desde a coleta para sincronizar o orquestrador. Uma falha específica de uma carteira ou a ausência da cotação ao vivo não descarta resultados confirmados das outras séries válidas.

## Critérios da versão 1

| Indicador | Atenção | Crítico |
| --- | --- | --- |
| Queda do resultado médio | Média das 5 últimas saídas negativa e pelo menos 0,25 R abaixo das 10 anteriores | Recuo de pelo menos 0,50 R com média recente negativa |
| Perdas consecutivas | 3 ou 4 | 5 ou mais |
| Drawdown realizado desde o pico | A partir de 2% | A partir de 5% |

R corresponde ao resultado líquido dividido pelo risco inicial da operação. No orquestrador, ambos os valores são proporcionais à fração selecionada. Os custos já constam do líquido. Não há comparação de médias antes de 15 saídas. Os outros dois critérios independem desse mínimo. Uma saída zerada interrompe a sequência de perdas.

O drawdown parte de US$ 10.000 por série e considera apenas o saldo após liquidações. Não inclui perdas flutuantes. Resultados da mesma vela M15 são somados antes de avaliar o pico e o drawdown. Para as janelas e sequências, o desempate usa a entrada mais antiga primeiro. Não se infere a ordem intraminuto. Esta métrica pode divergir do drawdown marcado a mercado na página QuantLab.

## Verificação

`GET /quantlab/alerts` exige o titular da conta e não permite cache. Consome as projeções existentes em leitura, sem gravar no estudo e sem chamadas adicionais ao MT5. O monitor acompanha apenas o estudo BTC do QuantLab. Não mede a demo nem estratégias de outros ativos. Os limiares não foram validados como previsão de perdas futuras.

Testes em `python -B -m pytest -q tests/test_strategy_alerts.py tests/test_lab_dashboard.py` e `node tests/dashboard-alerts.cjs` com Chrome e Puppeteer. Imagem web `oraclepro:btc-alerts-1`, anterior `oraclepro:btc-selector-1`.
