"""Consistency checks and local dashboard for the BTC 5.28 offline study."""
from gen528 import pd,np,OUT,RISKS,ARMS,PLANS,PERIODS,PRIOR,CASES,performance,G527
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
import json


def read(name):
    return pd.read_csv(OUT/(name+'.csv'))


a,m,t,dec,mc,recent=map(read,['annual','monthly','trades','decisions','monte','monte_recent'])
assert len(a)==176 and a.tag.is_unique and not m.duplicated(['month','tag']).any()
assert set(a.tag)==set(t.tag)==set(m.tag)==set(dec.tag)
for v in (mc,recent):
    assert len(v)==88 and (v.n==10000).all() and not v.duplicated(['mode','scenario','block','arm']).any()
    assert (v.net_p5<=v.net_p50).all() and (v.dd_p50<=v.dd_p95).all() and (v.dd_p95<=v.dd_p99).all()
assert (t.side==-1).all() and (t.total_pct<=t.ceiling_pct+1e-7).all()
assert (t.exposure_pct<=50+1e-7).all()
assert (a.max_days>=a.dd_days-1e-6).all() and (a.recovered==a.recovery.notna()).all()
np.testing.assert_allclose(t.net,(t.entry-t.exit)*t.qty+t.swap-t.fee,atol=.000001,rtol=0)
np.testing.assert_allclose(t.cost,t.spread+t.slip+t.fee-t.swap,atol=.000001,rtol=0)
for sums in [t.groupby('tag')[['net','cost']].sum(),m.groupby('tag')[['net','cost']].sum()]:
    np.testing.assert_allclose(a.set_index('tag').loc[sums.index,['net','cost']],sums,atol=.00001)
assert len(dec[dec.decision=='enter'])==len(t)
assert len(t.merge(dec[dec.decision=='enter'],on=['at','tag','source'],validate='one_to_one'))==len(t)
for frame in (dec,t):
    for key in ('at','close'):
        if key in frame:
            frame[key]=pd.to_datetime(frame[key],utc=True).astype('datetime64[s, UTC]').astype('int64')
for x in a.itertuples():
    tr=t[t.tag==x.tag].sort_values('at')
    assert len(tr)==x.n and x.n==json.loads(x.blocks)['enter']
    assert tr['at'].min()>=PERIODS[x.year][0] and tr.close.max()<PERIODS[x.year][1]
    assert (tr.close-tr['at']).between(0,43200).all()
    assert x.arm=='adaptive' or x.max_pct<=100*PLANS[x.mode][0]+1e-7
    opened=[]
    balance=10000.
    for trade in tr.to_dict('records'):
        stamp=trade['at']
        done=[v for v in opened if v['close']<stamp or v['reason']=='priority']
        balance+=sum(v['net'] for v in done)
        opened=[v for v in opened if v not in done]
        assert abs(balance-trade['balance'])<1e-5
        assert len(opened)+1==trade['simultaneous']
        assert not opened or (x.arm=='split' and len(opened)==1 and opened[0]['source']!=trade['source'])
        opened.append(trade)
        assert sum(v['qty'] for v in opened)<=.10000001
        assert abs(100*sum(v['planned'] for v in opened)/balance-trade['total_pct'])<1e-6
        if trade['reason']=='priority':
            assert x.arm=='priority' and trade['source']=='break_sell'
            assert trade['close'] in set(dec.loc[(dec.tag==x.tag)&(dec.source=='sell'),'at'])
    if x.arm=='complement':
        reference=t[t.tag==x.tag.removesuffix('complement')+'sell'].sort_values('close').to_dict('records')
        candidates=dec[(dec.tag==x.tag)&(dec.source=='break_sell')]['at']
        for at in candidates:
            assert performance([v for v in reference if v['close']<at],at)['weak']

labels=dict(zip(RISKS,['0,50%','0,75%','1,00%']))
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'



names=dict(sell='SELL 5.24',dual='Dois SELL sem seleção',regime='Seleção por regime',
           priority='Prioridade ao original',complement='Rompimento complementar',
           split='Duas posições',half='Uma posição a meio risco',adaptive='Risco adaptativo')
def rate(x):
    return '0,50–1%' if x.arm=='adaptive' else labels[x.mode]

def select(df,risk='R075_35',case='base',step='M15'):
    return df[(df['mode']==risk)&(df.scenario==case)&(df.interval==step)]

def duration(x):
    return ('' if x.recovered else '≥ ')+num(x.dd_days,1)

summary=[]
for step,years,period in [('M15',[2024,2025,2026],'2024–26'),('M15',[2025,2026],'2025–26'),('M5',[2026],'2026')]:
    d=a[(a.interval==step)&a.year.isin(years)]
    for (risk,arm,case),v in d.groupby(['mode','arm','scenario'],sort=False):
        parent=d[(d.scenario==case)&(d['mode']==risk)&(d.arm=='sell')]
        summary.append(dict(mode=risk,arm=arm,scenario=case,interval=step,period=period,n=v.n.sum(),
                      net=v.net.sum(),cost=v.cost.sum(),dd=v.dd_pct.max(),streak=v.streak.max(),
                      delta=v.net.sum()-parent.net.sum(),max_pct=v.max_pct.max(),overlap=v.overlap.sum(),
                      breaks=v.break_n.sum(),releases=v.releases.sum(),gaps=v.gaps.sum()))
s=pd.DataFrame(summary)
s.to_csv(OUT/'summary.csv',index=False)

def aggregate(period,risk=None):
    v=s[s.period==period]
    if risk:
        v=v[v['mode']==risk]
    rows=[]
    for x in v[v.scenario=='base'].itertuples():
        z=v[(v['mode']==x.mode)&(v.arm==x.arm)&(v.scenario=='stress')].iloc[0]
        rows.append([names[x.arm],rate(x),x.n,num(x.cost),span(x.net),num(x.dd),span(x.delta),
                     num(z.cost),span(z.net),num(z['dd'])])
    return table('Estratégia|Teto|Operações|Custos|Líquido|DD %|Δ vs. original|Custos altos|Líquido sob estresse|DD % sob estresse',rows)

def overview(v):
    return table('Ano|Estratégia|Teto|Entradas|Rompimentos|Custos|Líquido|DD US$|DD %|Recup. (dias)|Perdas seguidas|Com lacunas',
          [[x.year,names[x.arm],rate(x),x.n,x.break_n,num(x.cost),span(x.net),num(x.dd),num(x.dd_pct),
           duration(x),x.streak,x.gaps] for x in v.itertuples()])

def dist(df,block,case,risk=None):
    v=df[(df.block==block)&(df.scenario==case)]
    if risk:
        v=v[v['mode']==risk]
    return table('Estratégia|Teto|Líquido P5|Mediana líquida|Anos negativos %|DD P95 %|DD ≥ 10% (% dos anos)|Superou SELL 5.24 %',
        [[names[x.arm],rate(x),span(x.net_p5),span(x.net_p50),num(x.negative_pct),num(x.dd_p95),
          num(x.dd10_pct),num(x.beat_sell) if x.arm!='sell' else '—'] for x in v.itertuples()])
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.28</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.28 &nbsp; / &nbsp; BTCUSD</small>


<h1>Quando o Head Trader deve aceitar outro SELL?</h1>
<p>BTCUSD · Histórico Deriv · US$ 10 mil por período · Sinais H1 · Simulação local</p>
<nav><a href="#comparacao">Resultados</a> <a href="#mc">Monte Carlo</a> <a href="#ano">Por ano</a> <a href="#metodo">Regras</a></nav></header>
<section><h2>O melhor candidato para nova validação é o rompimento complementar</h2>
<p>O Head Trader permitiu vendas por rompimento quando o desempenho recente do SELL original ficou fraco. Com teto de 0,75% em M15, essa regra acrescentou US$ 254,96 ao resultado acumulado. O maior drawdown anual subiu de 3,63% para 5,13%. Em 2025 ocorreu a maior parte da melhora. Em 2026 o ganho adicional foi de US$ 27,60 e em M5 com custos altos a vantagem desapareceu.</p>
<p>Dar prioridade ao SELL original rendeu mais em custos normais a 0,75%, mas perdeu a vantagem com custos altos. A 0,50%, o complementar apresentou a menor frequência de anos negativos entre os cinco ajustes no Monte Carlo com o histórico inteiro e blocos semanais. Esse resultado depende dos anos considerados.</p></section>
<section id="comparacao"><h2>Comparação principal · M15</h2>
<p>Resultados em US$ de 08/02 a 31/12 de 2024, ano completo de 2025 e 01/01 a 14/12 de 2026. Cada período reinicia o capital e o histórico de desempenho. Lucro líquido e custos somados. A coluna DD mostra a maior queda percentual anual. A contagem de entradas e a diferença para o original usam os custos base. O adaptativo é comparado ao teto fixo de 0,75%.</p>"""
for risk in [RISKS[1],RISKS[0],RISKS[2]]:
    page+='<h3>Teto de '+labels[risk]+'</h3>'+aggregate('2024–26',risk)
page+='</section><details><summary>Somente 2025 e 2026 · M15</summary>'+aggregate('2025–26')+'</details>'
page+='<details><summary>Execução M5 em 2026</summary><p>Mais lacunas de cotações em M5. Os sinais horários são os mesmos. Veja também a contagem de operações afetadas nas tabelas por ano.</p>'+aggregate('2026')+'</details>'
page+='<section><h2>Auditoria da simultaneidade · M15</h2><p>O risco na abertura inclui as distâncias dos stops iniciais, o deslizamento estimado da saída e a taxa simulada. A reserva da primeira operação permanece integral, mesmo que o stop se mova. Custos de carregamento e saltos de preço podem elevar a perda final.</p>'
page+=table('Teto|Cenário|Aberturas com outra posição|Pico planejado %|Líquido com duas vagas|Uma vaga a meio risco|Efeito da segunda vaga',[
    [labels[x.mode],'Base' if x.scenario=='base' else 'Estresse',x.overlap,num(x.max_pct,4),span(x.net),span(y.net),span(x.net-y.net)]
    for x in s[(s.period=='2024–26')&(s.arm=='split')].itertuples()
    for y in s[(s.period==x.period)&(s.arm=='half')&(s.scenario==x.scenario)&(s['mode']==x.mode)].itertuples()])+'</section>'
page+='<section id="mc"><h2>Monte Carlo · trajetórias de 365 dias</h2><p>O P5 do lucro delimita os 5% piores resultados. O DD P95 é o drawdown superado em aproximadamente 5% das simulações. Cada estratégia é comparada com o SELL original nas mesmas datas e no mesmo teto. Para a regra adaptativa a referência é 0,75%.</p>'
page+='<h3>Histórico completo · blocos semanais · custos base</h3>'+dist(mc,7,'base','R075_35')
for data,title in [(mc,'2024–26'),(recent,'2025–26')]:
    for block in [7,28]:
        for case,costs in [('base','custos base'),('stress','custos elevados')]:
            page+=f'<details><summary>{title} · {block} dias · {costs} · todos os tetos</summary>'+dist(data,block,case)+'</details>'
page+='</section><section id="ano"><h2>Por período</h2><p>A recuperação conta os dias desde a primeira leitura abaixo do pico até recuperá-lo no episódio de maior DD percentual. O sinal ≥ indica que o pico não foi retomado até o fim do recorte.</p>'
for step in ['M15','M5']:
    for risk in RISKS:
        for case,title in [('base','Custos base'),('stress','Custos elevados')]:
            page+='<details'+(' open' if step=='M15' and risk==RISKS[1] and case=='base' else '')+'><summary>'+step+' · '+labels[risk]+' · '+title+'</summary>'+overview(select(a,risk,case,step))+'</details>'
page+='</section>'
v=select(m).pivot(index='month',columns='arm',values='net')[ARMS]
page+='<details><summary>Lucro líquido mensal · M15 · 0,75% e adaptativo</summary>'+table('Mês UTC|'+'|'.join(names[k] for k in ARMS),[[ix]+[span(x) for x in row] for ix,row in v.iterrows()])+'</details>'
page+="""<section id="metodo"><h2>Regras do teste</h2>
<p>A referência reproduz o SELL da Gen 5.24 em M15. As janelas de 10 segundos daquela geração cobrem sinais selecionados e não permitem comparar todas as novas entradas. O replay chama a função de avaliação de desempenho do Head Trader e preserva o orçamento, o Strategy Killer, o contador de perdas e o intervalo de segurança do estudo anterior. O Bull vs Bear permanece sem poder de veto. As regras novas só existem no simulador local.</p>
<ol><li><b>Regime.</b> O rompimento é a única fonte em expansão de baixa. Exige fechamento H1 abaixo da EMA20, EMA20 abaixo da EMA50, eficiência direcional de 24 horas ≤ −0,20 e ATR relativo igual ou superior à mediana das 168 horas anteriores, com pelo menos 144 observações. Fora desse regime vale o SELL 5.24.</li>
<li><b>Prioridade.</b> Uma nova venda original encerra um rompimento aberto na primeira cotação da vela, respeitando os stops e alvos já acionados. A nova ordem passa novamente pelos controles, podendo ser recusada. Ambas as execuções têm custo.</li>
<li><b>Complementar.</b> O SELL continua habilitado. Um rompimento só concorre por uma vaga quando o Head Trader considera fraco o SELL isolado, simulado em paralelo com o mesmo teto e custos. Usa somente operações já encerradas nos últimos 30 dias. Exige pelo menos cinco operações com resultado agregado negativo ou uma virada de resultado não negativo para negativo entre as janelas do avaliador.</li>
<li><b>Duas posições.</b> Uma vaga por estratégia e até metade do risco planejado por entrada. Mantêm-se o teto total de risco, até 0,10 BTC somados e o limite de exposição na abertura. O controle de uma vaga a meio risco isola o efeito da segunda vaga.</li>
<li><b>Adaptativo.</b> Apenas o SELL original. Teto de 0,50% quando o histórico está fraco, 1% com ao menos cinco operações, saldo positivo e avaliação sem fraqueza, e 0,75% nos outros casos.</li></ol>
<ul><li>Controle adicional com os dois SELL sem seleção, em ordem de chegada e uma vaga. Se houver coincidência, o original tem prioridade nas combinações, exceto quando o regime escolhe somente uma fonte. Todos os sinais usam velas fechadas.</li>
<li>Rompimento H1 da Gen 5.26. Largura relativa das bandas de Bollinger (20, 2 desvios) anterior abaixo da mediana móvel de 120 horas, mínimo de 100 observações. Amplitude verdadeira maior que 1,5 ATR anterior. O fechamento deve ficar abaixo da mínima das 12 velas anteriores. Todas as entradas simuladas são SELL.</li>

<li>Os sinais usam velas fechadas e a execução entra na abertura seguinte. Encerramento em até 12 horas. Stop de 2 ATR, alvo de 3 ATR, breakeven com custos em 0,35R e trailing de meio ATR em 0,75R. ATR de 14 horas para o rompimento. R representa a distância inicial ao stop. A revisão do stop ocorre nas aberturas. Conflito dentro da vela prioriza o stop. Exposição até 50%, máximo de 0,10 BTC em passos de 0,01. O risco indicado é um teto planejado.</li>
<li>Monte Carlo com 10 mil trajetórias de 365 dias por configuração, blocos de 7 e 28 dias sorteados com reposição, sem cruzar anos dentro de um bloco. Mesmas datas sorteadas para todas as estratégias, custos e riscos em cada recorte e tamanho de bloco. A simulação recompõe retornos diários líquidos e considera as quedas intradiárias medidas. Não recalcula os sinais e lotes para cada nova sequência. As amostras com e sem 2024 se sobrepõem e não são previsões.</li>
<li>Spread estimado pelo último valor positivo anterior, swap estimado, comissão zero e deslizamento de US$ 0,002 por BTC por execução a mercado. No estresse o spread mínimo é US$ 25, o deslizamento é US$ 2 e a taxa extra US$ 6 por BTC por operação completa. Novas trajetórias podem alterar o lote e os bloqueios.</li>
<li>DD calculado sobre patrimônio com posições abertas na abertura e fechamento ou saída de cada vela disponível. Pode omitir extremos intrabar. Sem interpolar cotações ausentes. Os anos reiniciam o capital e os filtros de desempenho. Estes períodos já foram usados em pesquisas anteriores e não constituem validação inédita.</li></ul>


<p>Reprodução local em docs/backtests com gen528.py, gen528_mc.py e gen528_report.py nessa ordem. Dependem dos módulos históricos, das séries locais da Deriv e dos resultados arquivados de 5.24 e 5.27. Nos CSV, a linha adaptive usa a chave R075_35 para identificar o controle fixo, e o teto efetivo aparece na coluna ceiling_pct das operações.</p></section></main></html>"""
html=OUT/'BTC-Gen-528.html'
html.write_text(page,encoding='utf8')
bundle=OUT/'BTC-Gen-528.zip'
with ZipFile(bundle,'w',ZIP_DEFLATED) as z:
    for item in [html,OUT/'days.npz']+[OUT/(name+'.csv') for name in ['annual','monthly','decisions','trades','regimes','monte','monte_recent','summary']]:
        z.write(item,item.name)
    for name in ['gen528.py','gen528_report.py','gen528_mc.py','gen523.py']:
        z.write(Path(__file__).with_name(name),'docs/backtests/'+name)
with ZipFile(bundle) as z:
    assert not z.testzip()
print(html,bundle,len(a),len(t),mc.n.sum()+recent.n.sum(),sep='\n')
