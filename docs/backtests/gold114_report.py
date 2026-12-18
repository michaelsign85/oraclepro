"""Gen 1.14. Local report and reconciliation."""
from gold114 import OUT,KEY,CAP,pd,np,MODELS,CASES,SPANS,RULES
from pathlib import Path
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




s=pd.read_csv(OUT/'resumo.csv')
d=pd.read_csv(OUT/'operacoes.csv')
m=pd.read_csv(OUT/'mensal.csv')
tr=pd.read_csv(OUT/'treinos.csv')
j=pd.read_csv(OUT/'sell.csv')
mc=pd.read_csv(OUT/'monte_carlo.csv')
cap=pd.read_csv(OUT/'risco_demo.csv')
fixed=pd.read_csv(OUT/'controle_fixo.csv').set_index(KEY)
ref=s.set_index(KEY)
assert len(s)==len(fixed)==588 and ref.index.is_unique and len(tr)==44 and (tr.last_label_by<tr.test_start).all()
assert len(d.groupby(KEY))==588
for k,z in d.groupby(KEY):
    row=ref.loc[k]
    h=fixed.loc[k]
    assert row.n==len(z) and abs(row.net-z.net.sum())<.001 and abs(row.cost-z.cost.sum())<.001
    assert (z.h1_end<=z.entry).all() and (z.risk_pct==.75).all()
    assert not ((z.side=='BUY')&(z.adx>=20)&(z.adx<25)).any()
    assert not ((z.side=='BUY') & (z.reason=='BE')).any()
    assert z.entry.is_unique and z.entry.is_monotonic_increasing
    assert abs((z.net+z.cost-z.gross)).max()<.00001
    assert abs((z.net.cumsum()+CAP-z.equity)).max()<.00001
    assert abs(row.saved-row.sacrificed-row.fixed_delta)<.0001
    assert abs(row.fixed_delta+row.other_delta-row.delta_net)<.0001
    assert abs(h.buy_net-ref.loc[k[:-1]+('A',)].buy_net)<.0001
np.testing.assert_allclose(m.groupby(KEY)[['cost','net']].sum(),ref.sort_index()[['cost','net']],atol=.00001)
def detail(title,html):return '<details><summary>'+title+'</summary>'+html+'</details>'
periods=['2025-2026','2025','2026','Deriv 2024','Tickmill 2024','Tickmill abr-jun','Tickmill jul-set']
def title(code):return code+' · '+RULES[code]
def book(sc,p,model):
    rows=[]
    for k in RULES:
        r=ref.loc[sc,model,p,k]
        rows.append([title(k),int(r.buys),int(r.sells),fmt(r.cost),money(r.net),money(r.delta_net),pc(r.dd_pct),fmt(r.delta_dd),days(r.dd_days,r.recovered)])
    return table('Teste|BUY|SELL|Custo|Líquido|Δ líquido|DD máx.|Δ DD (pp)|Recup. (d)',rows)
def control(sc,p,model):
    rows=[]
    for k in RULES:
        r=ref.loc[sc,model,p,k]
        a=fixed.loc[sc,model,p,k]
        rows.append([title(k),int(a.sells),fmt(a.cost),money(a.net),pc(a.dd_pct),fmt(r.saved),fmt(r.sacrificed),money(r.fixed_delta),money(r.other_delta)])
    return table('Teste|SELL|Custos¹|Líquido¹|DD¹|Perdas evitadas²|Ganhos cortados²|Δ direto|Δ restante',rows)
page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ouro 1.14 • Ouro · Vendas perto da mínima</title><style>
body{font:16px/1.55 system-ui;background:#f1f4f7;color:#18314a;margin:0}main{max-width:1320px;margin:auto;padding:clamp(10px,3vw,38px)}
header,section,details{padding:clamp(14px,2vw,28px);background:white;border-radius:14px;margin-bottom:16px;border:1px solid #dce4ed}
header{background:#10253b;color:white}header small{letter-spacing:2px;color:#fdd98e}nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#86e1cf}p,li{max-width:102ch}
h1,h2,h3{line-height:1.23}h1{font-size:clamp(27px,3vw,42px)}h2{margin-top:0}h3{font-size:17px}
.wrap{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid #e3e8ed}th{background:#eaf1f7;color:#385370}td:first-child,th:first-child{text-align:left}
tr:hover{background:#fff4d9}.pos{color:#00705e}.neg{color:#ac3037}summary{cursor:pointer;font-weight:700}
.note{border-left:4px solid #df9d37;padding:10px 15px;background:#fff7e9}
@media print{table{font-size:9px}td,th{padding:3px}.wrap{overflow:visible}table{break-inside:avoid}nav{display:none}}
</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; XAUUSD &nbsp; / &nbsp; GEN 1.14</small>




<h1>Quanto espaço resta para vender ouro?</h1>
<p>14 regras por modelo · 2024 a 2026 parcial · US$ 10 mil iniciais · compras preservadas</p>
<nav><a href="#periodos">Anos</a><a href="#mc">Monte Carlo</a><a href="#demo">Risco da demo</a><a href="#audit">Todos os cenários</a><a href="#metodo">Método</a></nav></header>"""
assert len(mc)==336 and len(cap)==168
page+='<section><h2>Distância da mínima · 2025 e 2026 contínuos</h2><p>O melhor líquido do cenário base nos dois modelos veio ao exigir mais de 0,75 ATR acima da mínima das últimas 30 velas M5. Excluir a reação de alta reduziu mais o drawdown, mas cortou vendas lucrativas no teste de entradas fixas. A referência A conserva o SELL anterior.</p>'
for model in MODELS:
    page+='<h3>'+model+' · custo base · risco 0,75%</h3>'+book('Base','2025-2026',model)
page+='<p class="note">A vantagem é sensível aos custos. Em 2024, a condição de 30 velas e 0,75 ATR não melhorou o resultado negativo da Deriv. O drawdown de 2026 subiu ligeiramente nos dois modelos. O histórico já orientou a seleção.</p></section>'
def panel(v):
    return table('Modelo|Regra|BUY|SELL|Custo US$|Líquido US$|DD máx.',[
        [x.model,title(x.rule),int(x.buys),int(x.sells),fmt(x.cost),money(x.net),pc(x.dd_pct)] for x in v.itertuples()])
codes=['A','D2','M20_75','M30_75']
page+='<section id="periodos"><h2>Janelas independentes · 0,75%</h2>'
for p in ['Tickmill 2024','Deriv 2024','2025','2026']:
    page+='<h3>'+p+'</h3>'+panel(s[(s.period==p)&(s.scenario=='Base')&s.rule.isin(codes)])
page+='</section><section id="mc"><h2>Monte Carlo · 365 dias</h2><p>10.000 trajetórias por configuração. Blocos móveis de 7 e 28 dias, sorteados com reposição dentro de cada ano e combinados a partir da carteira contínua de 2025 e 2026. Mesmas datas sorteadas para todas as regras. O DD P95 é a queda máxima que 5% das trajetórias ultrapassaram. A frequência de superar A mede apenas estas reamostragens. O histórico de 2024 fica fora da simulação.</p>'
for sc in CASES:
    for span in [28,7]:
        z=mc[(mc.scenario==sc)&(mc.block==span)&(mc['mode']=='dinamico')]
        tb=table('Modelo|Regra|Líq. P5|Mediana US$|DD P95|Perda|Supera A em lucro|Mais lucro e menor DD',[
            [x.model,title(x.rule),money(x.net_p5),money(x.net_p50),pc(x.dd_p95),pc(x.loss_pct),
             pc(x.beat_net) if x.rule!='A' else '—',pc(x.both) if x.rule!='A' else '—'] for x in z.itertuples()])
        page+=detail(sc+' · '+str(span)+' dias',tb)
page+='</section><section id="demo"><h2>Teto da demo · 0,50%</h2><p>Simulação adicional por tamanho de posição. A demo mantém vetos de exposição, histórico e Bull vs Bear. O preenchimento, os preços e os horários efetivos podem divergir.</p>'
for sc in CASES:
    page+='<h3>'+sc+' · 2025 e 2026 contínuos</h3>'+panel(cap[(cap.period=='2025-2026')&(cap.scenario==sc)])
page+='</section><section id="audit"><h2>Todos os cenários · 0,75%</h2><p>Valores em US$. Δ contra a referência A. * indica recuperação incompleta. ¹ O controle fixa as entradas e lotes originais, preservando as compras. ² Perdas evitadas e ganhos cortados medem o efeito direto da exclusão de vendas. O restante decorre da sequência de operações e do saldo reinvestido.</p>'
for p in periods:
    page+='<h3>'+p+'</h3>'
    for sc in CASES:
        for model in MODELS:
            page+=detail(sc+' · '+model,book(sc,p,model)+'<h3>Controle com compras fixas</h3>'+control(sc,p,model))
page+='''</section><section id="metodo"><h2>Método e limites</h2>
<p>A distância usa o fechamento da última M5 encerrada menos a mínima das últimas 10, 20 ou 30 velas, incluindo a última. A venda exige distância superior ao corte em ATR simples de 14 M5. D2 veta se uma das três últimas M5 tocou sua mínima móvel de 20 velas e a última fechou acima da abertura e do fechamento anterior. D2 é um teste independente.</p>
<p>SELL com M15 e H1 de baixa, XGBoost positivo e breakeven em 0,75R. BUY de rompimento confirmado com volume e ADX crescente, H1 em alta, excluindo ADX H1 entre 20 inclusive e 25 exclusive. A 1.5 F requer expectativa positiva e a 1.6 E exige ao menos 0,05R no BUY. O modelo de saída avalia a primeira perda entre os minutos 3 e 9. Prazo de 60 minutos. Os 44 treinos terminam antes da janela de teste correspondente.</p>
<p>Risco planejado de 0,75% do saldo, lote de 0,01 a 1, uma posição por vez, ao menos 15 minutos entre entradas e suspensão por perda realizada diária de 3% em UTC. Base com spread do último M1 encerrado com leitura positiva e US$ 0,02 por onça de deslizamento. Custo alto com 1,5 vez o spread e US$ 0,05. Extremo com o dobro do spread e US$ 0,10. Deslizamento nas entradas, stops e saídas a mercado. Sem swap ou comissão extra. Teto de spread de US$ 0,45. Na Tickmill, piso de spread simulado de US$ 0,15 antes do multiplicador.</p>
<p>Deriv 2024 inclui novembro e dezembro. Tickmill 2024 cobre 1º de abril a 23 de setembro com subdivisões. Deriv 2025–2026 vai de 08/01/2025 a 18/12/2026 às 04h UTC. Cada janela reinicia em US$ 10 mil. A carteira contínua reinveste o saldo. As janelas se sobrepõem e não devem ser somadas. As 126 comparações de controle reproduziram as operações anteriores. O histórico já foi utilizado no desenvolvimento. A execução M1 não reproduz todos os ticks e a latência.</p>
</section></main></body></html>'''

assert page.count('<table>')==page.count('</table>')==99 and '>nan' not in page.lower()
(OUT/'Ouro-1.14.html').write_text(page,encoding='utf8')
files=['Ouro-1.14.html','resumo.csv','controle_fixo.csv','mensal.csv','sell.csv','operacoes.csv','treinos.csv','monte_carlo.csv','risco_demo.csv','diario.npz']
with ZipFile(OUT/'Ouro-1.14.zip','w',ZIP_DEFLATED) as pack:
    for name in files:pack.write(OUT/name,name)
    for script in Path(__file__).parent.glob('gold114*.py'):pack.write(script,'scripts/'+script.name)
with ZipFile(OUT/'Ouro-1.14.zip') as pack:
    assert pack.testzip() is None and all(pack.read(n)==(OUT/n).read_bytes() for n in files)
print('Validated',len(s),len(d),len(m),len(page))
