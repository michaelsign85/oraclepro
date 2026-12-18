from gold11 import OUT as REF
OUT=REF.parent/"gold-15"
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




page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>XAU · Oracle Pro Ouro 1.5</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.45}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
.scroll th{position:sticky;top:0}td:first-child{font-weight:600}tr:has(td:first-child strong){background:#e3f6f2}details[open]{border-color:#8ca9c7}p{max-width:106ch}h3{font-size:18px}.tag{color:#165e55;background:#ddf7ef;padding:4px 9px;border-radius:4px;font-size:13px}@media print{.scroll{overflow:visible}table{font-size:9px}td,th{padding:4px}section{break-inside:avoid}}</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB Ouro 1.5 &nbsp; / &nbsp; XAUUSD</small>



<h1>Ouro · seis ajustes no rompimento com XGBoost</h1>
<p>XAUUSD · 08/01/2025 a 18/12/2026 às 04h UTC · saldo inicial anual de US$ 10.000 · risco de 0,50% por operação</p>
<a href="#carteiras">Resultados</a><a href="#compras">BUY isolado</a><a href="#mes">Meses</a><a href="#metodo">Método</a></header>"""
s=pd.read_csv(OUT/'resumo.csv')
m=pd.read_csv(OUT/'mensal.csv')
d=pd.read_csv(OUT/'operacoes.csv')
train=pd.read_csv(OUT/'treinos.csv')
assert len(s)==56 and len(d)==s.n.sum() and (train.last_label_by<train.test_start).all()
labels=dict(A='A · Gen 1.4 F',B='B · Volume ≥ 1,2×',C='C · Volume ≥ 1,5×',D='D · ADX > 20',E='E · ADX > 25',F='F · Alta H1',G='G · EV ≥ 0,10R')
def sub(yr,sc,side):
    return s[(s.year==yr)&(s.scenario==sc)&(s.portfolio==side)].set_index('experiment')
def view(yr,sc,side):
    a=sub(yr,sc,side)
    rows=[]
    for code,r in a.iterrows():
        rows.append([labels[code],int(r.buys),int(r.sells),num(r.cost),span(r.net),span(r.net-a.loc['A','net']),num(r.dd_usd),num(r.dd_pct)+'%',int(r.positive_months),span(r.ex_best_month)])
    return table('Ajuste|BUY|SELL|Custo|Líquido|Δ vs. A|DD US$|DD %|Meses +|Sem melhor mês',rows)
def month_table(sc):
    a=m[(m.scenario==sc)&(m.portfolio=='Ambos')].pivot(index='month',columns='experiment',values='net').reindex(index=pd.period_range('2025-01','2026-12',freq='M').astype(str),columns=list(labels))
    return table('Mês|'+'|'.join(labels),[[month]+[span(x) if pd.notna(x) else '—' for x in row] for month,row in a.iterrows()])
def robustness(sc):
    a=m[(m.scenario==sc)&(m.portfolio=='Ambos')].pivot(index='month',columns='experiment',values='net').fillna(0)
    rows=[]
    for code in labels:
        z=a[code]
        q=z.groupby(pd.PeriodIndex(z.index,freq='M').asfreq('Q')).sum()
        rows.append([labels[code],int((z>0).sum()),int((q>0).sum()),int((z>a.A).sum()) if code!='A' else '—',str(z.idxmin()),span(z.min()),str(z.idxmax()),span(z.max())])
    return table('Ajuste|Meses + de 24|Trimestres + de 8|Meses acima de A|Pior mês|Líquido|Melhor mês|Líquido',rows)
for k,z in d.groupby(['year','scenario','portfolio','experiment']):
    yr,sc,side,code=k
    r=sub(yr,sc,side).loc[code]
    assert abs(z.net.sum()-r.net)<.001 and abs(z.cost.sum()-r.cost)<.001
    assert abs(r.net-z.groupby('month').net.sum().max()-r.ex_best_month)<.001
page+='''<section><h2>O H1 reduziu o drawdown nos dois anos</h2>
<p>A candidata F adiciona confirmação de alta em H1 à compra por rompimento da Gen 1.4. Ela reduziu as compras de 459 para 269 em 2025 e de 300 para 125 em 2026. O recuo máximo caiu de 11,04% para 8,40% e de 8,20% para 5,72%. Os custos também caíram. Em 2025, o lucro aumentou US$ 758,96. Em 2026, diminuiu US$ 112,13.</p>
<p>No cenário elevado, a carteira F teve lucro de US$ 1.058,24 em 2025 e US$ 1.655,44 em 2026. Após retirar o melhor mês de cada ano, a carteira ainda ficou positiva nos quatro cenários. Nas compras isoladas, a mesma retirada levou o resultado com custo elevado de 2026 para −US$ 49,08.</p>
<p><b>Concentração.</b> Em 2026, o trimestre de outubro a 18 de dezembro respondeu por US$ 2.183,10 dos US$ 2.639,66 líquidos com custo base. Com custo elevado, o saldo dos primeiros nove meses foi negativo. O ADX acima de 25 liderou 2026, mas reduziu o líquido de 2025 e aumentou o recuo naquele ano no cenário base.</p></section>'''
def quarters(sc):
    a=m[(m.scenario==sc)&(m.portfolio=='Ambos')].pivot(index='month',columns='experiment',values='net').fillna(0)
    return a.groupby(pd.PeriodIndex(a.index,freq='M').asfreq('Q')).sum()
q=quarters('Base')
h=quarters('Alto')
page+='<section><h2>Resultado trimestral da referência e da candidata H1</h2>'+table('Período|A · Base|F · Base|A · Elevado|F · Elevado',[[f'{i.year} · T{i.quarter}',span(q.loc[i,'A']),span(q.loc[i,'F']),span(h.loc[i,'A']),span(h.loc[i,'F'])] for i in q.index])+'</section>'
page+='''<section id="carteiras"><h2>01 · Carteira com vendas M15 + H1</h2>
<p>O código A representa a versão F da Gen 1.4 com XGBoost. Os demais códigos aplicam um único filtro adicional às compras. A coluna Δ mede o ganho ou a perda frente a A no mesmo cenário. O líquido já desconta os custos. DD é a queda máxima desde o pico, incluindo posições abertas no fechamento de cada M1.</p>'''
for year in [2025,2026]:
    page+=f'<h3>{year} · custo base</h3>'+view(year,'Base','Ambos')
    page+=f'<h3>{year} · custo elevado</h3>'+view(year,'Alto','Ambos')
page+='''<small>O cálculo sem o melhor mês subtrai o resultado daquele mês e preserva os lotes das outras operações. O DD máximo em dólares e em porcentagem pode ocorrer em datas distintas.</small></section>
<section id="compras"><h2>02 · Compras isoladas</h2>
<p>O BUY isolado parte de US$ 10.000 e ajusta o lote com o próprio saldo. O resultado difere da contribuição das compras quando elas compartilham o saldo, o limite de uma posição e o intervalo entre operações com as vendas.</p>'''
for year in [2025,2026]:
    for sc in ['Base','Alto']:
        page+=f'<details><summary>{year} · custo {sc.lower()}</summary>'+view(year,sc,'BUY')+'</details>'
page+='</section><section id="mes"><h2>03 · Distribuição do resultado da carteira</h2><p>Janeiro de 2025 e dezembro de 2026 são parciais. O capital inicial de cada ano é independente. Um traço na tabela mensal indica ausência de operações.</p>'
for sc in ['Base','Alto']:
    page+=f'<h3>Custo {sc.lower()}</h3>'+robustness(sc)+f'<details><summary>Líquido mensal · custo {sc.lower()}</summary>'+month_table(sc)+'</details>'
page+='''</section><section id="metodo"><h2>04 · Como o teste foi feito</h2>
<ul><li><b>Referência A.</b> Duas velas M5 fecham acima da máxima das 20 anteriores à primeira. O volume de ticks da vela de rompimento supera a média das 20 anteriores. O ADX de Wilder de 14 períodos sobe nessa mesma vela. O XGBoost exige expectativa positiva e pode encerrar uma posição negativa na primeira revisão entre o terceiro e o nono minuto.</li>
<li><b>B e C.</b> O volume de ticks do rompimento deve atingir pelo menos 1,2 ou 1,5 vez a média. O volume de ticks mede a atividade de cotações da Deriv.</li>
<li><b>D e E.</b> O ADX continua crescente e precisa superar 20 ou 25, respectivamente.</li>
<li><b>F.</b> O último H1 encerrado na decisão precisa fechar acima da média móvel exponencial de 21 períodos, que deve superar a de 55.</li>
<li><b>G.</b> O modelo de entrada deve estimar pelo menos +0,10R. R corresponde ao risco inicial até o stop. Esse limiar é uma estimativa do modelo.</li></ul>
<p>O SELL original exige confirmação de baixa em M15 e H1 e preserva o XGBoost de venda. O SELL tem prioridade em sinais simultâneos. O saldo e o tempo de ocupação da carteira podem mudar o lote ou o número de vendas.</p>
<p>O teste usa previsões walk-forward de oito trimestres da Gen 1.4. Foram reutilizados 32 ajustes de modelo, com o último exemplo encerrado antes do início de cada janela. Os filtros sobre o sinal foram aplicados sem refazer os treinos. Os dados começam com aquecimento em setembro de 2024. Estes anos já orientaram a escolha dos filtros. Ainda falta avaliação prospectiva.</p>
<p>Risco planejado de até 0,50% do saldo. Uma posição, volume em passos de 0,01 até 1 lote, intervalo mínimo de 15 minutos e bloqueio diário a partir de 3% de perda realizada. Compras com stop de 2 ATR e alvo de 3 ATR. Horizonte máximo de 60 minutos. Excluídas janelas incompletas e entradas próximas da virada. Prioridade do stop em caso de toque duplo.</p>
<p>Custo base com spread histórico do último minuto fechado com valor positivo e deslizamento de 0,02 por onça na entrada e em saídas a mercado ou por stop. Custo elevado com 1,5 vez o spread e deslizamento de 0,05. Os dois cenários recalculam sinais e lotes. Sem comissão adicional ou swap. A simulação intradiária M1 não reproduz ticks, trailing stop, gestão SPM e exposição entre ativos.</p></section></main></html>'''
(OUT/'Ouro-1.5.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'Ouro-1.5.zip','w',ZIP_DEFLATED) as pack:
    for name in ['Ouro-1.5.html','mensal.csv','resumo.csv','operacoes.csv','treinos.csv','filtros.csv']:pack.write(OUT/name,name)
with ZipFile(OUT/'Ouro-1.5.zip') as pack:assert pack.testzip() is None
assert page.count('<table>')==page.count('</table>')==13 and '>nan' not in page.lower()
print(len(s),len(page),(OUT/'Ouro-1.5.zip').stat().st_size)
