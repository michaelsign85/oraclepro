"""Validate and publish the local 5.27 tables. Run after gen527.py."""
from gen527 import pd,np,OUT,RISKS,ARMS,PLANS,PERIODS,PRIOR
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
import json

def read(name):
    return pd.read_csv(OUT/(name+'.csv'))

a,m,t,signals=map(read,['annual','monthly','trades','signals'])
for frame in (signals,t):
    frame['at']=pd.to_datetime(frame['at'],utc=True)
assert len(a)==144 and not a.tag.duplicated().any()
assert not m.duplicated(['tag','month']).any()
assert not signals.duplicated(['at','arm']).any()
assert set(a.tag)==set(t.tag)==set(m.tag)
assert (a.max_days>=a.dd_days-1e-6).all() and (a.recovered==a.recovery.notna()).all()
assert (t.loc[t.arm.isin(['raw_buy','trend_buy']),'side']==1).all() and (t.loc[t.arm.isin(['sell','break_sell','dual']),'side']==-1).all()
assert (a.buy_net+a.sell_net-a.net).abs().max()<1e-6
assert (t.merge(signals,on=['at','arm','side','source'],validate='many_to_one').shape[0]==len(t))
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


names=dict(sell='SELL 5.24',break_sell='Rompimento SELL',dual='Dois SELL',
           raw_buy='BUY sem filtro',trend_buy='BUY com alta D1',all='Dois SELL + BUY D1')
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

def keys(arm):
    return set(signals.loc[signals.arm==arm,'at'])

assert keys('dual')==keys('sell')|keys('break_sell')
assert keys('all')==keys('dual')|keys('trend_buy')
f=read('daily_filter')
assert (f.day_end<=f['at']).all()
assert keys('trend_buy')==set(pd.to_datetime(f.loc[f.regime=='up','at'],unit='s',utc=True))
assert keys('trend_buy')<keys('raw_buy')
assert signals.query("arm=='dual' and source=='both'").shape[0]==12
assert all(sum(d.values())+x.n==x.signals for x in a.itertuples() for d in [json.loads(x.blocks)])
mc=read('monte')
recent=read('monte_recent')
for v in [mc,recent]:
    assert len(v)==72 and (v.n==10000).all() and not v.duplicated(['mode','scenario','block','arm']).any()
    assert (v.net_p5<=v.net_p50).all() and (v.dd_p50<=v.dd_p95).all() and (v.dd_p95<=v.dd_p99).all()

def totals(step,case,years):
    selection=a[(a.interval==step)&(a.scenario==case)&a.year.isin(years)]
    return selection.groupby(['mode','arm'],sort=False).agg(
        n=('n','sum'),cost=('cost','sum'),net=('net','sum'),dd=('dd_pct','max'),
        gaps=('gaps','sum'),worst=('worst','min'),streak=('streak','max')).reset_index()

summary=[]
for step,years,period in [('M15',[2024,2025,2026],'2024–26'),('M15',[2025,2026],'2025–26'),('M5',[2026],'2026')]:
    for case in ['base','stress']:
        summary.append(totals(step,case,years).assign(interval=step,period=period,scenario=case))
summary=pd.concat(summary,ignore_index=True)
summary.to_csv(OUT/'summary.csv',index=False)

# Attribute the dual vs. individual SELL differences to previously executed entries,
# extra entries and changed trade sizes or protective exits on the common entries.
items=[]
for (year,step,case,risk),tr in t.groupby(['year','interval','scenario','mode']):
    for arm in ['sell','break_sell']:
        left=tr[tr.arm==arm].set_index('at').net
        right=tr[tr.arm=='dual'].set_index('at').net
        both=left.index.intersection(right.index)
        lost=left[~left.index.isin(both)]
        extra=right[~right.index.isin(both)]
        repriced=(right.loc[both]-left.loc[both]).sum()
        delta=right.sum()-left.sum()
        assert abs(extra.sum()-lost.sum()+repriced-delta)<1e-5
        items.append(dict(year=year,interval=step,scenario=case,mode=risk,compared_to=arm,
                    omitted=len(lost),omitted_net=lost.sum(),added=len(extra),added_net=extra.sum(),
                    common=len(both),common_delta=repriced,delta=delta))
effects=pd.DataFrame(items)
effects.to_csv(OUT/'dual_effect.csv',index=False)

def agg(period='2024–26'):
    d=summary[summary.period==period]
    rows=[]
    for x in d[d.scenario=='base'].itertuples():
        z=d[(d.scenario=='stress')&(d['mode']==x.mode)&(d.arm==x.arm)].iloc[0]
        rows.append([labels[x.mode],names[x.arm],x.n,num(x.cost),span(x.net),num(x.dd),
                     num(z.cost),span(z.net),num(z['dd'])])
    return table('Teto|Estratégia|Operações|Custos|Líquido|DD %|Custos altos|Líquido sob estresse|DD % sob estresse',rows)

def dist(data,block,case):
    v=data[(data.block==block)&(data.scenario==case)]
    return table('Teto|Estratégia|Líquido P5|Mediana líquida|Anos negativos %|DD P95 %|DD ≥ 10% (% dos anos)|Superou SELL 5.24 %',
        [[labels[x.mode],names[x.arm],span(x.net_p5),span(x.net_p50),num(x.negative_pct),num(x.dd_p95),
          num(x.dd10_pct),num(x.beat_sell) if x.arm!='sell' else '—'] for x in v.itertuples()])

page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.27</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.27 &nbsp; / &nbsp; BTCUSD</small>


<h1>O rompimento SELL melhora as vendas do BTC?</h1>
<p>US$ 10 mil por período · Histórico Deriv · Sinais H1 · Execução M15 · Simulação local</p>
<nav><a href="#risco">Risco e custo</a> <a href="#mc">Monte Carlo</a> <a href="#anual">Por ano</a> <a href="#metodo">Método</a></nav></header>
<section><h2>A vantagem do rompimento depende de 2024</h2>
<p>O rompimento SELL isolado liderou o lucro acumulado nos três tetos de risco. O SELL 5.24 teve menor drawdown máximo anual em todos eles e lucrou mais em 2025 e em 2026. Nenhuma combinação de duas vendas superou o SELL 5.24 no agregado com custos base.</p>
<p>O filtro diário de alta autorizou 171 dos 499 sinais de compra. O BUY filtrado ficou negativo nos três tetos. A carteira com as três regras divide uma única vaga. Seus resultados dependem de quais operações ocupam essa vaga e de como elas afetam o risco das próximas entradas.</p></section>
<section id="risco"><h2>Risco e custos · M15</h2>
<p>Os valores em dólares somam os períodos de 08/02 a 31/12/2024, o ano de 2025 e 01/01 a 14/12/2026. O saldo reinicia a cada ano. O drawdown (DD) é a maior queda percentual anual. Custos já descontados. A contagem de operações é do cenário base.</p>"""
page+=agg()+'</section>'
page+='<details open><summary>Resultado sem 2024 · 2025 e 2026 · M15</summary>'+agg('2025–26')+'</details>'
page+='<details><summary>Execução M5 · 2026</summary><p>Teste de sensibilidade com mais lacunas nas cotações que no M15. Sinais H1 mantidos.</p>'+agg('2026')+'</details>'
page+='<section id="mc"><h2>Monte Carlo · 365 dias por trajetória</h2><p>O P5 do líquido mostra o limite dos 5% de anos simulados com pior resultado. O P95 do DD é a queda superada em cerca de 5% das trajetórias. As frequências dependem do histórico selecionado.</p>'
for data,title in [(mc,'2024–26'),(recent,'2025–26')]:
    for block in [7,28]:
        for case,costs in [('base','custos base'),('stress','custos elevados')]:
            page+='<details'+(' open' if block==7 and case=='base' else '')+f'><summary>{title} · blocos de {block} dias · {costs}</summary>'+dist(data,block,case)+'</details>'
page+='</section><section id="anual"><h2>Resultados anuais · M15</h2><p>Recuperação medida desde a primeira leitura abaixo do pico até recuperá-lo no episódio de maior queda percentual. O asterisco indica episódio em aberto no final do período. A última coluna conta operações afetadas por lacunas.</p>'
for risk in RISKS:
    for case,title in [('base','Custos base'),('stress','Custos elevados')]:
        page+='<details'+(' open' if risk==RISKS[1] and case=='base' else '')+'><summary>'+labels[risk]+' · '+title+'</summary>'+overview(select(a,'M15',case,risk))+'</details>'
page+='</section>'
page+='<section><h2>Por que o resultado muda ao juntar as vendas?</h2><p>Variação da carteira com dois SELL em relação à regra individual, a 0,75% em M15. O efeito líquido soma o resultado das novas entradas e a diferença nas entradas comuns e subtrai o resultado das omitidas.</p>'
page+=table('Ano|Referência|Omitidas|Líquido omitido|Novas|Líquido novo|Δ em comuns|Δ total',[
    [x.year,names[x.compared_to],x.omitted,span(x.omitted_net),x.added,span(x.added_net),span(x.common_delta),span(x.delta)] for x in select(effects).itertuples()])+'</section>'
page+='<details><summary>Lucro líquido mensal · M15 · 0,75% · custos base</summary>'+table('Mês UTC|'+'|'.join(names[k] for k in ARMS),
            [[ix]+[span(v) for v in row] for ix,row in mth.iterrows()])+'</details>'
page+="""<section id="metodo"><h2>Regras do teste</h2>
<ul><li>Referência SELL da Gen 5.24, com os mesmos sinais e controles. Os 18 cenários M15 de referência foram conferidos contra a série arquivada. A cobertura de 10 segundos da Gen 5.24 é seletiva e foi excluída da comparação.</li>
<li>Rompimento H1 da Gen 5.26. Largura relativa das bandas de Bollinger (20, 2 desvios) anterior abaixo da mediana móvel de 120 horas, mínimo de 100 observações. Amplitude verdadeira maior que 1,5 ATR anterior. A vela fecha abaixo da mínima das 12 anteriores para SELL e acima da máxima para BUY.</li>
<li>O BUY D1 exige o último fechamento diário acima da EMA20, EMA20 acima da EMA50 e EMA20 maior do que cinco dias antes. Dias em UTC. O controle BUY sem filtro usa os mesmos rompimentos de alta.</li>
<li>Uma única posição por carteira. Vale o primeiro sinal elegível. Em 12 coincidências de venda, o sinal e o ATR da Gen 5.24 têm prioridade. Em cada carteira os limites de risco, a sequência de perdas e o Strategy Killer são compartilhados. Bull vs Bear sem veto.</li>
<li>Os sinais usam velas fechadas e a execução entra na abertura seguinte. Encerramento em até 12 horas. Stop de 2 ATR, alvo de 3 ATR, breakeven com custos em 0,35R e trailing de meio ATR em 0,75R. ATR de 14 horas para o rompimento. R representa a distância inicial ao stop. A revisão do stop ocorre nas aberturas. Conflito dentro da vela prioriza o stop. Exposição até 50%, máximo de 0,10 BTC em passos de 0,01. O risco indicado é um teto planejado.</li>
<li>Monte Carlo com 10 mil trajetórias de 365 dias por configuração, blocos de 7 e 28 dias sorteados com reposição, sem cruzar anos dentro de um bloco. Mesmas datas sorteadas para todas as estratégias, custos e riscos em cada recorte e tamanho de bloco. A simulação recompõe retornos diários líquidos e considera as quedas intradiárias medidas. Não recalcula os sinais e lotes para cada nova sequência. As amostras com e sem 2024 se sobrepõem e não são previsões.</li>
<li>Spread estimado pelo último valor positivo anterior, swap estimado, comissão zero e deslizamento de US$ 0,002 por BTC por execução a mercado. No estresse o spread mínimo é US$ 25, o deslizamento é US$ 2 e a taxa extra US$ 6 por BTC por operação completa. Novas trajetórias podem alterar o lote e os bloqueios.</li>
<li>DD calculado sobre patrimônio com posições abertas na abertura e fechamento ou saída de cada vela disponível. Pode omitir extremos intrabar. Sem interpolar cotações ausentes. Os anos reiniciam o capital e os filtros de desempenho. Estes períodos já foram usados em pesquisas anteriores e não constituem validação inédita.</li></ul>

<p>Arquivos CSV em UTF-8 com ponto decimal. No repositório local, execute em ordem gen527.py, gen527_mc.py e gen527_report.py em docs/backtests. Dependem dos módulos históricos, dos dados da Deriv e das saídas das gerações 5.24 e 5.26.</p></section></main></html>"""
html=OUT/'BTC-Gen-527.html'
html.write_text(page,encoding='utf8')
bundle=OUT/'BTC-Gen-527.zip'
with ZipFile(bundle,'w',ZIP_DEFLATED) as z:
    for item in [html,OUT/'days.npz']+[OUT/(name+'.csv') for name in ['annual','monthly','signals','trades','daily_filter','monte','monte_recent','dual_effect','summary']]:
        z.write(item,item.name)
    for name in ['gen527.py','gen527_report.py','gen527_mc.py']:
        z.write(Path(__file__).with_name(name),'docs/backtests/'+name)
with ZipFile(bundle) as z:
    assert not z.testzip()
print(html,bundle,len(a),len(t),mc.n.sum()+recent.n.sum(),sep='\n')
