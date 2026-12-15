# Oracle Pro | O que a IA acrescentou ao ouro

Auditoria em 15 de dezembro de 2026. Os testes rodaram localmente, sem modificar a Deriv Demo. A análise se concentra em XAUUSD porque ouro e Volatility 75 concentravam as perdas do [extrato consolidado](2026-12-15-relatorio-desempenho-demo.md). As conclusões sobre a rede valem para o Automatic Gold.

## Decisão

Nenhuma alternativa mostrou lucro consistente. Manter a conta em demonstração, sem aumentar o risco. A prioridade é alinhar as velas das entradas e distinguir nos logs o voto da rede, a direção técnica, o motivo do veto e a ordem executada. O monitor de stops precisa continuar lendo cotações atuais.

| Outubro, novembro e dezembro | Operações base | Líquido base | Pior DD de uma janela na base | Líquido sob estresse |
| --- | ---: | ---: | ---: | ---: |
| Controle com rede neutra | 657 | −839,39 | 887,41 | −1.806,01 |
| Apenas 08h a 16h UTC | 112 | −399,50 | 354,37 | −401,50 |
| Custo no máximo 10% do ATR | 634 | −449,22 | 893,39 | −892,99 |
| Rompimento de 20 barras | 266 | −643,41 | 417,73 | −863,09 |
| Retomada da EMA21 | 233 | −409,96 | 449,74 | −708,64 |
| Filtro de resultado | 231 | −282,48 | 278,81 | −478,11 |

Valores em US$. Os líquidos são somas de três janelas com saldo inicial reiniciado. O drawdown é o pior de uma janela, sem encadear curvas. Em custo base, o filtro de resultado reduziu as entradas em 65% e a perda por operação passou de US$ 1,28 para US$ 1,22. A maior parte da redução de perda veio da menor exposição. Em dezembro, a perda por operação desse filtro foi US$ 3,95 contra US$ 1,39 com a rede atual. Não há justificativa para substituir o modelo por esse filtro.

No próximo teste, comparar o filtro com um controle de mesma frequência e risco em um período novo. Registrar todas as oportunidades, inclusive as vetadas, e simular seu desfecho com as mesmas regras de saída. Para testar a saída antecipada, comparar quanto se ganhou ou perdeu em relação a manter cada posição, em vez de classificar todo fechamento negativo como erro. Fixar as regras antes do novo período e avaliar lucro por unidade de risco, drawdown e sensibilidade a custos.

## O que ocorreu na conta

Até 01h24 de Manaus, o bot havia encerrado 169 posições, com 92 ganhos, 75 perdas e duas zeradas. O resultado era −US$ 167,29. Com os valores médios de +US$ 10,05 e −US$ 14,56, seria necessário ganhar aproximadamente 59,2% das operações não zeradas para empatar, mantendo essas médias. A taxa observada entre elas foi de 55,1%.

No ouro, o resultado das 61 posições fechadas era −US$ 137,36. O Volatility 75 acumulava −US$ 94,15. Os outros ativos juntos somavam +US$ 64,22. Depois desse corte, a venda de ouro anterior ao retreino fechou em +US$ 32,49. O primeiro negócio do novo modelo foi uma compra de 0,06 lote às 01h47min26s por 3.695,95. Saiu às 01h51min39s por 3.699,95, com +US$ 24,00. Até a consulta ao MT5 às 01h53min37s, isso levou o bot a −US$ 110,80, incluindo −US$ 80,87 de ouro em 63 posições. O recorte reúne várias versões do software.

## De onde veio a compra

O registro da compra mostrou rede em 0,48, dentro da faixa neutra de 0,47 a 0,53. A técnica apontou compra com força 0,47. A regra de mercado lateral elevou a confiança combinada a 0,42. O motor chamou o negócio de `AI_CONFIRMED`. Essa etiqueta identifica o caminho seguido pelo sinal combinado. Não comprova concordância da rede.

O candidato `153b208aff36` usa uma rede convolucional de três classes. A interface legada imprime `LSTM`. O escore é P(alta) + 0,5 × P(neutro). A confiança que o painel exibe depois de combinar as regras não é a probabilidade de ganhar a operação. Na rota de ouro, a reanálise recebe as mesmas fontes técnica e neural, sem manchetes. O código de sentimento devolve zero nessa condição. Não encontrei um modelo de linguagem decidindo as ordens nessa rota.

## Quanto a rede mudou no replay de dezembro

| Medida | Modelo atual | Rede fixada em 0,50 |
| --- | ---: | ---: |
| Operações base | 130 | 131 |
| Líquido base em US$ | −180,76 | −271,40 |
| Drawdown máximo base em US$ | 417,16 | 507,80 |
| Líquido sob estresse em US$ | −370,09 | −437,75 |
| Drawdown sob estresse em US$ | 533,45 | 601,10 |

A comparação mantém a combinação com indicadores, os filtros e a reanálise das posições. Substituir apenas o escore neural por 0,50 isola melhor seu efeito do que desligar o motor de sinais inteiro. A diferença a favor da rede foi de US$ 90,64 na base e US$ 67,66 sob estresse. O resultado líquido continuou negativo.

* Houve 127 entradas coincidentes em horário e direção na base, todas com a mesma hora de saída. Três ocorreram só com a rede e quatro só no controle. Os intervalos entre ordens e o tamanho dos lotes também mudam a sequência.
* Das 130 entradas, 127 tiveram voto neural neutro e três tiveram voto de venda com operação de compra. Das 71 marcadas `AI_CONFIRMED`, 70 foram neutras e uma contrariou o voto. A rede também pode vetar oportunidades que não aparecem na lista de operações.
* O alvo de treino cobre cinco minutos. Em 108 operações, a duração foi superior a cinco minutos. A mediana foi dez minutos. O monitor técnico pode agir antes da reanálise da rede, que exige duas velas de idade da posição.
* O cenário base teve US$ 24,96 em derrapagem e US$ 102,78 de spread medido na entrada. O spread já está refletido nos preços. É uma aproximação do custo, pois o spread de fechamento de uma venda pode mudar. Não se deve descontá-lo novamente.

## Problemas verificados

1. O coletor da VPS usa a posição zero do MT5. Às 05h53 UTC, a última M5 tinha começado às 05h50 e a H1 às 05h00. Os indicadores usam a última linha. A sequência da rede exclui a última linha, embora a normalização a inclua. O replay considera as barras encerradas. A solução é separar o instante de corte das entradas das cotações usadas para monitorar stops e registrar os horários de cada fonte. A [documentação do MT5](https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesfrompos_py) confirma a convenção.
2. Na VPS, o ouro registra o intervalo de espera antes da confirmação de execução. O código local já contém a verificação de sucesso. Uma rejeição pode atrasar outra tentativa na VPS. Não há atribuição de prejuízo a esse desvio.
3. No RSI de sete períodos do Automatic Gold, uma sequência de altas sem queda produz um valor ausente e vira 50, mesmo com ganho positivo. O valor deveria chegar a 100 nesse caso. O caminho oposto de baixas chega a zero. Em dezembro, 23 velas fechadas apresentaram essa condição, uma imediatamente antes de uma das 130 entradas. O efeito financeiro ainda precisa de teste isolado.
4. O filtro chamado de notícias no módulo do ouro cobre um intervalo fixo de virada do dia. Ele não lê um calendário macroeconômico. A proteção contra eventos precisa de uma fonte datada e de validação histórica.

## Método das alternativas

Cada janela começa com US$ 10.000. A entrada usa velas fechadas, com M5 e regime H1. A execução considera M1, incluindo stops e alvos intrabar e drawdown sobre o patrimônio por minuto. A demo verifica posições em intervalos menores. O replay não reproduz cada tick ou a concorrência entre ativos. A referência de perda diária do ouro nesta simulação é de 3% com flutuante e o risco nominal por entrada é 0,50%. O teste usa o motor local. Outubro e novembro usam o contrato coletado em dezembro.

O cenário base usa spread histórico, dois pontos de derrapagem por execução e swap estimado. O estresse usa 1,5 vez o spread, US$ 0,05 no preço por execução e US$ 6 por lote de comissão de ida e volta. A sequência de negócios pode mudar entre os cenários. Datas UTC de 2026 com fim exclusivo. Agosto de 10 a 21 às 19h, setembro de 7 até 1º de outubro, outubro de 1º a 30 às 20h45, novembro de 2 até 1º de dezembro e dezembro de 1º a 15 às 05h40.

* **Controle** mantém as regras atuais com rede neutra. **Horário** limita as entradas desse controle ao intervalo de 08h a 16h UTC. **Custo** exige que spread, derrapagem e comissão estimados caibam em 10% do ATR de 14 velas M5.
* **Filtro de resultado** usa regressão ridge treinada com as 315 operações do controle sob estresse de agosto e setembro. Prevê o líquido por unidade de risco inicial a partir de direção, horário, volatilidade, retornos recentes e tipo de entrada. Só aceita previsão positiva. Os parâmetros ficaram fixos para outubro, novembro e dezembro.
* **Rompimento** exige fechamento M5 fora do canal das 20 velas anteriores. **Retomada** exige cruzamento da EMA21 com fechamento além da máxima ou mínima anterior. Ambos exigem direção H1 compatível e usam a gestão técnica do ouro sem reanálise neural. São estratégias completas distintas.
* A rede atual foi treinada com dados que incluem setembro, outubro e parte de novembro. Por isso sua comparação direta foi limitada a dezembro. Dezembro também já serviu para selecionar o candidato. Os resultados aqui são exploratórios.

## Referências e limites

[Batten e coautores](https://ideas.repec.org/a/eee/intfin/v52y2018icp102-113.html) encontraram capacidade preditiva para algumas combinações de médias no ouro intradiário. [Um estudo sobre o mercado chinês](https://www.sciencedirect.com/science/article/pii/S1042443121001876) encontrou dificuldade em sustentar o desempenho depois de considerar custos e seleção de parâmetros. Os mercados e os contratos diferem da Deriv Demo.

A hipótese de horário veio da pesquisa sobre [liquidez e spreads dos metais preciosos](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0174232). A janela fixa é uma escolha experimental. O rompimento segue o [canal de Donchian](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/price-channels), excluindo a barra do sinal. [Bailey e coautores](https://escholarship.org/uc/item/4hn4t174) explicam por que selecionar a melhor entre muitas alternativas no mesmo histórico pode produzir um falso vencedor.

## Reprodução

Os scripts [gold_edge_study.py](gold_edge_study.py) e [gold_attribution.py](gold_attribution.py) usam o [simulador local](replay_pair.py) e os arquivos privados em `D:\trading\oracle-backtest-data`. O primeiro reaproveita resultados existentes. Para uma nova rodada, use outro diretório de saída e disponibilize nele o histórico `octnov.json.gz`. O segundo refaz a contagem dos votos brutos. O ambiente usado foi Python 3.11, TensorFlow 2.20 e Keras 3.16. As janelas de rompimento e retomada também foram recalculadas cortando as séries em três pontos de cada período. Os sinais anteriores aos cortes foram preservados.

## Resultados por janela

Valores em US$. Os dois números de cada cenário são o resultado líquido e o drawdown máximo. As contagens mostram operações na base e sob estresse.

| Janela | Regra | Operações | Base, líquido / DD | Estresse, líquido / DD |
|---|---|---:|---:|---:|
| Ago | Controle com rede neutra | 103 / 102 | −507,09 / 725,63 | −575,04 / 797,93 |
| Ago | Horário | 25 / 25 | 71,99 / 141,22 | 40,47 / 155,29 |
| Ago | Custo | 102 / 68 | −520,95 / 739,49 | −398,37 / 572,25 |
| Ago | Rompimento | 59 / 57 | 107,03 / 297,16 | 179,67 / 228,34 |
| Ago | Retomada | 39 / 39 | 20,64 / 196,84 | −4,64 / 202,37 |
| Set | Controle com rede neutra | 215 / 213 | −181,36 / 374,70 | −422,99 / 518,66 |
| Set | Horário | 46 / 46 | −133,16 / 222,71 | −171,95 / 256,48 |
| Set | Custo | 210 / 152 | −161,55 / 408,28 | 39,75 / 213,39 |
| Set | Rompimento | 85 / 85 | −355,95 / 406,61 | −471,32 / 501,19 |
| Set | Retomada | 71 / 71 | −78,36 / 342,38 | −189,59 / 392,45 |
| Out | Controle com rede neutra | 261 / 261 | −494,00 / 887,41 | −901,72 / 1.086,33 |
| Out | Horário | 52 / 52 | −214,84 / 354,37 | −254,53 / 385,69 |
| Out | Custo | 254 / 148 | −313,35 / 893,39 | −556,76 / 805,23 |
| Out | Rompimento | 91 / 91 | −274,94 / 417,73 | −359,68 / 488,87 |
| Out | Retomada | 88 / 88 | −216,01 / 449,74 | −356,68 / 523,62 |
| Out | Filtro de resultado | 88 / 88 | −132,38 / 263,71 | −241,92 / 332,00 |
| Nov | Controle com rede neutra | 265 / 265 | −73,99 / 593,10 | −466,54 / 700,37 |
| Nov | Horário | 39 / 40 | −51,52 / 185,05 | −14,28 / 133,18 |
| Nov | Custo | 253 / 186 | 83,36 / 601,57 | −74,36 / 446,33 |
| Nov | Rompimento | 123 / 123 | −137,10 / 352,01 | −256,97 / 390,37 |
| Nov | Retomada | 101 / 102 | −36,41 / 422,54 | −159,39 / 489,99 |
| Nov | Filtro de resultado | 100 / 100 | 19,73 / 190,15 | −28,82 / 231,20 |
| Dez | Controle com rede neutra | 131 / 131 | −271,40 / 507,80 | −437,75 / 601,10 |
| Dez | Horário | 21 / 21 | −133,14 / 149,37 | −132,69 / 148,01 |
| Dez | Custo | 127 / 105 | −219,23 / 441,71 | −261,87 / 419,06 |
| Dez | Rompimento | 52 / 52 | −231,37 / 236,53 | −246,44 / 250,94 |
| Dez | Retomada | 44 / 44 | −157,54 / 232,09 | −192,57 / 257,24 |
| Dez | Filtro de resultado | 43 / 44 | −169,83 / 278,81 | −207,37 / 286,85 |
| Dez | Rede atual | 130 / 131 | −180,76 / 417,16 | −370,09 / 533,45 |
