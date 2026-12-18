from gold11 import OUT as REF
OUT=REF.parent/"gold-17"
import pandas as pd
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'




page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>XAU · Oracle Pro Ouro 1.7</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.45}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
.scroll th{position:sticky;top:0}td:first-child{font-weight:600}tr:has(td:first-child strong){background:#e3f6f2}details[open]{border-color:#8ca9c7}p{max-width:106ch}h3{font-size:18px}.tag{color:#165e55;background:#ddf7ef;padding:4px 9px;border-radius:4px;font-size:13px}@media print{.scroll{overflow:visible}table{font-size:9px}td,th{padding:4px}section{break-inside:avoid}}</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB Ouro 1.7 &nbsp; / &nbsp; XAUUSD</small>



<h1>Ouro · quando mover o stop no M1?</h1>
<p>Gen 1.5 F e 1.6 E · 08/01/2025 a 18/12/2026 às 04h UTC · US$ 10.000 por ano · risco de 0,50% por operação</p>
<a href="#carteiras">Carteiras</a><a href="#lados">BUY e SELL</a><a href="#fixo">Mesmas entradas</a><a href="#meses">Por mês</a><a href="#metodo">Método</a></header>"""
s=pd.read_csv(OUT/'resumo.csv')
m=pd.read_csv(OUT/'mensal.csv')
d=pd.read_csv(OUT/'operacoes.csv')
tr=pd.read_csv(OUT/'treinos.csv')
assert len(s)==140 and len(d)==s.n.sum() and len(tr)==32 and (tr.last_label_by<tr.test_start).all()
labels=dict(A='A · Original',B='B · BE 0,35R',C='C · BE 0,50R',D='D · BE 0,75R',E='E · Trailing 0,75R',F='F · Trailing 1R',G='G · BE 0,50R + trailing 1R')
groups=[('1.5 F','Ambos'),('1.6 E','Ambos'),('1.5 F','BUY'),('1.6 E','BUY'),('1.5 F','SELL')]
def title(model,side):
    if side=='SELL':return 'SELL · comum às duas gerações'
    return 'Gen '+model+' · '+('carteira' if side=='Ambos' else 'BUY')
def sel(model,side,year,cost):
    return s[(s.model==model)&(s.portfolio==side)&(s.year==year)&(s.scenario==cost)].set_index('rule')
def annual(model,side,year):
    a=sel(model,side,year,'Base')
    h=sel(model,side,year,'Alto')
    rows=[]
    for k,r in a.iterrows():
        j=h.loc[k]
        rows.append([labels[k],int(r.n),num(r.cost),span(r.net),span(r.delta),num(r.dd_usd),num(r.dd_pct)+'%',num(j.cost),span(j.net),num(j.dd_pct)+'%'])
    return table('Proteção|Ordens|Custos|Líquido|Δ vs. A|DD US$|DD %|Custos altos|Líq. alto|DD alto',rows)
def paired(model,side,year,cost):
    a=sel(model,side,year,cost)
    return table('Proteção|SL movido|Saída BE|Saída trailing|Gaps|Δ lotes fixos|Δ restante|Δ total|Novas|Ausentes',
        [[labels[k],int(r.changed),int(r.be),int(r.trail),int(r.gaps),span(r.fixed_delta),span(r.other_delta),span(r.delta),int(r.added),int(r.removed)] for k,r in a.iterrows()])
def month_table(model,side,cost):
    a=m[(m.model==model)&(m.portfolio==side)&(m.scenario==cost)].pivot(index='month',columns='rule',values='net').reindex(index=pd.period_range('2025-01','2026-12',freq='M').astype(str),columns=list(labels))
    return table('Mês|'+'|'.join(labels),[[month]+[span(x) if pd.notna(x) else '—' for x in row] for month,row in a.iterrows()])
for key,z in d.groupby(['model','portfolio','year','scenario','rule']):
    r=sel(*key[:4]).loc[key[-1]]
    assert abs(z.net.sum()-r.net)<.001 and abs(z.cost.sum()-r.cost)<.001
    assert abs(r.net-z.groupby('month').net.sum().max()-r.ex_best_month)<.001
    z2=z[z.reason.isin(['BE','TRAIL'])]
    assert ((z2.active_stop-z2.stop)*z2.side.map({'BUY':1,'SELL':-1})>0).all()

sell=pd.read_csv(OUT/'carteira_protecao_sell.csv')
extra=pd.read_csv(OUT/'operacoes_protecao_sell.csv')
assert len(sell)==56 and len(extra)==sell.n.sum()
for key,z in extra.groupby(['model','year','scenario','rule']):
    r=sell.set_index(['model','year','scenario','rule']).loc[key]
    assert len(z)==r.n and abs(z.net.sum()-r.net)<.001 and abs(z.cost.sum()-r.cost)<.001
    assert abs(r.net-z.groupby('month').net.sum().max()-r.ex_best_month)<.001
    assert not z[z.side=='BUY'].reason.isin(['BE','TRAIL']).any()
page+="""
<section><span class="tag">196 cenários · simulação local</span>
<h2>Preservar a saída das compras e testar breakeven em 0,75R nas vendas</h2>
<p>Na seção 3, essa combinação melhorou o lucro líquido das duas gerações nos dois anos, inclusive sob custos elevados. Em condições base, a Gen 1.5 F acrescentou US$ 403,68 em 2025 e US$ 376,00 em 2026. A Gen 1.6 E acrescentou US$ 433,95 e US$ 635,84. O drawdown caiu nos quatro casos. Com custos elevados, houve uma ressalva em 2026 na Gen 1.6 E, cujo drawdown passou de 4,99% para 5,05%.</p>
<p>O breakeven de 0,35R só no SELL rendeu mais em 2025. Com custos elevados em 2026, porém, ficou abaixo da saída original nas duas gerações. Nas vendas isoladas com entradas e lotes fixos, o ajuste de 0,75R acrescentou US$ 209,20 e US$ 455,25 nos respectivos anos com custos base.</p>
<p>Nas compras isoladas, todas as seis proteções reduziram o lucro de 2026 nas duas gerações no cenário base. Na carteira da Gen 1.6 E, o breakeven de 0,50R nos dois lados melhorou o resultado de 2026 em US$ 289,59, mas teria custado US$ 90,77 mantendo entradas e volumes originais. A diferença veio das mudanças nas operações seguintes. Os dois trailings isolados reduziram o lucro de ambas as carteiras em 2025.</p>
<p>As conclusões descrevem esta amostra. A comparação adicional por direção foi exploratória e precisa ser repetida com dados novos. A demo e o QuantLab permaneceram inalterados.</p></section>"""
page+='''<section id="carteiras"><h2>01 · Proteção aplicada a compras e vendas</h2>
<p>BE significa breakeven. Valores em US$. A coluna Δ mede a mudança no líquido frente à saída original da mesma geração. O líquido já incorpora os custos. As três colunas da direita mostram o cenário de custos elevados. DD é o recuo máximo desde o pico, incluindo posições abertas no fechamento de cada minuto.</p>'''
for model,side in groups[:2]:
    for yr in (2025,2026):
        page+=f'<h3>{title(model,side)} · {yr}</h3>'+annual(model,side,yr)
page+='</section><section id="lados"><h2>02 · Direções isoladas</h2><p>As carteiras de compra e venda são reiniciadas de forma independente. Os dois modelos têm exatamente o mesmo SELL isolado. Na carteira conjunta, o saldo e o tempo de ocupação de uma operação interferem nas seguintes.</p>'
for model,side in groups[2:]:
    page+=f'<details open><summary>{title(model,side)}</summary>'
    for yr in (2025,2026):page+=f'<h3>{yr}</h3>'+annual(model,side,yr)
    page+='</details>'
page+='</section><section><h2>03 · Controle adicional com a nova proteção só nas vendas</h2><p>Carteira conjunta. O BUY mantém a gestão original em todas as linhas. A regra de proteção indicada se aplica somente ao SELL. Esta análise foi escolhida após observar as direções isoladas e precisa de confirmação em outra amostra.</p>'
for model,side in groups[:2]:
    page+=f'<details open><summary>Gen {model}</summary>'
    for yr in [2025,2026]:
        z=sell[(sell.model==model)&(sell.year==yr)]
        high=z[z.scenario=='Alto'].set_index('rule')
        page+=f'<h3>{yr}</h3>'+table('Proteção SELL|Ordens|Custo|Líquido|Δ vs. A|DD %|Sem melhor mês|Custo alto|Líq. alto|DD alto',
            [[labels[r.rule],r.n,num(r.cost),span(r.net),span(r.delta),num(r.dd_pct)+'%',span(r.ex_best_month),num(high.loc[r.rule].cost),span(high.loc[r.rule].net),num(high.loc[r.rule].dd_pct)+'%'] for r in z[z.scenario=='Base'].itertuples()])
    page+='</details>'
page+='''</section><section id="fixo"><h2>04 · O que o stop mudou nas mesmas operações?</h2>
<p>Para cada carteira das seções 1 e 2, repeti as entradas e os lotes originais e alterei só a saída. A coluna “Δ lotes fixos” mostra o efeito direto em US$. “Δ restante” inclui redimensionamento, horários que ficaram livres e bloqueios diários. “Novas” e “Ausentes” contam as mudanças de entradas em relação à referência. Os resultados do controle adicional da seção 3 estão separados.</p>'''
for model,side in groups:
    for sc in ['Base','Alto']:
        page+=f'<details><summary>{title(model,side)} · custo {sc.lower()}</summary>'
        for yr in [2025,2026]:page+=f'<h3>{yr}</h3>'+paired(model,side,yr,sc)
        page+='</details>'
page+='</section><section id="meses"><h2>05 · Resultado líquido mensal</h2><p>Carteiras das seções 1 e 2. Janeiro de 2025 e dezembro de 2026 são parciais. Um traço indica ausência de operações.</p>'
for model,side in groups:
    for sc in ['Base','Alto']:
        page+=f'<details><summary>{title(model,side)} · custo {sc.lower()}</summary>'+month_table(model,side,sc)+'</details>'
page+='''</section><section id="metodo"><h2>06 · Protocolo</h2>
<ul><li>Entrada por rompimento M5, volume de ticks, ADX crescente e H1 de alta na compra. A Gen 1.5 F exige expectativa positiva e a 1.6 E exige pelo menos 0,05R. O SELL usa confirmação M15 e H1. Permanecem o stop inicial, o alvo, a revisão de perda do XGBoost entre os minutos 3 e 9 e o limite de 60 minutos.</li>
<li>R é a distância da entrada executada ao stop inicial. Na abertura de cada minuto após a entrada, uso o bid para fechar compras e o ask estimado para fechar vendas. O stop anterior tem prioridade em saltos de preço. Só depois da decisão uso as extremas daquele minuto para verificar o toque. Se stop e alvo forem tocados e a sequência for desconhecida, prevalece o stop.</li>
<li>O breakeven posiciona o stop na entrada mais uma reserva para deslizamento de saída no sentido do lucro. Um salto de preço pode gerar perda. O trailing acompanha o melhor preço de abertura M1 executável observado desde a entrada, com distância de 1,5 vez a média dos últimos 14 intervalos verdadeiros M1 encerrados. O stop não recua. O cálculo usa passo de US$ 0,01 e separação mínima simulada de um ponto.</li>
<li>Capital inicial de US$ 10 mil por ano, risco planejado de 0,50% do saldo, lote em passos de 0,01 até 1, uma posição e intervalo de 15 minutos. Suspensão a partir de 3% de perda realizada no dia. A queda percentual e a monetária podem atingir o máximo em momentos diferentes.</li>
<li>Histórico M1 da Deriv Demo. Spread do último minuto encerrado com valor positivo e deslizamento de 0,02 por onça na entrada e saídas a mercado ou stop. Cenário elevado com spread multiplicado por 1,5 e deslizamento de 0,05. Sem comissão adicional ou swap. Excluídas janelas incompletas e entradas próximas da virada de sessão.</li>
<li>Previsões walk-forward reutilizadas de 32 ajustes XGBoost em oito trimestres, com último exemplo de treinamento encerrado antes do trimestre. A amostra já foi usada para selecionar estratégias. Os candles de minuto não reproduzem ticks, latência, recusas da corretora ou o restante da gestão de risco da VPS.</li></ul></section></main></html>'''
(OUT/'Ouro-1.7.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'Ouro-1.7.zip','w',ZIP_DEFLATED) as pack:
    for name in ['Ouro-1.7.html','mensal.csv','resumo.csv','operacoes.csv','treinos.csv','carteira_protecao_sell.csv','operacoes_protecao_sell.csv']:
        pack.write(OUT/name,name)
with ZipFile(OUT/'Ouro-1.7.zip') as pack:
    assert pack.testzip() is None and all(pack.read(n)==(OUT/n).read_bytes() for n in pack.namelist())
assert page.count('<table>')==page.count('</table>')==44 and '>nan' not in page.lower()
print(len(s),len(sell),len(page),(OUT/'Ouro-1.7.zip').stat().st_size)
