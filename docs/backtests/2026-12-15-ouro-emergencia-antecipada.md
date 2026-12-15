# Ouro, corte de emergência antes dos dez minutos

O motor da Deriv Demo verifica as posições cerca de uma vez a cada dez segundos entre os ciclos de entrada M5. A regra de prejuízo do monitor técnico começou com uma carência de 600 segundos, inclusive para emergências. A reanálise pela IA tem sua própria carência, de duas velas do período operacional.

A comparação mantém o modelo e as entradas em M5. A variante permite, apenas no ouro, um corte entre três e dez minutos de posição aberta. Nesse intervalo, exige perda de pelo menos 70% do ATR medido pelo monitor e dois dos três indicadores de movimento adverso. A regra de mercado lateral continua valendo. Depois dos dez minutos, vale a gestão de referência. O teste histórico usa o fechamento de cada M1 para reavaliar a posição, com stop e alvo simulados dentro da barra. Os sinais usam velas fechadas. São as mesmas janelas, parâmetros de risco e custos das comparações de [agosto](2026-12-14-ouro-modelos-agosto.md) e [setembro](2026-12-14-ouro-validacao-setembro.md).

## Duas perdas observadas na demo

| Entrada, horário de Manaus | Primeiro sinal em checagens de 10 s | Perda estimada na cotação do sinal | Perda líquida executada |
| --- | --- | ---: | ---: |
| 14/12 01h10 | 01h13min53s | −US$ 19,76 | −US$ 50,40 |
| 14/12 20h20 | 20h23min03s | −US$ 35,46 | −US$ 52,98 |

A reprodução das duas posições usa os ticks da Deriv, a cotação disponível no instante da checagem e os indicadores reconstruídos até aquele instante. As perdas estimadas representam o preço observado para recomprar cada venda. A execução efetiva de uma ordem alternativa poderia ocorrer em outro preço. O estudo de sequência completa também contabiliza as posições que o corte cedo teria convertido de ganhos em perdas.

## Comparação da estratégia completa

| Período e custos | Líquido controle → variante | Drawdown controle → variante | Saídas em perda antes de 10 min | Vencedoras no controle entre essas saídas |
| --- | ---: | ---: | ---: | ---: |
| Agosto, custos base | +US$ 159,01 → +US$ 191,15 | US$ 310,30 → US$ 300,31 | 13 | 1 |
| Agosto, custos elevados | −US$ 9,19 → +US$ 59,46 | US$ 311,10 → US$ 303,00 | 13 | 1 |
| Setembro, custos base | +US$ 452,42 → +US$ 424,30 | US$ 540,82 → US$ 579,57 | 37 | 3 |
| Setembro, custos elevados | +US$ 160,40 → +US$ 307,62 | US$ 675,87 → US$ 627,63 | 34 | 2 |

Os ganhos cortados identificam as posições com entrada, direção e estratégia iguais no controle. O resultado total reflete também a mudança na sequência de entradas provocada pelas saídas antecipadas. A variante reduziu a perda média nos quatro cenários. Com custos elevados, melhorou o líquido e o drawdown nas duas janelas. Setembro com custos base teve líquido e drawdown piores. Os resultados por operação ficam em `D:\trading\oracle-backtest-data\ouro-saida-antecipada`.

## Implantação na conta demo

A opção `automatic_gold.earlyEmergencyExit` ficou ativa na VPS em 15 de dezembro de 2026. Às 01h16 de Manaus, confirmei o novo processo conectado, o candidato `225c2ef21b37` carregado, as entradas em M5 e o limite diário de 3% do ouro. A ativação se aplica às posições do Automatic Gold e usa o mesmo intervalo aproximado de dez segundos entre verificações. O registro de uma tentativa de corte aparece com `EMERGÊNCIA ANTECIPADA`. O backup da implantação está em `/opt/oracle-mt5-wine/backups/ouro-emergencia-antecipada-20261215-051501`.
