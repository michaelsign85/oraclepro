"""Gen 1.11. Standalone Portuguese report, checked against trade-level files."""
from gold111 import OUT,KEY,CAP,pd,np,Path,RULES,MODELS,CASES,SPANS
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
assert len(s)==234 and ref.index.is_unique and len(d)==s.n.sum()
assert s.filter(like='skip_').sum().sum()==len(v)
assert len(m.groupby(KEY))==234
for k,z in d.groupby(KEY):
    r=ref.loc[k]
    assert len(z)==r.n and abs(z.net.sum()-r.net)<1e-5 and abs(z.cost.sum()-r.cost)<1e-5
    assert z.entry.is_monotonic_increasing and z.entry.is_unique
    assert abs((z.net.sum()-z.nlargest(10,'net').net.sum())-r.ex10)<1e-5
    np.testing.assert_allclose(z.gross-z.net,z.cost,atol=.00001)
    assert (z.risk_usd<=(z.equity-z.net)*z.risk_pct/100+.00001).all()
    assert not ((z.side=='BUY')&(z.reason=='BE')).any()
    assert z.risk_pct.max()<=.75
    assert (z.h1_end<=z.entry).all()
    assert abs(locked.loc[k].delta_net-r.fixed_delta)<1e-6
    assert abs(r.fixed_delta+r.other_delta-r.delta_net)<1e-6
    assert abs(locked.loc[k].sell_net-ref.loc[k[:-1]+('A',)].sell_net)<1e-6
assert (v[v['filter']!='minimum'].side=='BUY').all()
np.testing.assert_allclose(m.groupby(KEY)[['cost','net']].sum(),ref.sort_index()[['cost','net']],atol=.00001)

mc=pd.read_csv(OUT/'monte_carlo.csv').set_index(['scenario','model','mode','block','rule'])
assert len(mc)==312 and mc.index.is_unique and mc.reps.sum()==3120000
assert (mc.both<=mc.beat_net).all() and (mc.both<=mc.lower_dd).all()
assert not mc.isna().any().any()
cont='2025-2026'
best='20_25_100'
for key,z in s[s.period==cont].groupby(['scenario','model']):
    assert z.loc[z.net.idxmax(),'rule']==best
    assert z[z.rule.str.startswith('25_30_')].net.max()<z[z.rule=='A'].net.iloc[0]
m['quarter']=pd.to_datetime(m.month).dt.to_period('Q').astype(str)
q=m[m.period==cont].groupby(['scenario','model','quarter','rule']).net.sum().unstack(fill_value=0)
for k in RULES:
    if k!='A':q[k]-=q.A
q.reset_index().to_csv(OUT/'trimestres.csv',index=False,encoding='utf-8-sig',float_format='%.2f')
def label(k):
    if k=='A':return ['Referência','—']
    a,b,c=RULES[k]
    return [f'{a} a &lt;{b}',('Bloquear' if c==100 else f'−{c}%')]
def stats(sc,model,p,mode):
    data=ref if mode=='dinamico' else locked
    rows=[]
    for k in RULES:
        a=data.loc[sc,model,p,k]
        rows.append(label(k)+[int(a.buys),int(a.sells),fmt(a.cost),money(a.net),money(a.delta_net),pc(a.dd_pct),fmt(a.delta_dd_pct),days(a.dd_days,a.recovered)])
    return table('ADX H1|Corte BUY|BUY|SELL|Custos|Líquido|Δ líquido|DD|Δ DD (pp)|Recup. (d)',rows)
def mc_table(sc,model,mode,block):
    rows=[]
    for k in RULES:
        a=mc.loc[sc,model,mode,block,k]
        rows.append(label(k)+[money(a.net_p5),money(a.net_p50),pc(a.loss_pct),pc(a.dd_p95),pc(a.dd10),pc(a.dd20)]+
          ([pc(a.beat_net),pc(a.lower_dd),pc(a.both)] if k!='A' else ['—']*3))
    return table('ADX H1|Corte BUY|Líquido P5|Mediana|Prejuízo|DD P95|DD ≥ 10%|DD ≥ 20%|Mais lucro|Menor DD|Ambos',rows)
def quarter_table(sc,model):
    z=q.loc[sc,model]
    assert len(z)==8
    out=[]
    for k in RULES:
        a=ref.loc[sc,model,cont,k]
        assert abs(z[k].sum()-(a.net if k=='A' else a.delta_net))<.0001
        out.append(label(k)+[money(v) for v in z[k]]+['—' if k=='A' else str(int((z[k]>.001).sum()))+'/8'])
    return table('ADX H1|Corte BUY|'+'|'.join(v.replace('Q',' T') for v in z.index)+'|Superou',out)
page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ouro 1.11 • Compras com ADX intermediário</title><style>
body{font:16px/1.55 system-ui;background:#f1f4f7;color:#18314a;margin:0}main{max-width:1320px;margin:auto;padding:clamp(10px,3vw,38px)}
header,section,details{padding:clamp(14px,2vw,28px);background:white;border-radius:14px;margin-bottom:16px;border:1px solid #dce4ed}
header{background:#10253b;color:white}header small{letter-spacing:2px;color:#fdd98e}nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#86e1cf}p,li{max-width:102ch}
h1,h2,h3{line-height:1.23}h1{font-size:clamp(27px,3vw,42px)}h2{margin-top:0}h3{font-size:17px}
.wrap{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid #e3e8ed}th{background:#eaf1f7;color:#385370}td:first-child,th:first-child{text-align:left}
tr:hover{background:#fff4d9}.pos{color:#00705e}.neg{color:#ac3037}summary{cursor:pointer;font-weight:700}
.note{border-left:4px solid #df9d37;padding:10px 15px;background:#fff7e9}
@media print{table{font-size:9px}td,th{padding:3px}.wrap{overflow:visible}table{break-inside:avoid}nav{display:none}}
select{display:block;font:inherit;font-weight:600;padding:8px 12px;border:1px solid #abbfd2;border-radius:8px;background:white;color:#143350}label{font-size:14px;color:#36516b}
.filters{display:flex;flex-wrap:wrap;gap:13px;align-items:center;margin:14px 0}.filters label{flex:auto}.filters select{width:100%}tbody tr:first-child{background:#edf3fc}tbody tr:nth-child(5){background:#dcf6ee}tbody tr:hover{background:#ffedbe}td:first-child{font-weight:650}
[hidden]{display:none!important}.top tbody tr{background:white}.top td:nth-child(5){font-weight:700}.top tbody tr:hover{background:#ecf3fa}</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; XAUUSD &nbsp; / &nbsp; GEN 1.11</small>


<h1>Ouro · em qual faixa do ADX reduzir as compras?</h1>
<p>08/01/2025 a 18/12/2026 às 04h UTC · US$ 10.000 iniciais · risco de 0,75% por operação · walk-forward trimestral</p>
<nav><a href="#principal">Resultado</a><a href="#comparar">Comparar testes</a><a href="#trimestral">Trimestres</a><a href="#metodo">Método</a></nav></header>
<section id="principal" class="top"><h2>O bloqueio de 20 até menos de 25 liderou o lucro acumulado</h2>
<p>O mesmo ajuste liderou as duas carteiras com reinvestimento nos três cenários de custos. Bloquear ou reduzir as compras de 25 até menos de 30 diminuiu o resultado em todos esses cenários. A tabela compara o bloqueio de 20 a &lt;25 com cada referência, em US$.</p>"""
summary=[]
for model in MODELS:
    for sc in CASES:
        orig=ref.loc[sc,model,cont,'A']
        a=ref.loc[sc,model,cont,best]
        summary.append([model,sc,fmt(a.cost),fmt(orig.net),money(a.net),money(a.delta_net),pc(orig.dd_pct),pc(a.dd_pct),pc(mc.loc[sc,model,'dinamico',28,best].loss_pct)])
page+=table('Gen|Custo|Custos com filtro|Original|Com filtro|Δ líquido|DD original|DD com filtro|MC prejuízo¹',summary)
page+="""
<p>¹ Fração de trajetórias de 365 dias que terminaram negativas com o filtro e blocos de 28 dias.</p>
<p class="note">No cenário base, bloquear essa faixa retirou 66 compras da referência 1.5 F e 35 da 1.6 E. O ganho foi concentrado em 2026. Reiniciando cada ano com US$ 10 mil, o efeito em 2025 foi de −US$ 115,09 e +US$ 45,61, respectivamente. Com custo alto, o DD da 1.6 E subiu de 8,35% para 8,78%.</p>
<p>Fixando horários e lotes das demais ordens, o filtro ainda acrescentou US$ 935,10 à 1.5 F e US$ 577,49 à 1.6 E em condições base. Nesse controle, o DD ficou em 10,16% e 9,35%. Parte da melhora da carteira dinâmica veio do redimensionamento dos lotes seguintes.</p></section>
<section id="comparar"><h2>Comparar as 12 alternativas com a referência</h2>
<div class="filters" id="selectors" hidden>
<label>Estratégia<select id="model"><option>1.5 F</option><option>1.6 E</option></select></label>
<label>Custo<select id="scenario"><option selected>Alto</option><option>Base</option><option>Extremo</option></select></label>
<label>Carteira<select id="mode"><option value="dinamico">Saldo reinvestido</option><option value="fixo">Demais ordens fixas</option></select></label>
<label>Período histórico<select id="period"><option>2025-2026</option><option>2025</option><option>2026</option></select></label>
<label>Bloco Monte Carlo<select id="block"><option>28</option><option>7</option></select></label></div>
<p>A linha verde destaca o bloqueio das compras de 20 a &lt;25. Custos e lucro líquido em US$. DD mede a maior queda desde um pico incluindo marcações M1. Δ compara com a linha azul. A recuperação vai do pico até seu retorno na maior queda. Um asterisco indica que o pico ainda não havia sido recuperado no fim da janela.</p>"""

def view(title,html,**attrs):
    tags=' '.join(f'data-{k}="{v}"' for k,v in attrs.items())
    return f'<div class="view" {tags}><h3>{title}</h3>{html}</div>'
modes={'dinamico':'Saldo reinvestido','fixo':'Demais ordens fixas'}
for model in MODELS:
    for sc in CASES:
        for mode,name in modes.items():
            for p in [cont,'2025','2026']:
                page+=view(f'{model} · {sc} · {name} · {p}',stats(sc,model,p,mode),model=model,scenario=sc,mode=mode,period=p)
page+='''<h2>Monte Carlo · 365 dias</h2>
<p>Usa o histórico contínuo dos dois anos, independentemente do período histórico selecionado. P5 do líquido e P95 do DD delimitam os 5% piores resultados em cada métrica. As três últimas colunas comparam trajetórias com sorteios idênticos à referência.</p>'''
for model in MODELS:
    for sc in CASES:
        for mode,name in modes.items():
            for block in [28,7]:
                page+=view(f'{model} · {sc} · {name} · blocos de {block} dias',mc_table(sc,model,mode,block),model=model,scenario=sc,mode=mode,block=block)
page+='''<h2 id="trimestral">Por trimestre · saldo reinvestido</h2><p>A primeira linha mostra o lucro líquido da referência em US$. As demais mostram a diferença em relação a ela. O último trimestre é parcial.</p>'''
for model in MODELS:
    for sc in CASES:page+=view(f'{model} · {sc}',quarter_table(sc,model),model=model,scenario=sc)
page+="""
</section><section id="metodo"><h2>Método e limites</h2><ul>
<li>Usamos as previsões históricas dos 32 ajustes XGBoost validados em oito trimestres, com desfechos de treino anteriores à janela de teste. Foram reproduzidos os resultados da Gen 1.10 para a referência, o meio risco e o bloqueio de 20 até menos de 30. Sem retreinamento ou alterações na demo e no QuantLab.</li>
<li>ADX de Wilder de 14 períodos no último H1 fechado. O limite inferior pertence à faixa, o superior fica fora. As compras de rompimento M5 mantêm volume, ADX crescente no rompimento e H1 de alta. Expectativa positiva na 1.5 F e pelo menos 0,05R na 1.6 E. As vendas conservam o alinhamento M15 e H1 e o breakeven a 0,75R no M1. R é a distância da entrada ao stop inicial.</li>
<li>Cortes de 25%, 50%, 75% e 100% sobre 0,75% deixam risco de 0,5625%, 0,375%, 0,1875% e zero. Os lotes são arredondados para baixo em passos de 0,01 até um lote. Se o lote mínimo ultrapassar o orçamento, o sinal fica de fora.</li>
<li>Na carteira com reinvestimento, o lote usa o saldo disponível. Uma posição por vez, pelo menos 15 minutos entre entradas, suspensão diária após perda realizada de 3% em UTC. A regra do SELL permanece igual, mas o saldo pode afetar a execução. Em custos extremos houve dez cenários dinâmicos com uma venda a mais ou a menos, contando as janelas anuais e contínuas. No controle fixo, cada venda e cada compra fora da faixa conserva seu horário, lote, saída e custo. O ajuste na faixa usa o saldo da referência, sem reposição de sinais. Esse controle serve para atribuição.</li>
<li>XAUUSD Deriv Demo. Spread do último M1 fechado com leitura positiva. Base, alto e extremo usam respectivamente 1×, 1,5× e 2× o spread e US$ 0,02, 0,05 e 0,10 por onça de deslizamento na entrada e nas saídas a mercado ou stop. Teto de spread de US$ 0,45. Sem comissão adicional ou swap. Execução por minuto não reproduz todos os ticks e atrasos.</li>
<li>Monte Carlo com 10 mil trajetórias por combinação, sorteando blocos móveis de 7 e 28 dias corridos com reposição. Os blocos não atravessam a virada do ano. As trajetórias usam o mesmo sorteio em cada comparação. Retornos diários compostos com preservação do pico, da mínima e da queda intradiária. A simulação não recalcula lotes nem novos sinais na ordem sorteada. As frequências dependem da amostra e não representam probabilidades garantidas.</li>
<li>As faixas foram escolhidas após examinar este histórico. A validação walk-forward dos modelos não elimina o risco de escolher o filtro que melhor se ajusta aos dados já vistos.</li></ul></section></main>
<script>
const controls=document.getElementById('selectors');
function refresh(){
 document.querySelectorAll('.view').forEach(v=>{v.hidden=Object.entries(v.dataset).some(([k,val])=>document.getElementById(k).value!==val)});
}
controls.addEventListener('change',refresh);
refresh();
controls.hidden=false;
</script></body></html>"""
assert page.count('<table>')==page.count('</table>')==67 and '>nan' not in page.lower()
(OUT/'Ouro-1.11.html').write_text(page,encoding='utf-8')
files=['Ouro-1.11.html','resumo.csv','controle_fixo.csv','operacoes.csv','mensal.csv','trimestres.csv','filtros.csv','treinos.csv','monte_carlo.csv','diario.npz']
with ZipFile(OUT/'Ouro-1.11.zip','w',ZIP_DEFLATED) as pack:
    for name in files:pack.write(OUT/name,name)
    for name in ['gold111.py','gold111_mc.py','gold111_report.py','gold110.py','gold19.py','gold18.py']:pack.write(Path(__file__).with_name(name),'scripts/'+name)
with ZipFile(OUT/'Ouro-1.11.zip') as pack:
    assert pack.testzip() is None and all(pack.read(n)==(OUT/n).read_bytes() for n in files)
print('Validated',len(s),len(locked),len(d),len(v),len(page))
