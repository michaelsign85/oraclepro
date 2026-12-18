"""Reconcile 5.25 with 5.24 and package a self-contained BTC review."""
from gen525 import OUT,PRIOR,RISKS,ARMS,pd,np
from zipfile import ZipFile,ZIP_DEFLATED
import json

def read(name):
    return pd.read_csv(OUT/(name+'.csv'))

a,m,t,f=map(read,['annual','monthly','trades','features'])
assert len(a)==160 and not a.tag.duplicated().any()
assert not t.duplicated(['tag','at']).any() and not m.duplicated(['tag','month']).any()
assert ((a.streak>=a.strict)&(a.max_days>=a.dd_days-1e-6)).all()
assert (pd.to_datetime(t['at'])>=pd.to_datetime(t.day_end)).all()
np.testing.assert_allclose(t.net,t.side*(t.exit-t.entry)*t.qty+t.swap-t.fee,atol=2e-7)
np.testing.assert_allclose(t.cost,t.spread+t.slip+t.fee-t.swap,atol=2e-7)
assert (t.risk_pct<=t.ceiling+1e-6).all()
assert not ((t.arm=='daily')&(t.regime=='up')).any()
assert not ((t.arm=='reverse4')&(t.regime=='up')&~t.reversal).any()
assert not ((t.arm=='block30')&t.strong).any()
assert not ((t.arm=='reduce30')&t.strong&(t.ceiling!=.25)).any()
assert (t.strong==(t.ret30>=10)).all()
adaptive=t[t.arm=='adaptive']
assert (adaptive.ceiling==adaptive.regime.map(dict(up=.25,down=.75,mixed=.50))).all()
old=pd.read_csv(PRIOR/'trades.csv')
assert len(old)==len(t[t.arm=='control'])
for r in a.itertuples():
    g=t[t.tag==r.tag]
    assert len(g)==r.n and abs(g.net.sum()-r.net)<1e-5 and abs(g.cost.sum()-r.cost)<1e-5
    assert (pd.to_datetime(g['at']).values[1:]>pd.to_datetime(g.close).values[:-1]).all()
    assert r.n+sum(json.loads(r.blocks).values())+r.excluded==r.signals
    assert r.recovered==pd.notna(r.recovery)
    if r.arm=='control':
        d=old[old.tag==r.tag[:-8]]
        assert d['at'].tolist()==g['at'].tolist() and d.close.tolist()==g.close.tolist()
        np.testing.assert_allclose(d[['net','cost','qty']],g[['net','cost','qty']],atol=1e-7)
print('Checked',len(a),'runs,',len(t),'trades and',len(old),'archived trades')
labels=dict(zip(RISKS,['0,50%','0,75%','1,00%']))
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'


names={'control':'Gen 5.24','daily':'Bloqueio D1','reduce30':'Alta 30d · reduzir','block30':'Alta 30d · bloquear',
       'reverse4':'Confirmação H4','adaptive':'Risco adaptativo'}

def dur(x,done):
    return num(x,1)+('' if done else ' *')
def compare(df):
    return table('Regra|N|Custos|Líquido|Δ líquido|DD US$|DD %|Recup. DD (dias)|Fundo até pico (dias)|Maior período (dias)|Meses positivos|Pior perda',[
        [names[x.arm],x.n,num(x.cost),span(x.net),span(x.delta_net),num(x.dd),num(x.dd_pct),
         dur(x.dd_days,x.recovered),dur(x.trough_days,x.recovered),dur(x.max_days,not x.longest_open),
         x.positive_months,num(x.worst)] for x in df.itertuples()])
def months(df):
    rows=[]
    for k,g in df.groupby('month'):
        v=g.set_index('arm').net
        rows.append([k+(' †' if g.iloc[0].partial else ''),span(g.iloc[0].btc),*[span(v[x]) for x in ARMS]])
    return table('Mês UTC|BTC %|'+'|'.join(names.values()),rows)
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.25</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.25 &nbsp; / &nbsp; BTCUSD</small>
<h1>Quando vale a pena evitar uma venda?</h1>
<p>US$ 10 mil por ano · SELL da Gen 5.24 · Bull vs Bear consultivo · Deriv · sem alteração na demo</p>
<nav><a href="#m">Meses</a> <a href="#altas">Altas fortes</a> <a href="#stress">Custos elevados</a> <a href="#method">Método</a></nav></header>"""

main=a.query("interval=='10s' and scenario=='base' and mode=='R075_35'")
annual=m.query("interval=='10s' and scenario=='base' and mode=='R075_35'")
sums=[]
for arm in ARMS:
    g=main[main.arm==arm]
    h=annual[annual.arm==arm]
    hot=h[h.strong] if 'strong' in h else h[(h.btc>=10)&~h.partial]
    stress=a.query("interval=='10s' and scenario=='stress' and mode=='R075_35' and arm==@arm")
    sums.append(dict(arm=arm,n=g.n.sum(),cost=g.cost.sum(),net=g.net.sum(),delta=g.delta_net.sum(),
                     dd_pct=g.dd_pct.max(),longest=g.max_days.max(),hot=hot.net.sum(),prior30=g.bull_net.sum(),
                     positives=g.positive_months.sum(),stress=stress.net.sum(),worst=g.worst.min()))
combined=pd.DataFrame(sums)
combined.to_csv(OUT/'combined.csv',index=False)
print(combined.round(2).to_string(index=False))
tr=t.query("mode=='R075_35' and interval=='10s' and scenario=='base'")
paired=tr[tr.arm=='control'].merge(tr[tr.arm=='reduce30'],on='at',
        suffixes=('_base','_reduced'),validate='one_to_one')
paired['change']=paired.net_reduced-paired.net_base
assert len(paired)==218 and paired.strong_base.sum()==13
assert paired.loc[~paired.strong_base,'change'].abs().max()<.00001
assert abs(paired.change.sum()-combined.loc[combined.arm=='reduce30','delta'].iloc[0])<.00001
changes=paired[paired.strong_base][['at','ret30_base','qty_base','qty_reduced','net_base','net_reduced','change']]
changes.to_csv(OUT/'paired.csv',index=False)
page+="""<section><h2>O resultado dependeu de uma venda</h2>
<p>Na série de 10 segundos, reduzir o teto de 0,75% para 0,25% após uma alta de 10% em 30 dias melhorou o saldo líquido em US$ 42,59. Em 30/05/2025, o lote menor evitou US$ 40,37 de perda simulada. Retirando esse par de operações e mantendo as demais fixas, a vantagem cai para US$ 2,23.</p>
<p>A maior queda anual caiu de 2,77% para 2,67%, mas a recuperação de 2025 levou cerca de 250 dias nas duas versões. O controle M15 melhorou em 2024 e perdeu para a referência em 2025 e 2026. A amostra ainda não sustenta substituir a Gen 5.24.</p></section>"""
page+='<details><summary>As 13 entradas com risco reduzido · 2025 e 2026</summary>'+table(
    'Entrada UTC|BTC 30 dias %|Lote base|Lote menor|Base US$|Reduzido US$|Diferença US$',
    [[x.at[:16],num(x.ret30_base),num(x.qty_base),num(x.qty_reduced),span(x.net_base),span(x.net_reduced),span(x.change)]
     for x in changes.itertuples()])+'</details>'
page+='<section><h2>Resumo com referência de 0,75%</h2><p>Valores em US$ líquidos de custos. Somamos dois anos independentes, com reinício anual. DD e tempo abaixo do pico mostram o maior valor anual. A coluna de estresse já inclui todos os custos do cenário adverso.</p>'
page+=table('Regra|Vendas|Custos|Líquido|Δ líquido|DD %|Máx. dias|Meses positivos|Meses de alta US$|Estresse US$',[
 [names[x.arm],x.n,num(x.cost),span(x.net),span(x.delta),num(x.dd_pct),num(x.longest,1),x.positives,span(x.hot),span(x.stress)]
 for x in combined.itertuples()])+'</section>'
page+="""<section><h2>Execução a cada 10 segundos</h2>
<p>Recup. DD mede a duração da maior queda percentual, desde a primeira observação abaixo do pico até recuperar esse valor. O intervalo do fundo até o pico começa no mínimo dessa queda. O maior período abaixo de um pico pode ocorrer em outra sequência. * Indica um período sem recuperação no corte, com duração mínima observada.</p>"""
for year in [2025,2026]:
    page+=f'<h3>{year} · referência de 0,75%</h3>'+compare(main[main.year==year])
page+='</section><section id="m"><h2>Resultado mensal · referência de 0,75%</h2><p>Por fechamento, já com custos. † Período parcial. BTC % mede a variação do ativo no mês e não é usado na entrada.</p>'+months(annual)+'</section>'
page+='<section id="altas"><h2>Alta forte · dois recortes distintos</h2><p>Primeiro, meses completos em que o BTC subiu pelo menos 10%, conhecidos só ao fim do mês.</p>'+months(annual[(annual.btc>=10)&~annual.partial])
page+='<p>Segundo, vendas que começaram depois de uma alta de pelo menos 10% nos 30 dias anteriores. Essa condição já era conhecida ao abrir a posição. A tabela inclui o controle M15 de 2024 separadamente.</p>'
page+=table('Ano|Execução|Regra|N com alta prévia|Líquido US$|N em tendência D1 de alta|Líquido D1 US$',[
  [x.year,x.interval,names[x.arm],x.bull_n,span(x.bull_net),x.up_n,span(x.up_net)] for x in a.query("mode=='R075_35' and scenario=='base' and (interval=='10s' or year==2024)").itertuples()])+'</section>'
page+='<section id="stress"><h2>Sensibilidade aos custos, frequência e teto de risco</h2><p>A versão adaptativa usa tetos próprios e aparece apenas na referência de 0,75%. A versão de 2024 só tem cobertura M15. Não some os resultados de M15 aos de 10 segundos.</p>'
for step in ['10s','M15']:
    for case,title in [('base','Custos base'),('stress','Custos elevados')]:
        for mode,desc in labels.items():
            if step=='10s' and case=='base' and mode=='R075_35':
                continue
            page+=f'<details><summary>{step} · {title} · {desc}</summary>'
            for year,part in a[(a.interval==step)&(a.scenario==case)&(a['mode']==mode)].groupby('year'):
                page+=f'<h3>{year}</h3>'+compare(part)
            page+='</details>'
page+='</section>'
page+="""<section id="method"><h2>Regras isoladas e limites</h2>
<ul><li>Base Gen 5.24 com rompimento H1, SELL, uma posição por vez, Bull vs Bear consultivo, Head Trader, Strategy Killer e controles de risco do BTC. O estudo exclui as posições de ouro e Forex.</li>
<li>D1 forte exige fechamento acima da EMA20, EMA20 acima da EMA50 e EMA20 maior do que cinco dias antes. A baixa forte usa o inverso. O bloqueio diário recusa vendas em alta forte.</li>
<li>Alta de 30 dias usa dois fechamentos H1 separados por 720 horas. Ao atingir 10%, uma variante limita o risco a 0,25% e a outra bloqueia a entrada.</li>
<li>A confirmação H4 só restringe vendas contra uma alta D1 forte. Para vender, a última H4 fechada precisa ser baixista e fechar abaixo da mínima da H4 anterior. Havendo lacuna na confirmação, a entrada contra a alta é vetada.</li>
<li>Risco adaptativo sem veto adicional. Teto de 0,25% em alta forte, 0,50% no regime misto e 0,75% em baixa forte. Os filtros são testados separadamente. Todas as velas são fechadas e alinhadas em UTC.</li>
<li>SL inicial de 2 ATR e alvo de 3 ATR. Breakeven em 0,35R e trailing em 0,75R a meio ATR H1. Exposição até 50%, lote de até 0,10 em passos de 0,01. Os percentuais são limites planejados. A perda pode ser maior com custos ou saltos de preço.</li>
<li>01/01/2025 a 14/12/2026 inclusive na base de 10 segundos. O controle M15 começa em 08/02/2024. Os anos reiniciam com US$ 10 mil. A série de 10 segundos cobre as janelas dos sinais e possui lacunas. O DD considera posições abertas nas amostras disponíveis.</li>
<li>Spread observado em 10 segundos ou da vela anterior em M15, swap estimado, comissão base zero e deslizamento de 0,002 por BTC por execução a mercado. No estresse o spread mínimo sobe para 25, o deslizamento para 2 e a taxa adicional para 6 por BTC por operação completa. Os períodos já foram usados em desenvolvimento. Os resultados são históricos.</li></ul></section></main></html>"""
(OUT/'BTC-Gen-525.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'BTC-Gen-525.zip','w',ZIP_DEFLATED) as z:
    for name in ['BTC-Gen-525.html','combined.csv','annual.csv','monthly.csv','trades.csv','features.csv','paired.csv']:
        z.write(OUT/name,name)
with ZipFile(OUT/'BTC-Gen-525.zip') as z:
    assert z.testzip() is None
print('Report ready',len(page))
