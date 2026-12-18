# EURUSD · Histórico de pesquisa até a Gen 1.24

Ponto de recuperação dos testes locais. A publicação deste material não altera a conta demo nem o QuantLab. Cada pasta contém resultados derivados. Para usar um painel interativo, abra o HTML localmente no navegador.

## Última comparação

A Gen 1.24 C ativa o breakeven em 0,50R e o trailing em 0,90R. Com custos normais e risco de 0,50%, acumulou US$ 1.107,74 líquidos na Deriv em 113 compras (2022 a 18/12/2026), com drawdown de 3,48%. Na Tickmill, com premissas de custos da Deriv, foram US$ 363,38 em 34 compras (2020 e 2021), com drawdown de 2,43%. Os anos reiniciam com US$ 10 mil. As janelas são distintas e já foram usadas na pesquisa. O resultado da Tickmill cai para US$ 5,83 sem as cinco melhores compras.

A [comparação com a 1.23](1.24/comparacao_123.csv) usa as referências 23B e 23D. Consulte também a [série anual](1.24/anual.csv), a [atribuição por saída](1.24/impacto.csv) e o [Monte Carlo pareado](1.24/monte_carlo_pareado.csv).

## Arquivos por geração

| Gen | Metodologia | HTML | CSV | Simulação |
|---|---|---|---|---|
| 1.8 | [Relatório](1.8/EURUSD-Gen-1.8.md) | [Painel](1.8/EURUSD-Gen-1.8.html) | [Resumo](1.8/resumo.csv) | [Monte Carlo](1.8/monte_carlo.csv) |
| 1.9 | [Relatório](1.9/EURUSD-Gen-1.9.md) | [Painel](1.9/EURUSD-Gen-1.9.html) | [Resumo](1.9/resumo.csv) | [Monte Carlo](1.9/monte_carlo.csv) |
| 1.10 | [Relatório](1.10/EURUSD-Gen-1.10.md) | [Painel](1.10/EURUSD-Gen-1.10.html) | [Resumo](1.10/resumo.csv) | [Monte Carlo](1.10/monte_carlo.csv) |
| 1.11 | [Relatório](1.11/EURUSD-Gen-1.11.md) | [Painel](1.11/EURUSD-Gen-1.11.html) | [Resumo](1.11/resumo.csv) | [Monte Carlo](1.11/monte_carlo.csv) |
| 1.12 | [Relatório](1.12/EURUSD-Gen-1.12.md) | [Painel](1.12/EURUSD-Gen-1.12.html) | [Resumo](1.12/resumo.csv) | [Monte Carlo](1.12/monte_carlo.csv) |
| 1.13 | [Relatório](1.13/EURUSD-Gen-1.13.md) | [Painel](1.13/EURUSD-Gen-1.13.html) | [Resumo](1.13/resumo.csv) | [Monte Carlo](1.13/monte_carlo.csv) |
| 1.14 | [Relatório](1.14/EURUSD-Gen-1.14.md) | [Painel](1.14/EURUSD-Gen-1.14.html) | [Resumo](1.14/resumo.csv) | [Monte Carlo](1.14/monte_carlo.csv) |
| 1.15 | [Relatório](1.15/EURUSD-Gen-1.15.md) | [Painel](1.15/EURUSD-Gen-1.15.html) | [Resumo](1.15/resumo.csv) | [Monte Carlo](1.15/monte_carlo.csv) |
| 1.16 | [Relatório](1.16/EURUSD-Gen-1.16.md) | [Painel](1.16/EURUSD-Gen-1.16.html) | [Resumo](1.16/resumo.csv) | [Monte Carlo](1.16/monte_carlo.csv) |
| 1.17 | [Relatório](1.17/EURUSD-Gen-1.17.md) | [Painel](1.17/EURUSD-Gen-1.17.html) | [Resumo](1.17/resumo.csv) | [Monte Carlo](1.17/monte_carlo.csv) |
| 1.18 | [Relatório](1.18/EURUSD-Gen-1.18.md) | [Painel](1.18/EURUSD-Gen-1.18.html) | [Resumo](1.18/resumo.csv) | [Monte Carlo](1.18/monte_carlo.csv) |
| 1.19 | [Relatório](1.19/EURUSD-Gen-1.19.md) | [Painel](1.19/EURUSD-Gen-1.19.html) | [Resumo](1.19/resumo.csv) | [Monte Carlo](1.19/monte_carlo.csv) |
| 1.20 | [Relatório](1.20/EURUSD-Gen-1.20.md) | [Painel](1.20/EURUSD-Gen-1.20.html) | [Resumo](1.20/resumo.csv) | [Monte Carlo](1.20/monte_carlo.csv) |
| 1.21 | [Relatório](1.21/EURUSD-Gen-1.21.md) | [Painel](1.21/EURUSD-Gen-1.21.html) | [Resumo](1.21/resumo.csv) | [Monte Carlo](1.21/monte_carlo.csv) |
| 1.22 | [Relatório](1.22/EURUSD-Gen-1.22.md) | [Painel](1.22/EURUSD-Gen-1.22.html) | [Resumo](1.22/resumo.csv) | [Monte Carlo](1.22/monte_carlo.csv) |
| 1.23 | [Relatório](1.23/EURUSD-Gen-1.23.md) | [Painel](1.23/EURUSD-Gen-1.23.html) | [Resumo](1.23/resumo.csv) | [Monte Carlo](1.23/monte_carlo.csv) |
| 1.24 | [Relatório](1.24/EURUSD-Gen-1.24.md) | [Painel](1.24/EURUSD-Gen-1.24.html) | [Resumo](1.24/resumo.csv) | [Monte Carlo](1.24/monte_carlo.csv) |

## Reprodução local

Os scripts estão em `docs/backtests`. O sufixo 124 identifica a versão 1.24. A sequência é `eur124_test.py`, `eur124.py`, `eur124_mc.py`, `eur124_impact.py` e `eur124_report.py`. As dependências e os arquivos de entrada estão descritos ao final de cada relatório. A execução completa depende dos históricos e caches locais. Os arquivos de trabalho, os extratos detalhados e os ZIPs originais ficam na pasta `quantlab-results` ao lado do repositório.
