"""Consistency checks and local dashboard for the BTC 5.29 offline study."""
from gen529 import pd,np,OUT,RISKS,ARMS,PLANS,PERIODS,PRIOR,CASES,SCALE,G528,select as choose,DAY
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
import json


def read(name):
    return pd.read_csv(OUT/(name+'.csv'))


a,m,t,dec,mc,recent=map(read,['annual','monthly','trades','decisions','monte','monte_recent'])
assert len(a)==258 and a.tag.is_unique and not m.duplicated(['month','tag']).any()
assert set(a.tag)==set(t.tag)==set(m.tag)==set(dec.tag)
for v in (mc,recent):
    assert len(v)==(120 if v is mc else 132) and (v.n==10000).all() and not v.duplicated(['mode','scenario','block','arm']).any()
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
    assert x.max_pct<=100*PLANS[x.mode][0]+1e-7
    assert (tr['at'].to_numpy()[1:]>tr.close.to_numpy()[:-1]).all()
    np.testing.assert_allclose(tr.balance,10000+tr.net.cumsum()-tr.net,atol=1e-5,rtol=0)
    fraction=tr.rule.map(SCALE).fillna(1).where(tr.source=='break_sell',1.)
    np.testing.assert_allclose(tr.ceiling_pct,100*PLANS[x.mode][0]*fraction,atol=1e-7)
    if x.arm!='walk':
        assert (tr.rule==x.arm).all()

ind,sel,q=map(read,['indicators','selection','quarters'])
assert (ind['last']<ind['at']).all() and (ind.recover<=ind.complement).all()
assert (ind.loss3<=ind.loss2).all()
assert ((ind.size50==ind.complement)&(ind.size75==ind.complement)).all()
assert len(sel)==240 and sel.groupby(['mode','begin']).selected.sum().eq(1).all()
picks=sel[sel.selected]
with np.load(OUT/'days.npz') as paths:
    # Recompute the selector with the suffix removed at each decision, to test causality.
    source=dict(paths)
    for risk in RISKS:
        for year in [2025,2026]:
            for pick in picks[(picks['mode']==risk)&picks.begin.str.startswith(str(year))].itertuples():
                stamp=int(pd.Timestamp(pick.begin).timestamp())
                trimmed={k:d[:max(0,(stamp-PERIODS[int(k[:4])][0])//DAY)] for k,d in source.items()
                         if risk in k and not k.endswith('_walk') and int(k[:4])<=year}
                assert pick.train_days==(stamp-PERIODS[2024][0])//DAY
                # The function also computes subsequent quarters, so mask the removed tail.
                masked={k:np.vstack([d,np.tile([1.,1.,1.,0.],(len(source[k])-len(d),1))])
                        for k,d in trimmed.items()}
                replayed=[]
                assert choose(masked,year,risk,replayed)[stamp]==pick.arm
                rec=next(row for row in replayed if row['selected'] and row['begin']==pick.begin)
                for field in ('base_net','base_dd','stress_net','stress_dd'):
                    assert abs(rec[field]-getattr(pick,field))<1e-6
                stop=int((pd.Timestamp(pick.begin)+pd.DateOffset(months=3)).timestamp())
                live=t[(t.arm=='walk')&(t['mode']==risk)&t['at'].between(stamp,stop-1)]
                assert (live.rule==pick.arm).all()
by_tag=q.groupby('tag').net.sum()
np.testing.assert_allclose(by_tag,a.set_index('tag').loc[by_tag.index,'net'],atol=1e-5)
labels=dict(zip(RISKS,['0,50%','0,75%','1,00%']))
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'




names=dict(sell='SELL 5.24',complement='Gen 5.28 · 30 dias',d7='7 dias',d14='14 dias',d21='21 dias',
           loss2='2 perdas',loss3='3 perdas',recover='Pausa após 2 vitórias',size75='Rompimento a 75%',
           size50='Rompimento a 50%',walk='Seleção trimestral')
def rate(x):
    return labels[x.mode]

def select(df,risk='R075_35',case='base',step='M15'):
    return df[(df['mode']==risk)&(df.scenario==case)&(df.interval==step)]

def duration(x):
    return ('' if x.recovered else '≥ ')+num(x.dd_days,1)

summary=[]
for step,years,period in [('M15',[2024,2025,2026],'2024–26'),('M15',[2025,2026],'2025–26'),('M5',[2026],'2026')]:
    d=a[(a.interval==step)&a.year.isin(years)]
    for (risk,arm,case),v in d.groupby(['mode','arm','scenario'],sort=False):
        if period=='2024–26' and arm=='walk':
            continue
        parent=d[(d.scenario==case)&(d['mode']==risk)&(d.arm=='sell')]
        comp=d[(d.scenario==case)&(d['mode']==risk)&(d.arm=='complement')]
        summary.append(dict(mode=risk,arm=arm,scenario=case,interval=step,period=period,n=v.n.sum(),
                      net=v.net.sum(),cost=v.cost.sum(),dd=v.dd_pct.max(),streak=v.streak.max(),
                      delta=v.net.sum()-parent.net.sum(),delta528=v.net.sum()-comp.net.sum(),max_pct=v.max_pct.max(),overlap=v.overlap.sum(),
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
        rows.append([names[x.arm],rate(x),x.n,num(x.cost),span(x.net),num(x.dd),span(x.delta),span(x.delta528),
                     num(z.cost),span(z.net),num(z['dd'])])
    return table('Estratégia|Teto|Operações|Custos|Líquido|DD %|Δ 5.24|Δ 5.28|Custos altos|Líquido sob estresse|DD % sob estresse',rows)

def overview(v):
    return table('Ano|Estratégia|Teto|Entradas|Rompimentos|Custos|Líquido|DD US$|DD %|Recup. (dias)|Perdas seguidas|Com lacunas',
          [[x.year,names[x.arm],rate(x),x.n,x.break_n,num(x.cost),span(x.net),num(x.dd),num(x.dd_pct),
           duration(x),x.streak,x.gaps] for x in v.itertuples()])

def dist(df,block,case,risk=None):
    v=df[(df.block==block)&(df.scenario==case)]
    if risk:
        v=v[v['mode']==risk]
    return table('Estratégia|Teto|Líquido P5|Mediana líquida|Anos negativos %|DD P95 %|DD ≥ 10% (% dos anos)|Superou 5.24 %|Superou 5.28 %',
        [[names[x.arm],rate(x),span(x.net_p5),span(x.net_p50),num(x.negative_pct),num(x.dd_p95),
          num(x.dd10_pct),num(x.beat_sell) if x.arm!='sell' else '—',num(x.beat_complement) if x.arm not in ('sell','complement') else '—'] for x in v.itertuples()])
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.29</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.29 &nbsp; / &nbsp; BTCUSD</small>


<h1>Quando liberar o rompimento complementar?</h1>
<p>BTCUSD · Deriv · Sinais H1 · US$ 10 mil por ano · Estudo local</p>
<nav><a href="#fixas">Regras</a> <a href="#wf">Walk-forward</a> <a href="#mc">Monte Carlo</a> <a href="#anual">Por ano</a> <a href="#metodo">Método</a></nav></header>
<section id="fixas"><h2>Comparação com as duas referências · M15</h2>
<p>O primeiro período, de 08/02 a 31/12/2024, serviu para a seleção inicial. A tabela principal cobre 01/01/2025 a 14/12/2026. Os valores em US$ somam os dois períodos com capital reiniciado em janeiro. O DD é o maior drawdown percentual anual. Os custos já foram descontados.</p>
<p>A Gen 5.24 usa apenas o SELL original. A Gen 5.28 permite o rompimento quando o Head Trader identifica fraqueza no SELL em 30 dias. As linhas fixas da Gen 5.29 mudam uma regra por vez. A última linha mostra a estratégia que pode mudar de regra no início de cada trimestre.</p>"""
for risk in [RISKS[1],RISKS[0],RISKS[2]]:
    page+='<h3>Teto de '+labels[risk]+'</h3>'+aggregate('2025–26',risk)
page+='</section><details><summary>Incluindo 2024 · M15 · regras fixas</summary>'+aggregate('2024–26')+'</details>'
page+='<details><summary>Execução M5 · 2026</summary><p>As escolhas são as mesmas do M15. Esta análise de sensibilidade tem mais lacunas nas cotações.</p>'+aggregate('2026')+'</details>'
page+='<section id="wf"><h2>Walk-forward · oito decisões por teto</h2><p>A escolha vale para o trimestre seguinte, sem recalibrar durante o teste. Lucro trimestral pela variação do patrimônio, incluindo posições abertas. A coluna de estresse usa a mesma escolha com custos elevados. O último trimestre termina em 14/12/2026.</p>'
for risk in RISKS:
    rows=[]
    for x in picks[picks['mode']==risk].sort_values('begin').itertuples():
        index=q[(q['mode']==risk)&(q.interval=='M15')&(q.begin==x.begin)]
        w=index[index.scenario=='base'].set_index('arm')
        z=index[index.scenario=='stress'].set_index('arm')
        rows.append([x.begin[:7],x.train_days,names[x.arm],num(x.worst_dd),'Exceção' if x.fallback else 'Dentro',
                     span(w.loc['sell','net']),span(w.loc['complement','net']),span(w.loc['walk','net']),
                     num(w.loc['walk','dd_pct']),span(z.loc['walk','net']),num(z.loc['walk','dd_pct'])])
    page+='<h3>'+labels[risk]+'</h3>'+table('Início|Dias anteriores|Regra escolhida|DD histórico %|Limite de 4%|5.24|5.28|Seleção|DD %|Seleção sob estresse|DD % sob estresse',rows)
page+='</section><section id="mc"><h2>Monte Carlo · 365 dias por trajetória</h2><p>O P5 do líquido representa o limite dos 5% piores resultados. O DD P95 é a queda superada em aproximadamente 5% dos anos simulados. Os percentuais de vantagem comparam estratégias nas mesmas datas e sob o mesmo teto de risco. A simulação da seleção trimestral reamostra a trajetória já executada.</p>'
page+='<h3>2025 e 2026 · 0,75% · blocos semanais · custos base</h3>'+dist(recent,7,'base','R075_35')
for data,title in [(recent,'2025–26'),(mc,'2024–26')]:
    for block in [7,28]:
        for case,costs in [('base','custos base'),('stress','custos elevados')]:
            page+=f'<details><summary>{title} · {block} dias · {costs} · todos os tetos</summary>'+dist(data,block,case)+'</details>'
page+='</section><section id="anual"><h2>Por período</h2><p>A recuperação conta os dias desde a primeira leitura abaixo do pico até recuperá-lo no episódio de maior DD percentual. O sinal ≥ indica que o pico não foi retomado até o fim do recorte.</p>'
for step in ['M15','M5']:
    for risk in RISKS:
        for case,title in [('base','Custos base'),('stress','Custos elevados')]:
            page+='<details'+(' open' if step=='M15' and risk==RISKS[1] and case=='base' else '')+'><summary>'+step+' · '+labels[risk]+' · '+title+'</summary>'+overview(select(a,risk,case,step))+'</details>'
page+='</section>'
v=select(m).pivot(index='month',columns='arm',values='net')[ARMS+['walk']]
page+='<details><summary>Lucro por mês de encerramento · M15 · 0,75%</summary>'+table('Mês UTC|'+'|'.join(names[k] for k in v.columns),[[ix]+[span(x) if pd.notna(x) else '—' for x in row] for ix,row in v.iterrows()])+'</details>'
page+="""<section id="metodo"><h2>Regras do teste</h2>
<p>A Gen 5.24 foi reproduzida em M15. A série de 10 segundos cobre janelas selecionadas do SELL e não permite a mesma comparação com o rompimento. Os limites abaixo foram definidos para este estudo. Os anos históricos já foram explorados em outras gerações.</p>
<ul><li>O histórico do SELL independente é simulado em paralelo para cada teto e custo. Só entram na avaliação operações já encerradas. Em sinais simultâneos, o SELL original tem prioridade. Uma posição por vez e controles da Gen 5.28, incluindo o Head Trader e o Strategy Killer.</li>
<li>As janelas de 7, 14 e 21 dias substituem os 30 dias apenas na condição que habilita o rompimento. Mantêm a regra de fraqueza do Head Trader, com pelo menos cinco operações e saldo negativo ou deterioração recente identificada pelo avaliador. A janela de avaliação de risco da carteira permanece inalterada.</li>
<li>Nos testes de perdas, o gatilho substitui a condição de fraqueza pela sequência de pelo menos duas ou três perdas nos últimos 30 dias do SELL. Resultados zerados ao centavo são ignorados. Uma vitória ou a expiração da sequência desativa a permissão.</li>
<li>A Gen 5.28 já bloqueia novas entradas de rompimento quando o SELL deixa de estar fraco. O teste de recuperação antecipa a pausa com duas vitórias consecutivas nos últimos 30 dias, enquanto a sequência permanecer positiva. Posições abertas mantêm as saídas originais.</li>
<li>Os limites de 75% e 50% aplicam-se somente ao risco planejado do rompimento. O limite de exposição e o lote mínimo podem reduzir o efeito no tamanho executado.</li>
<li>No início de cada trimestre, para cada teto, o seletor compara as dez regras fixas, incluindo as duas referências. Usa o patrimônio diário normalizado desde 08/02/2024 até o dia anterior. Compara o pior DD de cada regra entre custos base e altos. Entre as que ficam em até 4%, escolhe o maior dos lucros mínimos nos dois cenários. Se nenhuma passar, usa o menor DD entre esses piores resultados. O DD de seleção considera todo o histórico encadeado. Os resultados anuais respeitam o reinício de capital. Em caso de empate no lucro mínimo, vence o menor DD. Persistindo o empate, vale a ordem da tabela. A seleção controla apenas novas entradas e não reinicia o saldo, as posições ou os contadores a cada trimestre.</li>
<li>Rompimento H1 da Gen 5.26. Largura relativa das bandas de Bollinger (20, 2 desvios) anterior abaixo da mediana móvel de 120 horas, mínimo de 100 observações. Amplitude verdadeira maior que 1,5 ATR anterior. A vela fecha abaixo da mínima das 12 anteriores para SELL e acima da máxima para BUY.</li>

<li>Os sinais usam velas fechadas e a execução entra na abertura seguinte. Encerramento em até 12 horas. Stop de 2 ATR, alvo de 3 ATR, breakeven com custos em 0,35R e trailing de meio ATR em 0,75R. ATR de 14 horas para o rompimento. R representa a distância inicial ao stop. A revisão do stop ocorre nas aberturas. Conflito dentro da vela prioriza o stop. Exposição até 50%, máximo de 0,10 BTC em passos de 0,01. O risco indicado é um teto planejado.</li>
<li>Monte Carlo com 10 mil trajetórias de 365 dias por configuração, blocos de 7 e 28 dias sorteados com reposição, sem cruzar anos dentro de um bloco. Mesmas datas sorteadas para todas as estratégias, custos e riscos em cada recorte e tamanho de bloco. A simulação recompõe retornos diários líquidos e considera as quedas intradiárias medidas. Não recalcula os sinais e lotes para cada nova sequência. As amostras com e sem 2024 se sobrepõem e não são previsões.</li>
<li>Spread estimado pelo último valor positivo anterior, swap estimado, comissão zero e deslizamento de US$ 0,002 por BTC por execução a mercado. No estresse o spread mínimo é US$ 25, o deslizamento é US$ 2 e a taxa extra US$ 6 por BTC por operação completa. Novas trajetórias podem alterar o lote e os bloqueios.</li>
<li>DD calculado sobre patrimônio com posições abertas na abertura e fechamento ou saída de cada vela disponível. Pode omitir extremos intrabar. Sem interpolar cotações ausentes. Os anos reiniciam o capital e os filtros de desempenho. Estes períodos já foram usados em pesquisas anteriores e não constituem validação inédita.</li></ul>



<p>Reprodução local em docs/backtests com gen529.py, gen529_mc.py e gen529_report.py, nessa ordem. Os scripts dependem dos módulos históricos, dos arquivos da Deriv e dos resultados arquivados das gerações 5.24, 5.27 e 5.28.</p></section></main></html>"""
html=OUT/'BTC-Gen-529.html'
html.write_text(page,encoding='utf8')
bundle=OUT/'BTC-Gen-529.zip'
with ZipFile(bundle,'w',ZIP_DEFLATED) as z:
    for item in [html,OUT/'days.npz']+[OUT/(name+'.csv') for name in ['annual','monthly','decisions','trades','selection','indicators','quarters','monte','monte_recent','summary']]:
        z.write(item,item.name)
    for name in ['gen529.py','gen529_report.py','gen529_mc.py','gen528.py','gen528_mc.py']:
        z.write(Path(__file__).with_name(name),'docs/backtests/'+name)
with ZipFile(bundle) as z:
    assert not z.testzip()
print(html,bundle,len(a),len(t),mc.n.sum()+recent.n.sum(),sep='\n')
