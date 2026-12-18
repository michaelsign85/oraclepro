from gold11 import OUT as REF
OUT=REF.parent/"gold-14"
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




page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>XAU · Oracle Pro Ouro 1.4</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.45}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
.scroll th{position:sticky;top:0}td:first-child{font-weight:600}tr:has(td:first-child strong){background:#e3f6f2}td:nth-child(2){text-align:left}details[open]{border-color:#8ca9c7}p{max-width:106ch}h3{font-size:18px}.tag{color:#165e55;background:#ddf7ef;padding:4px 9px;border-radius:4px;font-size:13px}@media print{.scroll{overflow:visible}table{font-size:9px}td,th{padding:4px}section{break-inside:avoid}}</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB Ouro 1.4 &nbsp; / &nbsp; XAUUSD</small>



<h1>Ouro · cinco regras de compra com o mesmo SELL</h1>
<p>Deriv Demo · XAUUSD · de 08/01/2025 a 18/12/2026 às 04h UTC · US$ 10 mil por ano · risco de 0,50%</p>
<a href="#carteira">Carteiras</a><a href="#compras">Compras isoladas</a><a href="#efeito">Efeito nas vendas</a><a href="#mensal">Mês a mês</a><a href="#metodo">Método</a></header>"""
s=pd.read_csv(OUT/'resumo.csv')
monthly=pd.read_csv(OUT/'mensal.csv')
train=pd.read_csv(OUT/'treinos.csv')
assert len(train)==32 and (train.last_label_by<train.test_start).all()
assert len(s[s.portfolio=='Ambos'])==44
labels={'A':'A · Só SELL','B':'B · EMA21 + H1','C':'C · EMA21 + H4','D':'D · Rompimento','E':'E · Reteste','F':'F · Volume + ADX'}
names={'Tech':'Técnica','XGB':'XGBoost','SELL':'Referência'}
def subset(year,side,sc):
    return s[(s.year==year)&(s.portfolio==side)&(s.scenario==sc)].set_index(['experiment','policy'])
def comparison(year,side):
    base=subset(year,side,'Base')
    high=subset(year,side,'Alto')
    rows=[]
    for code,policy in base.index.union(high.index,sort=False):
        row=[labels[code],names[policy]]
        if (code,policy) in base.index:
            r=base.loc[code,policy]
            row.extend([int(r.buys),int(r.sells),num(r.cost),span(r.net),num(r.dd_usd),num(r.dd_pct)+'%'])
        else:row.extend(['—']*6)
        if (code,policy) in high.index:
            h=high.loc[code,policy]
            row.extend([num(h.cost),span(h.net),num(h.dd_pct)+'%'])
        else:row.extend(['—']*3)
        rows.append(row)
    return table('Regra|BUY|Compras|Vendas|Custos|Líquido|DD US$|DD %|Custo alto|Líq. alto|DD alto',rows)
def effect(year,sc):
    a=subset(year,'Ambos',sc)
    return table('Regra|BUY|Propostas BUY|Aceitas|Líq. BUY|Líq. SELL|Vendas ausentes|Vendas extras|Δ líquido|Meses +|Sem melhor mês',[
        [labels[c],names[k],int(r.buy_proposals),int(r.buy_allowed),span(r.buy_net),span(r.sell_net),int(r.missed),int(r.extra),span(r.delta),int(r.positive_months),span(r.ex_best_month)] for (c,k),r in a.iterrows()])
def month_table(sc,policy):
    sub=monthly[(monthly.scenario==sc)&(monthly.portfolio=='Ambos')&monthly.policy.isin([policy,'SELL'])]
    a=sub.pivot(index='month',columns='experiment',values='net').reindex(index=pd.period_range('2025-01','2026-12',freq='M').astype(str),columns=list('ABCDEF'))
    return table('Mês|A|B|C|D|E|F',[[month]+[span(x) if pd.notna(x) else '—' for x in row] for month,row in a.iterrows()])
page+='''<section id="carteira"><h2>O filtro de volume e ADX com XGBoost merece validação</h2>
<p>F com XGBoost foi a única combinação que superou o SELL sozinho em ambos os anos e nos dois cenários de custos. Com custo base, acrescentou US$ 633,35 em 2025 e US$ 755,92 em 2026. O recuo máximo passou de 8,26% para 11,04% em 2025 e de 4,75% para 8,20% em 2026.</p>
<p>Com custo alto, a vantagem sobre A caiu para US$ 101,53 e US$ 192,25. F com técnica pura teve o maior lucro de 2025, mas ficou abaixo de A em 2026 com custos altos. D com XGBoost liderou 2026, mas perdeu US$ 65,35 em 2025 com custos altos.</p>
<p><b>Risco de concentração.</b> A carteira F com XGBoost terminou 2025 em −24,03 ao excluir o melhor mês e em −394,54 na mesma verificação com custos elevados. A vantagem em relação ao SELL sozinho ocorreu em sete meses de 2025 e oito de 2026 no cenário base. Ainda não há evidência suficiente para promover a estratégia.</p>\n<p>O rompimento independente D gerou 5.412 propostas elegíveis no cenário base. O XGBoost aprovou 1.596 antes dos limites de carteira. Essa amostra permite examinar os rompimentos que o filtro de Bollinger do seletor antigo restringia.</p></section>'''
page+='''<section id="tabelas"><h2>01 · Carteiras com SELL M15 + H1</h2>
<p>A é a referência sem compras. Nas linhas B a F só a regra de compra muda. O custo já está descontado do líquido. As três colunas à direita repetem o teste com spread e deslizamento maiores. DD é a queda máxima desde o pico da carteira.</p>'''
for year in [2025,2026]:
    page+=f'<h3>{year}</h3>'+comparison(year,'Ambos')
page+='''</section><section id="compras"><h2>02 · Compras isoladas</h2>
<p>Estas simulações retiram todas as vendas. O saldo e os lotes evoluem separadamente. Por isso, estes resultados não devem ser somados ao SELL de referência. Um traço indica ausência de operações.</p>'''
for year in [2025,2026]:
    page+=f'<h3>{year}</h3>'+comparison(year,'BUY')
page+='</section><section id="efeito"><h2>03 · Contribuição das compras</h2><p>As propostas aceitas ainda passam pelo controle de capital e de horário. As contagens de vendas ausentes e extras comparam os horários de venda com a referência A. A variação do líquido também reflete o redimensionamento dos lotes. A última coluna exclui o melhor mês sem recalcular o saldo.</p>'
for year in [2025,2026]:
    for sc in ['Base','Alto']:
        page+=f'<details {"open" if sc=="Base" else ""}><summary>{year} · custo {sc.lower()}</summary>'+effect(year,sc)+'</details>'
page+='</section><section id="mensal"><h2>04 · Líquido por mês</h2><p>Carteira conjunta. Um traço indica um mês sem operações. Janeiro de 2025 e dezembro de 2026 são parciais.</p>'
for policy in ['Tech','XGB']:
    for sc in ['Base','Alto']:
        page+=f'<details><summary>{names[policy]} · custo {sc.lower()}</summary>'+month_table(sc,policy)+'</details>'
page+='''</section><section id="metodo"><h2>05 · Como foi feito o teste</h2>
<ul><li><b>A.</b> SELL aprovado pelo modelo trimestral da Gen 1.3 com último fechamento abaixo da EMA21, e EMA21 abaixo da EMA55, tanto em M15 como H1. A venda tem prioridade em caso de sinais simultâneos.</li>
<li><b>B e C.</b> Compras técnicas do Automatic Gold que tocam a EMA21 em M5 e fecham em alta acima dela, após fechamento anterior acima da média. Exigem fechamento acima da EMA21 e esta acima da EMA55 no H1 (B) ou H4 (C).</li>
<li><b>D.</b> Duas M5 fechadas acima da máxima das 20 velas anteriores à primeira. As versões D, E e F geram sinais independentes do seletor original, sem veto superior das Bandas de Bollinger. Stop de 2 ATR e alvo de 3 ATR.</li>
<li><b>E.</b> Depois de uma M5 romper a máxima das 20 anteriores no fechamento, a primeira vela que toca o nível e fecha acima dele confirma a compra. O prazo é de seis velas e um fechamento no nível ou abaixo cancela o sinal.</li>
<li><b>F.</b> Mesma confirmação de D, com volume de ticks da vela que rompeu acima da média das 20 anteriores e ADX de Wilder de 14 períodos subindo nessa vela. O volume de ticks mede atividade de cotações.</li></ul>
<p><b>Walk-forward.</b> Oito janelas trimestrais. Aquecimento desde setembro de 2024. O último resultado de treino antecede o início de cada trimestre. O histórico de 2025 e 2026 já orientou hipóteses anteriores. Uma confirmação em dados inéditos continua necessária.</p>
<p>As compras técnicas usam stop, alvo e limite de 60 minutos. O XGBoost exige estimativa positiva na entrada e pode encerrar na primeira avaliação negativa da posição entre os minutos 3 e 9 se a vantagem estimada de sair for positiva. SELL, B e C usam as previsões conjuntas da Gen 1.2. D, E e F compartilham novos modelos de compra ajustados na união dos rompimentos e retestes, uma amostra por horário. São 43 variáveis e treino com custos elevados, com meia-vida dos pesos de 60 dias. O arquivo de treinos distingue os 16 ajustes reutilizados dos 16 novos.</p>
<p>Cada carteira parte de US$ 10.000 em cada ano. Risco planejado de até 0,50% por operação, lote arredondado para baixo em passos de 0,01 até 1 lote, uma posição, intervalo mínimo de 15 minutos e bloqueio a partir de 3% de perda realizada no dia. Drawdown medido no fechamento M1 e nas saídas. O maior recuo em dinheiro e o percentual podem ocorrer em datas diferentes.</p>
<p>Entrada após M5 encerrada. Spread do último minuto completo com valor positivo. Deslizamento de 0,02 por onça na entrada e na saída a mercado ou por stop. Na simulação elevada, spread multiplicado por 1,5 e deslizamento de 0,05. O limite de spread é 45 pontos. O cenário recalcula aprovações e volume. Sem swap ou comissão adicional. Histórico da Deriv Demo com janelas incompletas e horários próximos da virada excluídos. Em caso de toque duplo, o stop prevalece. O cálculo não reproduz ticks, SPM, trailing nem filtros de carteira entre ativos.</p></section></main></html>'''
(OUT/'Ouro-1.4.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'Ouro-1.4.zip','w',ZIP_DEFLATED) as pack:
    for name in ['Ouro-1.4.html','mensal.csv','resumo.csv','operacoes.csv','treinos.csv']:pack.write(OUT/name,name)
with ZipFile(OUT/'Ouro-1.4.zip') as pack:assert pack.testzip() is None
assert page.count('<table>')==page.count('</table>')==12 and '>nan' not in page.lower()
print(len(s),len(page),(OUT/'Ouro-1.4.zip').stat().st_size)
