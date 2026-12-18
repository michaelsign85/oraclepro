"""Gen 1.12. Standalone Portuguese report, checked against trade-level files."""
from gold112 import CENTER, OUT,KEY,CAP,pd,np,RULES,MODELS,CASES,SPANS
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
best=pd.read_csv(OUT/'dez_melhores.csv')
ref=s.set_index(KEY)
assert len(s)==504 and ref.index.is_unique and len(tr)==44 and (tr.last_label_by<tr.test_start).all()
assert len(d.groupby(KEY))==84
for k,z in d.groupby(KEY):
    row=ref.loc[k]
    assert row.n==len(z) and abs(row.net-z.net.sum())<.001 and abs(row.cost-z.cost.sum())<.001
    assert (z.h1_end<=z.entry).all() and (z.risk_pct==.75).all()
    assert not ((z.side=='BUY') & (z.reason=='BE')).any()
    if k[-1]==CENTER:assert not ((z.side=='BUY')&(z.adx>=20)&(z.adx<25)).any()
    assert z.entry.is_unique and z.entry.is_monotonic_increasing
    assert abs(row.ex10-z.loc[~z.top10,'net'].sum())<.001
    assert abs(row.top10-z.loc[z.net>0,'net'].nlargest(10).sum())<.001
    assert abs((z.net+z.cost-z.gross)).max()<.00001
    assert abs((z.net.cumsum()+CAP-z.equity)).max()<.00001
    streak=neutral=peak=peak_neutral=0
    for net in z.net:
        streak=streak+1 if net<0 else 0
        neutral=0 if net>0 else neutral+int(net<0)
        peak=max(peak,streak)
        peak_neutral=max(peak_neutral,neutral)
    assert row.strict==peak and row.neutral==peak_neutral
assert len(best)==d.top10.sum()
np.testing.assert_allclose(m.groupby(KEY)[['cost','net']].sum(),d.groupby(KEY)[['cost','net']].sum(),atol=.00001)
def detail(title,html):return '<details><summary>'+title+'</summary>'+html+'</details>'
def fetch(sc,model,p,k=CENTER):return ref.loc[sc,model,p,k]
def pct(x):return pc(x) if pd.notna(x) else '—'
periods=['Tickmill 2024','Deriv 2024','2025','2026','2025-2026','Tickmill abr-jun','Tickmill jul-set']
def sens(sc,model,p):
    z=s[(s.scenario==sc)&(s.period==p)&(s.model==model)&(~s.rule.isin(['A',CENTER]))]
    return int((z.delta_net>.005).sum()),int((z.delta_net<-.005).sum()),z.delta_net.min(),z.delta_net.max()
page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ouro 1.12 • Validação das finalistas</title><style>
body{font:16px/1.55 system-ui;background:#f1f4f7;color:#18314a;margin:0}main{max-width:1320px;margin:auto;padding:clamp(10px,3vw,38px)}
header,section,details{padding:clamp(14px,2vw,28px);background:white;border-radius:14px;margin-bottom:16px;border:1px solid #dce4ed}
header{background:#10253b;color:white}header small{letter-spacing:2px;color:#fdd98e}nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#86e1cf}p,li{max-width:102ch}
h1,h2,h3{line-height:1.23}h1{font-size:clamp(27px,3vw,42px)}h2{margin-top:0}h3{font-size:17px}
.wrap{overflow:auto}table{white-space:nowrap;border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid #e3e8ed}th{background:#eaf1f7;color:#385370}td:first-child,th:first-child{text-align:left}
tr:hover{background:#fff4d9}.pos{color:#00705e}.neg{color:#ac3037}summary{cursor:pointer;font-weight:700}
.note{border-left:4px solid #df9d37;padding:10px 15px;background:#fff7e9}
@media print{table{font-size:9px}td,th{padding:3px}.wrap{overflow:visible}table{break-inside:avoid}nav{display:none}}
</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; XAUUSD &nbsp; / &nbsp; GEN 1.12</small>



<h1>Ouro · o bloqueio de compras se sustenta em 2024?</h1>
<p>Gen 1.5 F e 1.6 E · Conta simulada de US$ 10 mil · Risco de 0,75% · SELL original</p>
<nav><a href="#validar">Validação</a><a href="#sens">Sensibilidade</a><a href="#perdas">Perdas e recuperação</a><a href="#metodo">Método</a></nav></header>
<section><h2>O filtro reduziu perdas na Deriv, mas o resultado permaneceu negativo</h2>
<p>Com custos de referência, em novembro e dezembro de 2024 o bloqueio melhorou o resultado da Gen 1.5 F em US$ 146,38 e o da 1.6 E em US$ 27,73. O filtro atingiu apenas quatro e duas compras das respectivas referências. As duas estratégias perderam dinheiro nos três níveis de custo.</p>
<p>Nos dados da Tickmill, a Gen 1.6 E teve o melhor desempenho de abril a 23 de setembro. A vantagem se concentrou entre abril e junho. De julho a setembro, os dois modelos perderam dinheiro com saldo reiniciado. Com custos base, retirar as dez melhores operações do período contínuo da Tickmill deixou a 1.5 F em −US$ 931,26 e a 1.6 E em −US$ 451,78.</p>
<p class="note">Na extensão da Tickmill até dezembro, a 1.6 E teve queda máxima de 9,88% e ganho de US$ 674,29, mas perdeu US$ 120,43 com custo extremo. É a candidata para acompanhar em observação. A 1.5 F continua como comparação. Não há evidência suficiente para declarar uma vencedora. Os retornos históricos da Tickmill usam custos simulados e não representam resultados da conta Deriv.</p></section>
<section id="validar"><h2>01 · Efeito de bloquear BUY com 20 ≤ ADX H1 &lt; 25</h2>
<p>US$ por carteira. O líquido já incorpora custos. A referência mantém todos os sinais originais. O ganho do filtro é a diferença entre os dois resultados líquidos. “Cortadas” conta compras da referência dentro da faixa. O resultado incorpora ajustes de lotes e eventuais mudanças nas entradas posteriores.</p>
<p>Tickmill 2024 abrange 1º de abril a 23 de setembro. Deriv 2024 abrange novembro e dezembro. Os dois recortes menores da Tickmill recomeçam com US$ 10 mil, assim como cada ano isolado. Não some períodos sobrepostos.</p>"""
def pair(sc,p):
    for model in MODELS:yield (model,fetch(sc,model,p,'A'),fetch(sc,model,p))
for sc in CASES:
    rows=[]
    for p in periods:
        for model,b,a in pair(sc,p):
            rows.append([p,model,int(a.n),int(a.excluded),fmt(a.cost),money(b.net),money(a.net),money(a.delta_net),pc(b.dd_pct),pc(a.dd_pct)])
    html=table('Janela|Gen|Ordens|Cortadas|Custos|Sem filtro|Com filtro|Ganho do filtro|DD antes|DD após',rows)
    page+=('<h3>Custo base</h3>'+html if sc=='Base' else detail('Custo '+sc.lower(),html))
page+='''</section><section id="sens"><h2>02 · O que acontece quando mudamos os limites?</h2>
<p>Em cada coluna, comparamos dez faixas vizinhas com a ausência de bloqueio. Os limites inferiores são inclusivos e os superiores exclusivos. A coluna central mostra o efeito da faixa original 20 a &lt;25. As contagens medem melhora, piora e empate entre faixas sobrepostas, sem independência estatística.</p>'''
summary=[]
for sc in CASES:
    rows=[]
    for p in periods:
        for model,b,a in pair(sc,p):
            win,loss,lo,hi=sens(sc,model,p)
            tie=10-win-loss
            rows.append([p,model,money(a.delta_net),win,loss,tie,money(lo),money(hi)])
            summary.append(dict(scenario=sc,period=p,model=model,central=a.delta_net,better=win,worse=loss,ties=tie,min_delta=lo,max_delta=hi))
    html=table('Janela|Gen|Δ 20–25|Melhoraram|Pioraram|Empataram|Menor Δ|Maior Δ',rows)
    page+=('<h3>Custo base</h3>'+html if sc=='Base' else detail('Custo '+sc.lower(),html))
    view=[]
    for k,(lo,hi,cut) in RULES.items():
        if k=='A':continue
        view.append([f'{lo} a &lt;{hi}']+[money(fetch(sc,model,p,k).delta_net) for p in periods[:2]+['2025-2026'] for model in MODELS])
    page+=detail('Todas as faixas · custo '+sc.lower()+' · diferença de líquido em US$',table('ADX H1|Tickmill 1.5 F|Tickmill 1.6 E|Deriv 2024 F|Deriv 2024 E|2025–26 F|2025–26 E',view))
pd.DataFrame(summary).to_csv(OUT/'sensibilidade.csv',index=False,encoding='utf-8-sig',float_format='%.2f')
page+='''</section><section id="perdas"><h2>03 · Concentração dos ganhos e sequências de perda</h2>
<p>As dez maiores operações foram retiradas pelo líquido individual, sem refazer lotes ou reinvestimentos. “% ganhos” mostra a parcela que essas dez representam entre as operações positivas. O corte é mais severo em janelas curtas. Uma saída a zero encerra uma sequência estrita de perdas e é ignorada na contagem neutra. A pior série em US$ segue a contagem neutra e pode ter menos operações.</p>'''
for sc in CASES:
    rows=[]
    for p in periods:
        for model,b,a in pair(sc,p):
            rows.append([p,model,money(a.net),fmt(a.top10),pc(a.top10_win_pct),money(a.ex10),int(a.strict),int(a.neutral),money(a.worst_run)])
    html=table('Janela|Gen|Líquido|Dez melhores|% ganhos|Sem as dez|Estrita|Neutra|Pior série',rows)
    page+=('<h3>Custo base</h3>'+html if sc=='Base' else detail('Custo '+sc.lower(),html))
page+='''</section><section><h2>04 · Tempo de recuperação</h2>
<p>Maior queda percentual do patrimônio considerando posições abertas no fechamento de cada minuto e saídas. Duração em dias corridos. Um asterisco indica que o pico não havia sido recuperado até o fim da janela. A coluna final mede o episódio mais longo, mesmo quando outro episódio apresentou queda maior.</p>'''
for sc in CASES:
    rows=[]
    for p in periods:
        for model,b,a in pair(sc,p):
            rows.append([p,model,pc(a.dd_pct),a.peak,a.trough,a.recovery if a.recovered else 'Pendente',days(a.dd_days,a.recovered),days(a.trough_days,a.recovered),days(a.longest_days,a.longest_recovered)])
    html=table('Janela|Gen|DD|Pico UTC|Fundo UTC|Retorno UTC|Pico ao retorno|Fundo ao retorno|Mais longo',rows)
    page+=('<h3>Custo base</h3>'+html if sc=='Base' else detail('Custo '+sc.lower(),html))

follow=pd.read_csv(OUT/'acompanhamento.csv')
extra=pd.read_csv(OUT/'tickmill_ate_dezembro.csv')
assert len(follow)==12 and len(extra)==6
page+='''<h3>Depois do encerramento de cada teste de 2024</h3>
<p>Continuei cada carteira sem reiniciar o saldo para observar o primeiro retorno ao pico anterior. As operações até o corte original coincidiram em data, direção, lote, resultado e saldo. Na Deriv, o histórico de sinais de 2025 recomeça em 8 de janeiro. Os dias anteriores de janeiro ficam sem entradas. Na Tickmill, o acompanhamento termina na virada do ano.</p>'''
page+=table('Fonte|Custo|Gen|Pico em US$|Data do pico|Recuperação|Dias',[
    [r.period,r.scenario,r.model,fmt(r.peak_usd),r.peak,r.until if r.recovered else 'Pendente',days(r.days,r.recovered)]
    for r in follow.itertuples()])
page+='<h3>Tickmill · de abril até dezembro de 2024</h3><p>Extensão da mesma carteira. Este intervalo inclui o teste até 23 de setembro e meses que coincidem com o treino antigo da Deriv. Ele mostra a trajetória completa e não constitui uma segunda amostra independente.</p>'
page+=table('Custo|Gen|Ordens|Custos|Líquido|DD|Sem as dez|Perdas seguidas',[[r.scenario,r.model,int(r.n),fmt(r.cost),money(r.net),pc(r.dd_pct),money(r.ex10),int(r.strict)] for r in extra.itertuples()])
page+='''</section><section id="metodo"><h2>05 · Protocolo e limitações</h2>
<ul><li>Filtro congelado da Gen 1.11 aplicado apenas às compras, de 20 inclusive até 25 exclusive no ADX(14) do último H1 fechado. Referência sem bloqueio. Sensibilidade ao variar os limites em um ponto nas duas direções e deslocar a faixa inteira em dois pontos. As dez alternativas servem para diagnóstico.</li>
<li>Mesmas regras de entrada e saída. A Gen 1.5 F exige previsão XGBoost positiva no BUY e a 1.6 E exige pelo menos 0,05R. O SELL mantém M15 e H1 de baixa e breakeven em 0,75R no M1. R é a distância ao stop inicial. Risco planejado de 0,75% do saldo, uma posição, lotes de 0,01 a 1, intervalo mínimo de 15 minutos entre entradas e suspensão após perda realizada de 3% no dia UTC.</li>
<li>O teste com outro provedor aproveita dados M1 do arquivo local Tickmill de abril a 23 de setembro de 2024, antes do primeiro dado de treino da Deriv arquivado. O primeiro trimestre serviu para treino. Em julho, os modelos incorporaram o segundo trimestre. Nos dados de fim de ano usados para conferir o relógio, a correlação das variações por minuto entre fontes foi superior a 0,98 após converter os horários por deslocamentos de duas e três horas. A diferença de provedor inclui preços e volume de ticks.</li>
<li>Na Deriv 2024, os modelos usaram apenas exemplos encerrados antes de novembro para testar novembro e dezembro. Esse histórico já integrava o treino antigo da Gen 1.11. A nova divisão evita usar o futuro em cada ajuste, mas não transforma a janela em dados totalmente inéditos para o projeto. Os 12 ajustes XGBoost de 2024 usaram horizonte de maturação de uma hora e dados próprios de cada fonte. Os resultados originais de 2025 e 2026, com 32 ajustes históricos, foram reproduzidos em 36 controles.</li>
<li>Deriv de 8 de janeiro de 2025 até 18 de dezembro de 2026 às 04h UTC. Esses anos foram usados para selecionar a regra. Valores por ano reiniciam o saldo em US$ 10 mil. A carteira contínua reinveste o resultado.</li>
<li>Spread do último M1 encerrado com valor positivo. Na Tickmill, piso simulado de US$ 0,15 por onça pela mediana da Deriv de 2024. Custo base com spread de 1× e deslizamento de US$ 0,02 por onça. Alto com 1,5× e US$ 0,05. Extremo com 2× e US$ 0,10. Deslizamento na entrada e nas saídas a mercado ou stop. Teto de spread de US$ 0,45. Sem swap ou comissão adicional. Essas premissas não reproduzem um tipo específico de conta Tickmill. Barras de minuto não capturam todos os ticks e atrasos.</li>
<li>Amostras pequenas e sobrepostas. A remoção das dez melhores é uma análise contábil que mantém os lotes das demais ordens. O controle sem bloqueio e a sensibilidade usam carteira dinâmica com recálculo de lotes. Simulação local, sem alteração na demo nem no QuantLab.</li></ul></section></main></body></html>'''
assert page.count('<table>')==page.count('</table>')==17 and '>nan' not in page.lower()
(OUT/'Ouro-1.12.html').write_text(page,encoding='utf8')
files=['Ouro-1.12.html','resumo.csv','sensibilidade.csv','mensal.csv','operacoes.csv','dez_melhores.csv',
       'treinos.csv','treinos_2024.csv','treinos_acompanhamento.csv','acompanhamento.csv','tickmill_ate_dezembro.csv']
with ZipFile(OUT/'Ouro-1.12.zip','w',ZIP_DEFLATED) as pack:
    for name in files:pack.write(OUT/name,name)
    for name in ['gold112_fit.py','gold112.py','gold112_follow.py','gold112_report.py']:
        pack.write(Path(__file__).with_name(name),'scripts/'+name)
with ZipFile(OUT/'Ouro-1.12.zip') as pack:
    assert pack.testzip() is None and all(pack.read(n)==(OUT/n).read_bytes() for n in files)
print('Validated',len(s),len(d),len(m),len(page))
