"""Render the local standalone Gen 5.19 comparison from three audit files."""
from pathlib import Path
import pandas as pd

out=Path(__file__).resolve().parents[3]/'quantlab-results/gen519-btc'
summary=pd.read_csv(out/'summary.csv')
trades=pd.read_csv(out/'trades.csv')
pairs=pd.read_csv(out/'paired.csv')
assert len(summary)==36 and len(pairs)==228
names=dict(A='QuantLab F · M15',B='Proteção rápida · 10 s',
           C='Oracle Pro · M5',D='Oracle Pro · piso H1',
           C0='C sem reanálise neural',D0='D sem reanálise neural')

def money(x):
    return f'{x:,.2f}'.translate(str.maketrans(',.','.,')).replace('-','−')

def net(x):
    return '<b class="%s">%s</b>'%('pos' if x>0 else 'neg',money(x))

def table(header,rows):
    return ('<div class="scroll"><table><thead><tr>'+
            ''.join('<th>'+x+'</th>' for x in header.split('|'))+
            '</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+
            '</tr>' for row in rows)+'</tbody></table></div>')

def group(case='base',delay=0,models=('A','B','C','D')):
    return summary[(summary.case==case)&(summary.delay==delay)&summary['mode'].isin(models)]

def annual(df):
    return table('Ano|Gestão|Compras / vendas|Custos|Líquido|DD em US$|DD em %|Fator de lucro',
                 [(r.year,r.mode+' · '+names[r.mode],f'{r.buy} / {r.n-r.buy}',money(r.cost),
                   net(r.net),money(r.dd),money(r.dd_pct)+'%',money(r.pf)) for r in df.itertuples()])

base=group()
main=trades.query("case=='base' and delay==0 and mode in ['A','B','C','D']").copy()
main['minutes']=(pd.to_datetime(main.close)-pd.to_datetime(main['at'])).dt.total_seconds()/60
costs=[]; means=[]
for r in base.itertuples():
    x=main[(main.year==r.year)&(main['mode']==r.mode)]
    assert abs(x.net.sum()-r.net)<.0051 and abs(x.cost.sum()-r.cost)<.0051
    assert len(x)==r.n and abs(r.cost-r.spread-r.slip-r.fee+r.swap)<.021
    costs.append((r.year,r.mode,money(r.spread),money(abs(r.swap)),money(r.slip),money(r.fee),money(r.cost)))
    means.append((r.year,r.mode,r.n,money(x.minutes.median()),(x.updates>0).sum(),
                  (x.reason=='target').sum(),money(x.net[x.net>=.005].mean()),money(x.net[x.net<=-.005].mean())))

controlled=[]
for year,p in pairs.groupby('year'):
    clean=p[p.filter(regex='_gap').max(axis=1)<=60]
    for k in 'ABCD':
        delta=p[k]-p.A
        controlled.append((year,k,len(p),net(p[k].sum()),money(delta[p.A>=.005].sum()),
                           money(delta[p.A<.005].sum()),len(clean),net(clean[k].sum())))

cards=''
for k in 'ABCD':
    s=base[base['mode']==k]
    cards+=f'<article>{k} · {names[k]}<strong>{net(s.net.sum())}</strong>Custos de US$ {money(s.cost.sum())}</article>'

html="""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>QuantLab | BTCUSD • Gen 5.19</title>
<style>
*{box-sizing:border-box}body{background:#f4f6fa;color:#172840;margin:0;font:16px/1.5 system-ui,sans-serif}
main{max-width:1160px;margin:auto;padding:28px}header{background:#102338;color:#fff;padding:30px;border-radius:14px}
h1{font-size:clamp(26px,4vw,43px);line-height:1.15;margin:14px 0}small{letter-spacing:2px;color:#87ded6}
section{background:white;border-radius:12px;padding:22px;margin-top:20px}h2{margin:0;font-size:21px}
p,li{max-width:92ch}li{margin-bottom:9px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:10px;margin-top:15px}
article{padding:16px;background:#fff;border:1px solid #dde6ee;border-radius:12px;font-size:14px}
strong{display:block;font-size:26px;margin:6px 0}article:first-child{border-color:#147e70}
.pos{color:#066557}.neg{color:#a72b3c}.scroll{overflow-x:auto;margin:15px 0 6px}
table{border-collapse:collapse;width:100%;white-space:nowrap;text-align:right;font:14px/1.6 system-ui;font-variant-numeric:tabular-nums}
td,th{padding:8px 9px;border-bottom:1px solid #e2e8ef}th{color:#40536d;font-size:13px;background:#edf3f7}
td:nth-child(2),th:nth-child(2){text-align:left}tr:hover{background:#edf7f6}a{color:#135b8e}summary{cursor:pointer;font-weight:650}
@media(max-width:600px){main{padding:10px}section,header{padding:16px}}
@media print{main,section,header{padding:6px}body,header,small{background:white;color:black}.scroll{overflow:visible}td,th{font-size:10px;padding:3px}table,article,h2{break-inside:avoid}h2{break-after:avoid}.grid{grid-template-columns:repeat(4,1fr)}strong{font-size:18px}}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB &nbsp; / &nbsp; GEN 5.19</small>
<h1>BTCUSD · Quanto custa proteger o lucro cedo?</h1>
<p>A gestão original em M15 teve o maior resultado líquido nos dois períodos. A gestão clássica do Oracle Pro teve o menor drawdown, mas terminou 2026 no negativo.</p>
Deriv Demo · 2025 e 2026 até 16 de dezembro às 19h de Manaus · Valores em US$</header>
<div class="grid">"""+cards+"""</div>
<p>Os cartões somam dois testes independentes com US$ 10.000 iniciais por ano. Os custos já estão descontados do resultado. Não há reinvestimento entre anos.</p>
<section><h2>01 &nbsp; Resultado por ano</h2>"""+annual(base)+"""
<p>O drawdown (DD) mede a maior queda desde um pico do patrimônio, incluindo posições em aberto. Os máximos em dólares e em percentual são calculados separadamente. Em 2026 só houve vendas. O desempenho das compras nesse período continua sem validação.</p>
<ul><li><b>A</b> usa o fechamento M15. A partir de 0,5R, protege a entrada nas compras e acompanha as vendas a 0,25R de distância.</li>
<li><b>B</b> avalia a proteção a cada 10 segundos. Tenta cobrir a entrada a 0,10R e acompanhar o preço a partir de 0,15R. R representa a distância até o stop inicial.</li>
<li><b>C</b> reproduz a gestão clássica em M5, com breakeven, trailing progressivo, microtrailing, bandas de Bollinger, corte de perdas, reversão, proteção de ganhos e reanálise neural.</li>
<li><b>D</b> aplica as mesmas regras de C e usa o ATR de H1 do sinal de entrada como piso para as amplitudes médias de 14 e 20 velas M5. Os gatilhos em dólares e os indicadores de reversão permanecem iguais.</li></ul></section>
<section><h2>02 &nbsp; Efeito das saídas</h2>"""+table('Ano|Gestão|Operações|Duração mediana (min)|Com ajuste de SL|Alvos atingidos|Ganho médio|Perda média',means)+"""
<p>Ganhos e perdas médios excluem resultados menores que meio centavo em valor absoluto. No conjunto dos dois anos, A chegou ao alvo 28 vezes, B apenas duas. A saída mais rápida também libera espaço para novas entradas.</p>
<h2>Mesmas 228 entradas e volumes de A</h2><p>Este diagnóstico isola as saídas. Mantive as entradas de A mesmo quando outra versão teria uma posição aberta ou orçamento diferente. As duas colunas de variação medem a diferença líquida contra A, agrupada pelo resultado de A.</p>"""+table('Ano|Gestão|N|Líquido|Δ vencedoras|Δ demais|N sem lacunas > 60 s|Líquido sem lacunas',controlled)+"""
<p>Em 2026, B recuperou US$ 1.223,30 nas operações perdedoras de A, mas deixou de capturar US$ 3.280,20 nas vencedoras. A continuou à frente nos dois anos ao excluir, para todas as versões, as operações com lacunas de cotação superiores a um minuto.</p></section>
<section><h2>03 &nbsp; De onde vieram os custos</h2>"""+table('Ano|Gestão|Spread|Swap|Deslizamento|Comissão|Total',costs)+"""
<p>O spread entra pelo bid/ask observado. A abertura e a saída usam uma estimativa média para atribuição do custo. A simulação considera comissão zero, deslizamento de US$ 0,002 por BTC por execução, exceto no alvo, e swap anual de −17,59% com base em 360 dias, às 22h UTC, triplo às segundas. São aproximações com a especificação disponível. Arredondamentos podem gerar diferenças de um centavo.</p>
<h2>Cenário de custos altos</h2><p>Spread mínimo de US$ 25, deslizamento de US$ 2 por BTC por execução, exceto no alvo, e comissão hipotética de US$ 6 por BTC na ida e volta.</p>"""+annual(group('stress'))+"""</section>
<section><h2>04 &nbsp; Validações</h2><p>O arquivo LSTM de cripto foi salvo em 1º de abril de 2026. C e D são simulações retrospectivas. O controle abaixo remove toda a reanálise AIRA, que combina a rede com a técnica, para evitar depender desse arquivo antes da sua data. A classificação das quatro versões se mantém em cada ano.</p>"""+annual(group(models=['C0','D0']))+"""
<h2>Entrada com atraso de 10 segundos</h2>"""+annual(group(delay=10))+"""
<p>Os sinais são os mesmos da estratégia F, com treino progressivo por trimestre para o XGBoost de compra e rompimento técnico na venda. Mudei apenas a gestão de saída. As regras de capital e exposição são comuns, com até duas posições e risco inicial limitado a 1,5% por operação. Os limites de tempo são 24 horas para compras e 12 horas para vendas.</p>
<p>Usei 37.272.817 ticks agrupados em 808.276 intervalos de 10 segundos nas janelas dos sinais. Houve cotação utilizável para 317 dos 318 sinais antes dos filtros da carteira. A decisão usa a primeira cotação do intervalo e o histórico disponível até ela. A simulação prioriza o stop quando o alvo e o stop cabem no mesmo intervalo. O patrimônio é amostrado na abertura e no fechamento dos intervalos, o que pode subestimar quedas intraintervalo. Maior lacuna observada em posição de 730 segundos em 2025 e 610 em 2026.</p>
<p>As referências A e B reproduziram o teste anterior nos dois anos e nos três cenários. Conferi 114 amostras da reanálise e dos votos técnicos contra o código do Oracle Pro. Estes períodos já foram usados no desenvolvimento. O resultado histórico não garante desempenho futuro.</p>
<p><a href="summary.csv">Resumo dos 36 testes</a> · <a href="trades.csv">Operações por cenário</a> · <a href="paired.csv">Entradas fixas</a></p></section></main></html>"""
(out/'relatorio.html').write_text(html,encoding='utf-8')
