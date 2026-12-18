from gold01 import *

# One additional complete M1. Closed bars only. Keep original barriers in place.
def wait_one(r):
    fill=fills[int(p.loc[p.id==r.id,'at'].iloc[0])]
    sign=1 if r.side=='BUY' else -1
    t=(r.end+59)//60*60
    shift=fill['spread'] if sign<0 else 0
    assert t+60<r.start+3600
    for k in range(r.end//60*60,t+1,60):
        o,h,lo,c=m1[k]
        if lo+shift<=min(fill['sl'],fill['tp']) or h+shift>=max(fill['sl'],fill['tp']):
            return r.hold
    return round((c+shift-.02*sign-r.entry)*sign*100*r.lot,2)

study=d[d.exit_type!='outro'].copy()
study['wait']=study.apply(wait_one,axis=1)
study['confirm']=np.where(study.wait>study.net,study.hold,study.wait)
study[['id','utc','side','exit_type','net','wait','confirm','hold']].to_csv(OUT/'saidas.csv',index=False)

from zipfile import ZipFile, ZIP_DEFLATED
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'




page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>XAU · Oracle Pro Ouro 01</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB Ouro 01 &nbsp; / &nbsp; XAUUSD</small>



<h1>Ouro · onde as entradas param e as perdas se formam</h1>
15 a 18 de dezembro de 2026 · até 04h54 UTC · Deriv Demo · valores em US$
<p>O risco de entrada e a saída por perda precisam de testes separados. A versão exclusiva ainda não acumulou operações para medir seu desempenho.</p>
<a href="#demo">Execuções</a><a href="#sinais">Filtros</a><a href="#saidas">Saídas</a><a href="#plano">Próximos testes</a></header>"""
assert stats(d)==[16,6,10,6.76,45.08] and len(v)==60 and len(current)==58
chosen=v[v.new>0]
assert (len(chosen),chosen.aligned.sum(),(chosen.decision=='FLAT').sum())==(10,0,4)
assert len(study)==10 and study.hold.notna().all()
page+='<section id="demo"><h2>01 · Resultado conferido no MT5</h2>'
page+='<p><b>+6,76 líquidos</b> em 16 operações do robô com identificação de modelo. A maior queda do saldo realizado foi de 45,08 entre um pico e o fundo seguinte. Acerto de 37,5%, ganho médio de 24,22 e perda média de 13,85 em valor absoluto. Sem a melhor operação, o resultado cai para −28,87.</p>'
def group(label,z):
    n,w,l,net,dd=stats(z)
    return [label,n,w,l,span(net),num(dd)]
page+=table('Recorte independente|Operações|Ganhos|Perdas|Líquido|Queda máxima',
    [group('Total',d)]+[group(str(i),z) for k in ('model','side','setup') for i,z in d.groupby(k)]+[['Exclusivo atual',0,0,0,'—','—']])
page+='''<small>Os recortes se sobrepõem. Cada queda usa apenas os fechamentos do respectivo grupo. Registros reconciliados com entrada e saída do MT5, livro do modelo e painel. O spread inicial estimado de 15,93 já está refletido nos preços. Comissão, taxa e swap somaram zero. Operações manuais e registros anteriores sem vínculo com o modelo ficam de fora.</small>
<p>As 13 operações mistas admitiam aprovação alternativa pelo modelo antigo. A operação individual do candidato também ocorreu antes da política atual. As seis vencedoras têm registros de breakeven e trailing. Isso confirma atividade da proteção, sem comprovar que cada alteração de stop foi aceita pela corretora.</p></section>
<section id="sinais"><h2>02 · O caminho de uma entrada na versão exclusiva</h2>
<p>Desde 18/12 às 00h01 UTC, o Automatic Gold usa o candidato <b>5d039be7-faa61b7e</b>. A referência antiga é registrada para comparação. A análise técnica em M5 produz propostas, o XGBoost aceita apenas escores positivos. O Head Trader, o Bull vs Bear e o Risk Wall podem vetar a execução. Esses controles entraram em momentos diferentes.</p>
<p>Risco configurado de 0,50% por operação, limite diário de 3%, semanal de 5%, intervalo de 15 minutos e spread máximo de 45 pontos. As distâncias de referência são 2 ATR para o stop e 3 ATR para o alvo, com adaptações por regime.</p>'''
page+=table('Avaliações M5 registradas|Quantidade|Proporção',[[k,n,num(100*n/len(current),1)+'%'] for k,n in counts.most_common()])
page+='''<p>O principal bloqueio vem antes do XGBoost. Em 49 de 58 avaliações a força combinada ficou abaixo de 0,20. Com a rede recorrente desativada no ouro, vale testar a calibração do peso técnico antes de alterar esse limite.</p>
<p><b>Venda de 18/12 às 00h55 UTC.</b> O novo modelo marcou +0,070 R e a referência −0,103 R. O Risk Wall bloqueou 0,07 lote porque a distância de 7,17 até o stop implicava risco de 50,19 frente a 48,81 disponíveis. O cálculo arredonda ao passo mais próximo. Arredondar para baixo daria 0,06 lote e 43,02 de risco antes de custos. Na simulação com esse lote, a venda teria atingido o stop e perdido 43,26. O bloqueio funcionou.</p></section>
<section><h2>03 · Mesmas 60 propostas, dois modelos</h2>
<p>Recalculei os escores com os vetores originais, conferi os valores registrados e fixei a mesma regra de saída. É uma comparação de sinais individuais. Os horários podem se sobrepor, o lote é o de cada proposta e não há restrições de carteira. As somas abaixo não representam o resultado de uma conta.</p>'''
page+=table('Critério aplicado|Sinais|Ganhos|Soma líquida|Custo elevado|Média|Sem o melhor',
    [[r.rule,r.n,r.wins]+([span(r.net),span(r.stress),span(r.avg),span(r.without_best)] if r.n else ['—']*4) for r in sim.itertuples()])
page+='''<p>Das dez aprovações do candidato, o Bull vs Bear teria votado no sentido oposto em seis e ficado neutro em quatro. Esta reconstrução usa as M5 fechadas disponíveis, o último M15 fechado e a cotação registrada. Não são dez vetos observados na demo.</p>
<p><b>Dependência do período.</b> As três compras vencedoras do candidato ocorreram em propostas de 15/12, antes da política mista. Nas 41 propostas das fases mista e exclusiva, o antigo selecionou nove e somou +217,86. O novo selecionou seis e somou −268,89. Há poucos dias, possível sobreposição com o treino e nenhuma validação independente aqui.</p>
<small>O caminho de preço usa M1, stop e alvo originais e prazo de 60 minutos. Spread inicial constante, deslizamento de 0,02 no preço por entrada e saída a mercado ou stop. Cenário elevado com spread dobrado sobre o mesmo bid e deslizamento de 0,05. Alvo executado no preço. Custos elevados mantêm os sinais fixos. As 60 propostas tiveram desfecho nos dois cenários. O cálculo descarta toques ambíguos, lacunas e viradas de sessão.</small></section>
<section id="saidas"><h2>04 · O que aconteceu depois dos fechamentos por perda</h2>
<p>O XGBoost pode revisar uma posição negativa a partir de três minutos e antes de dez minutos. A revisão do modelo é única. O gestor de posições (SPM) também pode encerrar perdas. Os dois mecanismos tiveram efeitos diferentes.</p>'''
page+=table('Mecanismo|Casos|MT5|Esperar uma M1|Confirmar piora|SL/TP até 60 min',[[k,len(z)]+[span(z[c].sum()) for c in ('net','wait','confirm','hold')] for k,z in study.groupby('exit_type')])
page+='''<small>Esperar uma M1 fecha ao fim da primeira vela completa após a saída, mantendo as barreiras originais. Confirmar piora encerra nesse instante se o resultado não melhorou, senão mantém até stop, alvo ou 60 minutos desde a entrada. Entrada real, spread inicial e deslizamento de 0,02 na saída a mercado ou stop. Sem novas mudanças de stop. A comparação usa apenas os dez casos encerrados com perda e não reproduz a gestão completa.</small>'''
page+=table('Data UTC|Lado|Saída|MT5|Esperar uma M1|Confirmar piora|SL/TP até 60 min',[[r.utc,r.side,r.exit_type,span(r.net),span(r.wait),span(r.confirm),span(r.hold)] for r in study.itertuples()])
page+='''<p>Esperar uma M1 melhorou dois dos cinco casos do XGBoost e piorou três. Deixar correr até o prazo ou as barreiras dependeu de duas recuperações de 16/12. Sem a maior delas, o total simulado cairia de +21,52 para −44,68. Adiar todas as saídas em uma vela teria aumentado o prejuízo combinado em 19,18.</p></section>
<section id="plano"><h2>05 · Próximos testes para XAUUSD</h2>
<p>O Alpha Hunter deixou três hipóteses em observação e reprovou doze. O Backtest Factory reprovou seis. Os valores abaixo seguem o dimensionamento próprio do laboratório e não são diretamente comparáveis aos da demo.</p>'''
page+=table('Em observação|Operações|Custos|Líquido|Custo elevado, líquido|Queda máxima',[[r['model'],r['n'],num(r['cost']),span(r['net']),span(r['stress']),num(r['dd'])] for r in g['alpha']['rows'] if r['status']=='watch'])
page+='''<ol><li>Reproduzir a estratégia com o orçamento de risco de 0,50%, preço executável e reserva para custos. Arredondar o lote para baixo e recusar se o mínimo exceder o limite. Manter o Risk Wall.</li>
<li>Separar BUY e SELL. Comparar modelo antigo, candidato e técnica em janelas cronológicas fora do treino. Testar a confirmação M15 para vendas e a tendência M5 para compras. Medir a taxa de aprovação do Bull vs Bear por tipo de entrada e o efeito de vetar apenas a direção contrária.</li>
<li>Manter a proteção do SPM como controle. Variar apenas o momento da saída do XGBoost, com os mesmos stops e trailing. Avaliar todas as posições, inclusive as vencedoras.</li>
<li>Comparar saldo líquido, drawdown incluindo perdas abertas, tempo de recuperação, custos elevados e dependência das melhores operações em 2025 e 2026, conforme cobertura dos dados. Reservar a última janela para validação.</li></ol></section>
<details><summary>Extrato das 16 operações da demo</summary>'''
page+=table('Entrada UTC|Lado|Estratégia|Política|Lote|Duração (s)|Líquido',[[r.utc,r.side,r.setup,r.model,num(r.lot),r.seconds,span(r.net)] for r in d.itertuples()])
page+='</details><small>Oracle Pro · diagnóstico local Ouro 01 · horário UTC · nenhum ajuste aplicado na VPS</small></main></html>'
(OUT/'Ouro-01.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'dados-ouro-01.zip','w',ZIP_DEFLATED) as bundle:
    for name in ['Ouro-01.html','operacoes.csv','propostas.csv','comparacao.csv','saidas.csv']:
        bundle.write(OUT/name,name)
with ZipFile(OUT/'dados-ouro-01.zip') as bundle:
    assert bundle.testzip() is None and page.count('<table>')==page.count('</table>')==7
    print(bundle.namelist(),len(page))
