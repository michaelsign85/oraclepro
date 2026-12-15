# BTCUSD — gestão das saídas com entrada PULLBACK

**Decisão: manter em pesquisa.** A saída por tempo melhorou o líquido de 13–20/out, mas piorou o período seguinte em ambos os regimes de custo. As duas proteções adicionais não mudaram o resultado em relação à gestão de referência. Nenhuma regra foi promovida à conta demo.

O [estudo anterior](quantlab-btc-astra-survey.md) escolheu PULLBACK para teste, não para implantação. Esta análise é local: as duas janelas de outubro de 2026 já tinham sido vistas, não constituem validação prospectiva. Não houve nova chamada ao modelo. As datas da tabela são inclusivas, UTC. Capital inicial independente de US$ 10.000 em cada cenário. Para reproduzir, consulte [o protocolo e os comandos do QuantLab](../quantlab.md).

## Resultados em US$

| Período | Custos | Entradas por regra | Controle PULLBACK | NET_BE | TRAIL_R | TIME_15 | Queda máxima controle → TIME_15 |
|---|---|---:|---:|---:|---:|---:|---:|
| 13–20/out | Base | 15 | +5,33 | +5,33 | +5,33 | +10,70 | 46,02 → 46,02 |
| 13–20/out | Estresse | 15 | −72,30 | −72,30 | −72,30 | −67,78 | 89,69 → 85,16 |
| 21–28/out | Base | 19 | −4,39 | −4,39 | −4,39 | −8,73 | 67,33 → 67,33 |
| 21–28/out | Estresse | 19 | −23,98 | −23,98 | −23,98 | −46,73 | 75,04 → 75,04 |

NET_BE conseguiu alterar o stop uma vez em cada janela com custos normais, mas não foi a causa final de nenhum encerramento. TRAIL_R não conseguiu apertar nenhum stop após a gestão já existente. Isso não permite afirmar que qualquer trailing é ineficaz. TIME_15 fechou 4, 4, 4 e 6 posições nas linhas acima. No último cenário, as vitórias caíram de 10 para 6 em 19 entradas.

## Excursões do controle

| Período | Custos | Mediana MFE | Mediana MAE | Perdas com pico líquido positivo / perdas | Velas finais censuradas |
|---|---|---:|---:|---:|---:|
| 13–20/out | Base | 6,19 | 5,66 | 7/8 | 7 |
| 13–20/out | Estresse | 2,49 | 8,91 | 7/9 | 5 |
| 21–28/out | Base | 7,64 | 3,95 | 6/7 | 12 |
| 21–28/out | Estresse | 4,66 | 7,21 | 4/9 | 11 |

MFE e MAE representam o maior ganho e a magnitude da maior perda observados por operação em valores líquidos estimados. Se a vela toca stop ou alvo, somente o preço de saída é usado nessa vela para não incluir movimento posterior ao fechamento. Picos não equivalem a lucro capturável. A classificação de perda usa o líquido sem arredondamento, inclusive perdas inferiores a um centavo.

Não houve posições atravessando lacunas nas 16 simulações do estudo de saídas, embora a série M1 tivesse 51 e 48 minutos ausentes. As quatro combinações de controle reproduziram os extratos de PULLBACK anteriores, operação por operação. Foram reconciliados votos, horários, somatório do líquido e limites de excursão.

## Checagem adicional de persistência

Reconstituindo o preço líquido de liquidação em cada fechamento M1 do controle, em 13–20/out houve pelo menos dois fechamentos positivos consecutivos em 6/8 perdas na base e 2/9 no estresse. Em 21–28/out foram 3/6 e 3/8, respectivamente, excluindo uma posição com swap em cada cenário dessa segunda janela para não atribuir a cobrança ao minuto errado. Os grupos diferem: a simulação com estresse pode gerar outra trajetória. Os cálculos usaram spread na recompra de vendas, derrapagem de saída, preço de entrada já executado e comissão do cenário. Cada valor foi confrontado com o teto MFE registrado. Trata-se de diagnóstico retrospectivo das perdas; não estima quantas operações vencedoras seriam interrompidas. Evitar definir um gatilho usando apenas o melhor preço intraminuto.
