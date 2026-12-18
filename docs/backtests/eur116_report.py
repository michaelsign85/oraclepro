"""Offline EURUSD report, with an interactive matrix and trade audit."""
from eur111_data import OUT as REF,pd,np
OUT=REF.parent/'eurusd-116'
from pathlib import Path
import html,zipfile,hashlib,json
files=['resumo','anual','regimes','operacoes','monte_carlo']
df,annual,reg,t,mc=(pd.read_csv(OUT/(n+'.csv'),low_memory=False) for n in files)
windows=['Deriv 2022–26','Tickmill 2020–21','Deriv T4 2021']
costs={'base':'Base','alto':'Altos','extremo':'Extremos','1min':'Base + 1 min','5min':'Base + 5 min','extremo5':'Extremos + 5 min'}
models=['B4',*'ABCDEF']
names=['Original 1.13','Confirmação + amplitude','Espera 1 min + amplitude','Confirmação + trailing 0,75R','Confirmação + trailing 1,25R','Confirmação + trailing amplo','Confirmação + spread até 1 pip']
loss=pd.read_csv(OUT/'diagnostico_2021_2023.csv')
def losses(k):
    x=loss[(loss.modelo==k)&loss.grupo.isin(['total','faixa','aberta_15m','regime','motivo'])]
    return ['Histórico','Grupo','Classe','N','Perdas','Perdas sem 0,5R','Perdas em até 30 min','Soma das perdas','Bruto','Custos','Líquido'],[
        [v.janela,v.grupo,v.classe,v.n,v.perdas,v.perda_sem_05R,v.perda_em_30min,val(v.soma_perdas),val(v.bruto),val(v.custos),val(v.liquido)] for v in x.itertuples()]
comp=pd.read_csv(OUT/'comparacao_115.csv')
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
    return ['Regra','Estratégia','N','Custos','Líquido','Δ vs B4','DD anual','DD total','Perdas seg.','Dias até recuperar','MC negativo','DD P95'],rows
def compare(w,c):
    z=pair(comp,w,c).set_index('modelo').loc[models].reset_index()
    return ['Regra','Origem 1.15','N anterior','N atual','Líquido anterior','Líquido atual','Δ líquido','Δ custos','Δ DD (p.p.)','Δ DD P95 (p.p.)'],[
        [v.modelo,v.origem,int(v.n_115),int(v.n),val(v.liquido_115),val(v.liquido),val(v.delta_liquido),val(v.delta_custos),val(v.delta_dd_m1_pct),val(v.delta_dd_p95)] for v in z.itertuples()]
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
    return ['Regra',*costs.values()],[[k,*[val(net.at[k,c]) if pair(df,w,c).set_index('modelo').loc[k,'n'] else 'Sem entradas' for c in costs]] for k in models]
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
    stem='EURUSD-Gen-1.16'
    parts=['# EURUSD · Gen 1.16 · Rompimento de Londres',notes,'Valores em US$. Dias de recuperação desde o pico da maior queda encadeada. MC em blocos de cinco, omitido para amostras de até cinco operações.']
    parts.extend(['## Diagnóstico de perdas de 2021 a 2023 · cenário base','15A é a referência da Gen 1.15. O retorno à faixa nos primeiros 15 minutos é uma medida posterior à entrada. Cada grupo classifica as mesmas operações. O T4 de 2021 da Deriv aparece à parte.'])
    for k in ['15A',*models]:parts.extend(['### '+k,markdown(losses(k))])
    matrix=[]
    for w in windows:
        one=[]
        parts.extend(['## Cenários · '+w,markdown(stress(w))])
        for c,caption in costs.items():
            tables=[rank(w,c),years(w,c),impact(w,c),compare(w,c)]
            groups=[breakdown(w,c,k) for k in models]
            parts.extend(['## '+w+' · '+caption,*map(markdown,tables),*[s for k,g in zip(models,groups) for s in ['### Regimes e saídas · '+k,markdown(g)]]])
            one.append([render(tables[0]),render(tables[1]),[render(tab) for tab in groups],render(tables[2]),render(stress(w)),render(tables[3])])
        matrix.append(one)
    parts.append(method)
    (OUT/(stem+'.md')).write_text('\n\n'.join(parts),encoding='utf8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Oracle Pro · EURUSD · Gen 1.16</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1430px;padding:clamp(12px,3vw,45px);background:#0b1320;color:#e2ebfa;font:15px/1.5 system-ui}small{font-weight:650;letter-spacing:2px;color:#77e0c7}
h1{font-size:clamp(25px,4vw,42px);margin:6px 0}h2{font-size:20px;margin:26px 0 6px}p{max-width:1080px;color:#c2cfe4;margin:10px 0}aside{border-left:3px solid #ecb355;padding-left:18px;margin:19px 0}nav{display:flex;flex-wrap:wrap;gap:16px;padding:14px 0;background:#0b1320}
select{border:1px solid #425372;background:#182840;color:white;border-radius:8px;padding:9px;margin-left:6px;font:inherit}
.scroll{overflow:auto;border-radius:10px;border:1px solid #263955}table{border-collapse:collapse;font-size:14px;text-align:right;font-variant-numeric:tabular-nums;width:100%;white-space:nowrap}
th,td{padding:10px 12px;border-bottom:1px solid #273751}th{color:#b8cce4;background:#19273c}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#172237}
tr:hover td,tr.sel td{background:#1a3e47}td.down{color:#ff998c}summary{cursor:pointer;color:#75d8cf;font-size:18px}details{margin-top:22px}a{color:#75d8cf}#warn{color:#edc77c}#audit{margin-top:14px}
</style><small>ORACLE PRO &nbsp; / &nbsp; EURUSD &nbsp; / &nbsp; GEN 1.16</small>
<h1>EURUSD · Rompimento de Londres</h1><p>BUY M15 · Proteção M1 · US$ 10.000 por ano · Simulação local</p>"""
    page+='<aside>'+''.join('<p>'+html.escape(n)+'</p>' for n in notes.splitlines())+'</aside>'
    page+='<nav><label>Histórico<select id="w">'+options(windows)+'</select></label><label>Custos e atraso<select id="c">'+options(costs.values())+'</select></label><label>Destacar regra<select id="k">'+options(models)+'</select></label></nav>'
    page+="""<p id="warn"></p><h2>Resultado por estratégia</h2>
<p>Valores em US$ após custos. Risco de 0,50% por compra. DD anual é a pior queda dentro de um ano. DD total encadeia os anos. Os dias contam desde o pico até a recuperação do maior DD total. Monte Carlo usa 10 mil trajetórias em blocos de cinco.</p>
<div id="score"></div><h2>Comparação com a Gen 1.15</h2><p>Cada linha usa a origem indicada sob o mesmo cenário. A, C, D, E e F derivam da confirmação M1 com trailing da 1.15 A. B deriva da espera de um minuto com trailing da 1.15 F. Uma diferença negativa em custos ou drawdown indica redução.</p><div id="prev"></div><h2>Lucro anual e dependência de ganhos</h2><div id="year"></div>
<h2>Lucro líquido nos seis cenários</h2><div id="stress"></div><h2>Execução e custos</h2><p>Os custos de execução incluem spread e deslizamento. O breakeven identifica o motivo da saída, que pode ter saldo diferente de zero.</p><div id="impact"></div><h2 id="title"></h2><p>Cada tipo de classificação divide a mesma carteira. Evite somar tipos diferentes. O regime usa médias H4. A volatilidade compara o ATR horário à mediana histórica.</p><div id="groups"></div>
"""
    page+='<h2>Diagnóstico de perdas de 2021 a 2023</h2><p>Seção fixa com custo base. Escolha uma regra abaixo. A volta à faixa em até 15 minutos é observada após a compra e serve só para análise. Não some grupos ou fontes. 15A é a referência da Gen 1.15.</p>'
    for k in ['15A',*models]:
        page+='<details><summary>'+k+'</summary>'+render(losses(k))+'</details>'
    page+='<details><summary>Metodologia e limitações</summary>'
    page+=''.join('<h2>'+html.escape(line[3:])+'</h2>' if line.startswith('## ') else '<p>'+html.escape(line)+'</p>' for line in method.splitlines() if line)
    page+='</details><script>const data='+json.dumps(matrix,ensure_ascii=False)+',codes='+json.dumps(models)+';'
    page+="""
const el=id=>document.getElementById(id);
function draw(){
 const w=+el('w').value, c=+el('c').value, k=+el('k').value, section=data[w][c];
 el('warn').textContent=['Histórico utilizado nas otimizações anteriores. O ano de 2026 termina em 18 de dezembro.','Preços da Tickmill com custos simulados comparáveis à Deriv. Aquecimento iniciado em 2019.','Trimestre adicional anterior à janela principal da Deriv.'][w];
 el('score').innerHTML=section[0];el('prev').innerHTML=section[5];el('impact').innerHTML=section[3];el('stress').innerHTML=section[4];el('year').innerHTML=section[1];
 el('groups').innerHTML=section[2][k];el('title').textContent='Regimes e saídas · '+codes[k];
 for(const tab of ['score','year','stress','prev'])el(tab).querySelectorAll('tbody tr')[k].classList.add('sel');
}
el('k').value='0';for(const id of ['w','c','k'])el(id).onchange=draw;draw();</script></html>"""
    (OUT/(stem+'.html')).write_text(page,encoding='utf8')
    here=Path(__file__).parent
    paths=[*sorted(OUT.glob('*.csv')),OUT/(stem+'.md'),OUT/(stem+'.html'),*sorted(here.glob('eur116*.py'))]
    paths.extend(here/f'eur{name}.py' for name in ['115','115_test','114','114_test','113','113_test','111','111_data','110','110_mc','19','16','15','14','14_prep','13','13_prep','12','11','11_data','11_cnn'])
    with zipfile.ZipFile(OUT/(stem+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(OUT/(stem+'.zip')) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        print('ZIP OK',len(z.namelist()))
def diagnostics():
    notes=[]
    for w in windows[:2]:
        g=pair(df,w,'base').set_index('modelo')
        k=g.drop(index='B4').liquido.idxmax()
        r=g.loc[k]
        base=g.loc['B4']
        notes.append(f'{w} · Melhor ajuste por resultado líquido foi {k} ({r.regra}). US$ {val(r.liquido)} em {int(r.n)} compras, com drawdown total de {pct(r.dd_m1_pct)}. Diferença de US$ {val(r.liquido-base.liquido)} contra B4.')
        p=pair(comp,w,'base').set_index('modelo')
        notes.append(f'F bloqueou {int(p.loc["F"].n_115-p.loc["F"].n)} das {int(p.loc["F"].n_115)} entradas da 1.15 A. Os custos altos e extremos elevam o spread mínimo acima do teto. Sem entradas, F não tem Monte Carlo nesses cenários.')
    ok=[k for k in models[1:] if (df[(df.modelo==k)&(df.anos>1)&(df.cenario=="base")].liquido>0).all()]
    notes.append('Lucro líquido em ambas as janelas principais com custo base · '+(', '.join(ok) if ok else 'nenhuma combinação')+'.')
    notes.append('Os períodos têm durações diferentes. A comparação mistura diferenças de cotações e de datas. Não some os saldos. O quarto trimestre de 2021 da Deriv é uma análise extra.')
    notes.append('MC negativo é a frequência de saldo final abaixo do inicial nas simulações. Δ vs B4 usa a original no cenário selecionado. O atraso selecionado se soma à espera de cada regra. Com N igual a zero, saldo e DD ficam inalterados e não há evidência de desempenho.')
    for k in ['B','D']:
        g=loss[(loss.grupo=='aberta_15m')&(loss.modelo==k)&(loss.janela!='2021 T4 Deriv')]
        yes=g[g.classe=='voltou']
        no=g[g.classe=='não voltou']
        notes.append(f'{k} · Entre as posições ainda abertas aos 15 minutos de 2021 a 2023, {yes.perdas.sum()} de {yes.n.sum()} terminaram em perda após voltar à faixa. Sem volta à faixa, foram {no.perdas.sum()} de {no.n.sum()}. Os valores finais incluem todo o movimento até a saída original. O teste não simulou encerrar no minuto 15.')
    return '\n'.join(notes)

if __name__=='__main__':
    build(diagnostics(),"""## Sete carteiras independentes

B4 · Referência da Gen 1.13. Na hora local de Londres, calcula a máxima e mínima da sessão de 00h até 08h com pelo menos 30 velas M15 válidas. Usa o primeiro fechamento M15 acima da máxima nas velas iniciadas das 08h até antes das 12h. Uma compra possível por dia. Os seis ajustes usam o mesmo rompimento. A confirmação exige que o primeiro minuto seguinte feche em alta acima da máxima asiática. Todas as candidatas esperam um minuto e usam trailing. A regra de referência da 1.15 A usa confirmação, ativa a proteção em 1R e acompanha o maior fechamento M1 a uma distância igual ao maior entre 0,35R e três ATR14 M1 simples. Respeita o breakeven e 22 pontos de distância. O stop só sobe e passa a valer na vela seguinte.

A · Confirmação com amplitude asiática de 1 a 3 ATR14 H1, inclusive.

B · Mesma amplitude com espera simples de um minuto, sem confirmação, a partir da 1.15 F.

C e D · Confirmação com ativação do trailing e breakeven em 0,75R e 1,25R, respectivamente.

E · Confirmação com trailing mais distante, usando o maior entre 0,50R e quatro ATR14 M1. Ativação em 1R.

F · Confirmação com spread máximo de 1 pip na entrada simulada, incluindo o multiplicador de estresse. As operações bloqueadas são descritas em bloqueadas_F.csv com o resultado hipotético da carteira 1.15 A. O lucro dessa carteira incorpora seus próprios lotes.

Na análise de perdas, uma volta à faixa ocorre se um fechamento M1 nos primeiros 15 minutos após a entrada alcança ou cruza para baixo a máxima asiática. O diagnóstico considera os 15 minutos mesmo após saídas rápidas. A excursão favorável considera apenas os fechamentos observados durante a operação e o resultado da saída. Os rótulos retrospectivos não alteram os sinais.

Os parâmetros foram definidos antes da execução desta rodada. Não houve ajuste de modelo ou uso de API. O controle B4 foi comparado operação a operação com a Gen 1.13.

## Dados e execução

Deriv Demo de 2022 até 18/12/2026 às 17h UTC, com aquecimento desde maio de 2021. O trimestre final de 2021 é uma avaliação separada iniciada em outubro. Tickmill Demo usa 2019 para aquecimento, seguido dos anos 2020–2021 para avaliação. A meia-noite do servidor Tickmill equivale a 17h de Nova York na conversão usada. Conferimos a correlação das variações de fechamento por minuto no trecho comum. O histórico da Tickmill recebe a mesma estrutura de custos da Deriv com seu próprio spread observado. Não equivale a uma simulação das tarifas específicas de outra conta. Como as fontes e períodos mudam juntos e existe sobreposição em 2021, não somamos as carteiras.

O risco é de até 0,50% do saldo. O lote é arredondado para baixo em etapas de 0,01 e limitado a 50. Para todas as regras, medimos a distância do stop a partir do preço pago, em 1,8 vezes o ATR14 H1 simples, com piso técnico da corretora. O alvo fica a 3 ATR. Na B4, atingir 0,50R de lucro de liquidação no fechamento do minuto habilita o breakeven ajustado ao deslizamento de saída e ao swap já pago, respeitando a distância de 22 pontos. A mudança só vale no minuto seguinte. Uma lacuna ou um swap posterior pode resultar em perda. O stop prevalece em empate intraminuto, salvo se a abertura já tiver atingido o alvo.

Janela geral de dados de 02h a 19h UTC, com cobertura mínima de 12 minutos na M15 e 50 minutos na H1. Uma posição por carteira. Prazo de oito horas com corte trimestral e saída antes do fim de semana. A carteira aguarda desde a entrada no mínimo 15 minutos, 30 após perda e 60 após a terceira perda consecutiva. Bloqueio após perda de 3% do saldo de abertura do dia. As carteiras reiniciam o ano com US$ 10.000 e carregam o saldo entre trimestres.

O custo base inclui spread da M1 anterior com piso de 0,8 pip e deslizamento de 0,1 pip por execução a mercado. Compra no ask, saída no bid. Alvo executado no preço contratado. Sem comissão adicional. O swap BUY estimado no snapshot da Deriv é de US$ 11,44 por lote às 17h de Nova York, triplo às quartas. Há provisão no risco se a operação puder chegar à virada. A cobrança ocorre se a posição passar pela virada. As taxas históricas podem variar.

Altos equivale a 1,5 vez spread e swap, com 0,3 pip de deslizamento. Extremos equivale a duas vezes spread e swap, com 0,5 pip. Atrasos de um e cinco minutos mudam apenas a entrada, mantendo o ATR do sinal e recalculando a carteira. O cenário combinado soma custos extremos e cinco minutos de atraso. Sem cotação no minuto pedido, descartamos a oportunidade. Custos já descontados uma vez do resultado.

## Risco e limitações

O lucro agregado soma os anos sem capitalização entre anos. DD anual mostra a pior queda dentro de um ano, com marcação nos fechamentos M1 e na saída. DD total encadeia as trajetórias anuais proporcionalmente sem recalcular lotes. A recuperação mede dias corridos do pico da maior queda encadeada até recuperar o pico. Se o período termina antes, a recuperação está em aberto. Quedas intraminuto podem ser maiores.

Monte Carlo usa 10 mil trajetórias com reposição por regra e cenário em blocos circulares de cinco operações. Na base há também blocos de dez, quando possível. São compostos os retornos percentuais, incluindo os custos e os extremos internos de cada negócio. A frequência de término negativo vale para o horizonte de cada amostra, sem equivalência a uma probabilidade anual. O DD P95 é a queda que 95% das simulações não excederam. Essa simulação não recria sinais, retreinamento, spreads inéditos ou um regime novo. Há viés de seleção por comparar seis ajustes nos mesmos históricos já estudados.

## Reprodução

Execute eur116_test.py, eur116.py, eur116_mc.py, eur116_loss.py e eur116_report.py, nessa ordem, com docs/backtests, deployed/pilot/engine e a raiz do projeto no PYTHONPATH. Requer os caches das gerações 1.4 e 1.11, os sinais e o livro de operações 1.13, os sinais, operações e resumos 1.15, as especificações EURUSD e o ambiente Python do projeto. O pacote inclui scripts e resultados derivados, sem as bases M1.""")
