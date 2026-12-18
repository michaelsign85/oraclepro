"""Independent Gen 5.23 reconciliation and stand-alone report."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from html import escape
import numpy as np
import pandas as pd
import json

D=Path(__file__).resolve().parents[3]/'quantlab-results/gen523-btc'
def read(name):
    return pd.read_csv(D/(name+'.csv'))
s,t,log=[pd.concat([read(x),read(x+'_m5')],ignore_index=True) for x in ['summary','trades','decisions']]
cal,score=map(read,['calibration','scores'])
keys=['year','scenario','interval','profile','mode','strategy']
assert len(s)==152 and len(cal)==8 and not s.duplicated(keys).any()
assert not t.duplicated(keys+['at']).any()
assert (pd.to_datetime(cal.train_end,utc=True)<pd.to_datetime(cal.cal_start,unit='s',utc=True)).all()
assert (pd.to_datetime(cal.cal_end,unit='s',utc=True)<pd.to_datetime(cal.fold,utc=True)).all()
assert (score.ok==((score.ev>=.75)&score.vol)).all()
assert score.groupby(score.fold.str[:4]).ok.sum().tolist()==[9,101]
assert len(log[log.decision=='pass'].merge(t,on=keys+['at'],validate='one_to_one'))==len(t)
np.testing.assert_allclose(t.net,t.side*(t.exit-t.entry)*t.qty+t.swap-t.fee,atol=1e-7)
np.testing.assert_allclose(t.cost,t.spread+t.fee+t.slip-t.swap,atol=3e-8)
assert (t.risk_pct<=np.where(t['mode']=='R050_35',.500001,.750001)).all()
index=s.set_index(keys)
for key,book in t.groupby(keys):
    r=index.loc[key]
    assert len(book)==r.n and abs(book.net.sum()-r.net)<.0001 and abs(book.cost.sum()-r.cost)<.0001
    assert abs(book.net.min()-r.worst)<.0001
    assert (pd.to_datetime(book['at']).values[1:]>pd.to_datetime(book.close).values[:-1]).all()
    assert r.n+sum(json.loads(r.blocks).values())==r.signals
    assert abs(r.buy_net+r.sell_net-r.net)<1e-5
    assert r.dd>=-r.worst-.001
    if key[-1]=='SELL':
        assert (book.side==-1).all()
    np.testing.assert_allclose(10000+np.r_[0,book.net.cumsum().values[:-1]],book.balance,atol=1e-5,rtol=0)
assert t.groupby(keys).ngroups==len(s)
for key,part in t.query("year==2026 and interval!='10s'").groupby(keys[:-1]):
    extract=lambda st:part[part.strategy==st][['at','close','qty','net']].reset_index(drop=True)
    pd.testing.assert_frame_equal(extract('SELL'),extract('F'),check_exact=True)
for k,d in [('summary',s),('trades',t),('decisions',log)]:
    d.to_csv(D/('all_'+k+'.csv'),index=False,float_format='%.8f')
def fmt(x):
    return f'{x:,.2f}'.replace(',','@').replace('.',',').replace('@','.')
def table(cols,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in cols.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr'+(' class="focus"' if 'Recalibrado' in row else '')+'>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def compare(df):
    types={'SELL':'Só SELL','F':'BUY original','Recal':'Recalibrado'}
    return table('Bull vs Bear|Estratégia|N|BUY|Saldo BUY|Saldo SELL|Custos|Líquido|DD US$|DD %|Pior|Sem 5 maiores ganhos',
        [('Consultivo' if r.profile=='observe' else r.profile,types[r.strategy],int(r.n),int(r.buy),
        fmt(r.buy_net),fmt(r.sell_net),fmt(r.cost),fmt(r.net),fmt(r.dd),fmt(r.dd_pct),fmt(r.worst),fmt(r.without_best)) for r in df.itertuples()])
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.23</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eff3f8;color:#162741}
main{max-width:1380px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #d5dfea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}.focus{background:#d8f6ee}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}</style><main>
<header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.23 &nbsp; / &nbsp; BTCUSD</small>
<h1>O que as compras acrescentam às vendas?</h1>
<p>US$ 10 mil por ano · Deriv · 2025 e 2026 até 14/12 inclusive (UTC) · 152 cenários históricos. A demo permaneceu inalterada.</p></header>
<section><h2>Como ler os testes</h2>
<p>As vendas seguem o rompimento H1 da Gen F. As carteiras mistas acrescentam as compras originais ou recalibradas. Compare linhas com a mesma frequência de execução. Como só há uma posição aberta de cada vez, uma compra pode substituir uma venda e mudar o próximo lote.</p>
<p>O Bull vs Bear consultivo registra a leitura sem poder de veto. Nas demais linhas, a primeira temporalidade fornece o gráfico de entrada e a segunda confirma a direção com a última vela fechada. Todas usam a pontuação e a exigência de spread da demo, com Head Trader e Strategy Killer simulados.</p></section>"""
page+="""<section><h2>Conclusão do teste</h2>
<p><b>O SELL com Bull vs Bear consultivo é o candidato para acompanhamento.</b> Com proteção revista a cada 10 segundos, o risco de 0,50% produziu US$ 716,67 em 2025 e US$ 708,97 em 2026. O risco de 0,75% elevou o resultado e também o drawdown. Entre os dois vetos testados, H1/H4 preservou mais lucro nas vendas que M15/H1.</p>
<p>Na comparação direta de 2026, com execução M15, risco de 0,50% e filtro consultivo, as 78 compras recalibradas perderam US$ 244,04. A carteira mista ficou US$ 416,51 abaixo das vendas isoladas. A diferença inclui mudanças nas vendas executadas e no tamanho das posições. Com execução M5, as compras também perderam, somando −US$ 235,12. A liberação de mais compras não se traduziu em ganho consistente.</p>
<p>O veto M15/H1 melhorou a carteira mista frente às vendas com esse mesmo veto, mas as vendas sem veto tiveram melhor resultado. Não foi feita alteração na demo.</p></section>"""
page+="""<section><h2>Calibração trimestral do XGBoost para BUY</h2>
<p>Preservei as árvores de cada trimestre e reajustei a relação entre escore bruto e resultado esperado usando apenas compras por tendência H4, com as novas saídas, barras M15 e custos base. Usei a porção disponível dos 12 meses anteriores a cada trimestre, depois do fim do treino. Excluí operações com horizonte de 24 horas incompleto ou com lacunas na calibração. O primeiro trimestre usa histórico desde fevereiro de 2024.</p>
<p>O ajuste é linear, com peso menor para janelas sobrepostas e inclinação limitada entre 0 e 1. Quando a inclinação é zero, as compras ficam bloqueadas. A referência do treino usa US$ 10 mil, risco de 0,30% e exposição máxima de 25%. Os filtros de EV mínimo de 0,75 e volatilidade foram mantidos.</p>"""
page+=table('Trimestre|Amostra de ajuste|Inclinação|Intercepto|Sinais H4|Elegíveis antes|Elegíveis agora',[
    (r.fold,r.n,fmt(r.slope),fmt(r.offset),r.signals,r.previous,r.eligible) for r in cal.itertuples()])+'</section>'
for year,step in [(2025,'M15'),(2026,'M15'),(2026,'M5'),(2025,'10s'),(2026,'10s')]:
    for mode,rate in [('R050_35','0,50%'),('R075_35','0,75%')]:
        sel=s[(s.year==year)&(s.interval==step)&(s['mode']==mode)]
        title=f'{year} · execução {step} · risco {rate}'
        page+='<section><h2>'+title+'</h2>'+compare(sel[sel.scenario=='base'])
        page+='<details><summary>Ver estresse de custos</summary>'+compare(sel[sel.scenario=='stress'])+'</details></section>'
page+="""<section><h2>Método e limites</h2><ul>
<li>Os testes M15 cobrem os dois anos em base comum. O teste M5 cobre 2026. O histórico de 10 segundos contém somente janelas selecionadas na Gen 5.22. Por isso usamos essa resolução apenas na comparação das vendas. Os resultados de frequências diferentes não são somáveis.</li>
<li>SL inicial de 2 ATR e alvo de 3 ATR. A 0,35R, o stop passa ao ponto de equilíbrio com custos explícitos. A partir de 0,75R, o trailing acompanha a melhor cotação observada com distância de meio ATR H1 fechado. O robô simulado revisa o stop na abertura de cada intervalo. O stop prevalece em toque simultâneo com o alvo. 1R é a distância inicial ao stop.</li>
<li>Os riscos de 0,50% e 0,75% são tetos planejados. Exposição nominal de até 50%, lote máximo 0,10 e passo de 0,01. DD mede a queda desde o pico de patrimônio nas aberturas, fechamentos e execuções observados. Há lacunas e oscilações intrabar que o teste não capta.</li>
<li>Spread estimado pela última vela fechada em M15 e M5 ou bid/ask observado em 10 segundos. Swap histórico aproximado, comissão base zero, deslizamento de 0,002 por BTC por execução a mercado. Sob estresse, spread mínimo de 25, deslizamento de 2 por execução e taxa de 6 por BTC por operação completa. O spread pode alterar a seleção. Custos já descontados.</li>
<li>O relógio da simulação fecha em 15/12/2026 às 00h UTC, antes do encerramento usado na Gen 5.22. Nenhuma posição é carregada entre anos. A carteira é exclusiva de BTC e não reproduz conflitos com outros ativos. Os períodos já foram usados em pesquisas anteriores. Os números não comprovam rentabilidade futura.</li>
</ul></section></main></html>"""
(D/'BTC-Gen-523.html').write_text(page,encoding='utf8')
with ZipFile(D/'BTC-Gen-523.zip','w',ZIP_DEFLATED) as z:
    for name in ['BTC-Gen-523.html','all_summary.csv','all_trades.csv','all_decisions.csv','scores.csv','calibration.csv']:
        z.write(D/name,name)
with ZipFile(D/'BTC-Gen-523.zip') as z:
    assert z.testzip() is None
print('Verified',len(s),'runs',len(t),'trades',len(log),'decisions')
