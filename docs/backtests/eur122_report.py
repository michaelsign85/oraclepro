"""Offline EURUSD report, with an interactive matrix and trade audit."""
from eur111_data import OUT as REF,pd,np
OUT=REF.parent/'eurusd-122'
from pathlib import Path
import html,zipfile,hashlib,json
files=['resumo','anual','regimes','operacoes','monte_carlo']
df,annual,reg,t,mc=(pd.read_csv(OUT/(n+'.csv')) for n in files)
windows=['Deriv 2022–26','Tickmill 2020–21','Deriv T4 2021']
costs={'base':'Base','alto':'Altos','extremo':'Extremos','1min':'Base + 1 min','5min':'Base + 5 min','extremo5':'Extremos + 5 min'}
models=list('0ABCDEF')
names=['B-C original','EV ≥ 0,05R','EV ≥ 0,10R','D1 menos restritivo','Alta H4','Treino 12 meses','Treino 24 meses']
scores=pd.read_csv(OUT/'previsao_erro.csv')
def quality(w,c):
    return ['Janela de treino','Sinais','EV positivo','EV médio (R)','Retorno médio (R)','Erro médio absoluto','Com EV positivo','Demais'],[
        [dict(previsto_R='Crescente',ev12='12 meses',ev24='24 meses')[v.modelo],v.n,v.aceita,*[val(x,4) for x in (v.ev,v.real,v.mae,v.com,v.sem)]] for v in pair(scores,w,c).itertuples()]
counter=pd.read_csv(OUT/'impacto.csv')
def changes(w):
    x=counter[counter.janela==w].set_index('modelo').loc[models].reset_index()
    return ['Regra','Compras','Excluídas','Perdas evitadas','Das quais <0,25R','Das quais ≥0,5R','US$ evitados','US$ sacrificados','Novas','US$ novas','Efeito lotes','Δ líquido','Líquido'],[
        [v.modelo,v.n,v.vetos,v.perdas_evitadas,v.vetos_fracas,v.vetos_devolvidas,val(v.evitado),val(v.sacrificado),v.novas,val(v.novas_liquido),val(v.lotes),val(v.delta),val(v.liquido)] for v in x.itertuples()]
def losses():
    loss=pd.read_csv(OUT/'diagnostico_perdas.csv')
    return ['Recorte','Grupo','N','Ganhos','Perdas','Soma ganhos','Soma perdas','Bruto','Custos','Líquido','EV estimado','R realizado'],[
        [r.tipo,r.grupo,r.n,r.wins,r.loss,*map(val,[r.ganhos,r.perdas,r.bruto,r.custos,r.liquido]),val(r.ev,3),val(r.real,3)] for r in loss.itertuples()]
comp=pd.read_csv(OUT/'comparacao_121.csv')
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
    assert len(z)==7
    rows=[]
    z=z.set_index('modelo').loc[models].reset_index()
    for r in z.itertuples():
        days='—' if not r.n else val(r.dias_recuperacao,1) if pd.notna(r.dias_recuperacao) else ('Em aberto' if r.n else '—')
        rows.append([r.modelo,names[models.index(r.modelo)],int(r.n),val(r.custos),val(r.liquido),val(r.liquido-z.liquido.iloc[0]),pct(r.anual),pct(r.dd_m1_pct),int(r.seq),days,
            pct(r.p_perda) if r.n>5 else '—',pct(r.dd_p95) if r.n>5 else '—'])
    return ['Regra','Estratégia','N','Custos','Líquido','Δ vs origem','DD anual','DD total','Perdas seg.','Dias até recuperar','MC negativo','DD P95'],rows
def compare(w,c):
    z=pair(comp,w,c).sort_values('modelo')
    return ['Regra','Origem 1.21','N anterior','N atual','Líquido anterior','Líquido atual','Δ líquido','Δ custos','Δ DD (p.p.)','Δ DD P95 (p.p.)'],[
        [v.modelo,'B-C',int(v.n_121),int(v.n),val(v.liquido_121),val(v.liquido),val(v.delta_liquido),val(v.delta_custos),val(v.delta_dd_m1_pct),val(v.delta_dd_p95)] for v in z.itertuples()]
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
    return ['Regra','Ganhos','Perdas','Breakeven acionado na saída','Bruto','Execução','Swap','Líquido','US$ por 100 de risco'],[[r.modelo,int(r.ganhos),int(r.perdas),int(r.be),val(r.bruto),val(r.custos-r.swap),val(r.swap),val(r.liquido),val(r.ret100)] for r in z.set_index('modelo').loc[models].reset_index().itertuples()]
def stress(w):
    net=df[df.janela==w].pivot(index='modelo',columns='cenario',values='liquido')
    return ['Regra',*costs.values()],[[k,*[val(net.at[k,c]) for c in costs]] for k in models]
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
    stem='EURUSD-Gen-1.22'
    parts=['# EURUSD · Gen 1.22 · Rompimento de Londres',notes,'Valores em US$. Dias de recuperação desde o pico da maior queda encadeada. MC em blocos de cinco, omitido para amostras de até cinco operações.']
    windows2=['2021–23',*windows]
    parts.extend(['## B-C · Diagnóstico de 2021 a 2023',markdown(losses())])
    parts.append('## Mudanças nas entradas · cenário base')
    for label in windows2:parts.extend(['### '+label,markdown(changes(label))])
    matrix=[]
    for w in windows:
        one=[]
        parts.extend(['## Cenários · '+w,markdown(stress(w))])
        for c,caption in costs.items():
            tables=[rank(w,c),years(w,c),impact(w,c),compare(w,c),quality(w,c)]
            groups=[breakdown(w,c,k) for k in models]
            parts.extend(['## '+w+' · '+caption,*map(markdown,tables),*[s for k,g in zip(models,groups) for s in ['### Regimes e saídas · '+k,markdown(g)]]])
            one.append([render(tables[0]),render(tables[1]),[render(tab) for tab in groups],render(tables[2]),render(stress(w)),render(tables[3]),render(tables[4])])
        matrix.append(one)
    parts.append(method)
    (OUT/(stem+'.md')).write_text('\n\n'.join(parts),encoding='utf8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Oracle Pro · EURUSD · Gen 1.22</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1430px;padding:clamp(12px,3vw,45px);background:#0b1320;color:#e2ebfa;font:15px/1.5 system-ui}small{font-weight:650;letter-spacing:2px;color:#77e0c7}
h1{font-size:clamp(25px,4vw,42px);margin:6px 0}h2{font-size:20px;margin:26px 0 6px}p{max-width:1080px;color:#c2cfe4;margin:10px 0}aside{border-left:3px solid #ecb355;padding-left:18px;margin:19px 0}nav{display:flex;flex-wrap:wrap;gap:16px;padding:14px 0;background:#0b1320}
select{border:1px solid #425372;background:#182840;color:white;border-radius:8px;padding:9px;margin-left:6px;font:inherit}
.scroll{overflow:auto;border-radius:10px;border:1px solid #263955}table{border-collapse:collapse;font-size:14px;text-align:right;font-variant-numeric:tabular-nums;width:100%;white-space:nowrap}
th,td{padding:10px 12px;border-bottom:1px solid #273751}th{color:#b8cce4;background:#19273c}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#172237}
tr:hover td,tr.sel td{background:#1a3e47}td.down{color:#ff998c}summary{cursor:pointer;color:#75d8cf;font-size:18px}details{margin-top:22px}a{color:#75d8cf}#warn{color:#edc77c}#audit{margin-top:14px}
</style><small>ORACLE PRO &nbsp; / &nbsp; EURUSD &nbsp; / &nbsp; GEN 1.22</small>
<h1>EURUSD · Rompimento de Londres</h1><p>BUY M15 · Proteção M1 · US$ 10.000 por ano · Simulação local</p>"""
    page+='<aside>'+''.join('<p>'+html.escape(n)+'</p>' for n in notes.splitlines())+'</aside>'
    page+='<nav><label>Histórico<select id="w">'+options(windows)+'</select></label><label>Custos e atraso<select id="c">'+options(costs.values())+'</select></label><label>Destacar regra<select id="k">'+options(models)+'</select></label></nav>'
    page+="""<p id="warn"></p><h2>Resultado por estratégia</h2>
<p>Valores em US$ após custos. Risco de 0,50% por compra. DD anual é a pior queda dentro de um ano. DD total encadeia os anos. Os dias contam desde o pico até a recuperação do maior DD total. Monte Carlo usa 10 mil trajetórias em blocos de cinco.</p>
<div id="score"></div><h2>XGBoost · expectativa antes da compra</h2><p>Médias de retorno líquido em unidades de risco. Cada janela é avaliada sobre os mesmos sinais que passaram no filtro diário original, antes do veto por valor esperado. A coluna de erro mede o desvio absoluto médio em R.</p><div id="xgb"></div><h2>Comparação com a Gen 1.21</h2><p>0 reproduz a B-C original. As demais regras alteram apenas um critério cada. Diferenças negativas de custos e drawdown indicam redução.</p><div id="prev"></div><h2>Lucro anual e dependência de ganhos</h2><div id="year"></div>
<h2>Lucro líquido nos seis cenários</h2><div id="stress"></div><h2>Execução e custos</h2><p>Os custos de execução incluem spread e deslizamento. O breakeven identifica o motivo da saída, que pode ter saldo diferente de zero.</p><div id="impact"></div><h2 id="title"></h2><p>Cada tipo de classificação divide a mesma carteira. Evite somar tipos diferentes. O regime usa médias H4. A volatilidade compara o ATR horário à mediana histórica.</p><div id="groups"></div>
"""
    page+='<h2>B-C · Diagnóstico de 2021 a 2023</h2><p>Tickmill em 2021 e Deriv em 2022 e 2023. Cada recorte descreve as mesmas 45 compras. As faixas de movimento medem o maior ganho observado em fechamento M1 ou saída, em unidades do risco inicial.</p>'+render(losses())
    page+='<h2>Impacto dos filtros de entrada</h2><p>Cenário base. Perdas evitadas e ganhos perdidos usam os lotes originais. A coluna de lotes isola o efeito de recalcular o tamanho das compras restantes. As duas colunas de perdas por faixa usam o maior ganho observado antes do stop.</p>'
    for label in windows2:page+='<details><summary>'+label+'</summary>'+render(changes(label))+'</details>'
    page+='<details><summary>Metodologia e limitações</summary>'
    page+=''.join('<h2>'+html.escape(line[3:])+'</h2>' if line.startswith('## ') else '<p>'+html.escape(line)+'</p>' for line in method.splitlines() if line)
    page+='</details><script>const data='+json.dumps(matrix,ensure_ascii=False)+',codes='+json.dumps(models)+';'
    page+="""
const el=id=>document.getElementById(id);
function draw(){
 const w=+el('w').value, c=+el('c').value, k=+el('k').value, section=data[w][c];
 el('warn').textContent=['Histórico utilizado nas otimizações anteriores. O ano de 2026 termina em 18 de dezembro.','Preços da Tickmill com custos simulados comparáveis à Deriv. Aquecimento iniciado em 2019.','Trimestre adicional anterior à janela principal da Deriv.'][w];
 el('xgb').innerHTML=section[6];el('score').innerHTML=section[0];el('prev').innerHTML=section[5];el('impact').innerHTML=section[3];el('stress').innerHTML=section[4];el('year').innerHTML=section[1];
 for(const row of el('prev').querySelectorAll('tbody tr'))if(row.cells[0].textContent===codes[k])row.classList.add('sel');
 el('groups').innerHTML=section[2][k];el('title').textContent='Regimes e saídas · '+codes[k];
 for(const tab of ['score','year','stress'])el(tab).querySelectorAll('tbody tr')[k].classList.add('sel');
}
el('k').value='0';for(const id of ['w','c','k'])el(id).onchange=draw;draw();</script></html>"""
    (OUT/(stem+'.html')).write_text(page,encoding='utf8')
    here=Path(__file__).parent
    paths=[*sorted(OUT.glob('*.csv')),OUT/(stem+'.md'),OUT/(stem+'.html'),*sorted(here.glob('eur122*.py'))]
    paths.extend(here/f'eur{name}.py' for name in ['121','121_test','120','120_test','119','119_test','118','118_test','117','117_test','116','116_test','115','115_test','114','114_test','113','113_test','111','111_data','110','110_mc','19','16','15','14','14_prep','13','13_prep','12','11','11_data','11_cnn'])
    with zipfile.ZipFile(OUT/(stem+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(OUT/(stem+'.zip')) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        print('ZIP OK',len(z.namelist()))
def diagnostics():
    notes=['Entre 2021 e 2023 houve 27 stops em 45 compras da B-C. Dessas 27 perdas, 13 chegaram a +0,5R e 13 ficaram abaixo de +0,25R. A perda já era de US$ 414,40 antes de US$ 127,81 em custos.']
    notes.append('C melhorou o resultado das duas fontes com o filtro diário menos restritivo. Na Deriv, sem 2025, sobrariam US$ 65,34. Na Tickmill, sem as cinco maiores vitórias, haveria perda de US$ 39,63. Em custos extremos com cinco minutos de atraso C perdeu US$ 47,92 na Deriv.')
    notes.append('D reduziu as perdas de 2021 a 2023 para US$ 159,87 em 20 compras. Eliminou 15 stops e 10 compras lucrativas. O XGBoost da referência previu em média +0,136R para as 45 entradas desse período. O resultado médio foi −0,251R.')
    for w in windows[:2]:
        g=pair(df,w,'base').set_index('modelo')
        k=g.loc[list('ABCDEF')].liquido.idxmax()
        notes.append(f'{w} · {k} teve o maior resultado entre as seis mudanças. Líquido de US$ {val(g.loc[k].liquido)} em {g.loc[k].n} operações. Sem as cinco melhores, US$ {val(g.loc[k].sem5)}.')
    notes.append('As fontes cobrem períodos diferentes. O quarto trimestre de 2021 da Deriv é um diagnóstico separado. Estes históricos já foram usados na pesquisa.')
    return '\n'.join(notes)

if __name__=='__main__':
    build(diagnostics(),"""## B-C · Rompimento de Londres · apenas compras

A referência usa o primeiro fechamento M15 acima da máxima asiática nas velas iniciadas entre 08h e antes de 12h de Londres. A amplitude de 00h às 08h deve medir entre 1 e 3 ATR14 H1. A entrada é um minuto depois da confirmação, com informação disponível até o fechamento desse minuto. Um veto encerra a busca do dia. O trailing começa em 1R e acompanha o maior fechamento M1 a uma distância igual ao maior entre 0,35R e três ATR14 M1. Outra saída ocorre no retorno à máxima asiática ou abaixo, em fechamento M1 com EMA20 M15 abaixo da EMA50 e em queda. Stop e alvo continuam ativos.

0 · Referência B-C da Gen 1.21. Exige expectativa de resultado líquido positiva do XGBoost e ausência de baixa D1. Baixa D1 exige que a última sessão encerrada às 17h de Nova York feche abaixo da EMA20, com EMA20 inferior à EMA50 e em queda frente a cinco sessões antes. Cada ajuste abaixo altera apenas uma condição.

A e B · Expectativa mínima de 0,05R e 0,10R, respectivamente. R é o risco inicial da operação.

C · Veta a baixa D1 somente quando a diferença EMA50 menos EMA20 for de pelo menos 0,25% do preço de fechamento diário.

D · Exige adicionalmente EMA20 H4 acima da EMA50 e EMA20 superior à de três barras H4 antes. Todas as barras devem estar fechadas.

E e F · Substituem o histórico crescente por janelas móveis de 12 e 24 meses de calendário. Quando o histórico ainda é curto, usam apenas o trecho disponível na própria fonte. Na Tickmill, o treino de 24 meses começa a divergir do crescente em abril de 2021. Em 2020, ambos usam o mesmo histórico.

## Treino temporal

XGBRegressor com 40 árvores, profundidade 2, taxa 0,05, min_child_weight 3 e regularização L2 de 5. Treino por fonte e janela com ao menos 20 exemplos. No começo de cada trimestre entram apenas exemplos já encerrados e iniciados mais de oito horas antes. As 17 variáveis incluem direção e inclinação diárias, força e posição do rompimento, distância à máxima, eficiência, amplitude, volatilidade, tendência, RSI, custo, momento e calendário. Os primeiros exemplos de treino sem médias diárias completas conservam valores ausentes. Todos os exemplos de avaliação exigem atributos completos. O modelo é fixo no trimestre. A previsão é de resultado após custos sob a gestão original da família B.

Os testes de custos e atrasos repetem as decisões sem retreino. Cada carteira recalcula o lote em função de seu próprio saldo.

## Dados e execução

Deriv Demo de 2022 até 18/12/2026 às 17h UTC, com aquecimento desde maio de 2021. O trimestre final de 2021 é uma avaliação separada iniciada em outubro. Tickmill Demo usa 2019 para aquecimento e treino, seguido dos anos 2020–2021 para avaliação. A meia-noite do servidor Tickmill equivale a 17h de Nova York na conversão usada. Conferimos a correlação das variações de fechamento por minuto no trecho comum. O histórico da Tickmill recebe a mesma estrutura de custos da Deriv com seu próprio spread observado. Não equivale a uma simulação das tarifas específicas de outra conta. Como as fontes e períodos mudam juntos e existe sobreposição em 2021, não somamos as carteiras.

O risco é de até 0,50% do saldo. O lote é arredondado para baixo em etapas de 0,01 e limitado a 50. Para todas as regras, medimos a distância do stop a partir do preço pago, em 1,8 vezes o ATR14 H1 simples, com piso técnico da corretora. O alvo fica a 3 ATR. Atingir o gatilho de lucro de liquidação no fechamento do minuto habilita o breakeven ajustado ao deslizamento de saída e ao swap já pago, respeitando a distância de 22 pontos. A mudança só vale no minuto seguinte. Uma lacuna ou um swap posterior pode resultar em perda. O stop prevalece em empate intraminuto, salvo se a abertura já tiver atingido o alvo.

Janela geral de dados de 02h a 19h UTC, com cobertura mínima de 12 minutos na M15 e 50 minutos na H1. Uma posição por carteira. Prazo de oito horas com corte trimestral e saída antes do fim de semana. A carteira aguarda desde a entrada no mínimo 15 minutos, 30 após perda e 60 após a terceira perda consecutiva. Bloqueio após perda de 3% do saldo de abertura do dia. As carteiras reiniciam o ano com US$ 10.000 e carregam o saldo entre trimestres.

O custo base inclui spread da M1 anterior com piso de 0,8 pip e deslizamento de 0,1 pip por execução a mercado. Compra no ask, saída no bid. Alvo executado no preço contratado. Sem comissão adicional. O swap BUY estimado no snapshot da Deriv é de US$ 11,44 por lote às 17h de Nova York, triplo às quartas. Há provisão no risco se a operação puder chegar à virada. A cobrança ocorre se a posição passar pela virada. As taxas históricas podem variar.

Altos equivale a 1,5 vez spread e swap, com 0,3 pip de deslizamento. Extremos equivale a duas vezes spread e swap, com 0,5 pip. Atrasos de um e cinco minutos mudam apenas a entrada, mantendo o ATR do sinal e recalculando a carteira. O cenário combinado soma custos extremos e cinco minutos de atraso. Sem cotação no minuto pedido, descartamos a oportunidade. Custos já descontados uma vez do resultado.

## Risco e limitações

Nenhuma perda excedeu o limite planejado no cenário base. No teste de atraso de cinco minutos, uma execução da regra C em 10/07/2023 atingiu perda de aproximadamente 0,501%. O diagnóstico de 2021 a 2023 soma valores em dólares de anos distintos, com Tickmill em 2021 e Deriv em 2022 e 2023. Os custos reportados já integram o líquido. O ganho máximo considera os fechamentos de minuto e a saída. A observação de lucro temporário não prova que uma mudança de stop teria aumentado o resultado total.

O lucro agregado soma os anos sem capitalização entre anos. DD anual mostra a pior queda dentro de um ano, com marcação nos fechamentos M1 e na saída. DD total encadeia as trajetórias anuais proporcionalmente sem recalcular lotes. A recuperação mede dias corridos do pico da maior queda encadeada até recuperar o pico. Se o período termina antes, a recuperação está em aberto. Quedas intraminuto podem ser maiores.

Monte Carlo usa 10 mil trajetórias com reposição por regra e cenário em blocos circulares de cinco operações. Na base há também blocos de dez, quando possível. São compostos os retornos percentuais, incluindo os custos e os extremos internos de cada negócio. A frequência de término negativo vale para o horizonte de cada amostra, sem equivalência a uma probabilidade anual. O DD P95 é a queda que 95% das simulações não excederam. Essa simulação não recria sinais, retreinamento, spreads inéditos ou um regime novo. Há viés de seleção por comparar seis ajustes nos mesmos históricos já estudados.

## Reprodução

Execute eur122_test.py, eur122.py, eur122_mc.py, eur122_loss.py e eur122_report.py, nessa ordem, com docs/backtests, deployed/pilot/engine e a raiz do projeto no PYTHONPATH. Requer os caches das gerações 1.4 e 1.11, os sinais da 1.17 e operações, resumo e previsões de 1.21, as especificações EURUSD e o ambiente Python do projeto. O pacote inclui scripts e resultados derivados, sem as bases M1.""")
