"""Gen 1.8. Standalone Portuguese report, checked against trade-level files."""
from gold18 import OUT,KEY,CAP,pd,np,Path
from zipfile import ZipFile, ZIP_DEFLATED
from decimal import Decimal, ROUND_HALF_UP
from html import escape

def fmt(x,d=2):
    v=Decimal(str(round(float(x),8))).quantize(Decimal(1).scaleb(-d),rounding=ROUND_HALF_UP)
    return f'{v:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def pc(x):return fmt(x)+'%'
def money(x):return '<b class="'+('neg' if x<0 else 'pos')+'">'+fmt(x)+'</b>'
def days(x,ok):return fmt(x,1)+('' if ok else '*')
def table(titles,rows):
    heads=titles.split('|')
    cells=[]
    for r in rows:
        assert len(r)==len(heads)
        cells.append('<tr>'+''.join('<td>'+str(x)+'</td>' for x in r)+'</tr>')
    return '<div class="wrap"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in heads)+'</tr></thead><tbody>'+''.join(cells)+'</tbody></table></div>'

s=pd.read_csv(OUT/'resumo.csv').sort_values(KEY)
mc=pd.read_csv(OUT/'monte_carlo.csv')
d=pd.read_csv(OUT/'operacoes.csv')
ten=pd.read_csv(OUT/'dez_melhores.csv')
training=pd.read_csv(OUT/'treinos.csv')
assert (training.last_label_by<training.test_start).all() and len(training)==32
assert len(ten)==360 and len(s)==36 and len(mc)==108
for k,z in d.groupby(KEY):
    row=s.set_index(KEY).loc[k]
    assert abs(row.net-z.net.sum())<1e-5 and abs(row.cost-z.cost.sum())<1e-5
    assert abs(row.ex10-z.net.nsmallest(len(z)-10).sum())<1e-5
    assert abs(row.top10-ten.set_index(KEY).sort_index().loc[k].net.sum())<1e-5
    assert (z.risk_usd<=(z.equity-z.net)*k[-1]/100+1e-5).all()
    assert z.entry.is_monotonic_increasing and z.entry.is_unique
    assert not ((z.side=='BUY')&(z.reason=='BE')).any()
assert not mc.isna().any().any() and (mc.reps==10000).all()
scenarios=['Base','Alto','Extremo']
page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ouro 1.8 • Risco e recuperação</title><style>
body{font:16px/1.55 system-ui;background:#f1f4f7;color:#18314a;margin:0}main{max-width:1320px;margin:auto;padding:clamp(10px,3vw,38px)}
header,section,details{padding:clamp(14px,2vw,28px);background:white;border-radius:14px;margin-bottom:16px;border:1px solid #dce4ed}
header{background:#10253b;color:white}header small{letter-spacing:2px;color:#fdd98e}nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#86e1cf}p,li{max-width:102ch}
h1,h2,h3{line-height:1.23}h1{font-size:clamp(27px,3vw,42px)}h2{margin-top:0}h3{font-size:17px}
.wrap{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid #e3e8ed}th{background:#eaf1f7;color:#385370}td:first-child,th:first-child{text-align:left}
tr:hover{background:#fff4d9}.pos{color:#00705e}.neg{color:#ac3037}summary{cursor:pointer;font-weight:700}
.note{border-left:4px solid #df9d37;padding:10px 15px;background:#fff7e9}
@media print{table{font-size:9px}td,th{padding:3px}.wrap{overflow:visible}table{break-inside:avoid}nav{display:none}}
</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; XAUUSD &nbsp; / &nbsp; GEN 1.8</small>
<h1>Quanto risco as duas estratégias suportaram?</h1>
<p>Walk-forward de 08/01/2025 a 18/12/2026 às 04h UTC · 36 carteiras anuais · 10.000 trajetórias por teste de Monte Carlo</p>
<nav><a href="#anual">Anos e custos</a><a href="#risco">Perdas e recuperação</a><a href="#mc">Monte Carlo</a><a href="#top">Dez melhores</a><a href="#metodo">Método</a></nav></header>"""

page+="""
<section><h2>O risco de 0,75% merece validação em dados novos</h2>
<p>A Gen 1.6 E com risco de 0,75% apresentou a menor frequência de prejuízo no Monte Carlo conjunto de 28 dias por bloco, tanto com custos normais quanto extremos. A Gen 1.5 F com o mesmo risco teve maior lucro mediano no cenário base, US$ 4.404 contra US$ 4.102, e dependeu menos das maiores operações de 2025.</p>
<p>Na Gen 1.6 E a 0,75%, o líquido de 2025 caiu de US$ 1.559 para US$ 298 ao remover as dez maiores vencedoras. Em 2026 restaram US$ 4.742. A vantagem ficou concentrada em 2026.</p>
<p class="note">Em 2025, sob custos extremos, todas as seis combinações perderam dinheiro sem as dez melhores operações. Nenhuma recuperou o pico da maior queda até a virada do ano. A 1.6 E a 0,75% terminou no prejuízo em 32,83% das trajetórias baseadas apenas nesse período extremo.</p>
<h3>Monte Carlo · 365 dias · blocos de 28 dias</h3>"""
joint=mc[(mc.year==0)&(mc.block==28)].set_index(['model','risk_pct','scenario'])
rows=[]
for model in ['1.5 F','1.6 E']:
    for pct in [.5,.75,1.]:
        a=joint.loc[model,pct,'Base']
        b=joint.loc[model,pct,'Extremo']
        rows.append([model,pc(pct),fmt(a.net_p50),pc(a.dd_p95),pc(a.prob_loss),fmt(b.net_p50),pc(b.dd_p95),pc(b.prob_loss)])
page+=table('Geração|Risco|Mediana base|DD P95 base|Prejuízo base|Mediana extrema|DD P95 extremo|Prejuízo extremo',rows)+'</section>'

def grouped(sc):return s[s.scenario==sc].sort_values(['year','model','risk_pct']).itertuples()
def ident(r):return [r.year,r.model,pc(r.risk_pct)]
def block(title,html,opened=False):return '<details'+(' open' if opened else '')+'><summary>'+title+'</summary>'+html+'</details>'
page+='<section id="anual"><h2>01 · Retorno e custo de execução</h2><p>Valores em US$. Cada ano parte de US$ 10.000. O líquido já desconta spread e deslizamento. DD é a queda máxima em relação a um pico, considerando também posições abertas ao fechamento de cada minuto.</p>'
for sc in scenarios:
    page+='<h3>'+sc+'</h3>'+table('Ano|Geração|Risco|Ordens|Bruto|Spread|Deslizamento|Custo total|Líquido|Retorno|DD máx.|DD US$',
    [ident(r)+[r.n,fmt(r.gross),fmt(r.spread),fmt(r.slippage),fmt(r.cost),money(r.net),pc(r.return_pct),pc(r.dd_pct),fmt(r.dd_usd)] for r in grouped(sc)])
page+='''</section><section id="risco"><h2>02 · Perdas seguidas e recuperação</h2>
<p>“Seguidas” conta apenas perdas ininterruptas. “Sem ganho” ignora as saídas a zero e conta quantas perdas ocorreram até o próximo ganho. “Pior série” soma a sequência mais cara em US$ com essa segunda regra. A série mais cara pode ser mais curta que a mais longa.</p>
<p>Os tempos estão em dias corridos. O tempo do pico ao retorno acompanha a maior queda percentual. “Mais longo” considera todas as quedas, inclusive menores. O asterisco indica que a recuperação ainda estava pendente no fim do período.</p>'''
for sc in scenarios:
    page+='<h3>'+sc+'</h3>'+table('Ano|Geração|Risco|Seguidas|Sem ganho|Pior série|Pior ordem|Pico ao retorno|Fundo ao retorno|Mais longo|Dias com bloqueio',
    [ident(r)+[r.strict,r.neutral,fmt(r.worst_run),fmt(r.worst),days(r.dd_days,r.recovered),days(r.trough_days,r.recovered),days(r.longest_days,r.longest_recovered),r.blocked_days] for r in grouped(sc)])
    page+=block('Datas UTC da maior queda · '+sc,table('Ano|Geração|Risco|Pico|Fundo|Retorno ao pico|DD ao fim',
        [ident(r)+[r.peak,r.trough,r.recovery if r.recovered else 'Pendente',pc(r.end_dd)] for r in grouped(sc)]))
page+='''</section><section id="mc"><h2>03 · Monte Carlo</h2>
<p>O P5 do lucro marca o limite inferior de 95% das trajetórias. O P95 do DD foi ultrapassado pelas 5% piores quedas. As frequências são condicionais aos dias históricos disponíveis. Prazos de 365 dias usam os dois anos. Os outros testes usam cada ano separadamente e preservam sua duração observada.</p>'''
for y in [0,2025,2026]:
    for length in (7,28):
        title=('365 dias · amostra conjunta' if not y else str(y)+' · amostra isolada')+f' · blocos de {length} dias'
        html=''
        for sc in scenarios:
            z=mc[(mc.scenario==sc)&(mc.year==y)&(mc.block==length)].sort_values(['model','risk_pct'])
            assert len(z)==6
            html+='<h3>'+sc+'</h3>'+table('Geração|Risco|Líquido P5|Mediana|Líquido P95|Prejuízo|DD mediano|DD P95|DD P99|DD ≥ 10%|DD ≥ 20%',
                [[r.model,pc(r.risk_pct),money(r.net_p5),money(r.net_p50),fmt(r.net_p95),pc(r.prob_loss),pc(r.dd_p50),pc(r.dd_p95),pc(r.dd_p99),pc(r.prob_dd10),pc(r.prob_dd20)] for r in z.itertuples()])
        page+=block(title,html,y==0 and length==28)
page+='''</section><section id="top"><h2>04 · Dependência das dez melhores operações</h2>
<p>Retirei o resultado líquido das dez maiores vencedoras de cada carteira anual, mantendo todas as outras operações e os lotes originais. Uma participação acima de 100% do líquido indica que, sem essas operações, o restante gerou prejuízo.</p>'''
for sc in scenarios:
    page+='<h3>'+sc+'</h3>'+table('Ano|Geração|Risco|Líquido|Dez melhores|% dos ganhos|% do líquido|Sem as dez',
       [ident(r)+[money(r.net),fmt(r.top10),pc(r.top10_win_pct),pc(r.top10_net_pct),money(r.ex10)] for r in grouped(sc)])

page+='''</section><section id="metodo"><h2>05 · Como reproduzir e interpretar</h2>
<ul>
<li>Histórico XAUUSD M1 da Deriv Demo. Janela de 08/01/2025 a 31/12/2025 e de 01/01/2026 a 18/12/2026 às 04h UTC. Cada ano começa com US$ 10 mil. A virada reinicia saldo e picos. Os lucros anuais não formam uma curva composta de dois anos.</li>
<li>BUY de rompimento M5 com confirmação, volume, ADX crescente, H1 em alta e saída original. A 1.5 F exige expectativa positiva, a 1.6 E pelo menos 0,05R. SELL com M15 e H1 em baixa, expectativa positiva e breakeven em 0,75R com reserva de deslizamento. R é a distância inicial da entrada ao stop. Revisão na abertura M1 usando a cotação de saída. Saltos podem gerar perdas.</li>
<li>Repetidos 32 ajustes XGBoost de entrada e saída, em oito trimestres, sobre exemplos encerrados antes de cada teste. Os identificadores SHA-256 dos modelos coincidiram com os da Gen 1.7. As oito carteiras de controle a 0,50% com custos base e altos reproduziram as operações, o líquido, o DD e os custos anteriores.</li>
<li>Uma posição, mínimo de 15 minutos entre entradas, risco sobre o saldo disponível, lote arredondado para baixo em passos de 0,01 até 1 lote. Sem entrada se o lote mínimo superar o orçamento. Novas entradas ficam suspensas ao atingir perda diária realizada de 3% em UTC. O limite é verificado antes de cada entrada. Uma perda pode ultrapassá-lo.</li>
<li>Spread do último M1 encerrado com valor positivo. Os cenários base, alto e extremo usam respectivamente 1×, 1,5× e 2× esse spread, mais US$ 0,02, 0,05 e 0,10 por onça na entrada e saída a mercado ou stop. Saída no alvo sem deslizamento. Sem swap ou comissão adicional. O custo inclui metade do spread em cada ponta. Reaplicados o teto de spread de US$ 0,45, as previsões, os stops e o cálculo do lote em cada cenário. Por isso as operações podem mudar.</li>
<li>DD por trajetória de patrimônio com marcação M1 e saídas. Os maiores recuos em US$ e em percentual podem ocorrer em momentos distintos. Recuperação desde o último pico até alcançá-lo novamente. A máxima sequência com zeros neutros tem finalidade descritiva.</li>
<li>Monte Carlo por reamostragem de blocos móveis de 7 e 28 dias corridos, com reposição, sem cruzar a virada dentro do bloco e com os mesmos sorteios para comparar modelos. Cada dia conserva seu retorno relativo, pico, mínima e queda interna. Os retornos são compostos na nova ordem. Não se refaz a seleção de sinais nem o arredondamento dos lotes nas trajetórias sintéticas. No CSV, ano 0 designa a simulação de 365 dias sobre os dois períodos.</li>
<li>Há reaproveitamento do histórico usado para escolher as regras. As trajetórias medem a sensibilidade à ordem e à composição dos dias observados. Não cobrem todos os regimes futuros, ticks, latências ou rejeições possíveis. Nenhuma alteração na demo ou no QuantLab.</li></ul>
</section></main></body></html>'''
assert page.count('<table>')==page.count('</table>')==31 and '>nan' not in page.lower()
(OUT/'Ouro-1.8.html').write_text(page,encoding='utf8')
files=['Ouro-1.8.html','resumo.csv','monte_carlo.csv','operacoes.csv','dez_melhores.csv','mensal.csv','treinos.csv']
with ZipFile(OUT/'Ouro-1.8.zip','w',ZIP_DEFLATED) as z:
    for name in files:z.write(OUT/name,name)
    for name in ['gold18_fit.py','gold18.py','gold18_report.py']:
        z.write(Path(__file__).with_name(name),'scripts/'+name)
with ZipFile(OUT/'Ouro-1.8.zip') as z:
    assert z.testzip() is None and all(z.read(n)==(OUT/n).read_bytes() for n in files)
print('Validated',len(s),'portfolios',len(d),'trades',len(mc),'MC sets',len(page),'characters')
