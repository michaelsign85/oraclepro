"""Independent arithmetic checks and printable Portuguese report for Gen 5.22."""
from pathlib import Path
from html import escape
from zipfile import ZipFile,ZIP_DEFLATED
import json
import numpy as np
import pandas as pd

D=Path(__file__).resolve().parents[3]/'quantlab-results/gen522-btc'
def read(name):
    return pd.read_csv(D/(name+'.csv'))
s,t,l,b,f=map(read,['summary','trades','decisions','buy','folds'])
keys=['year','scenario','delay','mode','arm']
assert len(s)==96 and not s.duplicated(keys).any() and not t.duplicated(keys+['at']).any()
assert not l.duplicated(keys+['at']).any()
np.testing.assert_allclose(t.net,t.side*(t.exit-t.entry)*t.qty+t.swap-t.fee,atol=1e-7)
np.testing.assert_allclose(t.cost,t.spread+t.slip+t.fee-t.swap,atol=3e-8)
assert (t.risk_pct<=np.where(t['mode']=='R050_35',.500001,.750001)).all()
index=s.set_index(keys)
for key,book in t.groupby(keys):
    r=index.loc[key]
    assert len(book)==r.n and abs(book.net.sum()-r.net)<.0001 and abs(book.cost.sum()-r.cost)<.0001
    assert abs(book.net.min()-r.worst)<.0001
    assert (pd.to_datetime(book['at']).values[1:]>pd.to_datetime(book.close).values[:-1]).all()
    assert r.n+sum(json.loads(r.blocks).values())==(166 if key[0]==2025 else 152)
assert (b.ev_ok==(b.ev>=.75)).all()
assert (b.eligible==(b.ev_ok&b.vol_ok)).all()
assert not b.query('year==2026').ev_ok.any() and not s.query('year==2026').buy.any()
assert l[l.decision=='pass'].shape[0]==len(t)
assert len(t)==len(l.query("decision=='pass'").merge(t,on=keys+['at'],validate='one_to_one'))
for mask,grp in t.groupby(keys[:-1]):
    if mask[1]=='base' and mask[2]==0:
        by_arm={key:part[['at','close','qty','net']].reset_index(drop=True)
                for key,part in grp.groupby('arm')}
        for left,right in [('-','H'),('-','K'),('-','HK'),('B','BK'),('BH','BHK')]:
            pd.testing.assert_frame_equal(by_arm[left],by_arm[right],check_exact=True)
cuts=[]
for year,group in b.groupby('year'):
    for cutoff in (.75,.60,.50,.25,0.):
        accepted=group.ev>=cutoff
        selected=accepted & group.vol_ok
        cuts.append(dict(year=year,cutoff=cutoff,proposals=len(group),ev_ok=int(accepted.sum()),
                         ev_and_vol=int(selected.sum()),with_quote=int((selected & group.quoted).sum())))
cuts=pd.DataFrame(cuts)
cuts.to_csv(D/'buy_thresholds.csv',index=False)
names={'-':'Sem B, H e K','B':'Bull vs Bear','H':'Head Trader','K':'Strategy Killer',
       'BH':'Bull + Head','BK':'Bull + Killer','HK':'Head + Killer','BHK':'Todos'}
def fmt(x):
    return f'{x:,.2f}'.replace(',','@').replace('.',',').replace('@','.')
def table(cols,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in cols.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr'+(' class="focus"' if row[0]=='Todos' else '')+'>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def compare(df):
    d=df.set_index('arm')
    return table('Filtros|Entradas|BUY|Custos|Líquido|DD US$|DD %|Pior|Sem os 5 maiores ganhos',
        [(names[k],int(r.n),int(r.buy),fmt(r.cost),fmt(r.net),fmt(r.dd),fmt(r.dd_pct),fmt(r.worst),fmt(r.without_best)) for k in names for r in [d.loc[k]]])
page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BTC · Oracle Pro 5.22</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eff3f8;color:#162741}
main{max-width:1160px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #d5dfea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:90ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}.focus{background:#d8f6ee;font-weight:650}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}tr:hover{background:#fff1cd}</style><main>
<header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.22 &nbsp; / &nbsp; BTCUSD</small>
<h1>Quais filtros mudaram o resultado?</h1>
<p>US$ 10 mil no início de cada ano · Deriv · 2025 e 2026 até 16/12 às 23h UTC · 96 cenários históricos. A demo permaneceu inalterada.</p></header>
<section><h2>Compras · da tendência H4 até a ordem</h2>
<p>A cada trimestre, o simulador usa o modelo da Gen F treinado e calibrado com o histórico anterior. O valor esperado (EV) é uma estimativa de resultado calibrada em dólares na escala do treino. O corte de 0,75 não representa uma probabilidade de acerto de 75%.</p>
<p>Em 2026, dos 265 sinais H4 de compra, apenas 9 tiveram EV não negativo. O máximo foi 0,6603. A etapa de volatilidade teria aceitado 127 candidatos isoladamente. Nenhum passou primeiro pelo EV. A queda começou no terceiro trimestre de 2025.</p>"""
page+=table('Início do trimestre|Sinais H4|EV máximo|EV ≥ 0|EV ≥ 0,75|Volatilidade isolada|Ambos',
            [(x.fold,x.n,f'{x.max_ev:.4f}'.replace('.',','),x.positive,x.ev_ok,x.vol_ok,x.eligible) for x in f.itertuples()])
page+="""<p>Em 2025, 65 compras superaram o corte de EV e 21 também passaram na volatilidade. Em 2026, a calibração teve intercepto negativo nos quatro trimestres. Os escores observados não alcançaram o corte. A causa econômica dessa mudança exige validação adicional.</p>
<p>O arquivo de 10 segundos cobre janelas dos sinais selecionados. Apenas três das 265 compras de 2026 têm cotação nos primeiros cinco minutos. Não há cobertura para medir o efeito de liberar compras com EV menor. A demo usa pesos fixos de outubro de 2026, enquanto o teste respeita os pesos disponíveis em cada trimestre.</p></section>
<section><h2>Como interpretar cada filtro</h2>
<ul><li><b>B · Bull vs Bear</b> verifica o spread e exige confirmação direcional em M5 e M15. Em condições normais, pede pelo menos cinco pontos.</li>
<li><b>H · Head Trader</b> em fase fraca exige seis pontos quando B está ativo e reduz o orçamento de 1,50% para 1,125%. Sem B, testa-se apenas o orçamento. Os dois riscos testados já estão abaixo desse limite.</li>
<li><b>K · Strategy Killer</b> pode vetar por reprovação após pelo menos 20 fechamentos em 30 dias. O histórico é refeito para cada configuração. A classificação usa apenas o BTC, sem estimativas de spread extra para resultados antigos.</li>
<li>As oito combinações preservam a lógica de sinal da Gen F, o limite de uma posição de BTC e o intervalo após três perdas em 24 horas. Os efeitos de cada filtro dependem dos demais. A simulação não reproduz conflitos com ouro ou Forex.</li></ul></section>"""
v=t.query("scenario=='base' and delay==0 and arm=='HK'").merge(
    l,on=keys+['at'],validate='one_to_one')
assert len(v)==480 and (v.decision=='pass').all()
v['reading']=np.where(v.choice==v.direction,'A favor',np.where(v.choice=='FLAT','Fora','Contra'))
evidence=v.groupby(['year','mode','reading']).net.agg(['count','sum']).reset_index()
evidence.to_csv(D/'evidence.csv',index=False,float_format='%.6f')
page+="""<section><h2>O que mudou ao retirar o veto do Bull vs Bear</h2>
<p>Com todos os filtros e risco de 0,50%, o saldo dos dois anos independentes foi US$ 244,14. Ao manter Head Trader e Strategy Killer e retirar apenas o veto B, o total passou a US$ 1.394,77 em 240 operações. A 0,75%, o lucro foi maior, com drawdown mais alto em ambos os anos. Os resultados líquidos permaneceram positivos nos testes com custos elevados.</p>
<p>O Head Trader melhorou a seleção com B em 2025 exigindo um ponto adicional. O Strategy Killer não vetou entradas na simulação principal. Com B e H, a amostra ficou abaixo dos 20 fechamentos em 30 dias necessários à reprovação. Sem B, o limite de orçamento de H não reduziu o risco nos níveis testados.</p>
<p>A tabela agrupa operações efetivamente simuladas sem o veto de B pela leitura que ele deu na entrada. É uma decomposição descritiva. Ao reativar o veto, mudam o histórico, as próximas vagas e os lotes.</p>"""
page+=table('Ano|Risco|Leitura de B|Entradas|Líquido US$',[(r.year,'0,50%' if r.mode=='R050_35' else '0,75%',r.reading,r.count,fmt(r.sum)) for r in evidence.itertuples()])
page+="""<p>Em 2025, as 20 compras com risco de 0,50% sem o veto de B somaram −US$ 28,65. As 111 posições de 2026 foram vendas. Em cada nível de risco, 61 das 240 posições tiveram algum intervalo entre cotações superior a 60 segundos. Ainda é necessário um teste com dados novos.</p></section>"""
page+="""<section><h2>Sensibilidade das compras ao corte do XGBoost</h2>
<p>Contagem antes dos demais filtros, sem simular a execução de compras novas. A coluna de cotações exige pelo menos uma leitura nos cinco minutos da entrada. Ela não garante cobertura até a saída.</p>"""
page+=table('Ano|Corte de EV|Sinais H4|Passam no EV|Passam também na volatilidade|Com cotação inicial',
            [(r.year,fmt(r.cutoff),r.proposals,r.ev_ok,r.ev_and_vol,r.with_quote) for r in cuts.itertuples()])
page+="""<p>Em 2026, baixar o corte para 0,50 liberaria apenas dois candidatos após o filtro de volatilidade. Mesmo com corte zero, restariam sete. Esses números não estimam lucro ou prejuízo.</p></section>"""
for year in [2025,2026]:
    df=s[s.year==year]
    for mode,rate in [('R050_35','0,50%'),('R075_35','0,75%')]:
        sel=df[df['mode']==mode]
        part=sel.query("scenario=='base' and delay==0")
        all_on=part[part.arm=='BHK'].iloc[0]
        page+=f'<section><h2>{year} · risco de {rate}</h2>'+compare(part)
        page+=f'<p>Com todos os filtros, entraram {all_on.buy} compras e {all_on.sell} vendas. Máximo de {int(all_on.max_n30)} fechamentos na janela móvel de 30 dias. Custos já descontados do líquido.</p></section>'
        for title,rows in [('Custos elevados',sel.query("scenario=='stress'")),('Entrada 10 segundos depois',sel.query('delay==10'))]:
            page+=f'<details><summary>{year} · {rate} · {title}</summary>'+compare(rows)+'</details>'
page+="""<section><h2>Método e limites</h2><ul>
<li>Os riscos são tetos planejados por operação. O lote respeita saldo, regra de redução após perdas, exposição máxima de 50% do saldo, teto de 0,10 lote e passo de 0,01. A proteção simulada move o stop para o ponto de equilíbrio com custos explícitos a 0,35R e acompanha o preço a partir de 0,75R, com distância de meio ATR H1 fechado. 1R é a distância inicial ao stop.</li>
<li>Foram usados 318 sinais e 37.272.817 ticks agrupados em 808.276 intervalos de 10 segundos, com janelas incompletas. O stop tem prioridade se alvo e stop forem atingidos no mesmo intervalo. O drawdown inclui posições abertas nas amostras disponíveis. Os dois anos começam com saldos independentes. A coluna sem os cinco maiores ganhos mantém as demais operações fixas.</li>
<li>Spread entre bid e ask, swap estimado pelas taxas arquivadas, comissão zero na base e deslizamento de 0,002 por BTC por execução a mercado. O estresse usa spread mínimo de 25, deslizamento de 2 por execução e taxa adicional de 6 por BTC por operação completa. O spread pode mudar as entradas aceitas. O atraso de dez segundos é testado separadamente.</li>
<li>Os mesmos períodos já foram usados em pesquisas anteriores. As classificações de risco e de desempenho representam o histórico de cada simulação. Os resultados não comprovam rentabilidade futura.</li>
</ul></section></main></html>"""
(D/'BTC-Gen-522.html').write_text(page,encoding='utf8')
with ZipFile(D/'BTC-Gen-522.zip','w',ZIP_DEFLATED) as z:
    for name in ['BTC-Gen-522.html','summary.csv','trades.csv','decisions.csv','buy.csv','folds.csv','evidence.csv','buy_thresholds.csv']:
        z.write(D/name,name)
with ZipFile(D/'BTC-Gen-522.zip') as z:
    assert z.testzip() is None
print('Verified',len(s),'runs',len(t),'trades',len(l),'decisions')
