"""Validate and publish the local 5.26 tables. Run after gen526.py."""
from gen526 import pd,np,OUT,RISKS,ARMS,PLANS,PERIODS,PRIOR
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path

def read(name):
    return pd.read_csv(OUT/(name+'.csv'))

a,m,t,signals=map(read,['annual','monthly','trades','signals'])
for frame in [signals,t]:
    frame['at']=pd.to_datetime(frame['at'],utc=True)
assert len(a)==96 and not a.tag.duplicated().any()
assert not m.duplicated(['tag','month']).any()
assert not signals.duplicated(['at','arm']).any()
assert set(a.tag)==set(t.tag)==set(m.tag)
assert (a.max_days>=a.dd_days-1e-6).all() and (a.recovered==a.recovery.notna()).all()
assert (t.loc[t.arm=='buy','side']==1).all() and (t.loc[t.arm=='sell','side']==-1).all()
assert (a.buy_net+a.sell_net-a.net).abs().max()<1e-6
assert (t.merge(signals,on=['at','arm','side'],validate='many_to_one').shape[0]==len(t))
np.testing.assert_allclose(t.net,t.side*(t.exit-t.entry)*t.qty+t.swap-t.fee,atol=2e-7)
np.testing.assert_allclose(t.cost,t.spread+t.slip+t.fee-t.swap,atol=2e-7)
for sums in [t.groupby('tag')[['net','cost']].sum(),m.groupby('tag')[['net','cost']].sum()]:
    np.testing.assert_allclose(a.set_index('tag').loc[sums.index,['net','cost']],sums,atol=.00001)
for x in a.itertuples():
    trades=t[t.tag==x.tag]
    assert len(trades)==x.n and trades.risk_pct.max()<=PLANS[x.mode][0]*100+1e-6
    start=pd.to_datetime(trades['at'],utc=True).astype('datetime64[s, UTC]').astype('int64').to_numpy()
    end=pd.to_datetime(trades.close,utc=True).astype('datetime64[s, UTC]').astype('int64').to_numpy()
    assert start[0]>=PERIODS[x.year][0] and end[-1]<PERIODS[x.year][1]
    assert (start[1:]>end[:-1]).all() and ((end-start)<=43200).all() and (end>=start).all()
    np.testing.assert_allclose(trades.balance,10000+trades.net.cumsum()-trades.net,atol=.00001,rtol=0)
prior=pd.read_csv(PRIOR/'annual.csv').query("interval=='M15'").set_index('tag')
assert len(prior)==18
for row in a.query("arm=='sell' and interval=='M15'").itertuples():
    for k in ['n','net','cost','dd_pct','dd_days','recovered']:
        assert abs(float(prior.loc[row.tag[:-5],k])-float(getattr(row,k)))<1e-6

labels=dict(zip(RISKS,['0,50%','0,75%','1,00%']))
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'


names=dict(sell='SELL 5.24',buy='BUY independente',mean='Retorno à média',breakout='Rompimento')
def duration(value,open_):
    return ('≥ ' if open_ else '')+num(value,1)+('*' if open_ else '')

def overview(d):
    return table('Ano|Estratégia|Operações|Custos|Líquido|Δ vs. SELL|DD US$|DD %|Recup. (dias)|Maior período abaixo do pico (dias)|Com lacuna',
        [[x.year,names[x.arm],x.n,num(x.cost),span(x.net),span(x.delta_net) if x.arm!='sell' else '—',
          num(x.dd),num(x.dd_pct),duration(x.dd_days,not x.recovered),duration(x.max_days,x.longest_open),x.gaps]
          for x in d.itertuples()])

def select(frame,step='M15',case='base',risk='R075_35'):
    return frame[(frame.interval==step)&(frame.scenario==case)&(frame['mode']==risk)]
base=select(a)
mth=select(m).pivot(index='month',columns='arm',values='net')[ARMS]
down=mth[mth.sell<0]
assert len(down)==10 and (down.breakout>0).sum()==2
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.26</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.26 &nbsp; / &nbsp; BTCUSD</small>

<h1>BTC · Qual entrada complementa as vendas?</h1>
<p>Histórico Deriv em UTC · US$ 10 mil por estratégia a cada ano · Simulação local</p>
<nav><a href="#base">Resultado anual</a> <a href="#risco">Risco e custos</a> <a href="#mes">Meses</a> <a href="#metodo">Método</a></nav></header>
<section><h2>O SELL foi o mais constante. O rompimento merece outro teste.</h2>
<p>O SELL foi o único positivo nos três recortes em M15 com teto de risco de 0,75%, inclusive com custos maiores. O rompimento concentrou o resultado em 2026. As vendas do rompimento foram positivas nos três períodos, enquanto as compras perderam em 2024 e 2025. A divisão por lado descreve as operações executadas e não equivale a rodar cada lado isolado.</p>
<p>Em 2026, o rompimento recuperou a queda mais profunda em 30,5 dias, mas passou até 106,2 dias abaixo de um pico em outro episódio. No M5 com custos altos, seu resultado ficou abaixo do SELL. Apenas dois dos dez meses negativos do SELL foram positivos para o rompimento.</p></section>
<section id="base"><h2>Resultados anuais · execução M15 · risco até 0,75%</h2>
<p>Valores em US$. Os custos já estão no lucro líquido. Cada estratégia opera sozinha. Os recortes começam em 08/02/2024, 01/01/2025 e 01/01/2026. O último termina em 14/12/2026, inclusive.</p>
<p><b>≥ e *</b> indicam que o pico ainda não tinha sido recuperado no fim do período. A recuperação conta os dias desde a primeira leitura abaixo do pico até recuperá-lo no episódio de maior drawdown percentual (DD). A coluna seguinte mede a maior duração entre todos os episódios. A última conta operações com lacunas de cotação.</p>"""
page+=overview(base)
page+='<h2>Resultado por direção e durante a queda do SELL</h2><p>A última coluna mede a variação do patrimônio no episódio de maior DD percentual do SELL, incluindo a recuperação ou o fim do recorte. Os saldos são independentes. Os resultados não simulam uma carteira conjunta.</p>'
page+=table('Ano|Estratégia|Compras|Líquido BUY|Vendas|Líquido SELL|Sem 5 melhores¹|Durante queda do SELL',[
    [x.year,names[x.arm],x.buy,span(x.buy_net),x.n-x.buy,span(x.sell_net),span(x.without_best),span(x.sell_window_pnl)] for x in base.itertuples()])
page+='<small>¹ Subtração dos cinco maiores ganhos, sem reprocessar os controles de risco.</small></section>'
page+='<section id="risco"><h2>Custos elevados · M15 · risco até 0,75%</h2>'+overview(select(a,case='stress'))
page+='<h2>Execução M5 em 2026 · risco até 0,75%</h2><p>Os sinais H1 permanecem iguais. Em M5 há mais lacunas nas cotações, por isso este é um teste de sensibilidade.</p>'
for case,title in [('base','Custos base'),('stress','Custos elevados')]:
    page+='<h3>'+title+'</h3>'+overview(select(a,'M5',case))
page+='</section>'
for risk in [RISKS[0],RISKS[2]]:
    page+='<details><summary>Outros limites de risco · '+labels[risk]+'</summary>'
    for step in ['M15','M5']:
        for case,title in [('base','Custos base'),('stress','Custos elevados')]:
            page+='<h3>'+step+' · '+title+'</h3>'+overview(select(a,step,case,risk))
    page+='</details>'
page+='<details id="mes" open><summary>Lucro líquido mensal · M15 · 0,75% · custos base</summary>'
page+=table('Mês UTC|SELL 5.24|BUY independente|Retorno à média|Rompimento',
            [[ix]+[span(v) for v in row] for ix,row in mth.iterrows()]+[['Soma nos meses negativos do SELL']+[span(v) for v in down.sum()]])
page+='<small>Operações contabilizadas no mês de fechamento. Fevereiro de 2024 e dezembro de 2026 são parciais.</small></details>'
page+="""<section id="metodo"><h2>Como reproduzir a comparação</h2>
<p>Quatro estratégias independentes, três tetos de risco e dois cenários de custo. A execução M15 cobre três períodos e a M5 apenas 2026, totalizando 96 simulações. Os 18 controles M15 reproduzem a Gen 5.24. As janelas de 10 segundos da referência não cobrem uniformemente os novos sinais.</p>
<ul><li><b>SELL 5.24</b> usa as vendas arquivadas com filtro de eficiência H1 da referência. Bull vs Bear sem veto em todos os testes.</li>
<li><b>BUY independente</b> exige fechamento H4 acima da EMA20 e EMA20 acima da EMA50. Na H1, a mínima toca ou cruza a EMA20 e a vela fecha em alta acima da média. Sem XGBoost.</li>
<li><b>Retorno à média</b> compra na reentrada pelas bandas inferiores de Bollinger e vende na reentrada pelas superiores (20 horas, 2 desvios populacionais). Exige eficiência direcional absoluta de 24 horas abaixo de 30%. A média serve para sinalizar a entrada. A saída é comum às quatro estratégias.</li>
<li><b>Rompimento de volatilidade</b> exige largura relativa das bandas anterior abaixo da mediana móvel de 120 horas (mínimo de 100 leituras), amplitude verdadeira acima de 1,5 ATR anterior e fechamento acima da máxima ou abaixo da mínima das 12 horas anteriores.</li>
<li>A decisão usa candles fechados até o horário da entrada, com verificação por truncamento de amostras do histórico. Entrada na abertura seguinte. SL de 2 ATR e alvo de 3 ATR (14 horas). Proteção dos custos em 0,35R e trailing de meio ATR em 0,75R, onde R é a distância do stop inicial. Duração máxima de 12 horas para todos os lados, sem a saída extra de deterioração da antiga compra. Em conflito intrabar, prioridade ao stop.</li>
<li>Uma posição de cada vez por simulação. Mesmos controles de orçamento, perda consecutiva e Strategy Killer, históricos independentes. Exposição máxima de 50% do saldo, até 0,10 BTC em passos de 0,01. O risco indicado é o limite planejado por entrada.</li>
<li>Spread estimado pelo último valor positivo anterior, swap estimado, comissão zero e deslizamento de US$ 0,002 por BTC por execução a mercado. No estresse o spread mínimo é US$ 25, o deslizamento é US$ 2 e a taxa extra US$ 6 por BTC por operação completa. Novas trajetórias podem alterar o lote e os bloqueios.</li>
<li>DD calculado sobre patrimônio com posições abertas na abertura e fechamento ou saída de cada vela disponível. Pode omitir extremos intrabar. Sem interpolar cotações ausentes. Os anos reiniciam o capital e os filtros de desempenho. Estes períodos já foram usados em pesquisas anteriores e não constituem validação inédita.</li></ul>
<p>Arquivos CSV em UTF-8 com ponto decimal. Para reproduzir, execute gen526.py e depois gen526_report.py em docs/backtests com os arquivos históricos locais e os resultados da Gen 5.24.</p></section></main></html>"""
html=OUT/'BTC-Gen-526.html'
html.write_text(page,encoding='utf8')
bundle=OUT/'BTC-Gen-526.zip'
with ZipFile(bundle,'w',ZIP_DEFLATED) as z:
    for item in [html]+[OUT/(name+'.csv') for name in ['annual','monthly','signals','trades']]:
        z.write(item,item.name)
    for name in ['gen526.py','gen526_report.py','gen523.py']:
        z.write(Path(__file__).with_name(name),'docs/backtests/'+name)
with ZipFile(bundle) as z:
    assert not z.testzip()
print(html,bundle,len(a),len(t),down.sum().round(2),sep='\n')
