"""Gen 1.9. Standalone Portuguese report, checked against trade-level files."""
from gold19 import OUT,KEY,CAP,pd,np,Path,RULES,MODELS,CASES,SPANS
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
g=pd.read_csv(OUT/'regimes.csv')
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
for key,z in g.groupby(KEY[:-1]):
    assert abs(z.net.sum()-ref.loc[key+('A',)].net)<1e-5
np.testing.assert_allclose(m.groupby(KEY)[['cost','net']].sum(),ref.sort_index()[['cost','net']],atol=.00001)
def detail(title,html):return '<details><summary>'+title+'</summary>'+html+'</details>'
def rows(sc,model,p):
    return [ref.loc[sc,model,p,k] for k in RULES]
def stats(sc,model,p):
    return table('Versão|Ordens|Custos|Líquido|Δ líquido|DD máx.|Δ DD (pp)|Recup. (d)|Fundo ao pico (d)|Mais longo (d)',
        [[k+' · '+RULES[k],int(a.n),fmt(a.cost),money(a.net),money(a.delta_net),pc(a.dd_pct),fmt(a.delta_dd_pct),
         days(a.dd_days,a.recovered),days(a.trough_days,a.recovered),days(a.longest_days,a.longest_recovered)]
         for k,a in zip(RULES,rows(sc,model,p))])
def group(sc,p):
    return ''.join('<h3>Gen '+model+'</h3>'+stats(sc,model,p) for model in MODELS)
page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ouro 1.9 • Risco e recuperação</title><style>
body{font:16px/1.55 system-ui;background:#f1f4f7;color:#18314a;margin:0}main{max-width:1320px;margin:auto;padding:clamp(10px,3vw,38px)}
header,section,details{padding:clamp(14px,2vw,28px);background:white;border-radius:14px;margin-bottom:16px;border:1px solid #dce4ed}
header{background:#10253b;color:white}header small{letter-spacing:2px;color:#fdd98e}nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#86e1cf}p,li{max-width:102ch}
h1,h2,h3{line-height:1.23}h1{font-size:clamp(27px,3vw,42px)}h2{margin-top:0}h3{font-size:17px}
.wrap{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid #e3e8ed}th{background:#eaf1f7;color:#385370}td:first-child,th:first-child{text-align:left}
tr:hover{background:#fff4d9}.pos{color:#00705e}.neg{color:#ac3037}summary{cursor:pointer;font-weight:700}
.note{border-left:4px solid #df9d37;padding:10px 15px;background:#fff7e9}
@media print{table{font-size:9px}td,th{padding:3px}.wrap{overflow:visible}table{break-inside:avoid}nav{display:none}}
</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; XAUUSD &nbsp; / &nbsp; GEN 1.9</small>

<h1>Ouro · como reduzir o tempo de recuperação?</h1>
<p>08/01/2025 a 18/12/2026 às 04h UTC · US$ 10 mil iniciais · 0,75% de risco máximo planejado por operação</p>
<nav><a href="#total">Saldo contínuo</a><a href="#ano">Anos isolados</a><a href="#gradual">Retomada</a><a href="#regimes">Regimes</a><a href="#audit">Conferência</a><a href="#metodo">Método</a></nav></header>
<section><h2>A referência manteve o maior lucro</h2>
<p>Em cada estratégia e em cada cenário de custos, a Gen 1.8 liderou em lucro líquido com saldo contínuo. Nenhuma das cinco mudanças simultaneamente aumentou o lucro, reduziu a queda máxima e acelerou a recuperação nesse período.</p>
<p>Com custos normais, a retomada gradual reduziu a maior queda da 1.5 F de 9,91% para 7,76%, mas custou US$ 2.566,27 de lucro e alongou a recuperação em 36,6 dias. Na 1.6 E, o filtro de ADX encurtou o período mais longo abaixo de um pico de 175,0 para 116,7 dias e custou US$ 3.849,53.</p>
<p class="note">Durante o corte por drawdown, o saldo menor e os lotes reduzidos também limitam os ganhos na volta. Na 1.5 F, o pico de julho de 2025 só foi recuperado em agosto de 2026 com esse corte. A referência o recuperou em novembro de 2025.</p>
</section>
<section id="total"><h2>01 · Saldo contínuo</h2>
<p>Os valores estão em US$. O líquido já desconta os custos. Δ compara cada linha com A no mesmo modelo e período. DD é a maior queda percentual do patrimônio. Recup. vai do pico à recuperação da maior queda. A coluna “Mais longo” considera qualquer queda. O asterisco marca duração mínima de um episódio ainda aberto ao fim da janela.</p>
<h3>Custos normais</h3>"""
page+=group('Base','2025-2026')
for sc in CASES[1:]:page+=detail('Custo '+sc.lower(),group(sc,'2025-2026'))
page+='</section><section id="ano"><h2>02 · Reinício com US$ 10 mil em cada ano</h2><p>O reinício zera o histórico de perdas e picos e altera os lotes. A soma dos resultados isolados pode diferir do saldo contínuo.</p>'
for sc in CASES:
    for p in ('2025','2026'):page+=detail(p+' · custo '+sc.lower(),group(sc,p))
page+='</section><section id="gradual"><h2>03 · Qual foi o efeito de voltar em duas etapas?</h2><p>Para isolar a retomada, a tabela calcula D menos B com saldo contínuo. Ambas cortam o risco pela metade após três perdas. Somente D passa por 0,5625% antes de voltar a 0,75%. Um número negativo na coluna de DD indica uma queda menor.</p>'
diff=[]
for sc in CASES:
    for model in MODELS:
        _,b,_,a,_,_=rows(sc,model,'2025-2026')
        diff.append([sc,model,int(a.intermediate),fmt(a.cost-b.cost),money(a.net-b.net),fmt(a.dd_pct-b.dd_pct),fmt(a.dd_days-b.dd_days,1) if a.recovered and b.recovered else 'Pendente'])
page+=table('Custo|Geração|Ordens a 0,5625%|Δ custos|Δ líquido|Δ DD (pp)|Δ recup. (d)',diff)

page+='''</section><section id="regimes"><h2>04 · O que o ADX está filtrando?</h2>
<p>O ADX mede a força da tendência no H1. O filtro F retira leituras abaixo de 20. No cenário base, essas operações contribuíram com US$ 3.275,08 na 1.5 F e US$ 3.341,00 na 1.6 E. As compras com ADX de 20 até menos de 30 deram prejuízo no acumulado das duas referências, mas o sinal do resultado mudou de um ano para outro. A faixa merece investigação em outro período.</p>
<p>Os valores abaixo são das operações originais A com saldo contínuo. Bloquear uma entrada também pode mudar o tamanho das próximas posições e liberar horários para outros sinais.</p>'''
for sc in CASES:
    data=g[(g.scenario==sc)&(g.period=='2025-2026')]
    rr=[]
    for model in MODELS:
        for label in ['ADX <20','ADX 20-30','ADX 30+']:
            for side in ['BUY','SELL']:
                z=data[(data.model==model)&(data.regime==label)&(data.side==side)]
                rr.append([model,label,side,int(z.n.sum()),fmt(z.cost.sum()),money(z[z.year==2025].net.sum()),money(z[z.year==2026].net.sum()),money(z.net.sum())])
    html=table('Geração|Faixa H1|Lado|Ordens|Custos|2025|2026|Líquido',rr)
    page+=html if sc=='Base' else detail('Custo '+sc.lower(),html)
page+='''</section><section id="audit"><h2>05 · Acionamentos e datas da maior queda</h2>
<p>Contagens de propostas vetadas antes da entrada. Uma proposta vetada pode ser seguida por outra. As contagens não equivalem à diferença de ordens executadas. Em E com custo base, somente o limite do ATR foi acionado. Os horários seguem UTC.</p>'''
for sc in CASES:
    for p in ['2025-2026','2025','2026']:
        rr=[]
        for model in MODELS:
            for k,a in zip(RULES,rows(sc,model,p)):
                rr.append([model,k,int(a.reduced),int(a.skip_minimum),int(a.skip_spread),int(a.skip_atr),int(a.skip_both),int(a.skip_adx),a.peak,a.trough,a.recovery if a.recovered else 'Pendente'])
        page+=detail(p+' · custo '+sc.lower(),table('Gen|Regra|Risco reduzido|Lote mínimo|Spread|ATR|Ambos|ADX|Pico|Fundo|Recuperação',rr))
page+='''</section><section id="metodo"><h2>06 · Regras e limites da comparação</h2>
<ul>
<li><b>A · Referência.</b> Propostas originais da Gen 1.8, com 32 ajustes XGBoost em oito trimestres walk-forward. BUY de rompimento M5 confirmado com volume, ADX crescente e H1 de alta. Expectativa positiva na 1.5 F e pelo menos 0,05R na 1.6 E. SELL com confirmação M15 e H1 e breakeven a 0,75R na abertura do M1. R é a distância inicial até o stop.</li>
<li><b>B · Perdas.</b> Após três perdas, risco de 0,375% até um ganho. Resultado zero mantém a contagem.</li>
<li><b>C · Drawdown.</b> Risco de 0,375% enquanto o saldo antes da entrada estiver pelo menos 5% abaixo do maior patrimônio observado, incluindo marcações M1. Volta direta ao normal abaixo do limite.</li>
<li><b>D · Retomada.</b> Mesmo início de B. Após um ganho, 0,5625%. Após dois, 0,75%. Uma perda durante a retomada retorna ao nível de 0,375%. Zero mantém a etapa. D é comparada com A e com B.</li>
<li><b>E · Spread e volatilidade.</b> Veto se o spread exceder 10% da distância ao stop ou se ATR(14) M5 dividido pelo fechamento superar o percentil 95 das 5.760 leituras anteriores. Uso da média simples do intervalo verdadeiro. O indicador é conhecido somente após fechar a vela.</li>
<li><b>F · Regime.</b> Veto nas duas direções quando o ADX(14) do último H1 encerrado estiver abaixo de 20. As faixas de análise são abaixo de 20, de 20 até menos de 30 e a partir de 30.</li>
</ul>
<p>Spread observado do último M1 encerrado com leitura positiva. No cenário base, spread normal e US$ 0,02 por onça de deslizamento. Custo alto usa 1,5 vez o spread e US$ 0,05. Extremo usa o dobro do spread e US$ 0,10. Deslizamento na entrada e em saídas a mercado ou stop. Sem comissão extra ou swap. Os cenários usam suas próprias propostas com teto de spread de US$ 0,45. O spread e os alvos podem variar conforme o cenário.</p>
<p>Uma posição, pelo menos 15 minutos entre entradas, lote de 0,01 a 1 em passos de 0,01 e bloqueio de entradas após perda realizada diária de 3% em UTC. Se não couber o lote mínimo, pula o sinal. O risco planejado não limita perdas em saltos de preço.</p>
<p>As 18 referências reproduziram as operações e os resultados da Gen 1.8. Os sinais usam a mesma amostra já estudada. Os parâmetros dos novos filtros são hipóteses de pesquisa e a execução M1 não reproduz os ticks e a latência da corretora. Nenhuma mudança na demo ou no QuantLab.</p></section></main></body></html>'''
assert page.count('<table>')==page.count('</table>')==31 and '>nan' not in page.lower()
(OUT/'Ouro-1.9.html').write_text(page,encoding='utf-8')
files=['Ouro-1.9.html','resumo.csv','operacoes.csv','mensal.csv','regimes.csv','filtros.csv','treinos.csv']
with ZipFile(OUT/'Ouro-1.9.zip','w',ZIP_DEFLATED) as pack:
    for name in files:pack.write(OUT/name,name)
    for name in ['gold19.py','gold19_report.py','gold18.py']:pack.write(Path(__file__).with_name(name),'scripts/'+name)
with ZipFile(OUT/'Ouro-1.9.zip') as pack:
    assert pack.testzip() is None and all(pack.read(n)==(OUT/n).read_bytes() for n in files)
print('Validated',len(s),len(d),len(v),len(page))
