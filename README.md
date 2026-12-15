# Oracle Pro

**Pesquisa local:** o [QuantLab](docs/quantlab.md) compara o motor, as proteções e uma hipótese em simulações independentes. Inclui planejamento cronológico opcional com GPT-6.3 Astra, observação passiva e relatórios HTML. Não é o serviço de execução da VPS.

O Oracle Pro reúne o painel de operação, o motor de trading e os testes históricos. A instância da Hostinger opera na conta Deriv Demo. O MetaTrader 5 roda na VPS com Wine, de forma independente do computador local.

- [Gen 4: valor esperado líquido, fluxo de negócios e funding](docs/backtests/quantlab-gen4-ev.md)
- [Gen 3: filtro de preço e volume e observação prospectiva](docs/backtests/quantlab-gen3-meta.md)
- [Gen 2: estratégias independentes de BTC à vista e decisão do Astra](docs/backtests/quantlab-gen2-spot.md)
- [QuantLab: regimes, Monte Carlo e painel de risco](docs/regimes.md)
- [Guia de acesso e operação na Hostinger](docs/operacao-hostinger.md)
- [Histórico dos avanços e situação atual](docs/avancos-oraclepro.md)
- [Índice dos backtests e auditorias](docs/README.md)
- [Checkpoint e inventário dos componentes implantados](deployed/README.md)

O painel em uso está em [Oracle Pro](https://oraclepro.aeyt54.easypanel.host). O código correspondente está em `deployed/dashboard` e `deployed/pilot`. O projeto Next.js em `web/` e o painel Node.js em `dashboard/` pertencem às versões anteriores.
