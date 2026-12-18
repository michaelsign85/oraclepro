"""Build and verify the local, self-contained Gen 5.20 report."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from html import escape
import pandas as pd
import numpy as np

out=Path(__file__).resolve().parents[3]/'quantlab-results/gen520-btc'
s=pd.read_csv(out/'summary.csv')
t=pd.read_csv(out/'trades.csv')
p=pd.read_csv(out/'paired.csv')
prev=pd.read_csv(out.parent/'gen519-btc/trades.csv')
labels={'A':'A · M15','BE35_T75':'0,35R / 0,75R','BE35_T100':'0,35R / 1R',
        'BE50_T75':'0,50R / 0,75R','BE50_T100':'0,50R / 1R',
        'BE35':'BE 0,35R','BE50':'BE 0,50R','T75':'Trailing 0,75R','T100':'Trailing 1R'}
main=list(labels)[:5]
assert len(s)==38 and len(p)==228 and p['at'].is_unique
def baseline(table):
    return table[table['mode']=='A'][prev.columns].sort_values(['year','case','delay','at']).reset_index(drop=True)
pd.testing.assert_frame_equal(baseline(t),baseline(prev),check_exact=True)
np.testing.assert_allclose(t.net,t.side*(t.exit-t.entry)*t.qty+t.swap-t.fee,atol=2e-8)
for row in s.itertuples():
    f=t[(t.year==row.year)&(t['mode']==row.mode)&(t.case==row.case)&(t.delay==row.delay)]
    assert len(f)==row.n and abs(f.net.sum()-row.net)<.0051 and abs(f.cost.sum()-row.cost)<.0051
    assert (f.risk<=f.balance*f.risk_rate+1e-6).all()

base=s[(s.case=='base')&(s.delay==0)&s['mode'].isin(main)]
stress=s[s.case=='stress']
delay=s[s.delay==10]
single=s[~s['mode'].isin(main)]
clean=p[p.filter(regex='_gap$').max(axis=1)<=60]

def fmt(x):
    return f'{x:,.2f}'.translate(str.maketrans(',.','.,')).replace('-','−')

def pct(x):
    # Display half-up rounding on the archived three-decimal percentages.
    from decimal import Decimal,ROUND_HALF_UP
    return str(Decimal(str(x)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)).replace('.',',')+'%'

def table(header,rows):
    return ('<div class="wrap"><table><thead><tr>'+''.join('<th>'+escape(h)+'</th>' for h in header.split('|'))+
            '</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in r)+'</tr>' for r in rows)+
            '</tbody></table></div>')

def annual(df):
    return table('Ano|Gestão|BUY / SELL|Custos|Líquido|DD em US$|DD em %|Fator de lucro',
                 [(r.year,labels[r.mode],f'{r.buy} / {r.n-r.buy}',fmt(r.cost),'<b>'+fmt(r.net)+'</b>',
                   fmt(r.dd),pct(r.dd_pct),fmt(r.pf)) for r in df.itertuples()])

def total(df,k):
    return df[df['mode']==k].net.sum()

summary=[]
for k in main:
    b=base[base['mode']==k]
    val=total(base,k)
    bar=f'<div class="bar" style="--w:{100*val/total(base,"A"):.2f}%">{fmt(val)}</div>'
    summary.append((labels[k],bar,fmt(b.cost.sum()),pct(b.dd_pct.max()),fmt(total(stress,k)),fmt(total(delay,k))))
effect=[]
for y in (2025,2026):
    a=p[p.year==y]
    c=clean[clean.year==y]
    for k in main:
        diff=a[k]-a.A
        effect.append((y,labels[k],fmt(a[k].sum()),fmt(diff[a.A>=.005].sum()),fmt(diff[a.A<.005].sum()),
                       fmt(total(base[base.year==y],k)-a[k].sum()),len(c),fmt(c[k].sum())))
costs=[(r.year,labels[r.mode],fmt(r.spread),fmt(-r.swap),fmt(r.slip),fmt(r.fee),fmt(r.cost))
       for r in base.itertuples()]

page="""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · Gestão de stops | QuantLab 5.20</title><style>
*{box-sizing:border-box}body{margin:0;background:#f2f5f8;color:#142c43;font:16px/1.55 system-ui,sans-serif}
main{max-width:1140px;margin:auto;padding:28px}header{background:#112b42;color:white;padding:32px;border-radius:16px}
h1{font-size:clamp(26px,4vw,40px);line-height:1.18;margin:12px 0}small{color:#8ce1d4;letter-spacing:1.6px}
h2{font-size:21px;margin:0 0 10px}section{background:white;margin:18px 0;padding:24px;border-radius:14px}
p,li{max-width:94ch}li{margin-bottom:9px}.wrap{overflow:auto;margin:14px 0}
table{width:100%;border-collapse:collapse;font:14px/1.6 system-ui;font-variant-numeric:tabular-nums;white-space:nowrap}
th,td{text-align:right;padding:8px;border-bottom:1px solid #e4ebf1}td:first-child,th:first-child,td:nth-child(2),th:nth-child(2){text-align:left}
th{background:#eff4f7;color:#435c71;font-size:13px}tbody tr:hover{background:#eff9f6}b,a{color:#096e62}
.bar{background:linear-gradient(90deg,#bcebe1 var(--w),transparent var(--w));min-width:140px;font-weight:bold;padding:3px 8px}
nav{display:flex;gap:20px;flex-wrap:wrap;margin:18px 0;font-size:14px}a{text-underline-offset:4px}
@media(max-width:660px){main{padding:10px}header,section{padding:16px}}
@media print{main,section,header{padding:6px;margin:0}header,small,body{color:black;background:white}table{break-inside:avoid}th,td{font-size:10px;padding:4px}.wrap{overflow:visible}nav{display:none}h2{break-after:avoid}}
</style></head><body><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.20 &nbsp; / &nbsp; BTCUSD</small>
<h1>Breakeven e trailing adaptativo</h1>
<p>A gestão original em M15 teve o maior lucro somando os dois períodos. A combinação de 0,35R com 0,75R teve a menor queda máxima em ambos.</p>
Deriv · 2025 e 2026 até 16 de dezembro às 19h de Manaus · Valores em US$</header>
<nav><a href="#anos">Resultados anuais</a><a href="#saidas">Efeito das saídas</a><a href="#custos">Custos</a><a href="#controles">Testes isolados</a><a href="#metodo">Método</a></nav>
<section><h2>Resultado dos dois períodos</h2>
<p>Nos pares de valores, o primeiro ativa o breakeven e o segundo ativa o trailing. R é a distância da entrada ao stop inicial. Cada ano começou com US$ 10.000. Os lucros abaixo somam os dois testes, sem reinvestimento de um ano para o outro.</p>"""
page+=table('Gestão|Líquido|Custos|Pior DD anual|Líquido com custos altos|Líquido com atraso de 10 s',summary)
page+="""<p>Em relação à versão A, 0,35R / 0,75R reduziu o pior drawdown anual em 1,18 ponto percentual e rendeu US$ 708,43 a menos. Entre as quatro combinações, 0,35R / 1R preservou mais lucro no cenário base e com custos altos.</p>
<p>Com o atraso de 10 segundos, a melhor combinação passou a ser 0,35R / 0,75R. A continuou à frente na soma dos dois períodos nos três cenários.</p></section>
<section id="anos"><h2>Resultados anuais com custos descontados</h2>"""+annual(base)+"""
<p>O drawdown (DD) mede a maior queda desde um pico do patrimônio e inclui o resultado das posições abertas. Os máximos em dólares e em percentual podem ocorrer em momentos diferentes. Todas as operações de 2026 foram vendas.</p></section>
<section id="saidas"><h2>Quanto veio da mudança de stop?</h2>
<p>Repeti as 228 entradas da versão A com os mesmos lotes para isolar as saídas. As variações mostram o efeito nas operações vencedoras de A e nas demais. A coluna “Carteira” mede quanto o resultado muda ao permitir entradas, exposição e tamanho das posições próprios de cada versão.</p>"""
page+=table('Ano|Gestão|Líquido fixo|Δ vencedoras|Δ demais|Carteira|N sem lacunas¹|Líquido¹',effect)
page+="""<p>Em 2026, 0,50R / 1R superou A por US$ 132,56 no teste da carteira. Com as mesmas entradas e lotes, ficou US$ 59,01 atrás. O restante, US$ 191,57, veio da mudança na carteira.</p>
<p>¹ Excluí para todas as versões qualquer entrada em que alguma delas teve intervalo entre cotações acima de 60 segundos. Restaram 150 operações. Nesse subconjunto, 0,50R / 1R supera A em 2026. O diagnóstico é sensível à cobertura dos dados.</p></section>
<section id="custos"><h2>Custos estimados por ano</h2>"""+table('Ano|Gestão|Spread|Swap|Deslizamento|Comissão|Total',costs)+"""
<p>O preço de execução usa o bid e o ask observados. O custo atribuído ao spread usa a média dos spreads de entrada e saída. Modelei swap anual de −17,59% nos dois sentidos, base 360, às 22h UTC, triplo às segundas. O deslizamento foi de US$ 0,002 por BTC em cada execução, exceto na saída pelo alvo. A comissão foi zero. Os componentes podem diferir do total em um centavo por arredondamento.</p>
<h2>Cenário de custos altos</h2><p>Spread mínimo de US$ 25, deslizamento de US$ 2 por BTC por execução, exceto no alvo, e comissão hipotética de US$ 6 por BTC na ida e volta.</p>"""+annual(stress)+"""
<h2>Entrada atrasada 10 segundos com custos normais</h2>"""+annual(delay)+"""</section>
<section id="controles"><h2>Breakeven e trailing testados isoladamente</h2>
<p>Em cada teste, somente a proteção indicada ficou ativa além do stop inicial, do alvo, dos prazos e da saída por deterioração das compras.</p>"""+annual(single)+"""</section>
<section id="metodo"><h2>Como o teste foi feito</h2><ul>
<li>A usa as regras da Gen 5.19 no fechamento M15. A partir de 0,50R protege a entrada nas compras e acompanha as vendas a 0,25R de distância. Conferi cada operação de A com o extrato anterior nos três cenários.</li>
<li>As novas regras verificam o preço executável a cada 10 segundos. O breakeven tenta cobrir o deslizamento de saída, a comissão e o swap negativo acumulado. Saltos de preço ainda podem gerar perdas.</li>
<li>O trailing acompanha a melhor cotação observada nas verificações. A distância é metade do ATR de 14 velas H1 fechadas, respeitando o mínimo de US$ 20 de distância no preço do BTC. O stop nunca recua. Mantive o mesmo sinal, alvo, limite de 24 horas nas compras e 12 nas vendas, risco de até 1,5% e até duas posições.</li>
<li>As janelas dos sinais da estratégia F contêm 37.272.817 ticks da Deriv em 808.276 intervalos de 10 segundos. Dos 318 sinais, 317 tinham cotação nos primeiros cinco minutos. As decisões usam a primeira cotação de cada intervalo. Se stop e alvo aparecem juntos, o stop tem prioridade. O drawdown pode omitir oscilações internas ao intervalo.</li>
<li>Os dados foram reutilizados de pesquisas anteriores. O resultado é histórico e precisa de validação em período novo. As compras de 2026 permanecem sem amostra.</li></ul>
<nav><a href="summary.csv">38 testes</a><a href="trades.csv">Extrato completo</a><a href="paired.csv">228 entradas fixas</a></nav></section></main></body></html>"""
assert page.count('<table>')==page.count('</table>')==7 and len(clean)==150
(out/'relatorio.html').write_text(page,encoding='utf-8')
with ZipFile(out/'BTC-Gen520.zip','w',compression=ZIP_DEFLATED) as z:
    for name in ('relatorio.html','summary.csv','trades.csv','paired.csv'):
        z.write(out/name,name)
with ZipFile(out/'BTC-Gen520.zip') as z:
    assert z.testzip() is None
print('Verified',len(s),'runs,',len(t),'trade records and',len(p),'paired entries')
