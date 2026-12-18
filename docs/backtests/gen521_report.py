"""Verify and render the standalone BTC review. Run after gen521 and gen521_paired."""
from pathlib import Path
from html import escape
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
import pandas as pd

D=Path(__file__).resolve().parents[3]/'quantlab-results/gen521-btc'
s=pd.read_csv(D/'summary.csv')
t=pd.read_csv(D/'trades.csv')
p=pd.read_csv(D/'paired.csv')
assert len(s)==88 and len(p)==68 and p['at'].is_unique
assert not t.duplicated(['year','scenario','delay','filters','mode','at']).any()
assert (t.risk_pct<=1.500001).all()
assert (t[t['mode'].str.startswith('R050')].risk_pct<=.500001).all()
assert (t[t['mode'].str.startswith('R075')].risk_pct<=.750001).all()
np.testing.assert_allclose(t.cost,t.spread+t.fee+t.slip-t.swap,atol=3e-8)
np.testing.assert_allclose(t.net,t.qty*t.side*(t.exit-t.entry)-t.fee+t.swap,atol=1e-7)
for r in s.itertuples():
    b=t[(t.year==r.year)&(t.scenario==r.scenario)&(t.delay==r.delay)&
        (t.filters==r.filters)&(t['mode']==r.mode)]
    assert len(b)==r.n and abs(b.net.sum()-r.net)<.00001 and abs(b.cost.sum()-r.cost)<.00001
    assert (pd.to_datetime(b['at']).values[1:]>pd.to_datetime(b.close).values[:-1]).all()
    if r.mode=='Atual' and r.filters and r.scenario=='base' and not r.delay:
        assert abs(p[p.year==r.year].Atual.sum()-r.net)<.0001
    if not r.filters and r.mode=='Atual':
        prior=pd.read_csv(D.parent/'btc-stop-20261216/summary.csv')
        check=prior.query("year==@r.year and mode=='new' and case=='base' and delay==0").iloc[0]
        assert check.n==r.n and abs(check.net-r.net)<.0051
base=t.query("filters and scenario=='base' and delay==0")
a=base[base['mode']=='Atual']
c=base[base['mode']=='R050_35']
assert len(a[a.net<=-50])==7 and not (a[a.net<=-50].updates>0).any()
assert len(c[c.net<=-50])==0
names={'Atual':'Atual · 1,50%','Lote05':'Lote máx. 0,05','R075':'Risco 0,75%','R050':'Risco 0,50%',
       'BE10_T75':'0,10R / 0,75R','BE35_T75':'0,35R / 0,75R','R075_10':'0,75% · 0,10R / 0,75R',
       'R050_10':'0,50% · 0,10R / 0,75R','R075_35':'0,75% · 0,35R / 0,75R',
       'R050_35':'0,50% · 0,35R / 0,75R','M15':'Anterior · M15'}
def fmt(x):
    return f'{x:,.2f}'.replace(',','@').replace('.',',').replace('@','.')
def table(cols,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in cols.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr'+(' class="focus"' if row[0]==names['R050_35'] else '')+'>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def compare(df):
    return table('Regra|N|BUY|Custos|Líquido|DD US$|DD %|Pior|Perdas ≥ 50|Sem 5 maiores ganhos',
        [(names[r.mode],r.n,r.buy,fmt(r.cost),fmt(r.net),fmt(r.dd),fmt(r.dd_pct),fmt(r.worst),
          r.lost50,fmt(r.without_best)) for r in df.itertuples()])
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Oracle Pro · BTC 5.21</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eff3f8;color:#162741}
main{max-width:1160px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #d5dfea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:90ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}.focus{background:#d8f6ee;font-weight:650}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}tr:hover{background:#fff1cd}</style><main>
<header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.21 &nbsp; / &nbsp; BTCUSD</small>
<h1>Quanto custa proteger o lucro cedo?</h1>
<p>Simulação histórica da Deriv com US$ 10 mil no início de cada ano. A demo permaneceu inalterada. Valores financeiros em US$.</p></header>
<section><h2>Reduzir o lote pelo risco e dar espaço ao movimento</h2>
<p>Na versão atual, 7 das 9 perdas atingiram US$ 50 ou mais. Nenhuma das sete teve o stop movido. O ganho médio de US$ 13,84 foi pequeno frente à perda média de US$ 56,45.</p>
<p>Com risco de 0,50%, breakeven em 0,35R e trailing em 0,75R, houve 17 perdas em 66 operações. A perda média caiu para US$ 35,60 e o ganho médio subiu para US$ 31,45. O drawdown aumentou nos dois anos. A candidata merece validação em simulação paralela.</p>
<p><b>Dependência dos grandes ganhos.</b> Somando os anos independentes, a candidata fez US$ 244,14 líquidos. Excluindo as cinco melhores operações do conjunto, o saldo cai para −US$ 49,86. Este diagnóstico mantém as demais operações fixas.</p></section>
<section><h2>A venda da demo de 16/12/2026</h2>
<p>Entrada em 42.847,900 com 0,10 lote e stop em 43.912,935. Risco inicial de US$ 106,50. Saída em 43.915,828, com perda de US$ 106,79. O melhor preço de recompra foi 42.492,436, com lucro flutuante de US$ 35,55 (0,334R).</p>
<p>O stop antigo precisava de 0,50R em M15. Com 99.663 cotações e a proteção atual, dez simulações com revisões a cada 10 segundos e latência de 300 ms renderam entre US$ 11,73 e 12,07. O filtro Bull vs Bear reconstruído teria ficado fora (4 pontos para compra e 1 para venda). A candidata de 0,35R também não teria ativado o breakeven se a entrada fosse forçada.</p></section>
<section><h2>Como ler as tabelas</h2>
<p>R é a distância inicial ao stop. Nos pares de números em R, o primeiro aciona o breakeven e o segundo ativa o trailing com distância de meio ATR H1 fechado. Esta proteção inclui custos explícitos estimados. A regra atual move o stop em 0,10R e inicia o trailing em 0,15R. As linhas de lote ou risco isolado mantêm essa saída. A regra M15 é a anterior.</p>
<p>Os percentuais limitam o risco planejado, sem garantia de execução no stop. O teto de volume é 0,10, salvo indicação contrária. O lote é arredondado para baixo em passos de 0,01, com exposição nominal de até 50% do saldo e reduções do modelo. DD mede a queda máxima desde o pico, incluindo a posição aberta nas amostras de 10 segundos.</p></section>"""
for year in [2025,2026]:
    df=s[s.year==year]
    page+=f'<section><h2>{year} · cenário principal com filtros</h2>'+compare(df.query("filters and scenario=='base' and delay==0"))+'</section>'
    for title,rows in [('Custos elevados',df.query("scenario=='stress'")),('Atraso de 10 segundos',df.query('delay==10')),
                       ('Sem os filtros adicionais do Oracle 2.0',df[~df.filters])]:
        page+=f'<details><summary>{year} · {title}</summary>'+compare(rows)+'</details>'
page+='<section><h2>Mesmas entradas e mesmos lotes da regra atual</h2><p>Somente a saída varia. O resultado abaixo não reinveste diferenças de saldo nem abre outras posições em vagas liberadas. A segunda linha de cada ano remove entradas com intervalos acima de 60 segundos em qualquer uma das quatro saídas.</p>'
pairs=[]
for y,f in p.groupby('year'):
    for desc,b in [('Todas',f),('Sem lacunas longas',f[f.filter(like='_gap').max(axis=1)<=60])]:
        pairs.append([str(y)+' · '+desc,len(b),*[fmt(b[k].sum()) for k in ['Atual','T10','T35','M15']]])
page+=table('Recorte|N|Atual|0,10R / 0,75R|0,35R / 0,75R|Anterior M15',pairs)+'</section>'
page+='<section><h2>Perdas de US$ 50 ou mais na regra atual</h2>'+table('Entrada UTC|Lote|Risco|Melhor saldo aberto¹|Ajustes de SL|Líquido',[
    [r.at[:16],fmt(r.qty),fmt(r.risk),fmt(r.peak),r.updates,fmt(r.net)] for r in a.nsmallest(7,'net').itertuples()])+'<small>¹ Estimativa na primeira cotação de cada intervalo de dez segundos, com piso em zero.</small></section>'
page+="""<section><h2>Método e limites</h2><ul>
<li>2025 e 2026 até 16/12 às 23h UTC, com reinício anual. Sinais Gen F históricos por janelas de treino sucessivas. A série de 2026 não produziu compras elegíveis. Os períodos já foram estudados e não constituem validação independente.</li>
<li>318 sinais e 37.272.817 ticks agrupados em 808.276 intervalos de 10 segundos nas janelas dos sinais. Uma entrada em 2026 foi descartada por falta de cotação dentro dos cinco minutos. Em caso de toque de stop e alvo no mesmo intervalo, o stop tem prioridade. Há lacunas e não se observa o caminho completo dentro de cada intervalo.</li>
<li>Reconstituição isolada do BTC com Bull vs Bear em velas fechadas, Head Trader com histórico móvel de 30 dias e limites de risco da estratégia. Uma posição BTC por vez devido à regra do dólar e ao bloqueio de posições opostas. Sem conflitos de outros ativos, interrupções do serviço ou bloqueios globais da conta. O cenário sem filtros mantém uma posição por vez.</li>
<li>Spread observado entre bid e ask, swap estimado com as taxas arquivadas, comissão zero no cenário base e deslizamento de 0,002 por BTC por execução a mercado. Os custos já estão no líquido. O spread é atribuído pela média dos dois extremos da operação. No estresse, spread mínimo de 25, deslizamento de 2 por execução a mercado e taxa adicional de 6 por BTC por operação completa. O spread também pode alterar os sinais aceitos.</li>
<li>O teste de atraso desloca a entrada dez segundos. As comparações com filtros refazem o histórico e o tamanho das posições para cada regra. Mudanças no número de entradas são esperadas. Resultados não garantem desempenho futuro.</li>
</ul></section></main></html>"""
(D/'BTC-Gen-521.html').write_text(page,encoding='utf8')
with ZipFile(D/'BTC-Gen-521.zip','w',ZIP_DEFLATED) as z:
    for name in ['BTC-Gen-521.html','summary.csv','trades.csv','paired.csv']:
        z.write(D/name,name)
print('Verified',len(s),'runs',len(t),'trades',len(p),'pairs')
