# Checkpoint estável do Oracle Pro

Checkpoint de 12 de dezembro de 2026, capturado dos contêineres que atendiam o painel e a conta Deriv Demo. A tag `oraclepro-estavel-2026-12-12` identifica o commit de retorno antes das mudanças de aprendizagem e sinais do ouro.

Para o domínio atual, o acesso SSH e os procedimentos da Hostinger, consulte o [guia de operação](../docs/operacao-hostinger.md). O [registro de avanços](../docs/avancos-oraclepro.md) reúne as mudanças posteriores ao checkpoint.

| Componente | Origem | Preservação |
| --- | --- | --- |
| Painel Flask e interface | `/app` no contêiner do painel | Fontes e dependências declaradas em `dashboard/backend` |
| Motor de trading, treinamento e ponte MT5 | `/pilot` na VPS | Fontes e quatro modelos base em `pilot` |
| Configuração efetiva e candidatos treinados | `/state` na VPS | Configurações revisadas, seleção do ouro e cinco candidatos em `state` |
| Imagem do painel | Docker da Hostinger | `oraclepro:estavel-2026-12-12` |
| Imagem do MT5, Wine e motor | Docker da Hostinger | `oracle-mt5-wine:estavel-2026-12-12` |

O [manifesto](remote-manifest.json) registra os identificadores das imagens, os comandos dos contêineres, as versões dos pacotes e o SHA-256 dos 49 arquivos capturados. As receitas Docker locais foram incluídas como referência para reconstrução. O executável do MT5 na instalação local e na VPS tem o mesmo SHA-256, registrado no manifesto.

## Retorno a este checkpoint

Use o código e os modelos desta tag com as imagens Docker marcadas como estáveis e os volumes existentes da Hostinger. Os parâmetros de execução, o login do MT5, as credenciais do painel e o banco são providos pelo ambiente da implantação. O checkpoint cobre código, configuração sem credenciais e pesos. Logs, dados de negociação, volume do Wine e dados do banco pertencem ao ambiente da VPS.

O pacote local `D:\trading\oraclepro-checkpoints\2026-12-12\deployed-source.zip` contém a captura original dos contêineres. Seu SHA-256 é `edafb759287c3250b1debe535af79992616079aa9103a2038af93b71372f33a8`.
