from gold11 import OUT as REF
OUT=REF.parent/"gold-12"
import pandas as pd
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'




page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>XAU · Oracle Pro Ouro 1.2</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.25}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB Ouro 1.2 &nbsp; / &nbsp; XAUUSD</small>



<h1>Ouro · quando permitir vendas?</h1>
<p>Seis experimentos · 2025 e 2026 até 18/12 às 04h UTC · XAUUSD · risco de 0,50% · valores em US$</p>
<a href="#gen">Gen 1.1 e 1.2</a><a href="#wf">Treino cronológico</a><a href="#mes">Mês a mês</a><a href="#metodo">Como testei</a></header>"""
s=pd.read_csv(OUT/'resumo.csv')
m=pd.read_csv(OUT/'mensal.csv')
train=pd.read_csv(OUT/'treinos.csv')
assert len(train)==48 and (train.last_label_by<train.test_start).all() and len(s)==100
labels={'A':'A · Referência','B':'B · Baixa diária','C':'C · Baixa H4','D':'D · M15 e H1','E':'E · ADX crescente','F':'F · Treino separado'}
def group(k,side,sc):
    z=s[(s.training.isin([k,'separate']))&(s.portfolio==side)&(s.scenario==sc)]
    return z.set_index(['year','experiment'])
def detail(year,k,side):
    base=group(k,side,'Base')
    high=group(k,side,'Alto')
    rows=[]
    for code in ('AF' if side=='BUY' else 'ABCDEF'):
        r=base.loc[year,code]
        h=high.loc[year,code]
        delta=r.net-base.loc[year,'A'].net
        rows.append([labels[code],r.n,(num(r.win_pct,1)+'%' if r.n else '—'),num(r.cost),span(r.net),span(delta),num(r.dd_usd),num(r.dd_pct)+'%',(num(r.pf) if r.n else '—'),num(h.cost),span(h.net),num(h.dd_pct)+'%'])
    return table('Experimento|Ordens|Acerto|Custo|Líquido|Δ vs. A|DD US$|DD %|Fator lucro|Custo alto|Líq. alto|DD alto',rows)
def months(k,sc):
    z=m[(m.portfolio=='Ambos')&(m.training.isin([k,'separate']))&(m.scenario==sc)].pivot(index='month',columns='experiment',values='net').reindex(columns=list('ABCDEF')).fillna(0)
    for year in ('2025','2026'):
        q=z.loc[z.index.str.startswith(year)]
        print(k,sc,year,'positive',(q>0).sum().tolist(),'without best',(q.sum()-q.max()).round(2).tolist())
    return table('Mês|A|B|C|D|E|F',[[month]+[span(x) for x in row] for month,row in z.iterrows()])
page+='''<section><h2>Nenhuma das seis versões resistiu aos dois anos no teste cronológico</h2>
<p>A referência da Gen 1.1 tinha lucro nos dois anos no teste retrospectivo. Quando refiz o treino a cada trimestre usando só o passado, todas as carteiras combinadas terminaram 2025 no negativo. Com custos elevados, todas perderam nos dois anos.</p>
<p><b>B eliminou todas as vendas de 2025.</b> Nesse ano, seu resultado corresponde integralmente às compras. D obteve o maior líquido de 2026 no controle cronológico com custos normais, mas passou de +1.309,50 para −641,56 com custos elevados. F aumentou a perda e o drawdown de 2025 em relação ao treino conjunto.</p>
<p>O controle muda tanto a época quanto os exemplos de treino em relação à Gen 1.1. A diferença entre resultados não quantifica isoladamente o efeito da sobreposição de dados. Os modelos da demo permaneceram intactos.</p></section>
<section><h2>O que muda em cada carteira</h2>
<p>O teste A repete o novo XGBoost da Gen 1.1. B a E mantêm as regras de compra e alteram uma única condição para vender. F treina modelos de entrada e saída próprios para cada direção, sem os filtros B a E.</p>
<p><b>Leia também o controle cronológico.</b> A a E usam inicialmente os modelos de dezembro de 2026. Eles podem ter aprendido com parte do período estudado. No controle, o XGBoost é treinado novamente antes de cada trimestre, usando somente exemplos anteriores. F é o mesmo nas duas tabelas.</p></section>'''
for k,title,ident in [('fixed','01 · Comparação direta com a Gen 1.1','gen'),('pooled','02 · Controle cronológico trimestral','wf')]:
    page+=f'<section id="{ident}"><h2>{title}</h2>'
    if k=='fixed':page+='<p>A reproduziu o número de operações, custos, líquido, saídas por IA e drawdown nas 12 combinações originais de período, carteira e cenário. A diferença entre F e A inclui a mudança de janela de treino.</p>'
    else:page+='<p>A a E usam um modelo conjunto por tarefa para BUY e SELL. A comparação entre F e este A mede o efeito de treinar por direção nas mesmas datas e com as mesmas variáveis. Cada trimestre utiliza dados anteriores ao seu início.</p>'
    for year in [2025,2026]:
        page+=f'<h3>{year} · Compras e vendas na mesma carteira</h3>'+detail(year,k,'Ambos')
        for side in ['SELL','BUY']:
            page+=f'<details><summary>{year} · {side} independente</summary>'+detail(year,k,side)+'</details>'
    page+='<small>Os valores de custo já estão descontados. Cada carteira começa com 10.000. As operações de BUY e SELL compartilham o capital e o intervalo entre entradas na carteira conjunta. As duas carteiras individuais não devem ser somadas. A a E têm o mesmo BUY isolado.</small></section>'
page+='<section id="mes"><h2>03 · Lucro líquido mensal</h2>'
for k,title in [('fixed','Gen 1.1 como referência'),('pooled','Controle cronológico')]:
    for sc in ('Base','Alto'):
        page+=f'<details><summary>{title} · custo {sc.lower()}</summary>'+months(k,sc)+'</details>'
page+='''</section><section id="metodo"><h2>04 · Protocolo e limites</h2><ul>
<li>B exige que o fechamento diário esteja abaixo da EMA 21 e esta abaixo da EMA 55. C aplica a mesma regra em H4. D exige as duas condições em M15 e em H1 simultaneamente. B ignora sessões com menos de seis horas de dados. Os períodos são UTC e só velas encerradas entram no cálculo.</li>
<li>E exige ADX de Wilder de 14 períodos em M5 maior que na vela anterior, sem piso adicional. Mede intensidade. A direção vem do sinal de venda original.</li>
<li>O treino cronológico começa com 95.524 minutos da Deriv desde 24/09/2024. A cada trimestre, usa histórico acumulado com peso reduzido pela metade a cada 60 dias e apenas propostas com horizonte completo de 60 minutos anterior ao corte. O treinamento usa o cenário de custos altos, 43 variáveis, profundidade 2 e 60 árvores por ajuste. A entrada estima o retorno em unidades de risco. A saída estima a vantagem de encerrar a primeira perda observada entre os minutos 3 e 9.</li>
<li>Amostra da Gen 1.1 com 693.451 velas M1. Primeira proposta em 08/01/2025, última em 18/12/2026. As regras de entrada usam M5 e contexto H1. Stop e alvo de referência de 2 e 3 ATR com ajustes de regime. Prazo de 60 minutos. Toques simultâneos favorecem o stop. Excluídas janelas incompletas e períodos próximos da virada. Sem swap ou comissão extra.</li>
<li>Spread do último minuto fechado com valor positivo e deslizamento de 0,02 por onça na entrada e na saída a mercado ou stop. Custo alto usa 1,5 vez o spread e 0,05 de deslizamento. As entradas e os lotes são recalculados. Teto de 45 pontos de spread.</li>
<li>Risco planejado de até 0,50% por operação com volume arredondado para baixo. Lote de 0,01 até 1, uma posição, intervalo de 15 minutos e suspensão diária a partir de perda realizada de 3%. Drawdown medido no fechamento M1 e nas saídas. Os piores recuos percentual e monetário podem ocorrer em datas diferentes.</li>
<li>Estudo isolado, sem Head Trader, Bull vs Bear, risco entre ativos, SPM, breakeven ou trailing. Os dados de 2025 e 2026 já orientaram a escolha das hipóteses. Os resultados precisam de validação prospectiva.</li></ul></section></main></html>'''
(OUT/'Ouro-1.2.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'Ouro-1.2.zip','w',ZIP_DEFLATED) as pack:
    for name in ['Ouro-1.2.html','mensal.csv','resumo.csv','operacoes.csv','treinos.csv']:pack.write(OUT/name,name)
with ZipFile(OUT/'Ouro-1.2.zip') as pack:assert pack.testzip() is None
assert page.count('<table>')==page.count('</table>')==16
print(s[(s.portfolio!='Ambos')&(s.scenario=='Base')][['training','year','portfolio','experiment','n','net','dd_pct']].round(2).to_string(index=False))
