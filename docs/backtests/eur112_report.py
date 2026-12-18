"""Offline EURUSD report, with an interactive matrix and trade audit."""
from eur111_data import OUT as REF,pd,np
OUT=REF.parent/'eurusd-112'
from pathlib import Path
import html,zipfile,hashlib,json
files=['resumo','anual','regimes','efeito','operacoes','monte_carlo']
df,annual,reg,detail,t,mc=(pd.read_csv(OUT/(n+'.csv')) for n in files)
windows=['Deriv 2022–26','Tickmill 2020–21','Deriv T4 2021']
costs={'base':'Base','alto':'Altos','extremo':'Extremos','1min':'Base + 1 min','5min':'Base + 5 min','extremo5':'Extremos + 5 min'}
models=['Base','T1','T2','T3','T4','T5','T6']
names=['B ou D','Só ADX + XGBoost','D com retorno negativo','D com queda ≥ 1%','EMA20 < EMA50','Meio risco na alta','XGBoost em D']
paired=pd.read_csv(OUT/'pareado.csv')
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
        days='—' if not r.n else val(r.dias_recuperacao,1) if pd.notna(r.dias_recuperacao) else ('Em aberto' if r.n else '—')
        rows.append([r.modelo,names[models.index(r.modelo)],int(r.n),val(r.custos),val(r.liquido),pct(r.anual),pct(r.dd_m1_pct),int(r.seq),days,
            pct(r.p_perda) if r.n>5 else '—',pct(r.dd_p95) if r.n>5 else '—'])
    return ['Regra','Filtro','N','Custos','Líquido','DD anual','DD total','Perdas seg.','Dias até recuperar','MC negativo','DD P95'],rows
def years(w,c):
    z=pair(annual,w,c)
    ys=sorted(z.ano.unique())
    return ['Regra',*map(str,ys),'Sem 5 maiores','Sem melhor ano','Pior operação'],[[k,*[val(z[(z.modelo==k)&(z.ano==y)].liquido.sum()) for y in ys],
        val(r.sem5) if r.n>5 else '—',val(r.sem_ano) if len(ys)>1 else '—',val(r.pior)] for k in models for r in pair(df,w,c).query('modelo==@k').itertuples()]
def breakdown(w,c,k):
    z=pair(reg,w,c)
    return ['Grupo','Classe','N','Ganhos','Perdas','Custos','Líquido','Pior','Por US$ 100 de risco'],[[r.tipo,r.grupo,int(r.n),int(r.ganhos),int(r.perdas),val(r.custos),val(r.lucro),val(r.pior),val(r.ret100)] for r in z[z.modelo==k].itertuples()]
def impact(w,c):
    z=pair(detail,w,c)
    p=pair(paired,w,c).set_index('modelo')
    return ['Ajuste','Omitidas','Perdas evitadas','Ganhos descartados','Novas','Líq. novas','Δ comuns','Δ total','Superou base'],[[r.modelo,int(r.omitidas),val(r.perdas_evitadas),val(r.ganhos_descartados),int(r.novas),val(r.novas_usd),val(r.comuns_usd),val(r.delta),pct(p.loc[r.modelo,'supera']) if r.modelo in p.index else '—'] for r in z.itertuples()]
def stress(w):
    prof=df[df.janela==w].pivot(index='modelo',columns='cenario',values='liquido')
    return ['Regra',*costs.values()],[[k,*[val(prof.loc[k,c]) for c in costs]] for k in models]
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
    stem='EURUSD-Gen-1.12'
    parts=['# EURUSD · Gen 1.12 · SELL H1/H4',notes,'Valores em US$. Dias de recuperação desde o pico da maior queda encadeada. MC em blocos de cinco, omitido para amostras de até cinco operações.']
    matrix=[]
    for w in windows:
        one=[]
        parts.extend(['## Cenários · '+w,markdown(stress(w))])
        for c,caption in costs.items():
            tables=[rank(w,c),years(w,c),impact(w,c)]
            groups=[breakdown(w,c,k) for k in models]
            parts.extend(['## '+w+' · '+caption,*map(markdown,tables),'### Regimes e origem · referência',markdown(groups[0])])
            one.append([render(tables[0]),render(tables[1]),[render(tab) for tab in groups],render(tables[2]),render(stress(w))])
        matrix.append(one)
    parts.append(method)
    (OUT/(stem+'.md')).write_text('\n\n'.join(parts),encoding='utf8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Oracle Pro · EURUSD · Gen 1.12</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1430px;padding:clamp(12px,3vw,45px);background:#0b1320;color:#e2ebfa;font:15px/1.5 system-ui}small{font-weight:650;letter-spacing:2px;color:#77e0c7}
h1{font-size:clamp(25px,4vw,42px);margin:6px 0}h2{font-size:20px;margin:26px 0 6px}p{max-width:1080px;color:#c2cfe4;margin:10px 0}aside{border-left:3px solid #ecb355;padding-left:18px;margin:19px 0}nav{display:flex;flex-wrap:wrap;gap:16px;padding:14px 0;background:#0b1320}
select{border:1px solid #425372;background:#182840;color:white;border-radius:8px;padding:9px;margin-left:6px;font:inherit}
.scroll{overflow:auto;border-radius:10px;border:1px solid #263955}table{border-collapse:collapse;font-size:14px;text-align:right;font-variant-numeric:tabular-nums;width:100%;white-space:nowrap}
th,td{padding:10px 12px;border-bottom:1px solid #273751}th{color:#b8cce4;background:#19273c}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:#172237}
tr:hover td,tr.sel td{background:#1a3e47}td.down{color:#ff998c}summary{cursor:pointer;color:#75d8cf;font-size:18px}details{margin-top:22px}a{color:#75d8cf}#warn{color:#edc77c}#audit{margin-top:14px}
</style><small>ORACLE PRO &nbsp; / &nbsp; EURUSD &nbsp; / &nbsp; GEN 1.12</small>
<h1>Filtros de venda no EURUSD</h1><p>H1 e H4 · Proteção M1 · US$ 10.000 por ano · Simulação local</p>"""
    page+='<aside>'+''.join('<p>'+html.escape(n)+'</p>' for n in notes.splitlines())+'</aside>'
    page+='<nav><label>Histórico<select id="w">'+options(windows)+'</select></label><label>Custos e atraso<select id="c">'+options(costs.values())+'</select></label><label>Destacar regra<select id="k">'+options(models)+'</select></label></nav>'
    page+="""<p id="warn"></p><h2>Resultado por regra</h2>
<p>Valores em US$ após custos. Risco de 0,50%, reduzido a 0,25% no T5 quando EMA20 &gt; EMA50 no diário. D é a retomada M15 com volatilidade normal. Os filtros T2 e T3 consideram 20 sessões. DD anual é a pior queda dentro de um ano. DD total encadeia os anos. Os dias contam desde o pico até a recuperação do maior DD total. Monte Carlo usa 10 mil trajetórias em blocos de cinco.</p>
<div id="score"></div><h2>Lucro anual e dependência de ganhos</h2><div id="year"></div>
<h2>Lucro líquido nos seis cenários</h2><div id="stress"></div><h2>Efeito sobre as operações da referência</h2><p>O delta total inclui o efeito de alterações no lote e de entradas novas ou omitidas. A última coluna mostra a frequência de vantagem sobre a referência em 10 mil reamostragens dos mesmos horários.</p><div id="impact"></div><h2 id="title"></h2><p>Cada tipo de classificação divide a mesma carteira. Evite somar tipos diferentes. O regime usa médias H4 e a tendência diária usa as EMA20 e EMA50 do último dia encerrado.</p><div id="groups"></div>
"""
    page+='<details><summary>Metodologia e limitações</summary>'
    page+=''.join('<h2>'+html.escape(line[3:])+'</h2>' if line.startswith('## ') else '<p>'+html.escape(line)+'</p>' for line in method.splitlines() if line)
    page+='</details><script>const data='+json.dumps(matrix,ensure_ascii=False)+',codes='+json.dumps(models)+';'
    page+="""
const el=id=>document.getElementById(id);
function draw(){
 const w=+el('w').value, c=+el('c').value, k=+el('k').value, section=data[w][c];
 el('warn').textContent=['Histórico utilizado nas otimizações anteriores. O ano de 2026 termina em 18 de dezembro.','Preços da Tickmill com custos simulados comparáveis à Deriv. Treino iniciado em 2019.','Amostra muito pequena. Não use para classificar as regras.'][w];
 el('score').innerHTML=section[0];el('impact').innerHTML=section[3];el('stress').innerHTML=section[4];el('year').innerHTML=section[1];
 el('groups').innerHTML=section[2][k];el('title').textContent='Regimes e origem das entradas · '+codes[k];
 for(const tab of ['score','year','stress'])el(tab).querySelectorAll('tbody tr')[k].classList.add('sel');
}
el('k').value='0';for(const id of ['w','c','k'])el(id).onchange=draw;draw();</script></html>"""
    (OUT/(stem+'.html')).write_text(page,encoding='utf8')
    here=Path(__file__).parent
    paths=[*sorted(OUT.glob('*.csv')),OUT/'origens.txt',OUT/(stem+'.md'),OUT/(stem+'.html'),*sorted(here.glob('eur11[12]*.py'))]
    paths.extend(here/f'eur{name}.py' for name in ['110','110_mc','19','16','15','14','14_prep','13','13_prep','12','11','11_data','11_cnn'])
    with zipfile.ZipFile(OUT/(stem+'.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(OUT/(stem+'.zip')) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        print('ZIP OK',len(z.namelist()))

if __name__=='__main__':
    build("Os seis ajustes ficaram positivos nas duas janelas principais com os custos base. Todos melhoraram o resultado na Tickmill e reduziram o lucro da referência na Deriv. As janelas e as fontes de preços mudam juntas. Não somamos os resultados.\nT6, com XGBoost obrigatório em D, rendeu US$ 765,56 na Deriv e US$ 138,74 na Tickmill. Na Deriv, acrescentou três vendas à T1, gerando US$ 39,62 líquidos a mais. Na Tickmill as duas versões fizeram as mesmas 35 operações. O resultado de T6 caiu para −US$ 50,81 com um minuto de atraso na Tickmill.\nT4 liderou na Tickmill com US$ 225,37. Na Deriv terminou quatro anos negativos antes do ganho de 2026. Sem os cinco maiores ganhos, todas as regras perderam na Tickmill. O trimestre adicional da Deriv teve no máximo duas operações por regra. A evidência ainda é insuficiente para escolher uma versão para execução.","## Como ler os resultados\n\nTodas as carteiras simulam vendas de EURUSD com H1 e H4, uma posição por vez, capital de US$ 10.000 no começo de cada ano e lucro líquido somado sem capitalização entre anos. Os trimestres de cada ano carregam o saldo. Cada cenário é independente. Cada regra parte de 0,50% do saldo por operação. A referência é a união de B e D da Gen 1.11, com o mesmo risco nas duas origens. Ela tem dimensionamento diferente das versões de risco seletivo. Uma posição no máximo por vez.\n\nB exige ADX14 H1 crescente frente a três horas antes e XGBoost com probabilidade de pelo menos 50% de atingir 0,50R. D exige retomada de baixa M15 e ATR14 H1 entre 75% e 125% da mediana anterior de 480 observações. O breakeven entra em 0,75R quando há B e 0,50R quando há apenas D. Contamos a coincidência uma vez. R inclui risco até o stop, deslizamento de saída e a provisão de swap. O stop muda após o fechamento M1 e passa a valer no minuto seguinte, com distância mínima de 22 pontos.\n\n## Seis experimentos independentes\n\nT1. Aceitar apenas B. Uma coincidência continua elegível por satisfazer B.\nT2. Manter B e aceitar D se o retorno das últimas 20 sessões for negativo.\nT3. Manter B e aceitar D se a queda nas últimas 20 sessões for de pelo menos 1%.\nT4. Exigir EMA20 abaixo de EMA50 no diário para todas as entradas.\nT5. Manter as entradas da referência e reduzir o risco para 0,25% quando a EMA20 diária estiver acima da EMA50.\nT6. Manter B e exigir nas entradas D o mesmo limiar do XGBoost, probabilidade estimada de pelo menos 50% de alcançar 0,50R. O classificador foi mantido sem retreinamento específico para D.\n\nUsamos somente sessões UTC encerradas com pelo menos mil velas de um minuto. O retorno compara o último fechamento elegível ao de 20 sessões antes. As médias exponenciais usam os mesmos fechamentos com no mínimo 50 sessões para a EMA50. A classificação não consulta o fechamento do próprio dia da entrada. As seis versões disputam suas entradas de forma independente e preservam bloqueios de horário, vagas e risco.\n\n## Fontes e validação temporal\n\nDeriv Demo, de 2022 até 18/12/2026 às 17h UTC, é a amostra já usada na escolha dos modelos. Mantivemos os 124 sinais elegíveis da Gen 1.10. Reutilizamos os escores registrados na Gen 1.11 para o treino trimestral expansivo de XGBoost com 48 árvores e profundidade 2, a partir dos dados de maio de 2021. O treino utilizou apenas alvos já encerrados e entradas anteriores em mais de oito horas ao corte. A previsão de alcançar 0,50R não mede diretamente a chance de lucro ao fechar.\n\nDeriv T4 2021 é uma reconstrução separada, com treino anterior a outubro. O trimestre fazia parte da base de treino em gerações anteriores. As poucas operações permitem conferir a execução, sem evidência suficiente para comparar risco futuro.\n\nTickmill Demo oferece outro histórico M1. Usamos 2019 para aquecimento e treino, depois 2020 e 2021 para reprodução trimestral sem usar 2022–2026. Os preços, os spreads observados e os dados de treino mudam com a fonte. Consideramos a meia-noite do servidor como 17h de Nova York e convertemos para UTC. Conferimos a correlação das diferenças de fechamento M1 limitadas a ±5 pips na sobreposição de 2021, inclusive deslocando os relógios em uma hora para os dois lados. A sobreposição de 2021 impede somar as duas fontes. Os dois históricos já foram examinados para propor as regras. Os resultados são retrospectivos e não constituem validação em uma amostra nova. Os custos são os de um cenário comparável à Deriv, sem pretensão de reproduzir uma conta específica da Tickmill.\n\n## Execução e cenários\n\nA base usa o spread do minuto anterior com piso de 0,8 pip, deslizamento de 0,1 pip por execução a mercado e swap SELL estimado de US$ 2,64 por lote na virada de Nova York, triplo às quartas. Sem comissão separada. O cenário alto multiplica spread e swap por 1,5 e usa 0,3 pip. O extremo dobra spread e swap e usa 0,5 pip. TP executado no preço contratado. Custos já descontados uma vez no líquido. Valores históricos de financiamento e execução tick a tick não estão disponíveis.\n\nAtrasos de 1 e 5 minutos são aplicados à entrada, no preço de abertura da M1 correspondente, mantendo o sinal original, as distâncias do SL e TP e o limite de oito horas desde o preenchimento. A ordem só é considerada se a carteira estava livre no sinal e há a cotação exata no minuto solicitado. O cenário combinado usa custos extremos e 5 minutos de atraso. Não simulamos latência em milissegundos nem atraso no acionamento de stops pela corretora. Recalculamos ocupação, preços, proteção e lotes a cada cenário. Com isso a lista de negócios pode mudar.\n\nO lote é arredondado para baixo em passos de 0,01. A pausa após perda e os cortes de fim de trimestre são os mesmos da Gen 1.10. O stop prevalece em empate intraminuto após a abertura. A exposição a saltos de preço permanece.\n\n## Queda e recuperação\n\nDD anual é a maior queda desde um pico dentro de um ano, com marcação no fechamento de cada M1 e nas saídas. O DD encadeado usa as mesmas trajetórias anuais redimensionadas proporcionalmente para continuar o saldo, sem recalcular os lotes. A recuperação mede dias corridos do pico da maior queda encadeada até voltar a esse patamar. O CSV traz também os dias a partir do fundo. Se a recuperação não ocorreu até o corte, o tempo fica em aberto. A série de perdas conta negócios com resultado negativo consecutivo, interrompida por qualquer resultado maior ou igual a zero.\n\n## Regimes e Monte Carlo\n\nClassificamos cada entrada com os indicadores conhecidos antes dela. Baixa exige que as médias exponenciais de 20 e 50 períodos em H4 estejam abaixo do valor de três H4 atrás. Alta exige ambas acima e misto é o restante. Volatilidade baixa, normal e alta seguem os cortes de 0,75 e 1,25 do ATR relativo. Resultados por grupo são atribuições dos negócios já executados. Remover os maiores ganhos mantém todas as demais operações e lotes históricos.\n\nMonte Carlo usa 10 mil trajetórias por regra e cenário, capital inicial de US$ 10.000, reamostragem circular de blocos de cinco negócios, retornos percentuais compostos e extremos internos de cada negócio. Comparamos blocos de um e dez quando a amostra permite. Não comparamos Monte Carlo de janelas com até cinco negócios. Frequência negativa é a fração que terminou abaixo do capital inicial. DD P95 é o percentil 95 da queda máxima simulada. As janelas têm durações diferentes. Não se trata de previsão de probabilidade anual. O sorteio não gera novas crises, não recria a sequência de sinais, nem simula lotes e pausas em outra ordem.\n\nO arquivo efeito.csv decompõe a variação de lucro em relação à referência. Perdas evitadas e ganhos descartados são operações da referência que ficaram de fora, usando os lotes da referência. Entradas novas podem surgir quando uma operação já não ocupa a carteira. Mudanças de lote e de saldo também alteram negócios em comum. A soma das diferenças sem arredondamento corresponde ao delta líquido. No teste pareado, sorteamos os mesmos blocos de cinco horários de entrada para cada regra e a referência. A operação que não ocorreu vale zero. São 10 mil amostras com reposição, sem redimensionar os lotes. O arquivo pareado.csv apresenta a frequência em que o ajuste superou a referência e os percentis da diferença em dólares.\n\n## Reprodução\n\nNa raiz do projeto local, com docs/backtests, deployed/pilot/engine e a raiz no PYTHONPATH, execute eur112.py, eur112_mc.py e eur112_report.py nessa ordem, após gerar os dados e controles da Gen 1.11. São necessários os arquivos locais do MT5, o cache de velas e indicadores, as especificações da Deriv, os sinais e CSV de controle e as dependências Python do projeto. O ZIP inclui os resultados e o código de pesquisa, sem os bancos de velas ou credenciais.")
