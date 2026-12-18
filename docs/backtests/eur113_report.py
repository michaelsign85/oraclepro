"""Offline EURUSD report, with an interactive matrix and trade audit."""
from eur111_data import OUT as REF,pd,np
OUT=REF.parent/'eurusd-113'
from pathlib import Path
import html,zipfile,hashlib,json
files=['resumo','anual','regimes','avaliacao_xgb','operacoes','monte_carlo']
df,annual,reg,detail,t,mc=(pd.read_csv(OUT/(n+'.csv')) for n in files)
windows=['Deriv 2022–26','Tickmill 2020–21','Deriv T4 2021']
costs={'base':'Base','alto':'Altos','extremo':'Extremos','1min':'Base + 1 min','5min':'Base + 5 min','extremo5':'Extremos + 5 min'}
models=['B1','B2','B3','B4','B5','B6']
names=['Rompimento H1 + H4','Reteste EMA20','Retomada M15','Londres','Captura de liquidez','XGBoost BUY']
for g in [t,annual]:
    g['janela']=np.where(g.fonte=='tick',windows[1],np.where(g.ano==2021,windows[2],windows[0]))
def val(x,dec=2):
    if pd.isna(x):return '—'
    return f'{x:,.{dec}f}'.replace(',','_').replace('.',',').replace('_','.')
def pct(x):
    return val(x)+'%' if pd.notna(x) else '—'
def pair(z,w,c):
    return z[(z.janela==w)&(z.cenario==c)]
def rank(w,c):
    z=pair(df,w,c)
    assert len(z)==6
    rows=[]
    for r in z.itertuples():
        days='—' if not r.n else val(r.dias_recuperacao,1) if pd.notna(r.dias_recuperacao) else ('Em aberto' if r.n else '—')
        rows.append([r.modelo,names[models.index(r.modelo)],int(r.n),val(r.custos),val(r.liquido),pct(r.anual),pct(r.dd_m1_pct),int(r.seq),days,
            pct(r.p_perda) if r.n>5 else '—',pct(r.dd_p95) if r.n>5 else '—'])
    return ['Regra','Estratégia','N','Custos','Líquido','DD anual','DD total','Perdas seg.','Dias até recuperar','MC negativo','DD P95'],rows
def years(w,c):
    z=pair(annual,w,c)
    ys=sorted(z.ano.unique())
    return ['Regra',*map(str,ys),'Sem 5 maiores','Sem melhor ano','Pior operação'],[[k,*[val(z[(z.modelo==k)&(z.ano==y)].liquido.sum()) for y in ys],
        val(r.sem5) if r.n>5 else '—',val(r.sem_ano) if len(ys)>1 else '—',val(r.pior)] for k in models for r in pair(df,w,c).query('modelo==@k').itertuples()]
def breakdown(w,c,k):
    z=pair(reg,w,c)
    return ['Grupo','Classe','N','Ganhos','Perdas','Custos','Líquido','Pior','Por US$ 100 de risco'],[[r.tipo,r.grupo,int(r.n),int(r.ganhos),int(r.perdas),val(r.custos),val(r.lucro),val(r.pior),val(r.ret100)] for r in z[z.modelo==k].itertuples()]
def impact(w,c):
    z=pair(df,w,c)
    return ['Regra','Ganhos','Perdas','Breakeven acionado na saída','Bruto','Execução','Swap','Líquido','US$ por 100 de risco'],[[r.modelo,int(r.ganhos),int(r.perdas),int(r.be),val(r.bruto),val(r.custos-r.swap),val(r.swap),val(r.liquido),val(r.ret100)] for r in z.itertuples()]
def stress(w):
    net=df[df.janela==w].pivot(index='modelo',columns='cenario',values='liquido')
    return ['Regra',*costs.values()],[[k,*[val(net.at[k,c]) for c in costs]] for k in models]
def xgb():
    return ['Histórico','Ano','Oportunidades','Aceitas','Previsão média em R','Resultado médio em R'],[[r.fonte,r.ano,r.total,r.aceitos,val(r.previsto_selecao,3),val(r.realizado_selecao,3)] for r in detail.itertuples()]
def markdown(tab):
    header,rows=tab
    return '\n'.join('| '+' | '.join(map(str,line))+' |' for line in [header,['---']*len(header),*rows])
def render(tab):
    header,rows=tab
    def cell(s,tag):
        color=' class="down"' if str(s).startswith('-') else ''
        return f'<{tag}{color}>'+html.escape(str(s))+'</'+tag+'>'
    return '<div class="scroll"><table><thead><tr>'+''.join(cell(v,'th') for v in header)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(cell(v,'td') for v in line)+'</tr>' for line in rows)+'</tbody></table></div>'
def options(d):
    return ''.join(f'<option value="{i}">{name}</option>' for i,name in enumerate(d))
def build(notes,method):
    stem='EURUSD-Gen-1.13'
    parts=['# EURUSD · Gen 1.13 · BUY M15, H1 e H4',notes,'Valores em US$. Dias de recuperação desde o pico da maior queda encadeada. MC em blocos de cinco, omitido para amostras de até cinco operações.']
    matrix=[]
    for w in windows:
        one=[]
        parts.extend(['## Cenários · '+w,markdown(stress(w))])
        for c,caption in costs.items():
            tables=[rank(w,c),years(w,c),impact(w,c)]
            groups=[breakdown(w,c,k) for k in models]
            parts.extend(['## '+w+' · '+caption,*map(markdown,tables),'### Regimes e saídas · B1',markdown(groups[0])])
            one.append([render(tables[0]),render(tables[1]),[render(tab) for tab in groups],render(tables[2]),render(stress(w))])
        matrix.append(one)
    parts.extend(['## XGBoost · oportunidades antes das restrições da carteira',markdown(xgb()),method])
    (OUT/(stem+'.md')).write_text('\n\n'.join(parts),encoding='utf8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Oracle Pro · EURUSD · Gen 1.13</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1430px;padding:clamp(12px,3vw,45px);background:#0b1320;color:#e2ebfa;font:15px/1.5 system-ui}small{font-weight:650;letter-spacing:2px;color:#77e0c7}
h1{font-size:clamp(25px,4vw,42px);margin:6px 0}h2{font-size:20px;margin:26px 0 6px}p{max-width:1080px;color:#c2cfe4;margin:10px 0}aside{border-left:3px solid #ecb355;padding-left:18px;margin:19px 0}nav{display:flex;flex-wrap:wrap;gap:16px;padding:14px 0;background:#0b1320}
select{border:1px solid #425372;background:#182840;color:white;border-radius:8px;padding:9px;margin-left:6px;font:inherit}
.scroll{overflow:auto;border-radius:10px;border:1px solid #263955}table{border-collapse:collapse;font-size:14px;text-align:right;font-variant-numeric:tabular-nums;width:100%;white-space:nowrap}
th,td{padding:10px 12px;border-bottom:1px solid #273751}th{color:#b8cce4;background:#19273c}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#172237}
tr:hover td,tr.sel td{background:#1a3e47}td.down{color:#ff998c}summary{cursor:pointer;color:#75d8cf;font-size:18px}details{margin-top:22px}a{color:#75d8cf}#warn{color:#edc77c}#audit{margin-top:14px}
</style><small>ORACLE PRO &nbsp; / &nbsp; EURUSD &nbsp; / &nbsp; GEN 1.13</small>
<h1>Estratégias de compra no EURUSD</h1><p>H1 e H4 · Proteção M1 · US$ 10.000 por ano · Simulação local</p>"""
    page+='<aside>'+''.join('<p>'+html.escape(n)+'</p>' for n in notes.splitlines())+'</aside>'
    page+='<nav><label>Histórico<select id="w">'+options(windows)+'</select></label><label>Custos e atraso<select id="c">'+options(costs.values())+'</select></label><label>Destacar regra<select id="k">'+options(models)+'</select></label></nav>'
    page+="""<p id="warn"></p><h2>Resultado por estratégia</h2>
<p>Valores em US$ após custos. Risco de 0,50% por compra. DD anual é a pior queda dentro de um ano. DD total encadeia os anos. Os dias contam desde o pico até a recuperação do maior DD total. Monte Carlo usa 10 mil trajetórias em blocos de cinco.</p>
<div id="score"></div><h2>Lucro anual e dependência de ganhos</h2><div id="year"></div>
<h2>Lucro líquido nos seis cenários</h2><div id="stress"></div><h2>Execução e custos</h2><p>Os custos de execução incluem spread e deslizamento. O breakeven identifica o motivo da saída, que pode ter saldo diferente de zero.</p><div id="impact"></div><h2 id="title"></h2><p>Cada tipo de classificação divide a mesma carteira. Evite somar tipos diferentes. O regime usa médias H4. A volatilidade compara o ATR horário à mediana histórica.</p><div id="groups"></div>
"""
    page+='<details><summary>Previsões do XGBoost por ano</summary><p>Oportunidades isoladas com custos base, antes das restrições de carteira. Os números independem dos filtros do painel.</p>'+render(xgb())+'</details><details><summary>Metodologia e limitações</summary>'
    page+=''.join('<h2>'+html.escape(line[3:])+'</h2>' if line.startswith('## ') else '<p>'+html.escape(line)+'</p>' for line in method.splitlines() if line)
    page+='</details><script>const data='+json.dumps(matrix,ensure_ascii=False)+',codes='+json.dumps(models)+';'
    page+="""
const el=id=>document.getElementById(id);
function draw(){
 const w=+el('w').value, c=+el('c').value, k=+el('k').value, section=data[w][c];
 el('warn').textContent=['Histórico utilizado nas otimizações anteriores. O ano de 2026 termina em 18 de dezembro.','Preços da Tickmill com custos simulados comparáveis à Deriv. Treino iniciado em 2019.','Trimestre adicional anterior à janela principal da Deriv.'][w];
 el('score').innerHTML=section[0];el('impact').innerHTML=section[3];el('stress').innerHTML=section[4];el('year').innerHTML=section[1];
 el('groups').innerHTML=section[2][k];el('title').textContent='Regimes e saídas · '+codes[k];
 for(const tab of ['score','year','stress'])el(tab).querySelectorAll('tbody tr')[k].classList.add('sel');
}
el('k').value='0';for(const id of ['w','c','k'])el(id).onchange=draw;draw();</script></html>"""
    (OUT/(stem+'.html')).write_text(page,encoding='utf8')
    here=Path(__file__).parent
    paths=[*sorted(OUT.glob('*.csv')),OUT/(stem+'.md'),OUT/(stem+'.html'),*sorted(here.glob('eur113*.py'))]
    paths.extend(here/f'eur{name}.py' for name in ['111','111_data','110','110_mc','19','16','15','14','14_prep','13','13_prep','12','11','11_data','11_cnn'])
    with zipfile.ZipFile(OUT/(stem+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(OUT/(stem+'.zip')) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        print('ZIP OK',len(z.namelist()))
def diagnostics():
    z=df[(df.anos>1)&(df.cenario=='base')]
    notes=[]
    for w in windows[:2]:
        g=z[(z.janela==w)&(z.modelo!='B6')&(z.n>0)]
        winner=g.loc[g.liquido.idxmax()]
        annual_best=pair(annual,w,'base')
        annual_best=annual_best[annual_best.modelo==winner.modelo]
        notes.append(f'{w} · {winner.modelo}, {winner.regra}, teve o maior resultado líquido entre as cinco regras técnicas. Foram US$ {val(winner.liquido)} em {winner.n} compras, com US$ {val(winner.custos)} de custos e drawdown anual máximo de {pct(winner.anual)}. Anos positivos {int(winner.positivos)} de {int(winner.anos)}.')
    notes.append('B6 · '+ ' / '.join(f'{r.janela}, {int(r.n)} compras, US$ {val(r.liquido)} líquidos' for r in z[z.modelo=='B6'].itertuples())+'. Não há Monte Carlo com cinco operações ou menos.')
    good=[]
    for k in models:
        sample=df[(df.anos>1)&(df.modelo==k)&(df.cenario.isin(["base","alto"]))]
        if len(sample)==4 and (sample.liquido>0).all():good.append(k)
    notes.append(('Positivas nas duas fontes com os custos base e altos · '+', '.join(good)+'.') if good else 'Nenhuma regra apresentou lucro nas duas fontes tanto com custos base quanto com custos altos.')
    notes.append('Os seis testes têm o mesmo stop, alvo e breakeven. O XGBoost opera sozinho no B6. As duas fontes cobrem períodos diferentes e seus saldos não devem ser somados. O trimestre extra da Deriv aparece separado.')
    notes.append('Com um minuto de atraso, B4 passou a lucrar na Deriv e continuou negativa na Tickmill. B6 gerou poucas operações nas duas janelas principais. Seus resultados de Monte Carlo são insuficientes para decidir sobre a estratégia.')
    return '\n'.join(notes)

if __name__=='__main__':
    build(diagnostics(),"## Seis estratégias BUY independentes\n\nUma carteira por estratégia, fonte e cenário. Se uma sessão termina antes do prazo e a próxima cotação fica fora do trimestre, usamos o último fechamento disponível no trimestre. O arquivo cortes.csv registra horários afetados, inclusive os exemplos isolados para o treino. Sinais gerados no fechamento das velas, execução na abertura do próximo minuto com cotação disponível no horário previsto. As regras e os parâmetros foram definidos para este experimento antes da leitura dos resultados. Nenhuma estratégia usa sinais de venda.\n\nB1 · Rompimento H1. O fechamento supera a máxima das 20 H1 anteriores, sem rompimento na vela precedente. No último H4 fechado, EMA20 acima da EMA50 e acima do seu valor de três H4 atrás.\n\nB2 · Reteste da EMA20. Mesma tendência de alta H4 de B1, EMA20 H1 acima da EMA50 H1 e fechamento anterior acima da EMA20. A mínima toca ou cruza a média, e a vela de alta fecha acima dela.\n\nB3 · Retomada M15. EMA20 H1 acima da EMA50. Pelo menos uma das duas M15 anteriores é de baixa. A vela seguinte é positiva e fecha acima da máxima anterior, com RSI14 M15 crescente e de pelo menos 55.\n\nB4 · Londres. Primeiro fechamento M15 acima da máxima entre meia-noite e 8h, durante as quatro primeiras horas a partir das 8h locais de Londres. Ajuste sazonal do fuso inglês. Exige ao menos 30 velas M15 com no mínimo 12 minutos cotados na faixa anterior. A sessão asiática é representada por essa faixa.\n\nB5 · Captura de liquidez. A mínima da última M15 atravessa a menor mínima das 20 velas de 15 minutos anteriores contíguas, mas a vela fecha positiva e acima do suporte rompido. Esse padrão é uma aproximação com preços, sem dados de ordens.\n\nB6 · XGBoost de regressão treinado somente em BUY. Cada H1 elegível gera um exemplo isolado, com os mesmos custos base, proteção, alvo e corte trimestral da carteira. O alvo é o resultado líquido final dividido pelo risco inicial. O modelo avalia retorno, tendência H1/H4, corpo, RSI, distâncias das máximas, mínimas e EMA20, horário, dia da semana, volatilidade e custo sobre ATR. Entra quando a previsão supera 0,10R. O filtro é independente das demais entradas.\n\nUsamos janelas expansivas por fonte, 48 árvores, profundidade máxima 2, taxa 0,045 e semente 1601. A cada trimestre só entram no treino rótulos com desfecho conhecido antes do início e sinais anteriores ao corte em mais de oito horas. Os exemplos de treinamento podem se sobrepor. A carteira executa no máximo uma operação simultânea. Reutilizamos os mesmos escores nos cenários de custo e atraso. O arquivo avaliacao_xgb.csv mede previsões sobre oportunidades isoladas, incluindo as que não couberam na carteira.\n\n## Dados e execução\n\nDeriv Demo de 2022 até 18/12/2026 às 17h UTC, com aquecimento e treino desde maio de 2021. O trimestre final de 2021 é uma avaliação separada iniciada em outubro com o treino disponível nessa data. Tickmill Demo usa 2019 para aquecimento e treino, seguido dos anos 2020–2021 para avaliação. A meia-noite do servidor Tickmill equivale a 17h de Nova York na conversão usada. Conferimos a correlação das variações de fechamento por minuto no trecho comum. O histórico da Tickmill recebe a mesma estrutura de custos da Deriv com seu próprio spread observado. Não equivale a uma simulação das tarifas específicas de outra conta. Como as fontes e períodos mudam juntos e existe sobreposição em 2021, não somamos as carteiras.\n\nO risco é de até 0,50% do saldo. O lote é arredondado para baixo em etapas de 0,01 e limitado a 50. Medimos a distância do stop a partir do preço pago, em 1,8 vezes o ATR14 H1 simples, com piso técnico da corretora. O alvo fica a 3 ATR. Atingir 0,50R de lucro de liquidação no fechamento do minuto habilita o breakeven ajustado ao deslizamento de saída e ao swap já pago, respeitando a distância de 22 pontos. A mudança só vale no minuto seguinte. Uma lacuna ou um swap posterior pode resultar em perda. O stop prevalece em empate intraminuto, salvo se a abertura já tiver atingido o alvo.\n\nSinais de 02h a 19h UTC, com cobertura mínima de 12 minutos na M15 e 50 minutos na H1. Uma posição por carteira. Prazo de oito horas com corte trimestral e saída antes do fim de semana. A carteira aguarda desde a entrada no mínimo 15 minutos, 30 após perda e 60 após a terceira perda consecutiva. Bloqueio após perda de 3% do saldo de abertura do dia. As carteiras reiniciam o ano com US$ 10.000 e carregam o saldo entre trimestres.\n\nO custo base inclui spread da M1 anterior com piso de 0,8 pip e deslizamento de 0,1 pip por execução a mercado. Compra no ask, saída no bid. Alvo executado no preço contratado. Sem comissão adicional. O swap BUY estimado no snapshot da Deriv é de US$ 11,44 por lote às 17h de Nova York, triplo às quartas. Há provisão no risco se a operação puder chegar à virada. A cobrança ocorre se a posição passar pela virada. As taxas históricas podem variar.\n\nAltos equivale a 1,5 vez spread e swap, com 0,3 pip de deslizamento. Extremos equivale a duas vezes spread e swap, com 0,5 pip. Atrasos de um e cinco minutos mudam apenas a entrada, preservando as distâncias do sinal e recalculando a carteira. O cenário combinado soma custos extremos e cinco minutos de atraso. Sem cotação no minuto pedido, descartamos a oportunidade. Custos já descontados uma vez do resultado.\n\n## Risco e limitações\n\nO lucro agregado soma os anos sem capitalização entre anos. DD anual mostra a pior queda dentro de um ano, com marcação nos fechamentos M1 e na saída. DD total encadeia as trajetórias anuais proporcionalmente sem recalcular lotes. A recuperação mede dias corridos do pico da maior queda encadeada até recuperar o pico. Se o período termina antes, a recuperação está em aberto. Quedas intraminuto podem ser maiores.\n\nMonte Carlo usa 10 mil trajetórias com reposição por regra e cenário em blocos circulares de cinco operações. Na base há também blocos de dez, quando possível. São compostos os retornos percentuais, incluindo os custos e os extremos internos de cada negócio. A frequência de término negativo vale para o horizonte de cada amostra, sem equivalência a uma probabilidade anual. O DD P95 é a queda que 95% das simulações não excederam. Essa simulação não recria sinais, retreinamento, spreads inéditos ou um regime novo. Há viés de seleção por comparar seis estratégias nos mesmos históricos já estudados.\n\n## Reprodução\n\nNo projeto local, execute eur113_test.py, eur113.py, eur113_mc.py e eur113_report.py na ordem. Inclua docs/backtests, deployed/pilot/engine e a raiz no PYTHONPATH. É necessário ter os caches locais da Gen 1.4 e 1.11, as especificações de EURUSD e as dependências Python do projeto. O pacote contém os scripts e resultados derivados, sem as bases M1 ou credenciais.")
