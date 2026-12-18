# QuantLab BTC · acompanhamento prospectivo da Gen 5.29

Instalação em 18/12/2026 na VPS Hostinger. A janela vai de **18/12/2026 05h UTC a 17/01/2027 05h UTC**, com 720 decisões H1 previstas. O painel usa Manaus, UTC−4. [Abrir QuantLab · BTC](https://oraclepro.aeyt54.easypanel.host/#quantlab) com a conta titular.

## O que medir

As três carteiras começam sem posições e sem perdas anteriores. Cada uma tem US$ 10.000 virtuais e teto de risco de 0,75% do saldo por entrada, equivalente a até US$ 75 de risco planejado inicialmente. A exposição é limitada a 50% e 0,10 BTC. Cada carteira aceita uma venda por vez, com prioridade ao SELL original em coincidências. As estratégias não alteram o saldo, os modelos, os controles ou as ordens de nenhuma conta.

| Carteira | Quando pode incluir vendas de rompimento adicionais |
| --- | --- |
| 5.24 | Somente entradas da referência SELL original. |
| 5.28 | Quando o Head Trader classifica o SELL 5.24 como fraco, usando os últimos 30 dias de fechamentos. |
| 5.29 | Após pelo menos duas perdas consecutivas nas vendas fechadas da 5.24 dentro dos últimos 30 dias. O zero ao centavo é ignorado. Um ganho ou a expiração da sequência desativa o gatilho. |

A Gen 5.29 usa a regra fixa de duas perdas. As três versões conservam os filtros de segurança e o gerenciamento testados. A ativação do complemento apenas habilita um segundo tipo de sinal, ainda sujeito aos demais controles. A apuração usa H1 fechado, abertura M15, último spread positivo anterior, deslizamento de US$ 0,002 por BTC nas execuções a mercado e swap do contrato. O stop inicial é de 2 ATR, alvo de 3 ATR, breakeven em 0,35R e trailing em 0,75R a meio ATR, com prazo de 12 horas. Os preços de abertura simulados podem diferir das execuções de uma corretora.

A tela mostra saldo realizado, flutuante, patrimônio, custos, drawdown, posição, stop e últimas decisões. Atualizações do painel e das cotações ocorrem aproximadamente a cada 15 segundos enquanto a aba está visível. O flutuante ao vivo usa o ask da venda. A contabilização do risco e dos resultados acontece nas leituras M15. O monitor se recusa a abrir operações retroativas após os primeiros 5 minutos da hora. A primeira leitura atrasada de uma H1 é marcada no histórico. Lacunas M15, alterações do contrato ou do código bloqueiam a continuação. Ao fechar a janela, a última barra liquida virtualmente a posição restante e o serviço conserva os resultados. Não existe promoção automática.

## Operação e auditoria

O timer independente `oracle-btc-529.timer` chama o serviço às marcas M15 + 22 s e repete três minutos depois. Consulte `systemctl list-timers oracle-btc-529.timer` e `journalctl -u oracle-btc-529.service -n 40`. O agendador permanece habilitado após reinicializações e fica ocioso quando o estado está concluído. A coleta requer a VPS e a ponte existente. Um contêiner temporário roda sem rede, como usuário sem privilégios, código somente leitura, 224 MiB e 0,40 CPU. O coletor usa exclusivamente os métodos de leitura BTC do arquivo `btc_shadow_feed.py`.

- `/opt/oracle-btc-529/state/study.json` contém a janela, as barras, decisões, fechamentos e resultados. Não apagar nem reinicializar durante a coleta.
- `/opt/oracle-quantlab-panel/feed/comparison529.json` publica o recorte para a rota autenticada `/quantlab/btc`. O receptor só lê a montagem. O complemento de cotação assume a leitura quando o estudo anterior termina.
- A imagem do painel é `oraclepro:quantlab529-1`. A imagem anterior foi registrada em `/opt/oracle-btc-529/ui/previous.image`. O serviço do terminal é independente. A instalação inicial não deve ser repetida sobre uma coleta existente.
- `shadow/observe529/package529.py` congela os cálculos do repositório. A auditoria em `shadow/observe529/audit529.py` usa os arquivos locais de 2026 e os resultados da Gen 5.29. Conferiu 97, 120 e 123 operações das três carteiras, respectivamente, inclusive o fechamento na última vela.

No final, comparar o lucro líquido, custos, queda máxima, lacunas, quantidade de rompimentos efetivamente usados e sinais originais omitidos. Se os gatilhos não dispararem ou houver poucas operações distintas, registrar evidência insuficiente.
