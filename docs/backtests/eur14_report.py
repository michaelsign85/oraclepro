"""Build the local interactive comparison and reproducibility bundle."""
import json,html,hashlib,zipfile
import pandas as pd
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]
OUT=BASE/'quantlab-results'/'eurusd-14'
a,mc,q,t=[pd.read_csv(OUT/(k+'.csv')) for k in ['comparacao','monte_carlo','trimestral','operacoes']]
keys=a.modelo.unique()
names=dict(zip(a.modelo,a.regra))
def val(v):
    if pd.isna(v):return '—'
    return f'{v:,.2f}'.replace(',','_').replace('.',',').replace('_','.')
def table(cost,year):
    d=a[(a.cenario==cost)&(a.ano==year)]
    lines=['| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in d.itertuples():
        lines.append(f'| {r.modelo} · {r.regra} | {r.n} | {val(r.custos)} | {val(r.swap)} | {val(r.liquido)} | {val(r.dd_usd)} | {val(r.dd_pct)} | {r.positivos}/{r.ativos} | {val(r.sem3)} |')
    return '\n'.join(lines)
def monte(cost):
    d=mc[(mc.cenario==cost)&(mc.ano==0)&(mc.bloco==5)]
    lines=['| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in d.itertuples():
        lines.append(f'| {r.modelo} | {r.n} | {val(r.p_perda)} | {val(r.pnl_p05)} | {val(r.pnl_p50)} | {val(r.pnl_p95)} | {val(r.dd_p95)} | {val(r.dd_p99)} | {int(r.sequencia_p95)} |')
    return '\n'.join(lines)

def export(notes,method):
    lines=['# EURUSD · Gen 1.4 · A8 SELL', notes]
    for cost,caption in [('base','Base'),('alto','Custos altos')]:
        for yr in [2024,2025,2026]:
            lines.extend([f'## {caption} · {yr}',table(cost,yr)])
        lines.extend([f'## {caption} · Monte Carlo · três anos em sequência',monte(cost)])
    lines.append(method)
    (OUT/'EURUSD-Gen-1.4.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EURUSD · Gen 1.4</title>
<style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:clamp(12px,3vw,42px);background:#0c1422;color:#e3edf8;font:15px/1.5 system-ui}
small{letter-spacing:1.4px;color:#79dcca}h1{font-size:34px;margin:8px 0}h2{font-size:21px}p{color:#c0cfe0;max-width:1080px}
select{border:1px solid #425986;background:#15263d;color:#fff;border-radius:6px;padding:8px 14px;margin:4px 15px 4px 6px;font:inherit}
section{overflow:auto;border:1px solid #293952;border-radius:10px}
table{border-collapse:collapse;font-size:14px;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 13px;border-bottom:1px solid #202e45}th{background:#1c3149}th:first-child,td:first-child{text-align:left}
tbody tr:first-child{background:#162945}tbody tr:hover{background:#243a58}.pos{color:#6be2c3}.neg{color:#ff9d91}summary{color:#98ccff;cursor:pointer}details{margin:24px 0}
</style><small>ORACLE PRO &nbsp; / &nbsp; PESQUISA LOCAL &nbsp; / &nbsp; GEN 1.4</small>
<h1>EURUSD · SELL H1/H4</h1><p>2024 até 18 de dezembro de 2026 às 17h UTC · US$ 10.000 por carteira anual · 0,50% de risco planejado</p>"""
    page+=''.join('<p>'+html.escape(x)+'</p>' for x in notes.splitlines())
    page+="""
<label>Cenário<select id="cost"><option value="base">Base</option><option value="alto">Custos altos</option></select></label>
<label>Período<select id="year"><option value="0">Três anos</option><option>2024</option><option>2025</option><option>2026</option></select></label>
<h2>Comparação anual</h2><p>Valores líquidos em US$ após custos. DD é a maior queda desde o pico, considerando as posições abertas. Anos independentes.</p>
<section><table><thead id="th"></thead><tbody id="annual"></tbody></table></section>
<h2>Monte Carlo · 10 mil trajetórias por variante</h2>
<label>Bloco<select id="block"><option value="5">5 operações</option><option value="1">1 operação</option><option value="10">10 operações</option></select></label>
<p>Nos três anos, o horizonte é o número total de operações da regra em uma única trajetória. Nos anos individuais, usamos blocos de cinco. A frequência de perdas descreve a amostra reordenada, sem prever a probabilidade futura.</p>
<section><table><thead><tr><th>Variante</th><th>N</th><th>Fim negativo</th><th>Líquido P5</th><th>Mediana</th><th>Líquido P95</th><th>DD P95</th><th>DD P99</th><th>Perdas seguidas P95</th></tr></thead><tbody id="mc"></tbody></table></section>
<details><summary>Método e limitações</summary>"""
    page+=''.join(('<h2>'+html.escape(p[3:])+'</h2>') if p.startswith('## ') else '<p>'+html.escape(p)+'</p>' for p in method.splitlines() if p)
    page+='</details><script>const a='+a.to_json(orient='records')+', mc='+mc.to_json(orient='records')+', keys='+json.dumps(list(keys))+';'
    page+="""
const el=id=>document.getElementById(id), fmt=n=>n==null?'—':n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
function render(){
 const y=+el('year').value,c=el('cost').value;
 el('block').disabled=y!==0; if(y)el('block').value='5';
 const years=y?[y]:[2024,2025,2026];
 for(const id of ['th','annual','mc'])el(id).replaceChildren();
 const head=el('th').insertRow();
 function put(row,txt,style=''){const td=row===head?document.createElement('th'):row.insertCell(); if(row===head)row.appendChild(td); td.textContent=txt;td.className=style;}
 put(head,'Regra');
 for(const year of years)for(const field of ['N','Custo','Líquido','DD'])put(head,field+' '+String(year).slice(-2));
 if(y)for(const field of ['Swap incluído','Δ líquido vs A8','Sem 3 melhores','Trim. +'])put(head,field);
 for(const k of keys){
   const arr=a.filter(r=>r.modelo===k&&r.cenario===c&&years.includes(r.ano)).sort((r,s)=>r.ano-s.ano);
   const tr=el('annual').insertRow();put(tr,k+' · '+arr[0].regra);
   for(const r of arr){put(tr,r.n);put(tr,fmt(r.custos));put(tr,r.n?fmt(r.liquido):'—',r.liquido>0?'pos':r.liquido<0?'neg':'');put(tr,r.n?fmt(r.dd_pct)+'%':'—')}
   if(y){const r=arr[0];put(tr,fmt(r.swap));put(tr,fmt(r.delta));put(tr,fmt(r.sem3));put(tr,r.positivos+'/'+r.ativos)}
   const r=mc.find(v=>v.modelo===k&&v.cenario===c&&v.ano===y&&v.bloco===+el('block').value);
   if(!r)continue;
   const row=el('mc').insertRow();
   for(const f of [k,r.n,fmt(r.p_perda)+'%',fmt(r.pnl_p05),fmt(r.pnl_p50),fmt(r.pnl_p95),fmt(r.dd_p95)+'%',fmt(r.dd_p99)+'%',r.sequencia_p95])put(row,f)
 }
}
for(const sel of document.querySelectorAll('select'))sel.onchange=render;render();</script></html>"""
    (OUT/'EURUSD-Gen-1.4.html').write_text(page,encoding='utf-8')
    paths=[*sorted(OUT.glob('*.csv')),OUT/'EURUSD-Gen-1.4.md',OUT/'EURUSD-Gen-1.4.html']
    scripts=Path(__file__).parent
    paths.extend(scripts/k for k in ['eur14_prep.py','eur14.py','eur14_mc.py','eur14_report.py','eur14_test.py','eur13_prep.py','eur13.py','eur12.py','eur11.py','eur11_cnn.py','eur11_data.py'])
    archive=OUT/'EURUSD-Gen-1.4.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        print(archive,len(z.namelist()),archive.stat().st_size)

def attribution():
    data=[]
    for (year,cost),rows in t.groupby(['ano','cenario']):
        ref=rows[rows.modelo=='A8'].set_index('entrada')
        candidate=rows[rows.modelo=='C50'].set_index('entrada')
        both=ref.index.intersection(candidate.index)
        closed=both.intersection(candidate.index[candidate.motivo=='BE'])
        similar=both.difference(closed)
        for group,ix in [('BE em comum',closed),('Demais em comum',similar),('Somente A8',ref.index.difference(both)),('Somente C50',candidate.index.difference(both))]:
            x=ref.reindex(ix).liquido
            y=candidate.reindex(ix).liquido
            data.append(dict(ano=year,cenario=cost,grupo=group,n=len(ix),ganhos_a8=(x>0).sum(),perdas_a8=(x<0).sum(),
                           liquido_a8=x.sum(),liquido_c50=y.sum(),delta=y.sum()-x.sum()))
    report=pd.DataFrame(data)
    report.to_csv(OUT/'c50_vs_a8.csv',index=False,float_format='%.6f')
    print(report.query("cenario=='base'").groupby('grupo')[['n','liquido_a8','liquido_c50','delta']].sum().round(2))
    print(mc.query("ano==0 and modelo=='C50'")[['cenario','bloco','p_perda','pnl_p50','dd_p95','sequencia_p95']].round(2))
attribution()

export("Nenhuma regra deu lucro nos três anos. A8 perdeu US$ 231,92 em 2024 e recuperou US$ 83,57 em 2025. Em 2026 até 18/12, rendeu US$ 436,14. Os 218 negócios de controle de 2025 e 2026, somados os dois cenários, coincidiram com a Gen 1.3.\nC50 foi a candidata mais favorável no conjunto. O breakeven em 0,50R reduziu a perda de 2024 para US$ 80,67. Os lucros de 2025 e 2026 foram US$ 9,07 e US$ 517,51. Esta regra teve nove trimestres positivos em 12 na base. Com custos altos, a frequência de perda no Monte Carlo conjunto subiu de 20,61% para 36,63% em blocos de cinco. Os números são sensíveis às operações observadas e ao período.\nO ganho relativo da C50 exige cautela. Em 33 entradas compartilhadas encerradas pelo breakeven, a A8 teve 15 perdas e 18 ganhos. Juntas, essas entradas dariam US$ 183,59 na A8 e cerca de US$ 0,20 na C50, somando carteiras anuais independentes. Nove entradas exclusivas da C50 somaram US$ 279,87 e três exclusivas da A8 somaram −US$ 57,27. A saída adiantada modificou os sinais disponíveis em seguida. A atribuição por horário de entrada está em c50_vs_a8.csv.\nO prazo de 12h alcançou o maior lucro de 2026, US$ 586,95. O fechamento antes da virada eliminou o swap e melhorou o resultado de 2024 e 2025 frente à A8. Os três trailings pioraram o resultado de 2026. O XGBoost perdeu em 2024 e 2025. Nas 3.979 simulações com repetições entre regras e custos, nove perdas passaram de 0,50%, chegando a 0,54%. Não houve promoção de estratégia.","## Desenho\n\nSomente vendas de EURUSD com sinal técnico H1 e confirmação H4, calculados em velas fechadas. Preço de entrada no primeiro minuto seguinte. O controle A8 usa o limite de oito horas da Gen 1.3. Mantivemos o stop de 1,8 ATR horário, o alvo original ajustado pela força, os intervalos entre ordens, a interrupção diária de 3% e uma posição por carteira. Entradas das 02h às 19h UTC inclusive. Uma saída diferente muda a disponibilidade para novos sinais. Os saldos anuais começam em US$ 10.000 e passam de um trimestre para o seguinte dentro do ano.\n\n- A mantém as mesmas condições e varia o prazo máximo entre 6h, 8h, 10h e 12h.\n- B liquida até 16h50 de Nova York, dez minutos antes da virada estimada, com o mesmo limite máximo de oito horas.\n- C50, C75 e C100 tentam levar o stop ao preço de entrada ajustado pelo deslizamento previsto de saída e pelo swap já cobrado. O gatilho usa lucro de liquidação de 0,50R, 0,75R ou 1R. R inclui stop, deslizamento projetado de saída e reserva de swap. A regra espera distância suficiente para o stop. Saltos de preço e swap posterior podem gerar perdas mesmo com a proteção.\n- D15, D20 e D25 aplicam somente trailing após atingir 0,75R. O novo stop acompanha o menor preço de compra para encerrar a venda nos fechamentos M1 desde a entrada, mais 1,5, 2 ou 2,5 vezes o ATR14 do M15 fechado. O stop só pode ficar mais próximo. As regras C e D são independentes. A revisão de cada minuto entra em vigor no próximo M1 e respeita 22 pontos de distância.\n- E usa um XGBoost exclusivo de SELL H1/H4 para filtrar as oportunidades da A8 por retorno líquido estimado acima de zero. Alvo de treino em R para cada sinal isolado com custos base. Dezenas de sinais podem se sobrepor no treino, mas a carteira de teste só abre uma posição por vez. O modelo usa indicadores de tendência, volatilidade, força, custo relativo e horário. Hiperparâmetros fixos, 64 árvores de profundidade máxima dois. Reajuste trimestral com janela expansiva e exclusão das oito horas anteriores e de qualquer saída ainda desconhecida. As previsões são mantidas no estresse.\n- F avalia todos os casos em 2024, 2025 e 2026 e aplica Monte Carlo. Histórico disponível a partir de maio de 2021, com dados anteriores a 2024 para aquecimento e treino. A validação de 2024 é retrospectiva. O desenho de A8 já havia sido escolhido observando 2025 e 2026. Os três anos não constituem uma amostra futura intocada.\n\n## Custos, execução e risco\n\nO lote é arredondado para baixo em passos de 0,01. O risco planejado até o stop é no máximo 0,50% do saldo. Reserva para o swap quando o prazo pode chegar à virada, com cobrança apenas se mantida a posição. Spread do M1 anterior com piso de 0,8 pip, deslizamento a mercado de 0,1 pip por execução, sem comissão separada. Custos altos usam 1,5 vez o spread e o swap, e 0,3 pip por execução a mercado. Alvo executado no preço contratado. Custos descontados uma vez. Não há bid/ask tick a tick.\n\nUsamos o snapshot do MT5 da Deriv Demo com swap SELL estimado de US$ 2,64 por lote por virada, triplo às quartas, e virada às 17h de Nova York. A taxa histórica exata pode variar. Fechamento preventivo às sextas-feiras, 24/12 e 31/12 dez minutos antes da virada e liquidação nos cortes trimestrais. Se faltar a cotação de vencimento, usamos a próxima abertura. Em empate após a abertura, o stop tem prioridade. O DD considera o preço de liquidação no fechamento de cada M1 e a saída final. Extremos intraminuto podem ser maiores.\n\n## Monte Carlo\n\nPara cada regra, cenário e ano, reamostramos blocos circulares de cinco negócios consecutivos com reposição, mantendo o tamanho da amostra. Para os três anos em conjunto, também avaliamos blocos de um e dez. Cada simulação começa com US$ 10.000. No horizonte combinado, os retornos percentuais são compostos em sequência, sem reinício anual. São 10 mil trajetórias por combinação, com sementes fixas. O resultado de cada negócio já inclui os custos simulados. O DD aproveita o mínimo, o máximo e o DD interno do negócio na ordem dos blocos.\n\nA frequência negativa mede quantas trajetórias terminam abaixo do capital inicial. O DD P95 é o nível de queda máxima que 95% das trajetórias não excederam. A simulação condiciona os resultados às operações já observadas. Não recria sinais, liquidez, lotes mínimos, pausas, crises inéditas ou a incerteza de selecionar a melhor regra. Intervalos com poucos negócios tornam os percentis instáveis.\n\n## Reprodução\n\nNo repositório local, execute eur14_prep.py, eur14.py, eur14_mc.py e eur14_report.py na ordem, com a raiz, docs/backtests e deployed/pilot/engine no PYTHONPATH. Os scripts requerem os históricos locais, os caches anteriores, o snapshot de especificações, os módulos e as dependências do projeto. Os arquivos de fontes contêm os hashes do histórico. O pacote inclui código e resultados derivados, sem credenciais.")
