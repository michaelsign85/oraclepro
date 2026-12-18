"""Offline EURUSD report, with an interactive matrix and trade audit."""
from eur111_data import OUT as REF,pd,np
OUT=REF.parent/'eurusd-124'
from pathlib import Path
import html,zipfile,hashlib,json
files=['resumo','anual','regimes','operacoes','monte_carlo']
df,annual,reg,t,mc=(pd.read_csv(OUT/(n+'.csv')) for n in files)
windows=['Deriv 2022–26','Tickmill 2020–21','Deriv T4 2021']
costs={'base':'Base','alto':'Altos','extremo':'Extremos','1min':'Base + 1 min','5min':'Base + 5 min','extremo5':'Extremos + 5 min'}
models=['23B','23D',*'ABCDEF']
names=['1.23 B','1.23 D','Trailing 0,60R','Trailing 0,75R','Trailing 0,90R','Proteger 25%','Proteger 40%','Força H4']
counter=pd.read_csv(OUT/'impacto.csv')
matched=pd.read_csv(OUT/'monte_carlo_pareado.csv')
def quality(w,c):
    x=pair(counter,w,c)
    b=x[x.base=='23B'].set_index('modelo').loc[models].reset_index()
    d=x[x.base=='23D'].set_index('modelo').loc[models].reset_index()
    return ['Regra','N','Positivas','Negativas','Zeradas','Melhores vs 23B','Piores vs 23B','Melhores vs 23D','Piores vs 23D'],[
        [v.modelo,v.n,v.ganhos,v.perdas,v.zeros,v.melhores,v.piores,u.melhores,u.piores] for v,u in zip(b.itertuples(),d.itertuples())]
def changes(w):
    x=pair(counter,w,'base')
    return ['Regra','Base','N','Melhores','Piores','US$ ganhos','US$ sacrificados','Efeito lotes','Custos','Δ líquido','Líquido'],[
        [v.modelo,v.base,v.n,v.melhores,v.piores,val(v.beneficio),val(v.sacrificio),val(v.lotes),val(v.custos),val(v.delta),val(v.liquido)] for v in x.itertuples()]
def matched_table():
    return ['Histórico','Regra','Base','Bloco','Oportunidades','Supera a base','Empate','Δ P05','Δ mediano','Δ P95'],[
        [v.janela,v.modelo,v.base,v.bloco,v.n,pct(v.supera),pct(v.empate),val(v.p05),val(v.p50),val(v.p95)] for v in matched.itertuples()]
comp=pd.read_csv(OUT/'comparacao_123.csv')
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
    assert len(z)==8
    rows=[]
    z=z.set_index('modelo').loc[models].reset_index()
    for r in z.itertuples():
        days='—' if not r.n else val(r.dias_recuperacao,1) if pd.notna(r.dias_recuperacao) else ('Em aberto' if r.n else '—')
        rows.append([r.modelo,names[models.index(r.modelo)],int(r.n),val(r.custos),val(r.liquido),val(r.liquido-z.liquido.iloc[0]),pct(r.anual),pct(r.dd_m1_pct),int(r.seq),days,
            pct(r.p_perda) if r.n>5 else '—',pct(r.dd_p95) if r.n>5 else '—'])
    return ['Regra','Estratégia','N','Custos','Líquido','Δ vs 23B','DD anual','DD total','Perdas seg.','Dias até recuperar','MC negativo','DD P95'],rows
def compare(w,c):
    z=pair(comp,w,c).sort_values('modelo')
    return ['Regra','Δ líquido B','Δ líquido D','Δ custos B','Δ custos D','Δ DD B (p.p.)','Δ DD D (p.p.)','Δ DD P95 B','Δ DD P95 D'],[
        [v.modelo,*[val(getattr(v,'delta_'+field+'_'+base)) for field in ['liquido','custos','dd_m1_pct','dd_p95'] for base in ['23B','23D']]] for v in z.itertuples()]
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
    stem='EURUSD-Gen-1.24'
    parts=['# EURUSD · Gen 1.24 · Rompimento de Londres',notes,'Valores em US$. Dias de recuperação desde o pico da maior queda encadeada. MC em blocos de cinco, omitido para amostras de até cinco operações.']
    windows2=['2021–23',*windows]
    parts.extend(['## Monte Carlo pareado · custos normais',markdown(matched_table()),'## Efeito da gestão · custos normais'])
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
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Oracle Pro · EURUSD · Gen 1.24</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1430px;padding:clamp(12px,3vw,45px);background:#0b1320;color:#e2ebfa;font:15px/1.5 system-ui}small{font-weight:650;letter-spacing:2px;color:#77e0c7}
h1{font-size:clamp(25px,4vw,42px);margin:6px 0}h2{font-size:20px;margin:26px 0 6px}p{max-width:1080px;color:#c2cfe4;margin:10px 0}aside{border-left:3px solid #ecb355;padding-left:18px;margin:19px 0}nav{display:flex;flex-wrap:wrap;gap:16px;padding:14px 0;background:#0b1320}
select{border:1px solid #425372;background:#182840;color:white;border-radius:8px;padding:9px;margin-left:6px;font:inherit}
.scroll{overflow:auto;border-radius:10px;border:1px solid #263955}table{border-collapse:collapse;font-size:14px;text-align:right;font-variant-numeric:tabular-nums;width:100%;white-space:nowrap}
th,td{padding:10px 12px;border-bottom:1px solid #273751}th{color:#b8cce4;background:#19273c}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#172237}
tr:hover td,tr.sel td{background:#1a3e47}td.down{color:#ff998c}summary{cursor:pointer;color:#75d8cf;font-size:18px}details{margin-top:22px}a{color:#75d8cf}#warn{color:#edc77c}#audit{margin-top:14px}
</style><small>ORACLE PRO &nbsp; / &nbsp; EURUSD &nbsp; / &nbsp; GEN 1.24</small>
<h1>EURUSD · Rompimento de Londres</h1><p>BUY M15 · Proteção M1 · US$ 10.000 por ano · Simulação local</p>"""
    page+='<aside>'+''.join('<p>'+html.escape(n)+'</p>' for n in notes.splitlines())+'</aside>'
    page+='<nav><label>Histórico<select id="w">'+options(windows)+'</select></label><label>Custos e atraso<select id="c">'+options(costs.values())+'</select></label><label>Destacar regra<select id="k">'+options(models)+'</select></label></nav>'
    page+="""<p id="warn"></p><h2>Resultado por estratégia</h2>
<p>Valores em US$ após custos. Risco de 0,50% por compra. DD anual é a pior queda dentro de um ano. DD total encadeia os anos. Os dias contam desde o pico até a recuperação do maior DD total. Monte Carlo usa 10 mil trajetórias em blocos de cinco.</p>
<div id="score"></div><h2>Quais resultados mudaram?</h2><p>Melhores e piores comparam o mesmo lote em cada entrada contra a referência indicada. Todas as regras utilizam os mesmos sinais.</p><div id="xgb"></div><h2>Diferenças frente à Gen 1.23</h2><p>B e D nesta tabela indicam as referências 23B e 23D. Diferenças negativas nos custos e na queda máxima indicam redução.</p><div id="prev"></div><h2>Lucro anual e dependência de ganhos</h2><div id="year"></div>
<h2>Lucro líquido nos seis cenários</h2><div id="stress"></div><h2>Execução e custos</h2><p>Os custos de execução incluem spread e deslizamento. O breakeven identifica o motivo da saída, que pode ter saldo diferente de zero.</p><div id="impact"></div><h2 id="title"></h2><p>Cada tipo de classificação divide a mesma carteira. Evite somar tipos diferentes. O regime usa médias H4. A volatilidade compara o ATR horário à mediana histórica.</p><div id="groups"></div>
"""
    page+='<h2>Monte Carlo pareado · custos normais</h2><p>Amostragem dos mesmos blocos de entradas para cada combinação e sua referência da Gen 1.23. As diferenças em US$ são de saldo final composto.</p>'+render(matched_table())
    page+='<h2>Efeito da gestão · custos normais</h2><p>Comparação com o lote original. A coluna de lotes mostra o efeito de redimensionar as posições. O recorte 2021–23 usa Tickmill em 2021 e Deriv em 2022 e 2023.</p>'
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
    paths=[*sorted(OUT.glob('*.csv')),OUT/(stem+'.md'),OUT/(stem+'.html'),*sorted(here.glob('eur124*.py'))]
    paths.extend(here/f'eur{name}.py' for name in ['123','123_test','122','122_test','121','121_test','120','120_test','119','119_test','118','118_test','117','117_test','116','116_test','115','115_test','114','114_test','113','113_test','111','111_data','110','110_mc','19','16','15','14','14_prep','13','13_prep','12','11','11_data','11_cnn'])
    with zipfile.ZipFile(OUT/(stem+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(OUT/(stem+'.zip')) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        print('ZIP OK',len(z.namelist()))
def diagnostics():
    notes=['23B e 23D reproduzem a Gen 1.23. Todas as carteiras usam a mesma entrada com risco de 0,50% e breakeven em 0,50R. A a F são os testes da Gen 1.24.']
    for w in windows[:2]:
        g=pair(df,w,'base').set_index('modelo')
        k=g.loc[list('ABCDEF')].liquido.idxmax()
        notes.append(f'{w} · {names[models.index(k)]} teve o maior líquido entre os seis testes, US$ {val(g.loc[k].liquido)} em {g.loc[k].n} operações. Sem as cinco maiores vitórias, US$ {val(g.loc[k].sem5)}.')
    notes.append('C teve o maior líquido com custos normais nas duas fontes e permaneceu positiva nos seis cenários. A vantagem sobre 23B depende de oito resultados diferentes a lote constante na Deriv e de dois na Tickmill. O número de perdas foi igual em todas as regras.')
    notes.append('A foi a única positiva no recorte 2021–23, com US$ 17,21. O ganho de C em toda a Deriv inclui US$ 638,74 em 2025. Na Tickmill, sem as cinco melhores compras, sobram US$ 5,83.')
    notes.append('Os históricos foram utilizados nas otimizações anteriores. As fontes cobrem períodos distintos. O quarto trimestre adicional da Deriv em 2021 aparece separado.')
    return '\n'.join(notes)

if __name__=='__main__':
    build(diagnostics(),"""## Rompimento de Londres · compras no EURUSD

Usamos a mesma seleção de compras da Gen 1.22 C para as oito carteiras, com previsões trimestrais do XGBoost fixas. A primeira vela M15 de rompimento da máxima asiática abriu entre 08h e antes de 12h em Londres. A entrada ocorre um minuto depois do sinal. A simulação de atraso adiciona um ou cinco minutos sem alterar o sinal. R é o risco inicial. A proteção acompanha os fechamentos M1 e nunca recua.

23B e 23D · Controles da Gen 1.23. Ambas começam o breakeven em 0,50R. A 23B inicia o trailing adaptativo em 1R e a 23D em 0,50R. A distância abaixo do melhor fechamento é o maior entre 0,35R e três ATR14 M1. A regra comum de retorno à máxima asiática ou abaixo, com EMA20 M15 sob a EMA50 e em queda, segue ativa.

A, B e C · Após o breakeven em 0,50R, acionam o mesmo trailing adaptativo em 0,60R, 0,75R e 0,90R, respectivamente.

D e E · A partir de 0,50R, tentam proteger 25% ou 40% do maior ganho líquido observado nos fechamentos M1, substituindo a distância adaptativa. O nível é arredondado para baixo em pontos e limitado pela distância mínima da corretora. Um salto de preço pode levar a uma execução pior.

F · Com alta forte H4 na entrada, aguarda 1R para ativar o trailing adaptativo. Nos demais casos inicia em 0,50R. O breakeven começa em 0,50R em ambos. A classificação usa o H4 já encerrado no sinal. Exige ADX14 com suavização de Wilder de pelo menos 25, EMA20 acima da EMA50 e EMA20 superior à de três barras antes. O regime não muda durante a operação.

## Comparação pareada

Usamos 10 mil trajetórias em blocos de cinco e dez operações com as mesmas datas sorteadas para cada par de regras. A frequência de saldo superior é medida separadamente contra 23B e 23D. A diferença é de saldo final em US$ com retornos compostos a partir de US$ 10 mil sem reinício anual. A atribuição dos ganhos e perdas utiliza o lote da referência e separa o efeito dos lotes novos. O recorte 2021–23 usa Tickmill em 2021 e Deriv em 2022–23.

## Dados e execução

Deriv Demo de 2022 até 18/12/2026 às 17h UTC, com aquecimento desde maio de 2021. O trimestre final de 2021 é uma avaliação separada iniciada em outubro. Tickmill Demo usa 2019 para aquecimento e treino, seguido dos anos 2020–2021 para avaliação. A meia-noite do servidor Tickmill equivale a 17h de Nova York na conversão usada. Conferimos a correlação das variações de fechamento por minuto no trecho comum. O histórico da Tickmill recebe a mesma estrutura de custos da Deriv com seu próprio spread observado. Não equivale a uma simulação das tarifas específicas de outra conta. Como as fontes e períodos mudam juntos e existe sobreposição em 2021, não somamos as carteiras.

O risco é de até 0,50% do saldo. O lote é arredondado para baixo em etapas de 0,01 e limitado a 50. Para todas as regras, medimos a distância do stop a partir do preço pago, em 1,8 vezes o ATR14 H1 simples, com piso técnico da corretora. O alvo fica a 3 ATR. Atingir o gatilho de lucro de liquidação no fechamento do minuto habilita o breakeven ajustado ao deslizamento de saída e ao swap já pago, respeitando a distância de 22 pontos. A mudança só vale no minuto seguinte. Uma lacuna ou um swap posterior pode resultar em perda. O stop prevalece em empate intraminuto, salvo se a abertura já tiver atingido o alvo.

Janela geral de dados de 02h a 19h UTC, com cobertura mínima de 12 minutos na M15 e 50 minutos na H1. Uma posição por carteira. Prazo de oito horas com corte trimestral e saída antes do fim de semana. A carteira aguarda desde a entrada no mínimo 15 minutos, 30 após perda e 60 após a terceira perda consecutiva. Bloqueio após perda de 3% do saldo de abertura do dia. As carteiras reiniciam o ano com US$ 10.000 e carregam o saldo entre trimestres.

O custo base inclui spread da M1 anterior com piso de 0,8 pip e deslizamento de 0,1 pip por execução a mercado. Compra no ask, saída no bid. Alvo executado no preço contratado. Sem comissão adicional. O swap BUY estimado no snapshot da Deriv é de US$ 11,44 por lote às 17h de Nova York, triplo às quartas. Há provisão no risco se a operação puder chegar à virada. A cobrança ocorre se a posição passar pela virada. As taxas históricas podem variar.

Altos equivale a 1,5 vez spread e swap, com 0,3 pip de deslizamento. Extremos equivale a duas vezes spread e swap, com 0,5 pip. Atrasos de um e cinco minutos mudam apenas a entrada, mantendo o ATR do sinal e recalculando a carteira. O cenário combinado soma custos extremos e cinco minutos de atraso. Sem cotação no minuto pedido, descartamos a oportunidade. Custos já descontados uma vez do resultado.

## Risco e limitações

Com atraso de cinco minutos, a compra de 10/07/2023 excedeu 0,50% em seis carteiras, com perda máxima de 0,503%. Isso não ocorreu no cenário base. O número de perdas independeu do trailing neste teste porque todas as estratégias usaram o mesmo breakeven. A amostra da Tickmill tem apenas 34 operações por regra.

O lucro agregado soma os anos sem capitalização entre anos. DD anual mostra a pior queda dentro de um ano, com marcação nos fechamentos M1 e na saída. DD total encadeia as trajetórias anuais proporcionalmente sem recalcular lotes. A recuperação mede dias corridos do pico da maior queda encadeada até recuperar o pico. Se o período termina antes, a recuperação está em aberto. Quedas intraminuto podem ser maiores.

Monte Carlo usa 10 mil trajetórias com reposição por regra e cenário em blocos circulares de cinco operações. Na base há também blocos de dez, quando possível. São compostos os retornos percentuais, incluindo os custos e os extremos internos de cada negócio. A frequência de término negativo vale para o horizonte de cada amostra, sem equivalência a uma probabilidade anual. O DD P95 é a queda que 95% das simulações não excederam. Essa simulação não recria sinais, retreinamento, spreads inéditos ou um regime novo. Há viés de seleção por comparar seis ajustes nos mesmos históricos já estudados.

## Reprodução

Execute eur124_test.py, eur124.py, eur124_mc.py, eur124_impact.py e eur124_report.py, nessa ordem, com docs/backtests, deployed/pilot/engine e a raiz do projeto no PYTHONPATH. Requer os caches das gerações 1.4 e 1.11, os sinais da 1.17 e previsões de 1.22, operações e resumo de 1.23, as especificações EURUSD e o ambiente Python do projeto. O pacote inclui scripts e resultados derivados, sem as bases M1.""")
