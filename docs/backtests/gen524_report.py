"""Standalone BTC 5.24 report and data bundle, no external scripts."""
from gen524_stats import pd,np,OUT,RISKS
from html import escape
from zipfile import ZipFile,ZIP_DEFLATED

def read(name):
    return pd.read_csv(OUT/(name+'.csv'))

a,m,r,c=map(read,['annual','monthly','regimes','monte'])
assert len(a)==30 and len(c)==12 and c.n.sum()==120000
assert not a.tag.duplicated().any() and not m.duplicated(['month','mode','scenario','interval']).any()
assert ((c.dd_p95>=c.dd_p50)&(c.dd_p99>=c.dd_p95)).all()
assert ((a.streak>=a.strict)&(a.max_days>=a.dd_days-1e-6)).all()
assert (a.n==a.wins+a.losses+a.flat).all()
labels=dict(zip(RISKS,['0,50%','0,75%','1,00%']))
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def overview(d):
    return table('Ano|Risco|Vendas|Custos|Líquido|DD US$|DD %|Pior perda|Perdas seguidas|Recup. DD (dias)|Maior período (dias)|Meses positivos',
       [[x.year,labels[x.mode],x.n,num(x.cost),span(x.net),num(x.dd),num(x.dd_pct),num(x.worst),x.streak,
         num(x.dd_days,1)+('' if x.recovered else ' *'),num(x.max_days,1)+(' *' if x.longest_open else ''),
         str(x.positive_months)+(' / 11' if x.year==2024 else ' / 12')] for x in d.itertuples()])
def monthly(d):
    out=[]
    for month,g in d.groupby('month'):
        assert len(g)==3
        base=g.iloc[0]
        row=[month+(' †' if base.partial else ''),span(base.btc)]
        for k in RISKS:
            tr=g[g['mode']==k].iloc[0]
            row+=[span(tr.net),num(tr.dd_pct)]
        out.append(row)
    return table('Mês UTC|BTC %|0,50% · US$|DD %|0,75% · US$|DD %|1,00% · US$|DD %',out)
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.24</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.24 &nbsp; / &nbsp; BTCUSD</small>
<h1>Até onde aumentar o risco nas vendas?</h1>
<p>US$ 10 mil por ano · SELL da Gen 5.23 · Bull vs Bear consultivo · Deriv · sem alteração na demo</p>
<nav><a href="#m">Meses</a> <a href="#altas">Altas fortes</a> <a href="#mc">Monte Carlo</a> <a href="#method">Método</a></nav></header>"""
page+="""
<section><h2>Decisão para a próxima validação</h2>
<p>Entre os três tetos, 0,50% preservou mais meses positivos e limitou melhor o drawdown. A carteira com 0,75% somou US$ 1.955,30 líquidos nos dois anos independentes. Elevar o teto a 1% acrescentou US$ 289,31, com maior drawdown e menos meses positivos. As três carteiras passaram cerca de 250 dias abaixo do pico em 2025.</p>
<p>Nos quatro meses completos com alta de pelo menos 10% na janela principal, as 20 vendas encerradas perderam US$ 39,74, US$ 101,57 e US$ 108,08 respectivamente. No controle M15 de 2024, o BTC subiu 111,05% no intervalo disponível. A maior queda nas três carteiras ainda estava em aberto no fim daquele ano.</p>
<p>Em 2026, junho respondeu por US$ 605,12 dos US$ 978,76 de lucro anual parcial com o teto de 0,75%. Observe essa concentração antes de comparar o resultado médio dos meses.</p></section>"""
def chart(year):
    curves=np.load(OUT/'paths.npz')
    series={}
    for risk in RISKS:
        tag=f'{year}_10s_base_{risk}'
        ts=curves[tag+'_time']
        v=curves[tag+'_equity']
        bounds=np.arange(ts[0],pd.Timestamp('2026-12-15' if year==2026 else '2026-01-01',tz='UTC').timestamp()+1,86400)
        vals=v[np.maximum(0,ts.searchsorted(bounds)-1)]-10000
        series[risk]=vals
    low=200*np.floor(min(map(min,series.values()))/200)
    high=200*np.ceil(max(map(max,series.values()))/200)
    x=lambda i:72+790*i/365
    y=lambda net:235-212*(net-low)/(high-low)
    colors=['#0e8066','#2252be','#b7530b']
    svg=f'<h3>{year} · resultado acumulado em US$</h3><svg viewBox="0 0 910 302" role="img" aria-label="Resultados diários das três estratégias em {year}" style="width:100%;max-width:960px;font:14px system-ui">'
    for level in np.arange(low,high+1,200):
        svg+=f'<text x="60" y="{y(level)+5}" text-anchor="end">{int(level)}</text><path stroke="#d8e2ec" d="M72 {y(level)}H862"/>'
    for i,name in enumerate('Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez'.split()):
        d=pd.Timestamp(year=year,month=i+1,day=1).dayofyear-1
        svg+=f'<text x="{x(d)}" y="258">{name}</text>'
    for idx,(risk,vals) in enumerate(series.items()):
        points=' '.join(f'{x(i):.1f},{y(val):.1f}' for i,val in enumerate(vals))
        color=colors[idx]
        svg+=f'<polyline fill="none" stroke="{color}" stroke-width="2.3" points="{points}"/><text x="{240+idx*166}" y="289" fill="{color}" font-weight="700">● {labels[risk]}</text>'
    return svg+'</svg>'
page+='<section><h2>Como o saldo evoluiu</h2><p>Patrimônio no fim de cada dia, descontado o capital inicial. Os dois anos começam separadamente. A medição do drawdown inclui as observações dentro de cada dia.</p>'+chart(2025)+chart(2026)+'</section>'
ten=a[a.interval=='10s']
page+='<section><h2>Vendas com revisão de stop a cada 10 segundos</h2>'+overview(ten[ten.scenario=='base'])
page+="""<p>O drawdown (DD) mede a maior queda a partir do pico de patrimônio, incluindo posições abertas. A recuperação da maior queda começa na primeira leitura abaixo do pico e termina quando o patrimônio o recupera. O maior período mede qualquer sequência abaixo do pico. Um asterisco indica uma recuperação ainda em aberto no corte.</p>
<p>Uma saída neutra preserva a sequência de perdas do Risk Wall. O CSV anual inclui também a contagem estrita, na qual uma saída neutra interrompe a sequência.</p></section>"""
page+='<details><summary>Custos elevados · execução de 10 segundos</summary>'+overview(ten[ten.scenario=='stress'])+'</details>'
page+='<section><h2>Onde se concentrou o risco</h2>'+table('Ano|Risco|Início da queda (UTC)|Fundo (UTC)|Pico recuperado (UTC)|Fundo até recuperação (dias)|Pior sequência US$|Saldo sem os 5 maiores ganhos',[
   [x.year,labels[x.mode],x.start[:16].replace('T',' '),x.trough[:16].replace('T',' '),str(x.recovery)[:16].replace('T',' ') if x.recovered else 'Em aberto',num(x.trough_days,1)+('' if x.recovered else ' *'),num(x.streak_net),span(x.without_best)]
   for x in ten[ten.scenario=='base'].itertuples()])+'</section>'
monthly10=m.query("scenario=='base' and interval=='10s'")
page+='<section id="m"><h2>Resultado mensal líquido · execução de 10 segundos</h2>'+monthly(monthly10)+"""<p>O resultado usa o mês de encerramento da posição. O DD mensal reinicia no patrimônio de abertura do mês. Os retornos do BTC usam a primeira abertura e o último fechamento H1 disponíveis. † Período parcial.</p></section>"""
page+='<section id="altas"><h2>Meses completos com valorização de pelo menos 10%</h2><p>Este recorte é retrospectivo. A variação do mês não é usada como sinal.</p>'
for step in ['10s','M15']:
    page+='<h3>Execução '+step+'</h3>'+monthly(m[(m.interval==step)&(m.scenario=='base')&m.strong&~m.partial])
page+='<h3>Alta já conhecida na entrada</h3><p>Vendas abertas após alta de pelo menos 10% nos 30 dias anteriores. A última cotação usada é o fechamento H1 anterior à entrada.</p>'
page+=table('Ano|Execução|Risco|Operações|Ganhos|Perdas|Custo|Líquido|Pior resultado',[
  [x.year,x.interval,labels[x.mode],x.n,x.wins,x.losses,num(x.cost),span(x.net),num(x.worst) if x.n else '—'] for x in r.query("bull and scenario=='base'").itertuples()])+'</section>'
for case in ['base','stress']:
    h='Custos base' if case=='base' else 'Custos elevados'
    page+='<details><summary>Controle M15 · '+h+' · 2024 a 2026</summary>'+overview(a[(a.interval=='M15')&(a.scenario==case)])
    page+=monthly(m[(m.interval=='M15')&(m.scenario==case)])+'</details>'
page+="""<section id="mc"><h2>Monte Carlo · 365 dias por trajetória</h2>
<p>10 mil trajetórias por linha. P5 é o percentil 5, P50 a mediana e P95 o percentil 95. Em aproximadamente 5% das trajetórias, o drawdown excede o DD P95. O tempo P95 é a duração do maior período contínuo de dias completos sem voltar ao pico acumulado, inclusive se terminar sem recuperação.</p>"""
for basis,case in [('10 segundos','base'),('10 segundos','stress'),('M15 com 2024','base'),('M15 com 2024','stress')]:
    c=read('monte' if basis=='10 segundos' else 'monte_m15')
    assert len(c)==12 and c.n.sum()==120000
    page+='<h3>'+basis+' · '+('Custos base' if case=='base' else 'Custos elevados')+'</h3>'
    page+=table('Bloco|Risco|Líquido P5|Líquido P50|Líquido P95|Ano negativo %|DD P50 %|DD P95 %|DD P99 %|DD ≥ 5% (freq. %)|Tempo P95 (dias)',[
        [str(x.block)+' dias',labels[x.mode],span(x.net_p5),num(x.net_p50),num(x.net_p95),num(x.negative_pct),num(x.dd_p50),num(x.dd_p95),num(x.dd_p99),num(x.dd5_pct),int(np.ceil(x.longest_p95))] for x in c[c.scenario==case].itertuples()])
page+="""<p>A simulação recompõe retornos relativos em blocos móveis de 7 ou 28 dias, sorteados com reposição do histórico de 10 segundos de 2025 e 2026 ou, separadamente, da série M15 de 2024 a 2026. A cada bloco, os três níveis de risco recebem as mesmas datas. Inclui dias sem trades e usa os extremos e a ordem das quedas intradiárias. Retornos são compostos, sem recalcular lotes, sinais e travas no novo caminho. As frequências refletem a amostra reutilizada e não são previsões.</p></section>
<section id="method"><h2>Critérios do estudo</h2><ul>
<li>Janela principal de 01/01/2025 a 14/12/2026 inclusive em UTC. O controle em velas M15 começa em 08/02/2024 e acompanha os três anos. Cada ano começa com US$ 10 mil e sem posição. O histórico M15 usa outra frequência de execução e não é somado à série de 10 segundos.</li>
<li>Rompimento H1 com eficiência mínima de 20%, uma venda de cada vez, prazo máximo de 12 horas, redução de exposição após perdas, controles simulados do Head Trader, Strategy Killer e Risk Wall para o BTC isolado. Limite nominal de 50% do saldo, até 0,10 lote com passo de 0,01. O percentual de risco é teto inicial. Gaps, custos e swap podem levar a perdas maiores.</li>
<li>Stop inicial a 2 ATR e alvo a 3 ATR. A 0,35R protege a entrada com custos explícitos e a partir de 0,75R acompanha a melhor cotação por meio ATR H1 fechado. 1R é a distância até o stop inicial. Em toque simultâneo do alvo e stop, o stop tem prioridade.</li>
<li>Bid e ask arquivados nos intervalos de 10 segundos e spread da vela anterior em M15. O swap é estimado com taxas arquivadas. A base usa comissão zero e deslizamento de 0,002 por BTC por execução a mercado. Sob estresse, o spread mínimo sobe para 25, com deslizamento de 2 e taxa adicional de 6 por BTC por operação completa. Custos já descontados do líquido.</li>
<li>As cotações de 10 segundos cobrem as janelas dos sinais. Há lacunas de dados e risco de subestimar o DD entre leituras. Não se reproduzem posições de Forex ou ouro na mesma conta. Nenhuma alteração na demo. Períodos já utilizados para desenvolvimento não constituem validação independente.</li>
</ul></section></main></html>"""
(D:=OUT/'BTC-Gen-524.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'BTC-Gen-524.zip','w',ZIP_DEFLATED) as z:
    for name in ['BTC-Gen-524.html','annual.csv','monthly.csv','regimes.csv','monte.csv','monte_m15.csv','trades.csv']:
        z.write(OUT/name,name)
with ZipFile(OUT/'BTC-Gen-524.zip') as z:
    assert z.testzip() is None
print(D,len(page),len(m))
