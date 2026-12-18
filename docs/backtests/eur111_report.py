"""Offline EURUSD report, with an interactive matrix and trade audit."""
from eur111_data import OUT,pd,np
from pathlib import Path
import html,zipfile,hashlib,json
files=['resumo','anual','regimes','vinte_entradas','operacoes','monte_carlo']
df,annual,reg,detail,t,mc=(pd.read_csv(OUT/(n+'.csv')) for n in files)
reg=pd.concat([reg,pd.read_csv(OUT/'regimes_20.csv')],ignore_index=True)
windows=['Deriv 2022–26','Tickmill 2020–21','Deriv T4 2021']
costs={'base':'Base','alto':'Altos','extremo':'Extremos','1min':'Base + 1 min','5min':'Base + 5 min','extremo5':'Extremos + 5 min'}
models=['B','A','R80','R85','R90','R95','C']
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
    for r in z.itertuples():
        days=val(r.dias_recuperacao,1) if pd.notna(r.dias_recuperacao) else 'Em aberto'
        rows.append([r.modelo,pct(r.taxa),int(r.n),val(r.custos),val(r.liquido),pct(r.anual),pct(r.dd_m1_pct),int(r.seq),days,
            pct(r.p_perda) if r.n>5 else '—',pct(r.dd_p95) if r.n>5 else '—'])
    return ['Regra','Risco D','N','Custos','Líquido','DD anual','DD total','Perdas seg.','Dias até recuperar','MC negativo','DD P95'],rows
def years(w,c):
    z=pair(annual,w,c)
    ys=sorted(z.ano.unique())
    return ['Regra',*map(str,ys),'Sem 5 maiores','Sem melhor ano','Pior operação'],[[k,*[val(z[(z.modelo==k)&(z.ano==y)].liquido.sum()) for y in ys],
        val(r.sem5) if r.n>5 else '—',val(r.sem_ano) if len(ys)>1 else '—',val(r.pior)] for k in models for r in pair(df,w,c).query('modelo==@k').itertuples()]
def breakdown(w,c,k):
    z=pair(reg,w,c)
    return ['Grupo','Classe','N','Ganhos','Perdas','Custos','Líquido','Pior','Por US$ 100 de risco'],[[r.tipo,r.grupo,int(r.n),int(r.ganhos),int(r.perdas),val(r.custos),val(r.lucro),val(r.pior),val(r.ret100)] for r in z[z.modelo==k].itertuples()]
def audit():
    return ['Entrada UTC','Origem','H4','Saída','MFE em R','Risco C','Custos C','Líq. B','Líq. A','Líq. C','C menos A'],[[r.sinal,r.origem,r.regime,r.motivo,val(r.mfe_R),val(r.risco),val(r.custo),val(r.lucro_B),val(r.lucro_A),val(r.lucro_C),val(r.delta_CA)] for r in detail.itertuples()]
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
    stem='EURUSD-Gen-1.11'
    parts=['# EURUSD · Gen 1.11 · SELL H1/H4',notes,'Valores em US$. Dias de recuperação desde o pico da maior queda encadeada. MC em blocos de cinco, omitido para amostras de até cinco operações.']
    matrix=[]
    for w in windows:
        one=[]
        for c,caption in costs.items():
            tables=[rank(w,c),years(w,c)]
            groups=[breakdown(w,c,k) for k in models]
            parts.extend(['## '+w+' · '+caption,*map(markdown,tables),'### Regimes e origem · C',markdown(groups[-1])])
            one.append([render(tables[0]),render(tables[1]),[render(tab) for tab in groups]])
        matrix.append(one)
    parts.extend(['## As vinte entradas de maior risco · Deriv 2022–26 · base',markdown(audit()),method])
    (OUT/(stem+'.md')).write_text('\n\n'.join(parts),encoding='utf8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Oracle Pro · EURUSD · Gen 1.11</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1430px;padding:clamp(12px,3vw,45px);background:#0b1320;color:#e2ebfa;font:15px/1.5 system-ui}small{font-weight:650;letter-spacing:2px;color:#77e0c7}
h1{font-size:clamp(25px,4vw,42px);margin:6px 0}h2{font-size:20px;margin:26px 0 6px}p{max-width:1080px;color:#c2cfe4;margin:10px 0}aside{border-left:3px solid #ecb355;padding-left:18px;margin:19px 0}nav{display:flex;flex-wrap:wrap;gap:16px;padding:14px 0;background:#0b1320}
select{border:1px solid #425372;background:#182840;color:white;border-radius:8px;padding:9px;margin-left:6px;font:inherit}
.scroll{overflow:auto;border-radius:10px;border:1px solid #263955}table{border-collapse:collapse;font-size:14px;text-align:right;font-variant-numeric:tabular-nums;width:100%;white-space:nowrap}
th,td{padding:10px 12px;border-bottom:1px solid #273751}th{color:#b8cce4;background:#19273c}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#172237}
tr:hover td,tr.sel td{background:#1a3e47}td.down{color:#ff998c}summary{cursor:pointer;color:#75d8cf;font-size:18px}details{margin-top:22px}a{color:#75d8cf}#warn{color:#edc77c}#audit{margin-top:14px}
</style><small>ORACLE PRO &nbsp; / &nbsp; EURUSD &nbsp; / &nbsp; GEN 1.11</small>
<h1>Risco nas vendas de EURUSD</h1><p>H1 e H4 · Proteção M1 · US$ 10.000 por ano · Simulação local</p>"""
    page+='<aside>'+''.join('<p>'+html.escape(n)+'</p>' for n in notes.splitlines())+'</aside>'
    page+='<nav><label>Histórico<select id="w">'+options(windows)+'</select></label><label>Custos e atraso<select id="c">'+options(costs.values())+'</select></label><label>Regra<select id="k">'+options(models)+'</select></label></nav>'
    page+="""<p id="warn"></p><h2>Resultado por risco</h2>
<p>Valores em US$ após custos. O risco indicado vale quando há sinal D. Entradas exclusivas de B usam 0,50%. DD anual é a pior queda dentro de um ano. DD total encadeia os anos. Os dias contam desde o pico até a recuperação do maior DD total. Monte Carlo usa 10 mil trajetórias em blocos de cinco.</p>
<div id="score"></div><h2>Lucro anual e dependência de ganhos</h2><div id="year"></div>
<h2 id="title"></h2><p>Cada tipo de classificação divide a mesma carteira. Evite somar tipos diferentes. A coluna de 20 sessões usa a variação do EURUSD até o último dia encerrado.</p><div id="groups"></div>
<details><summary>20 entradas de risco elevado · Deriv 2022–26 · base</summary><p>Esta tabela é fixa. MFE mede a maior excursão favorável registrada nos fechamentos M1 e na saída. Risco e custos em dólares.</p>"""
    page+=render(audit())+'</details><details><summary>Metodologia e limitações</summary>'
    page+=''.join('<h2>'+html.escape(line[3:])+'</h2>' if line.startswith('## ') else '<p>'+html.escape(line)+'</p>' for line in method.splitlines() if line)
    page+='</details><script>const data='+json.dumps(matrix,ensure_ascii=False)+',codes='+json.dumps(models)+';'
    page+="""
const el=id=>document.getElementById(id);
function draw(){
 const w=+el('w').value, c=+el('c').value, k=+el('k').value, section=data[w][c];
 el('warn').textContent=['Histórico utilizado nas otimizações anteriores. O ano de 2026 termina em 18 de dezembro.','Preços da Tickmill com custos simulados comparáveis à Deriv. Treino iniciado em 2019.','Amostra muito pequena. Não use para classificar as regras.'][w];
 el('score').innerHTML=section[0];el('year').innerHTML=section[1];
 el('groups').innerHTML=section[2][k];el('title').textContent='Regimes e origem das entradas · '+codes[k];
 for(const tab of ['score','year'])el(tab).querySelectorAll('tbody tr')[k].classList.add('sel');
}
el('k').value='6';for(const id of ['w','c','k'])el(id).onchange=draw;draw();</script></html>"""
    (OUT/(stem+'.html')).write_text(page,encoding='utf8')
    here=Path(__file__).parent
    paths=[*sorted(OUT.glob('*.csv')),OUT/'origens.txt',OUT/(stem+'.md'),OUT/(stem+'.html'),*sorted(here.glob('eur111*.py'))]
    paths.extend(here/f'eur{name}.py' for name in ['110','110_mc','19','16','15','14','14_prep','13','13_prep','12','11','11_data','11_cnn'])
    with zipfile.ZipFile(OUT/(stem+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(OUT/(stem+'.zip')) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        print('ZIP OK',len(z.namelist()))

if __name__=='__main__':
    build("Na Deriv de 2022 a 2026, C liderou com US$ 1.504,70 líquidos e 3,86% de drawdown. Na Tickmill de 2020 a 2021, as sete regras perderam. B teve a menor perda, US$ 49,28. C perdeu US$ 121,72 após US$ 168,42 em custos, com drawdown de 6,43%. As fontes usam o mesmo modelo de custos, com spreads observados em cada histórico. A mudança de período coincide com a mudança de fonte. Não somamos os resultados.\nEm C, as 20 entradas da Deriv com risco de 1% deram US$ 823,80 líquidos. Foram 11 ganhos, 7 perdas e 2 empates. As 15 com sinal D no histórico anterior custaram US$ 203,82 líquidos. As entradas exclusivas de B ganharam US$ 82,11 naquele período. Na Tickmill, C perdeu US$ 564,45 em 2020 e recuperou US$ 442,73 em 2021. A maior queda continuava em aberto ao fim da amostra.\nEm quedas de mais de 1% nas 20 sessões anteriores, C rendeu US$ 597,78 na Deriv e US$ 334,01 na Tickmill. Nas altas, rendeu US$ 445,65 na Deriv e perdeu US$ 272,39 em apenas cinco vendas na Tickmill. É uma hipótese para um teste independente. Não há evidência suficiente para aumentar o lote.\nNa Deriv, a C teve no máximo quatro perdas seguidas e levou 273 dias para recuperar o pico. Com o dobro de spread e swap, deslizamento de 0,5 pip e entrada cinco minutos depois do sinal, o líquido caiu para US$ 390,20 e o drawdown subiu para 6,17%. Na Tickmill, foram sete perdas seguidas na base e US$ 418,77 de prejuízo sob estresse combinado.","## Como ler os resultados\n\nTodas as carteiras simulam vendas de EURUSD com H1 e H4, uma posição por vez, capital de US$ 10.000 no começo de cada ano e lucro líquido somado sem capitalização entre anos. Os trimestres de cada ano carregam o saldo. Cada cenário é independente. A e B são os controles com risco de 0,75% e 0,65% quando há confirmação D, respectivamente. C usa 1%. R80, R85, R90 e R95 alteram apenas esse risco para 0,80%, 0,85%, 0,90% e 0,95%. B e D também identificam as origens dos sinais, distintas dos nomes das carteiras.\n\nAceitamos a união dos sinais B (ADX14 H1 crescente frente a três horas antes e XGBoost com probabilidade de pelo menos 50% de atingir 0,50R) e D (retomada de baixa M15 com ATR14 H1 entre 75% e 125% da mediana anterior de 480 observações). O risco em sinais exclusivos de B fica em 0,50% para todas as versões. O breakeven entra em 0,75R quando há B e 0,50R quando há apenas D. Coincidências usam o risco de D e o breakeven de B. R inclui o risco até o stop, deslizamento de saída e a provisão de swap. As mudanças no stop pelo fechamento M1 têm efeito no minuto seguinte e respeitam 22 pontos de distância mínima.\n\n## Fontes e validação temporal\n\nDeriv Demo, de 2022 até 18/12/2026 às 17h UTC, é a amostra já usada na escolha dos modelos. Mantivemos os 124 sinais elegíveis da Gen 1.10. Para conferir as previsões, repetimos o treino trimestral expansivo de XGBoost com 48 árvores e profundidade 2, a partir dos dados de maio de 2021. Treinamos apenas com alvos já encerrados e entradas anteriores em mais de oito horas ao corte. A previsão de alcançar 0,50R não mede diretamente a chance de lucro ao fechar.\n\nDeriv T4 2021 é uma reconstrução separada, com treino anterior a outubro. O trimestre fazia parte da base de treino em gerações anteriores. As poucas operações permitem conferir a execução, sem evidência suficiente para comparar risco futuro.\n\nTickmill Demo oferece outro histórico M1. Usamos 2019 para aquecimento e treino, depois 2020 e 2021 para reprodução trimestral sem usar 2022–2026. Os preços, os spreads observados e os dados de treino mudam com a fonte. Consideramos a meia-noite do servidor como 17h de Nova York e convertemos para UTC. Conferimos a correlação das diferenças de fechamento M1 limitadas a ±5 pips na sobreposição de 2021, inclusive deslocando os relógios em uma hora para os dois lados. A sobreposição de 2021 impede somar as duas fontes. O período externo é retrospectivo, com dados de outra corretora. Os custos são os de um cenário comparável à Deriv, sem pretensão de reproduzir uma conta específica da Tickmill.\n\n## Execução e cenários\n\nA base usa o spread do minuto anterior com piso de 0,8 pip, deslizamento de 0,1 pip por execução a mercado e swap SELL estimado de US$ 2,64 por lote na virada de Nova York, triplo às quartas. Sem comissão separada. O cenário alto multiplica spread e swap por 1,5 e usa 0,3 pip. O extremo dobra spread e swap e usa 0,5 pip. TP executado no preço contratado. Custos já descontados uma vez no líquido. Valores históricos de financiamento e execução tick a tick não estão disponíveis.\n\nAtrasos de 1 e 5 minutos são aplicados à entrada, no preço de abertura da M1 correspondente, mantendo o sinal original, as distâncias do SL e TP e o limite de oito horas desde o preenchimento. A ordem só é considerada se a carteira estava livre no sinal e há a cotação exata no minuto solicitado. O cenário combinado usa custos extremos e 5 minutos de atraso. Não simulamos latência em milissegundos nem atraso no acionamento de stops pela corretora. Recalculamos ocupação, preços, proteção e lotes a cada cenário. Com isso a lista de negócios pode mudar.\n\nO lote é arredondado para baixo em passos de 0,01. A pausa após perda e os cortes de fim de trimestre são os mesmos da Gen 1.10. O stop prevalece em empate intraminuto após a abertura. A exposição a saltos de preço permanece.\n\n## Queda e recuperação\n\nDD anual é a maior queda desde um pico dentro de um ano, com marcação no fechamento de cada M1 e nas saídas. O DD encadeado usa as mesmas trajetórias anuais redimensionadas proporcionalmente para continuar o saldo, sem recalcular os lotes. A recuperação mede dias corridos do pico da maior queda encadeada até voltar a esse patamar. O CSV traz também os dias a partir do fundo. Se a recuperação não ocorreu até o corte, o tempo fica em aberto. A série de perdas conta negócios com resultado negativo consecutivo, interrompida por qualquer resultado maior ou igual a zero.\n\n## Regimes e Monte Carlo\n\nClassificamos cada entrada com os indicadores conhecidos antes dela. Baixa exige que as médias exponenciais de 20 e 50 períodos em H4 estejam abaixo do valor de três H4 atrás. Alta exige ambas acima e misto é o restante. Volatilidade baixa, normal e alta seguem os cortes de 0,75 e 1,25 do ATR relativo. A janela de 20 sessões compara o último fechamento diário já disponível ao de 20 sessões antes, utilizando dias UTC com pelo menos mil velas M1. Acima de 1% classificamos como alta e abaixo de −1% como baixa. As demais são laterais. Resultados por grupo são atribuições dos negócios já executados. Remover os maiores ganhos mantém todas as demais operações e lotes históricos.\n\nMonte Carlo usa 10 mil trajetórias por regra e cenário, capital inicial de US$ 10.000, reamostragem circular de blocos de cinco negócios, retornos percentuais compostos e extremos internos de cada negócio. Comparamos blocos de um e dez quando a amostra permite. Não comparamos Monte Carlo de janelas com até cinco negócios. Frequência negativa é a fração que terminou abaixo do capital inicial. DD P95 é o percentil 95 da queda máxima simulada. As janelas têm durações diferentes. Não se trata de previsão de probabilidade anual. O sorteio não gera novas crises, não recria a sequência de sinais, nem simula lotes e pausas em outra ordem.\n\n## Reprodução\n\nNa raiz do projeto local, com docs/backtests, deployed/pilot/engine e a raiz no PYTHONPATH, execute eur111_data.py, eur111.py, eur111_mc.py, eur111_regimes.py e eur111_report.py nessa ordem. São necessários os arquivos locais do MT5, o cache de velas e indicadores, as especificações da Deriv, os CSV de controle e as dependências Python do projeto. O ZIP inclui os resultados e o código de pesquisa, sem os bancos de velas ou credenciais.")
