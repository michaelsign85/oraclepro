from gold11 import OUT as REF
OUT=REF.parent/"gold-13"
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




page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>XAU · Oracle Pro Ouro 1.3</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.35}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB Ouro 1.3 &nbsp; / &nbsp; XAUUSD</small>



<h1>Ouro · as compras melhoram a carteira?</h1>
<p>SELL confirmado em M15 e H1 · cinco filtros de BUY · XAUUSD · 0,50% por operação · valores em US$</p>
<a href="#anual">Ano a ano</a><a href="#separado">BUY isolado</a><a href="#efeito">Efeito nas vendas</a><a href="#meses">Por mês</a><a href="#metodo">Método</a></header>"""
s=pd.read_csv(OUT/'resumo.csv')
m=pd.read_csv(OUT/'mensal.csv')
train=pd.read_csv(OUT/'treinos.csv')
assert len(train)==16 and (train.last_label_by<train.test_start).all()
assert len(s[s.portfolio=='Ambos'])==28
labels=dict(A='A · Só SELL',B='B · Alta diária',C='C · Alta H4',D='D · Alta M15 e H1',E='E · Pullback EMA21',F='F · Rompimento',G='Controle · BUY sem filtro')
def subset(year,side,sc):
    return s[(s.year==year)&(s.portfolio==side)&(s.scenario==sc)].set_index('experiment')
def detail(year,side):
    base=subset(year,side,'Base')
    high=subset(year,side,'Alto')
    rows=[]
    for code in labels:
        if code=='A' and side=='BUY':continue
        row=[labels[code]]
        if code in base.index:
            r=base.loc[code]
            row.extend([int(r.buys),int(r.sells),num(r.cost),span(r.net),num(r.dd_usd),num(r.dd_pct)+'%',int(r.positive_months)])
        else: row.extend(['—']*7)
        if code in high.index:
            h=high.loc[code]
            row.extend([num(h.cost),span(h.net),num(h.dd_pct)+'%'])
        else:row.extend(['—']*3)
        rows.append(row)
    return table('Experimento|BUY|SELL|Custos|Líquido|DD US$|DD %|Meses positivos|Custos altos|Líq. alto|DD alto',rows)
def contribution(year,sc):
    a=subset(year,'Ambos',sc)
    return table('Experimento|BUY líquido|SELL líquido|Vendas ausentes|Outras vendas|Δ vendas|Δ total vs. A|Sem melhor mês',[
        [labels[c],span(r.buy_net),span(r.sell_net),int(r.missing_sells),int(r.added_sells),span(r.sell_delta),span(r.delta),span(r.ex_best_month)] for c,r in a.iterrows()])
def months(side,sc):
    a=m[(m.portfolio==side)&(m.scenario==sc)].pivot(index='month',columns='experiment',values='net')
    columns=list('ABCDEFG' if side=='Ambos' else 'BCDEFG')
    a=a.reindex(index=pd.period_range('2025-01','2026-12',freq='M').astype(str),columns=columns)
    return table('Mês|'+'|'.join(columns),[[month]+[span(x) if pd.notna(x) else '—' for x in row] for month,row in a.iterrows()])
page+='''<section id="anual"><h2>A venda M15 + H1 continua como referência</h2>
<p>Nenhum filtro de compras aumentou o lucro líquido da carteira nos dois anos. Em 2025, o pullback na EMA21 acrescentou US$ 175,61 ao resultado e elevou o drawdown de 8,26% para 10,77%. Em 2026, reduziu o lucro em US$ 299,79 e o drawdown subiu de 4,75% para 6,49%.</p>
<p><b>Dependência de maio de 2025.</b> Ao retirar apenas o resultado do melhor mês, o SELL sozinho passou de +70,78 para −258,87 e a carteira com pullback de +246,39 para −230,82. Em 2026, as duas permaneceram positivas sem novembro.</p>
<p><b>Rompimento com poucas oportunidades.</b> Em toda a série M5, 5.696 de 5.821 rompimentos confirmados estavam acima da posição de 82% nas Bandas de Bollinger, onde o sinal técnico de compra é bloqueado. A contagem inclui horários fora da janela de operação e condições que outros filtros também podem vetar. Nos horários e propostas elegíveis, o cenário base deixou duas propostas técnicas em 2025 e quatro em 2026. O XGBoost aprovou só uma em 2026. A amostra não permite avaliar o rompimento como estratégia independente.</p></section>'''
for year in [2025,2026]:
    page+=f'<section id="ano{year}"><h2>{year} · carteira com venda M15 + H1</h2>'+detail(year,'Ambos')
    page+='<small>DD representa o maior recuo desde o pico. O custo já foi descontado do líquido. As três últimas colunas mostram a simulação com custo elevado. A é a referência. O controle G admite todas as compras aprovadas pelo XGBoost.</small></section>'
page+='<section id="separado"><h2>Quanto rendeu cada filtro isolando as compras?</h2><p>Estas carteiras começam com saldo próprio. O volume muda conforme o saldo. Por isso, o lucro das compras isoladas pode diferir da parcela de compras na carteira conjunta. Um traço indica ausência de operações.</p>'
for yr in [2025,2026]:page+=f'<h3>{yr}</h3>'+detail(yr,'BUY')
page+='</section><section id="efeito"><h2>Efeito das compras na carteira</h2><p>O impacto total corresponde ao líquido das compras somado à variação no resultado das vendas. As vendas podem mudar de lote ou de horário porque há uma posição por vez. Vendas ausentes e outras vendas usam os horários de A como referência. A última coluna exclui o mês mais lucrativo sem recalcular os lotes.</p>'
for yr in [2025,2026]:
    for sc in ('Base','Alto'):
        page+=f'<details {"open" if sc=="Base" else ""}><summary>{yr} · custo {sc.lower()}</summary>'+contribution(yr,sc)+'</details>'
page+='</section><section id="meses"><h2>Resultado mensal líquido</h2><p>A é a carteira só de vendas. G é o controle com compras sem filtro adicional. Os meses sem operações aparecem com um traço.</p>'
for side in ('Ambos','BUY'):
    for sc in ('Base','Alto'):
        page+=f'<details><summary>{"Carteira" if side=="Ambos" else "Compras isoladas"} · custo {sc.lower()}</summary>'+months(side,sc)+'</details>'
page+='''</section><section id="metodo"><h2>Regras testadas</h2>
<ul><li><b>A · SELL.</b> O último fechamento está abaixo da EMA21 e a EMA21 abaixo da EMA55 em M15 e H1. O modelo conjunto precisa aprovar a venda. As demais carteiras mantêm essa regra.</li>
<li><b>B, C e D.</b> Exigem fechamento acima da EMA21 e EMA21 acima da EMA55, respectivamente no diário, H4 ou em M15 e H1 ao mesmo tempo. O diário ignora sessões com menos de seis horas de cotações.</li>
<li><b>E · Recuo até a EMA21.</b> A vela M5 anterior fechou acima da EMA21. A última vela tocou ou cruzou a média para baixo e fechou em alta acima dela.</li>
<li><b>F · Rompimento.</b> A penúltima M5 fechou acima da maior máxima das 20 velas que a antecederam. A última M5 fechou acima do mesmo nível, sem lacunas na janela. A compra precisa passar pela seleção técnica e pelo XGBoost originais.</li>
<li><b>G · Controle.</b> Usa todos os sinais de compra aprovados pelo modelo conjunto. A e G reproduziram as referências correspondentes da Gen 1.2 nos dois anos e nos dois cenários, incluindo custos e drawdown.</li></ul>
<h2>Validação e execução</h2>
<p>Reutilizei as previsões cronológicas da Gen 1.2 para isolar os filtros. São oito trimestres e 16 ajustes do XGBoost, com uma entrada e uma saída por trimestre, treinadas com as duas direções. Os últimos resultados usados em cada treino são anteriores ao início do trimestre. Aquecimento desde setembro de 2024 e simulação de 08/01/2025 até 18/12/2026 às 04h UTC. Os dois anos já orientaram hipóteses anteriores, portanto ainda é necessária uma validação em dados inéditos.</p>
<p>Cada carteira recomeça o ano com US$ 10 mil. Risco planejado de até 0,50% por operação, lote em passos de 0,01 limitado a 1 lote, intervalo mínimo de 15 minutos entre entradas, suspensão diária a partir de 3% de perda realizada. O drawdown considera a posição aberta ao fim de cada minuto e o saldo nas saídas.</p>
<p>Entradas em M5 fechado, contexto H1, execução com M1 da Deriv Demo. Stop e alvo de referência de 2 e 3 ATR, com ajustes do Automatic Gold. Revisão da primeira perda entre os minutos 3 e 9 e horizonte máximo de 60 minutos. O stop tem prioridade em toques ambíguos. Sem trailing, SPM ou filtros de carteira entre ativos. Excluídas janelas incompletas e entradas próximas da virada de sessão.</p>
<p>Spread do último minuto completo com valor positivo. Deslizamento de 0,02 por onça na entrada e na saída a mercado ou por stop. O cenário elevado multiplica o spread por 1,5 e usa deslizamento de 0,05. Os sinais e volumes podem mudar. Sem comissão adicional ou swap. A simulação por minuto não reproduz todos os ticks.</p>
</section></main></html>'''
(OUT/'Ouro-1.3.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'Ouro-1.3.zip','w',ZIP_DEFLATED) as pack:
    for name in ['Ouro-1.3.html','mensal.csv','resumo.csv','operacoes.csv','treinos.csv']:pack.write(OUT/name,name)
with ZipFile(OUT/'Ouro-1.3.zip') as pack:assert pack.testzip() is None
assert page.count('<table>')==page.count('</table>')==12
assert '>nan' not in page.lower()
print(len(s),len(page),(OUT/'Ouro-1.3.zip').stat().st_size)
