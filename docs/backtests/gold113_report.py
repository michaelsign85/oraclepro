"""Gen 1.13. Standalone Portuguese report, checked against trade-level files."""
from gold112 import KEY,CAP,pd,np,MODELS,CASES,SPANS
from pathlib import Path
OUT=Path(__file__).resolve().parents[3]/'quantlab-results'/'gold-113'
RULES={'A':'Gen 1.12','B':'Evitar volatilidade alta H1','C':'Evitar alta diária',
       'D':'Evitar fundo M5','D2':'Evitar reação M5','E':'Confirmar baixa H4',
       'E15':'ADX H1 ≥ 15','E20':'ADX H1 ≥ 20','E25':'ADX H1 ≥ 25','E30':'ADX H1 ≥ 30',
       'F':'Breakeven 0,50R','G':'Exploratório · evitar D1 lateral'}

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
g=pd.read_csv(OUT/'diagnostico.csv')
fixed=pd.read_csv(OUT/'controle_fixo.csv').set_index(KEY)
ref=s.set_index(KEY)
assert len(s)==len(fixed)==504 and ref.index.is_unique and len(tr)==44 and (tr.last_label_by<tr.test_start).all()
assert len(d.groupby(KEY))==504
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
for k,z in g.groupby(KEY[:-1]+['factor']):
    a=ref.loc[k[:-1]+('A',)]
    assert abs(z.net.sum()-a.sell_net)<.0001 and z.n.sum()==a.sells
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
def loss(sc,p,model):
    z=g[(g.scenario==sc)&(g.period==p)&(g.model==model)]
    rows=[]
    names={'d1':'Diário','h4':'H4','hot':'Volatilidade H1 alta','near':'Fundo M5','bounce':'Reação M5','adx_group':'ADX H1','reason':'Saída'}
    for x in z.itertuples():
        group={'True':'Sim','False':'Não','XGB':'Saída XGBoost','SL':'Stop','BE':'Breakeven','TP':'Alvo','60m':'60 minutos'}.get(x.bucket,x.bucket)
        rows.append([names[x.factor],escape(str(group)),int(x.n),int(x.losses),int(x.wins),money(x.loss_usd),money(x.gains),fmt(x.cost),money(x.net),money(x.avg),int(x.loss_after_half)])
    return table('Fator|Grupo|SELL|Perdas|Ganhos|US$ perdidos|US$ ganhos|Custos|Líquido|Média|Perdas após 0,5R',rows)
page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ouro 1.13 • Ouro · Diagnóstico das vendas</title><style>
body{font:16px/1.55 system-ui;background:#f1f4f7;color:#18314a;margin:0}main{max-width:1320px;margin:auto;padding:clamp(10px,3vw,38px)}
header,section,details{padding:clamp(14px,2vw,28px);background:white;border-radius:14px;margin-bottom:16px;border:1px solid #dce4ed}
header{background:#10253b;color:white}header small{letter-spacing:2px;color:#fdd98e}nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#86e1cf}p,li{max-width:102ch}
h1,h2,h3{line-height:1.23}h1{font-size:clamp(27px,3vw,42px)}h2{margin-top:0}h3{font-size:17px}
.wrap{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid #e3e8ed}th{background:#eaf1f7;color:#385370}td:first-child,th:first-child{text-align:left}
tr:hover{background:#fff4d9}.pos{color:#00705e}.neg{color:#ac3037}summary{cursor:pointer;font-weight:700}
.note{border-left:4px solid #df9d37;padding:10px 15px;background:#fff7e9}
@media print{table{font-size:9px}td,th{padding:3px}.wrap{overflow:visible}table{break-inside:avoid}nav{display:none}}
</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; XAUUSD &nbsp; / &nbsp; GEN 1.13</small>




<h1>Ouro · o que explica as perdas nas vendas?</h1>
<p>Gen 1.5 F e 1.6 E · Saldo inicial de US$ 10.000 · Risco de 0,75% · Regras de compra preservadas</p>
<nav><a href="#carteira">Carteiras</a><a href="#perdas">Vendas</a><a href="#fixo">Compras fixas</a><a href="#metodo">Método</a></nav></header>
<section><h2>O filtro de proximidade da mínima merece novo teste</h2>
<p>Com o saldo reinvestido de 2025 a 2026 e custo base, recusar vendas até meio ATR da mínima das últimas 20 velas M5 somou US$ 912,31 à 1.5 F e US$ 896,39 à 1.6 E. A queda máxima passou de 9,80% para 8,30% e de 9,23% para 8,20%, respectivamente.</p>
<p class="note">Somente 13 das 743 vendas originais estavam nessa região. Mantendo as demais ordens fixas, o ganho foi de US$ 211,71 e US$ 194,22. Sob custo extremo, o efeito direto caiu para US$ 4,68 e US$ 7,28. Essa regra não teria evitado nenhuma das 27 perdas na Deriv no fim de 2024.</p>
<p>O teste da reação de alta D2 teve o maior líquido da 1.5 F no cenário base, mas retirou vendas com lucro agregado de US$ 588,28. Nesse caso, a melhora veio das operações seguintes. A vantagem desapareceu com custos elevados.</p>
</section><section id="carteira"><h2>01 · Resultado por carteira</h2>
<p>Valores em US$. O líquido já desconta os custos. DD é a queda máxima do patrimônio desde um pico, incluindo posições abertas a cada fechamento M1. Δ compara com a Gen 1.12 na mesma janela. A recuperação vai do pico até a retomada após a maior queda. O asterisco marca duração mínima de um episódio ainda aberto ao encerramento.</p>
<p>A é a referência. B a F representam as cinco frentes de teste. D2 separa a reação de alta da proximidade da mínima. E15 a E30 variam o ADX sem exigir confirmação H4. G é uma verificação exploratória posterior. Cada linha modifica apenas uma condição do SELL.</p>"""
def display(builder,sc,p):
    return ''.join('<h3>Gen '+model+'</h3>'+builder(sc,p,model) for model in MODELS)
for sc in CASES:
    for p in periods:
        html=display(book,sc,p)
        heading=p+' · custo '+sc.lower()
        page+=('<h3>'+heading+'</h3>'+html if sc=='Base' and p=='2025-2026' else detail(heading,html))
page+='''</section><section id="perdas"><h2>02 · Onde a estratégia original perdeu?</h2>
<p>Na Deriv de novembro e dezembro de 2024, as duas carteiras tiveram 44 vendas, com 27 perdas, 14 ganhos e três saídas a zero. O mercado lateral concentrou 18 perdas em 27 vendas. As 17 vendas em baixa deram lucro líquido agregado. O ADX H1 mínimo de 25 ajudou nessa janela, mas cortou mais de US$ 2.900 de resultado direto por carteira em 2025–2026.</p>
<p>Em 2025–2026, 159 stops responderam por cerca de 72% da soma das perdas de vendas nas duas carteiras. Só 49 das 395 vendas negativas chegaram a 0,50R em uma abertura M1 observada antes da saída. Ao antecipar o breakeven, o ganho nessas 49 foi inferior ao lucro cortado em 44 outras posições nos controles fixos.</p>
<p>As tabelas agrupam as mesmas vendas de várias formas. Some apenas as linhas de um mesmo fator. “Perdas após 0,5R” conta vendas que terminaram em perda após registrar pelo menos 0,5R em uma abertura M1 executável. As saídas a zero não entram na contagem de ganhos nem na de perdas.</p>'''
for sc in CASES:
    for p in periods:
        page+=detail(p+' · custo '+sc.lower(),display(loss,sc,p))
page+='''</section><section id="fixo"><h2>03 · Quanto veio diretamente da mudança no SELL?</h2>
<p>¹ Custos, líquido e DD da carteira de controle. O controle congela as entradas e lotes originais, sem substituir as vendas bloqueadas. Nas compras, horários, lotes, saídas, custos e resultados foram conferidos ordem por ordem. O controle é uma comparação contábil. A carteira dinâmica da seção 1 recalcula lotes, limites e tempo disponível.</p>
<p>² As melhorias de resultado das vendas são somadas em “Perdas evitadas”. As reduções de resultado estão em “Ganhos cortados”. Δ direto é a diferença líquida sobre as ordens originais. Δ restante vem das entradas e tamanhos alterados em seguida.</p>'''
for sc in CASES:
    for p in periods:page+=detail(p+' · custo '+sc.lower(),display(control,sc,p))
page+='''</section><section id="metodo"><h2>04 · Regras e limites</h2>
<ul>
<li><b>A — Gen 1.12.</b> Mesmas propostas e previsões trimestrais XGBoost. Compras de rompimento M5, volume, ADX crescente e H1 em alta. A 1.5 F exige expectativa positiva e a 1.6 E pelo menos 0,05R. Ambas excluem compras com ADX H1 de 20 inclusive a 25 exclusive. As vendas originais usam M15 e H1 em baixa e breakeven em 0,75R. R é a distância entre entrada e stop inicial.</li>
<li><b>B — Volatilidade.</b> Recusar vendas se o ATR(14) no H1 dividido pelo fechamento ultrapassar o percentil 90 das 480 leituras anteriores, mínimo de 240. ATR com média simples dos intervalos verdadeiros.</li>
<li><b>C — Tendência diária.</b> Alta quando a variação de preço em cinco sessões encerradas supera um ATR(14) diário. Baixa quando fica abaixo de menos um ATR. Os demais dias são laterais. Dias com menos de 360 minutos foram excluídos do cálculo. C veta apenas a alta. G veta apenas a lateralização e foi escolhido após observar as perdas de 2024.</li>
<li><b>D — Mínima.</b> Evitar SELL se o fechamento da última vela M5 estiver até 0,5 ATR(14) M5 acima da mínima das 20 últimas velas. D2 recusa apenas se houve mínima de 20 velas em alguma das três últimas barras e o M5 mais recente fechou acima da abertura e do fechamento anterior.</li>
<li><b>E — Confirmação.</b> Exigir fechamento H4 abaixo da EMA21 e EMA21 abaixo da EMA55. E15, E20, E25 e E30 testam separadamente um mínimo de ADX(14) de Wilder no H1. Todos os indicadores usam somente velas encerradas.</li>
<li><b>F — Proteção.</b> Mover o stop para a entrada com reserva de deslizamento ao chegar a 0,50R, usando a cotação de saída na abertura de cada M1. Uma abertura com salto pode produzir perda. Mantidos o alvo, a saída XGBoost dos minutos 3 a 9 e a duração máxima de 60 minutos.</li>
</ul>
<p>Risco planejado de 0,75% do saldo, lote de 0,01 a 1, uma posição por vez, ao menos 15 minutos entre entradas e suspensão por perda realizada diária de 3% em UTC. Base com spread do último M1 encerrado com leitura positiva e US$ 0,02 por onça de deslizamento. Custo alto com 1,5 vez o spread e US$ 0,05. Extremo com o dobro do spread e US$ 0,10. Deslizamento nas entradas, stops e saídas a mercado. Sem swap ou comissão extra. Teto de spread de US$ 0,45. Na Tickmill, piso de spread simulado de US$ 0,15 antes do multiplicador.</p>
<p>Deriv 2024 inclui novembro e dezembro. Tickmill 2024 cobre 1º de abril a 23 de setembro com subdivisões. Deriv 2025–2026 vai de 08/01/2025 a 18/12/2026 às 04h UTC. Cada janela reinicia em US$ 10 mil. A carteira contínua reinveste o saldo. As janelas se sobrepõem e não devem ser somadas. As 42 referências reproduziram as operações anteriores. O histórico já foi utilizado no desenvolvimento. A execução M1 não reproduz todos os ticks e a latência.</p>
</section></main></body></html>'''

assert page.count('<table>')==page.count('</table>')==126 and '>nan' not in page.lower()
(OUT/'Ouro-1.13.html').write_text(page,encoding='utf8')
files=['Ouro-1.13.html','resumo.csv','controle_fixo.csv','mensal.csv','sell.csv','diagnostico.csv','operacoes.csv','treinos.csv']
with ZipFile(OUT/'Ouro-1.13.zip','w',ZIP_DEFLATED) as pack:
    for name in files:pack.write(OUT/name,name)
    for name in ['gold113.py','gold113_report.py']:
        pack.write(Path(__file__).with_name(name),'scripts/'+name)
with ZipFile(OUT/'Ouro-1.13.zip') as pack:
    assert pack.testzip() is None and all(pack.read(n)==(OUT/n).read_bytes() for n in files)
print('Validated',len(s),len(d),len(m),len(page))
