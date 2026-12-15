# Acesso e operação na Hostinger

O Oracle Pro usa a VPS Linux da Hostinger que já estava disponível. O MT5 para Windows roda em Wine no contêiner `oracle-mt5-wine-pilot`, junto com o motor Python e a ponte do MT5. O painel Flask roda no serviço `oraclepro` do Docker Swarm e é publicado por HTTPS com EasyPanel e Traefik. O Supabase fornece o login e armazena as preferências do usuário. Desligar o computador local ou fechar a página preserva a execução na VPS enquanto o MT5 e o motor estiverem ativos.

## Horários e confirmação de execução na demo

Em 15/12/2026 a janela de novas entradas de Forex e ouro mudou de 09h05–03h55 para 00h00–23h59 em Manaus. A abertura depende do mercado, das cotações e dos controles de risco. O BTCUSD ignora essa janela e pode ser analisado todos os dias. Boom, Crash e Volatility só aceitam novas entradas no sábado e domingo de Manaus, quando selecionados. O perfil clássico ativo não liga os sintéticos automaticamente.

Em Logs, filtre pelo ativo e procure “Sinal bloqueado” para identificar o motivo, incluindo a relação entre alvo e risco. Para confirmar uma execução, confira “Ordem executada” com ticket e o histórico do MT5. O comentário de scalp contra a tendência depende da confirmação do MT5. As mensagens antigas permanecem no histórico.

Na implantação, o motor foi recarregado sem posições ou ordens pendentes. O MT5 ficou aberto. A cópia anterior dos três arquivos e das preferências está em `/opt/oracle-mt5-wine/backups/session-20261215-zhCsMr/original` na VPS. Para reverter apenas o horário de Forex e ouro, restaure início 09h05 e fim 03h55 no controle da demo. Para reverter também as regras específicas por mercado e os logs, confira se houve atualizações posteriores, preserve as configurações atuais e recarregue o motor com os arquivos correspondentes à versão anterior durante uma janela sem posições.

## Acessos

| Acesso | Como abrir |
| --- | --- |
| Painel de operação | [Oracle Pro no EasyPanel](https://oraclepro.aeyt54.easypanel.host). Entre com a conta do Oracle Pro criada no Supabase. |
| Administração da VPS | [hPanel da Hostinger](https://hpanel.hostinger.com/) ou SSH com a chave já autorizada na VPS. |
| Administração do banco e usuários | [Projeto OraclePro no Supabase](https://supabase.com/dashboard/project/jrutbvtavndscnsmlwci). A tabela `public.user_settings` armazena as preferências do painel. |
| Console gráfico do MT5 | noVNC pelo túnel SSH durante manutenção. O serviço gráfico estava desativado na última conferência. |

No PowerShell, o acesso SSH usado na implantação é `ssh root@72.61.36.31`. A chave SSH, a senha do MT5 e as chaves do Supabase pertencem aos ambientes de acesso e à configuração do serviço. Para recuperar o acesso ao painel, use a conta já cadastrada e a administração de usuários do Supabase. A rota `/activate` atende os links de ativação do Oracle Pro.

## Operação pelo painel

1. Abra **Configurações** para conferir o perfil ativo, os símbolos selecionados, o limite de perda diária e os controles de breakeven e trailing.
2. Em **Sintéticos** ou **Controle do Bot**, confira o estado do MT5 e use o botão do perfil para iniciar ou pausar quando precisar. O indicador de bot ativo exige MT5 conectado, processo em execução e permissão para ordens demo.
3. Em **Posições / Ordens**, confira posições e negócios. Em **Logs**, consulte decisões, bloqueios, falhas de execução e o andamento do treinamento.
4. Ao pausar pelo painel, o controle desabilita as ordens demo e para o motor. O terminal continua conectado, com os stops e alvos já registrados no MT5.

Os perfis do painel incluem Automatic Gold, Forex, Cripto e Sintéticos. O painel oferece treinamento e escolha de candidatos para Automatic Gold e Forex. A seleção de mercados determina as novas entradas; a gestão de risco pode continuar acompanhando posições do bot que já estavam abertas. O acesso ao controle da conta demo é restrito ao usuário autorizado na configuração do serviço.

## Custos na conta demo

O histórico em **Posições / Ordens** calcula o líquido de cada execução somando o lucro informado pelo MT5, o swap, a comissão e as taxas com os respectivos sinais. Some as execuções de entrada e saída para avaliar a posição completa. O spread já afeta os preços de execução usados pelo MT5 nesse cálculo. A Deriv publica comissão zero para a conta Standard e spreads variáveis. [Contas Deriv MT5](https://deriv.com/trading-platforms/deriv-mt5)

O arquivo `demo-order-audit.jsonl` registra bid, ask, preço solicitado e preço executado para as novas ordens a mercado enviadas pela ponte. O campo `attempt` liga o envio ao resultado. Fechamentos automáticos do servidor da corretora, como SL e TP, entram no histórico do MT5. A auditoria de preço solicitado abrange apenas envios feitos pela ponte. Use o custo registrado na demo como referência para o cenário Standard e trate custos superiores de execução como estimativa em simulações.

## Diagnóstico por SSH

Execute estes comandos após entrar na VPS. Eles consultam o estado e os logs.

```bash
docker ps --filter name=oracle-mt5-wine-pilot
docker service ps oraclepro
docker service logs --tail 80 oraclepro
docker exec oracle-mt5-wine-pilot tail -n 80 /state/oracle-engine.log
```

Para conferir tentativa de ordem, validação e resposta da ponte, consulte `/opt/oracle-mt5-wine/state/demo-order-audit.jsonl`. Use o histórico do MT5 para confirmar uma operação executada. Uma avaliação barrada no log significa que o motor analisou o ativo e encerrou o ciclo sem enviar a ordem.

| Caminho no host | Conteúdo |
| --- | --- |
| `/opt/oracle-mt5-wine/pilot` | Código do motor, ponte e serviços no contêiner, montado em `/pilot`. |
| `/opt/oracle-mt5-wine/state` | Terminal, perfil Wine, configurações de execução, logs, modelos e estado persistente, montado em `/state`. |
| `/opt/oracle-mt5-wine/state/dashboard-feed` | `status.json` e `control.sock`, acessados pelo painel em `/run/oracle-mt5`. |
| `/opt/oracle-mt5-wine/backups` | Cópias de arquivos de motor e configuração anteriores às intervenções. |

### Acesso gráfico durante manutenção

O Docker encaminha `127.0.0.1:16081` na VPS para a porta `6080` do contêiner. No computador local, abra o túnel abaixo e mantenha o terminal SSH aberto.

```powershell
ssh -N -L 127.0.0.1:16081:127.0.0.1:16081 root@72.61.36.31
```

Com o noVNC habilitado na VPS, abra `http://127.0.0.1:16081/vnc.html` no navegador local. Em 13 de dezembro o endpoint local da VPS recusou a conexão. O script de inicialização só inicia noVNC quando `/opt/oracle-mt5-wine/state/enable-vnc-setup` existe no momento da partida do contêiner. Se for preciso acessá-lo, programe a manutenção, pause pelo painel, confira os stops e alvos das posições abertas, crie esse marcador na VPS e reinicie apenas `oracle-mt5-wine-pilot`. O gráfico fica acessível pelo túnel. Para encerrar o acesso gráfico, remova o marcador e programe o próximo reinício do contêiner. A retomada do trading é feita no painel após conferir a conexão da Deriv Demo.

## Deploy e retorno

O GitHub preserva código, configuração revisada e documentação. A VPS recebe a atualização por um passo separado. O serviço do painel usa uma imagem Docker local e o motor usa os arquivos montados em `/pilot`. Antes de atualizar, registre os identificadores das imagens e hashes dos arquivos, faça backup dos arquivos a substituir e preserve `/state`. Depois valide conexão, configuração efetiva, estado do motor e logs antes de retomar ordens. A [tag estável e o manifesto](../deployed/README.md) documentam a referência de retorno.

A integração da Vercel com o GitHub ainda gera previews do projeto. A interface em operação e os serviços de trading são os da Hostinger. O [guia antigo do frontend Next.js](../web/DEPLOY.md) descreve a arquitetura anterior.
