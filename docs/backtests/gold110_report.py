"""Gen 1.10. Standalone Portuguese report, checked against trade-level files."""
from gold110 import OUT,KEY,CAP,pd,np,Path,RULES,MODELS,CASES,SPANS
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
locked=pd.read_csv(OUT/'controle_fixo.csv').set_index(KEY)
v=pd.read_csv(OUT/'filtros.csv')
ref=s.set_index(KEY)
assert len(s)==108 and ref.index.is_unique and len(d)==s.n.sum()
assert s.filter(like='skip_').sum().sum()==len(v)
assert len(m.groupby(KEY))==108
for k,z in d.groupby(KEY):
    r=ref.loc[k]
    assert len(z)==r.n and abs(z.net.sum()-r.net)<1e-5 and abs(z.cost.sum()-r.cost)<1e-5
    assert z.entry.is_monotonic_increasing and z.entry.is_unique
    assert abs((z.net.sum()-z.nlargest(10,'net').net.sum())-r.ex10)<1e-5
    np.testing.assert_allclose(z.gross-z.net,z.cost,atol=.00001)
    assert (z.risk_usd<=(z.equity-z.net)*z.risk_pct/100+.00001).all()
    assert not ((z.side=='BUY')&(z.reason=='BE')).any()
    assert z.risk_pct.max()<=.75
    assert (z.h1_end<=z.entry).all() and (z.m15_end<=z.entry).all()
    assert abs(locked.loc[k].delta_net-r.fixed_delta)<1e-6
    assert abs(r.fixed_delta+r.other_delta-r.delta_net)<1e-6
    assert abs(locked.loc[k].sell_net-ref.loc[k[:-1]+('A',)].sell_net)<1e-6
assert (v[v['filter']!='minimum'].side=='BUY').all()
np.testing.assert_allclose(m.groupby(KEY)[['cost','net']].sum(),ref.sort_index()[['cost','net']],atol=.00001)
def detail(title,html):return '<details><summary>'+title+'</summary>'+html+'</details>'
def rows(sc,model,p):
    return [ref.loc[sc,model,p,k] for k in RULES]

def stats(sc,model,p):
    return table('Teste|Ordens|BUY na faixa|Custos|Líquido|Δ líquido|DD máx.|Δ DD (pp)|Recup. (d)',
        [[k+' · '+RULES[k],int(a.n),int(a.band_n),fmt(a.cost),money(a.net),money(a.delta_net),pc(a.dd_pct),fmt(a.delta_dd_pct),
         days(a.dd_days,a.recovered)] for k,a in zip(RULES,rows(sc,model,p))])
def group(sc,p):
    return ''.join('<h3>Gen '+model+'</h3>'+stats(sc,model,p) for model in MODELS)
page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ouro 1.10 • Compras com ADX intermediário</title><style>
body{font:16px/1.55 system-ui;background:#f1f4f7;color:#18314a;margin:0}main{max-width:1320px;margin:auto;padding:clamp(10px,3vw,38px)}
header,section,details{padding:clamp(14px,2vw,28px);background:white;border-radius:14px;margin-bottom:16px;border:1px solid #dce4ed}
header{background:#10253b;color:white}header small{letter-spacing:2px;color:#fdd98e}nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#86e1cf}p,li{max-width:102ch}
h1,h2,h3{line-height:1.23}h1{font-size:clamp(27px,3vw,42px)}h2{margin-top:0}h3{font-size:17px}
.wrap{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid #e3e8ed}th{background:#eaf1f7;color:#385370}td:first-child,th:first-child{text-align:left}
tr:hover{background:#fff4d9}.pos{color:#00705e}.neg{color:#ac3037}summary{cursor:pointer;font-weight:700}
.note{border-left:4px solid #df9d37;padding:10px 15px;background:#fff7e9}
@media print{table{font-size:9px}td,th{padding:3px}.wrap{overflow:visible}table{break-inside:avoid}nav{display:none}}
</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; XAUUSD &nbsp; / &nbsp; GEN 1.10</small>


<h1>Ouro · compras com ADX H1 de 20 a 30</h1>
<p>08/01/2025 a 18/12/2026 às 04h UTC · US$ 10.000 iniciais · risco planejado de 0,75% · 20 ≤ ADX &lt; 30</p>
<nav><a href="#total">Saldo contínuo</a><a href="#ano">Anos isolados</a><a href="#fixo">SELL fixo</a><a href="#trimestres">Trimestres</a><a href="#metodo">Método</a></nav></header>
<section><h2>O bloqueio ganhou força quando os custos subiram</h2>
<p>Com custos normais e saldo reinvestido, o meio risco (E) rendeu US$ 182,49 a mais na Gen 1.5 F e US$ 239,19 a mais na Gen 1.6 E. Congelando lotes e horários das demais ordens, o efeito direto foi de US$ 83,75 e US$ 131,12. O bloqueio (B) teve efeito direto maior, de US$ 131,14 e US$ 202,88.</p>
<p>O bloqueio recuperou a maior queda em cerca de 92 dias nas duas carteiras, frente a 116 e 117 dias nas referências. Com custos altos ou extremos, foi o ajuste de maior lucro acumulado nos dois modelos. Na Gen 1.6 E com custo alto, o drawdown subiu de 8,35% para 8,73%.</p>
<p class="note">O bloqueio superou a referência em quatro de oito trimestres em cada carteira no cenário base. Os ganhos dependem do período. A faixa foi escolhida após examinar esta amostra e deve ser validada com dados novos.</p></section>
<section id="total"><h2>01 · Saldo contínuo</h2><p>Valores em US$. Custos já descontados no lucro líquido. Δ compara com a referência A do mesmo modelo. DD é a maior queda percentual desde um pico do patrimônio. Recup. conta os dias até retomar o pico daquela queda. Um asterisco marca duração mínima quando a recuperação ficou pendente.</p>
<h3>Custos normais</h3>"""
page+=group('Base','2025-2026')
for sc in CASES[1:]:page+=detail('Custo '+sc.lower(),group(sc,'2025-2026'))
page+='</section><section id="ano"><h2>02 · Anos isolados</h2><p>O saldo é reiniciado em US$ 10.000 no começo de cada período. Os lotes podem mudar em relação à simulação contínua. Janeiro de 2025 e dezembro de 2026 são parciais.</p>'
for sc in CASES:
    for p in ('2025','2026'):page+=detail(p+' · custo '+sc.lower(),group(sc,p))
page+='''</section><section id="fixo"><h2>03 · Efeito direto nas compras, com todas as vendas fixas</h2>
<p>O controle conserva exatamente as vendas e as compras fora da faixa, incluindo lotes, horários, custos e saídas. Nas compras da faixa, aplica apenas o ajuste da linha. Para o meio risco, recalcula o lote com 0,375% do saldo original de cada entrada. Sem reposição de sinais, este controle isola a contribuição da decisão inicial.</p>
<p>Δ direto mede a mudança nesse controle. Δ restante inclui redimensionamento pelo saldo e alterações de disponibilidade na carteira dinâmica. As duas últimas colunas contam mudanças de horários de venda na carteira dinâmica frente à referência. Com custo normal todos os horários de venda foram preservados. No custo extremo, houve quatro cenários com mudança de uma venda.</p>'''
for sc in CASES:
    for p in ['2025-2026','2025','2026']:
        data=[]
        for model in MODELS:
            for k,x in zip(RULES,rows(sc,model,p)):
                a=locked.loc[sc,model,p,k]
                data.append([model,k+' · '+RULES[k],int(a.band_n),fmt(a.cost),money(a.net),pc(a.dd_pct),money(x.fixed_delta),money(x.other_delta),int(x.sell_added),int(x.sell_removed)])
        html=table('Geração|Teste|BUY na faixa|Custos¹|Líquido¹|DD¹|Δ direto|Δ restante|SELL novas|SELL ausentes',data)
        title=p+' · custo '+sc.lower()
        page+=('<h3>'+title+'</h3>'+html) if sc=='Base' and p=='2025-2026' else detail(title,html)
page+='''<p>¹ Custos totais, líquido e drawdown do controle com as demais ordens fixas.</p></section>
<section id="trimestres"><h2>04 · Diferença de lucro por trimestre</h2><p>A primeira coluna numérica mostra o líquido da referência. As demais mostram o quanto cada ajuste acrescentou ou retirou em US$ mantendo o saldo contínuo.</p>'''
m['quarter']=pd.to_datetime(m.month).dt.to_period('Q').astype(str)
q=m[m.period=='2025-2026'].groupby(['scenario','model','quarter','rule']).net.sum().unstack(fill_value=0)
for k in 'BCDEF':q[k]-=q.A
q.reset_index().to_csv(OUT/'trimestres.csv',index=False,encoding='utf-8-sig',float_format='%.2f')
for sc in CASES:
    chunks=''
    for model in MODELS:
        z=q.loc[sc,model]
        assert len(z)==8
        for k in 'BCDEF':assert abs(z[k].sum()-ref.loc[sc,model,'2025-2026',k].delta_net)<1e-5
        chunks+='<h3>Gen '+model+'</h3>'+table('Trimestre|A · Líquido|Δ B|Δ C|Δ D|Δ E|Δ F',[[name.replace('Q',' T')]+[money(v[k]) for k in RULES] for name,v in z.iterrows()])
    page+=('<h3>Custos normais</h3>'+chunks) if sc=='Base' else detail('Custo '+sc.lower(),chunks)

page+='''</section><section id="metodo"><h2>05 · Hipóteses e verificações</h2>
<p>As mudanças valem exclusivamente para BUY com ADX(14) de Wilder no último H1 encerrado, de 20 inclusive até 30 exclusive. Cada linha contém apenas uma mudança.</p>
<ul><li><b>A · Referência.</b> Regras originais da Gen 1.8 preservadas na 1.9 A. Compras de rompimento M5 confirmado com volume, ADX crescente no rompimento e H1 de alta. A 1.5 F exige expectativa positiva e a 1.6 E exige ao menos 0,05R. As vendas mantêm confirmação M15/H1 e breakeven a 0,75R no M1. R é a distância inicial da entrada ao stop.</li>
<li><b>B · Bloqueio.</b> Recusa todas as compras da faixa.</li>
<li><b>C · ADX crescente.</b> Exige que o ADX do último H1 fechado supere o do H1 anterior.</li>
<li><b>D · M15.</b> Exige fechamento do último M15 encerrado acima da EMA21 e EMA21 acima da EMA55.</li>
<li><b>E · Meio risco.</b> Limita a compra a 0,375% do saldo. Se o lote mínimo exceder esse orçamento, a operação é descartada.</li>
<li><b>F · Expectativa.</b> Exige previsão de entrada XGBoost de pelo menos 0,10R em ambas as estratégias.</li></ul>
<p>Uma posição por vez, pelo menos 15 minutos entre entradas, lotes de 0,01 até 1 em passos de 0,01. Antes de cada entrada, o simulador verifica a perda realizada diária de 3% em UTC. O risco planejado de 0,75% inclui uma reserva de deslizamento na saída. O DD acompanha o patrimônio no fechamento de cada M1 e nas saídas.</p>
<p>Histórico XAUUSD Deriv Demo. Spread do último minuto fechado com valor positivo e deslizamento de US$ 0,02 por onça na entrada e nas saídas a mercado ou stop. No custo alto, spread de 1,5 vez e deslizamento de US$ 0,05. No extremo, spread dobrado e US$ 0,10. Alvos sem deslizamento. Teto de spread de US$ 0,45. Sem comissão adicional nem swap. Preços por minuto não reproduzem a sequência de ticks.</p>
<p>Reutilizadas as previsões de 32 ajustes walk-forward do XGBoost em oito trimestres da Gen 1.8. Cada janela usou exemplos com desfecho anterior a ela. As 18 referências reproduziram os registros da Gen 1.9 A. Os indicadores de 2025 também foram conferidos removendo 2026 do histórico. O estudo é local. Demo e QuantLab ficaram inalterados.</p></section></main></body></html>'''
assert page.count('<table>')==page.count('</table>')==33 and '>nan' not in page.lower()
(OUT/'Ouro-1.10.html').write_text(page,encoding='utf-8')
files=['Ouro-1.10.html','resumo.csv','controle_fixo.csv','operacoes.csv','mensal.csv','trimestres.csv','filtros.csv','treinos.csv']
with ZipFile(OUT/'Ouro-1.10.zip','w',ZIP_DEFLATED) as pack:
    for name in files:pack.write(OUT/name,name)
    for name in ['gold110.py','gold110_report.py','gold19.py','gold18.py']:pack.write(Path(__file__).with_name(name),'scripts/'+name)
with ZipFile(OUT/'Ouro-1.10.zip') as pack:
    assert pack.testzip() is None and all(pack.read(n)==(OUT/n).read_bytes() for n in files)
print('Validated',len(s),len(locked),len(d),len(v),len(page))
