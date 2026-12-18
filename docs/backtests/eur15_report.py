"""Build the local interactive comparison and reproducibility bundle."""
import json,html,hashlib,zipfile
import pandas as pd
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]
OUT=BASE/'quantlab-results'/'eurusd-15'
a,mc,q,t=[pd.read_csv(OUT/(k+'.csv')) for k in ['comparacao','monte_carlo','trimestral','operacoes']]
keys=a.modelo.unique()
tot=pd.read_csv(OUT/'consolidado.csv')
def summary(cost):
    lines=['| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k in keys:
        z=tot[(tot.modelo==k)&(tot.cenario==cost)].iloc[0]
        lines.append(f'| {k} · {names[k]} | {z.n} | {val(z.custos)} | {val(z.novos)} | {val(z.estudados)} | {val(z.liquido)} | {val(z.dd_anual_max)}% | {z.anos_positivos}/5 | {z.trimestres_positivos}/20 |')
    return '\n'.join(lines)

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
    lines=['# EURUSD · Gen 1.5 · C50 SELL', notes]
    for cost,caption in [('base','Base'),('alto','Custos altos')]:
        lines.extend([f"## Total · {caption}",summary(cost)])
        for yr in [2022,2023,2024,2025,2026]:
            lines.extend([f'## {caption} · {yr}',table(cost,yr)])
        lines.extend([f'## {caption} · Monte Carlo · cinco anos em sequência',monte(cost)])
    lines.append(method)
    (OUT/'EURUSD-Gen-1.5.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EURUSD · Gen 1.5</title>
<style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:clamp(12px,3vw,42px);background:#0c1422;color:#e3edf8;font:15px/1.5 system-ui}
small{letter-spacing:1.5px;color:#79dcca}h1{font-size:34px;margin:8px 0}h2{font-size:21px}p{color:#c0cfe0;max-width:1080px}
select{border:1px solid #425986;background:#15263d;color:#fff;border-radius:6px;padding:8px 14px;margin:4px 15px 4px 6px;font:inherit}
section{overflow:auto;border:1px solid #293952;border-radius:10px}
table{border-collapse:collapse;font-size:14px;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 13px;border-bottom:1px solid #202e45}th{background:#1c3149}th:first-child,td:first-child{text-align:left}
tbody tr:first-child{background:#162945}tbody tr:hover{background:#243a58}.pos{color:#6be2c3}.neg{color:#ff9d91}summary{color:#98ccff;cursor:pointer}details{margin:24px 0}
</style><small>ORACLE PRO &nbsp; / &nbsp; PESQUISA LOCAL &nbsp; / &nbsp; GEN 1.5</small>
<h1>EURUSD · SELL H1/H4</h1><p>2022 até 18 de dezembro de 2026 às 17h UTC · US$ 10.000 por carteira anual · 0,50% de risco planejado</p>"""
    page+=''.join('<p>'+html.escape(x)+'</p>' for x in notes.splitlines())
    page+="""
<label>Cenário<select id="cost"><option value="base">Base</option><option value="alto">Custos altos</option></select></label>
<label>Período<select id="year"><option value="0">Cinco anos</option><option>2022</option><option>2023</option><option>2024</option><option>2025</option><option>2026</option></select></label>
<h2>Resultado por regra</h2><p>Valores líquidos em US$ após custos. DD é a maior queda desde o pico, considerando as posições abertas. Anos independentes. Na visão de cinco anos, somamos os resultados anuais sem capitalização e mostramos o maior DD anual. Selecione um ano para ver os custos e a queda naquele período.</p>
<section><table><thead id="th"></thead><tbody id="annual"></tbody></table></section>
<h2>Monte Carlo · 10 mil trajetórias por variante</h2>
<label>Bloco<select id="block"><option value="5">5 operações</option><option value="1">1 operação</option><option value="10">10 operações</option></select></label>
<p>Nos cinco anos, o horizonte é o número total de operações da regra em uma única trajetória. Nos anos individuais, usamos blocos de cinco. A frequência de perdas descreve a amostra reordenada, sem prever a probabilidade futura.</p>
<section><table><thead><tr><th>Variante</th><th>N</th><th>Fim negativo</th><th>Líquido P5</th><th>Mediana</th><th>Líquido P95</th><th>DD P95</th><th>DD P99</th><th>Perdas seguidas P95</th></tr></thead><tbody id="mc"></tbody></table></section>
<details><summary>Método e limitações</summary>"""
    page+=''.join(('<h2>'+html.escape(p[3:])+'</h2>') if p.startswith('## ') else '<p>'+html.escape(p)+'</p>' for p in method.splitlines() if p)
    page+='</details><script>const a='+a.to_json(orient='records')+', mc='+mc.to_json(orient='records')+', keys='+json.dumps(list(keys))+', totals='+tot.to_json(orient='records')+';'
    page+="""
const el=id=>document.getElementById(id), fmt=n=>n==null?'—':n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
function render(){
 const y=+el('year').value,c=el('cost').value;
 el('block').disabled=y!==0; if(y)el('block').value='5';
 const years=y?[y]:[2022,2023,2024,2025,2026];
 for(const id of ['th','annual','mc'])el(id).replaceChildren();
 const head=el('th').insertRow();
 function put(row,txt,style=''){const td=row===head?document.createElement('th'):row.insertCell(); if(row===head)row.appendChild(td); td.textContent=txt;td.className=style;}
 put(head,'Regra');
 if (!y) {
  for (const year of years)put(head,year);
  for(const label of ['N','Custos','Líquido','DD máx.','Anos +'])put(head,label);
 }else for(const f of ['N','Custo','Líquido','DD'])put(head,f);
 if(y)for(const field of ['Swap incluído','Δ líquido vs C50','Sem 3 melhores','Trim. +'])put(head,field);
 for(const k of keys){
   const arr=a.filter(r=>r.modelo===k&&r.cenario===c&&years.includes(r.ano)).sort((r,s)=>r.ano-s.ano);
   const tr=el('annual').insertRow();put(tr,k+' · '+arr[0].regra);
   if(!y){
    for(const r of arr)put(tr,fmt(r.liquido),r.liquido>0?'pos':'neg');
    const total=totals.find(v=>v.modelo===k&&v.cenario===c);
    put(tr,total.n);put(tr,fmt(total.custos));put(tr,fmt(total.liquido),total.liquido>0?'pos':'neg');put(tr,fmt(total.dd_anual_max)+'%');put(tr,total.anos_positivos+'/5');
   }else for(const r of arr){put(tr,r.n);put(tr,fmt(r.custos));put(tr,r.n?fmt(r.liquido):'—',r.liquido>0?'pos':r.liquido<0?'neg':'');put(tr,r.n?fmt(r.dd_pct)+'%':'—')}
   if(y){const r=arr[0];put(tr,fmt(r.swap));put(tr,fmt(r.delta));put(tr,fmt(r.sem3));put(tr,r.positivos+'/'+r.ativos)}
   const r=mc.find(v=>v.modelo===k&&v.cenario===c&&v.ano===y&&v.bloco===+el('block').value);
   if(!r)continue;
   const row=el('mc').insertRow();
   for(const f of [k,r.n,fmt(r.p_perda)+'%',fmt(r.pnl_p05),fmt(r.pnl_p50),fmt(r.pnl_p95),fmt(r.dd_p95)+'%',fmt(r.dd_p99)+'%',r.sequencia_p95])put(row,f)
 }
}
for(const sel of document.querySelectorAll('select'))sel.onchange=render;render();</script></html>"""
    (OUT/'EURUSD-Gen-1.5.html').write_text(page,encoding='utf-8')
    paths=[*sorted(OUT.glob('*.csv')),OUT/'EURUSD-Gen-1.5.md',OUT/'EURUSD-Gen-1.5.html']
    scripts=Path(__file__).parent
    paths.extend(scripts/k for k in ['eur14_prep.py','eur14.py','eur15.py','eur15_mc.py','eur15_test.py','eur15_report.py','eur13_prep.py','eur13.py','eur12.py','eur11.py','eur11_cnn.py','eur11_data.py'])
    archive=OUT/'EURUSD-Gen-1.5.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        print(archive,len(z.namelist()),archive.stat().st_size)

def narrative():
    base=tot[tot.cenario=='base'].set_index('modelo')
    stress=tot[tot.cenario=='alto'].set_index('modelo')
    sim=mc[(mc.ano==0)&(mc.bloco==5)].set_index(['modelo','cenario'])
    n=base.liquido.idxmax()
    stable=stress.liquido.idxmax()
    risk=sim.xs('base',level='cenario').p_perda.idxmin()
    op=t[(t.modelo=='C50')&(t.ano==2024)&(t.cenario=='base')]
    loses=op[op.liquido<0]
    worst=op.groupby('trimestre').liquido.sum()
    data=[]
    data.append(f'No cenário base, {n} teve o maior líquido somando carteiras anuais independentes, US$ {val(base.at[n,"liquido"])}. Em 2022 e 2023 essa regra somou US$ {val(base.at[n,"novos"])}. Nos anos já usados para escolher a C50 somou US$ {val(base.at[n,"estudados"])}. A referência C50 obteve US$ {val(base.at["C50","liquido"])} nos cinco anos.')
    data.append(f'Sob custos altos, {stable} liderou com US$ {val(stress.at[stable,"liquido"])}. No Monte Carlo base em blocos de cinco, {risk} apresentou a menor frequência de resultados negativos, {val(sim.loc[(risk,"base"),"p_perda"])}%. O drawdown P95 dessa regra foi {val(sim.loc[(risk,"base"),"dd_p95"])}%. As variantes foram avaliadas sobre o mesmo histórico. A liderança não garante persistência em dados novos.')
    data.append(f'Em 2024 a C50 fez {len(op)} operações no cenário base. Os mesmos negócios tiveram US$ {val(op.bruto.sum())} brutos, US$ {val(op.custo.sum())} de custos e US$ {val(op.liquido.sum())} líquidos. O trimestre {worst.idxmin()} teve a pior contribuição, US$ {val(worst.min())}. Das {len(loses)} perdas, {int((loses.mfe_R<.50).sum())} não chegaram a 0,50R favorável nas marcações por minuto. Dessas, {int((loses.mfe_R<.30-1e-8).sum())} tampouco chegaram a 0,30R.')
    data.append(f'O pior prejuízo foi de {val(-100*t.retorno.min())}% do saldo em uma operação. Em {int((t.retorno<-.00500001).sum())} das {len(t)} operações, com repetições entre testes, a perda ultrapassou 0,50%. Os horários podem coincidir entre variantes. Nenhuma regra foi enviada para execução.')
    return '\n\n'.join(data)

export(narrative(),"## Seis experimentos\n\nSomente vendas técnicas do EURUSD, com sinais em H1 e confirmação H4. Mantivemos os candidatos da Gen 1.4. O histórico M1 da Deriv Demo começa em maio de 2021. Usamos 2021 como aquecimento e avaliamos vinte blocos trimestrais entre 01/01/2022 e 18/12/2026 às 17h UTC. O último bloco está incompleto. O teste é cronológico com regras fixas, sem selecionar parâmetros a cada trimestre nem treinar outro modelo. A8 é o controle auxiliar sem breakeven. C50 é a referência com oito horas, gatilho de 0,50R e proteção para empatar após os custos já conhecidos.\n\n- A10 amplia até 10h e B12 até 12h, mantendo o breakeven de 0,50R.\n- C encerra até 16h50 de Nova York, dez minutos antes da virada estimada. Mantém o prazo máximo de oito horas.\n- D30, D40 e D60 mudam apenas a ativação para 0,30R, 0,40R e 0,60R.\n- E10 e E20 mantêm o gatilho de 0,50R e tentam proteger 0,10R e 0,20R, já descontados swap cobrado e deslizamento de saída previsto. Gap, slippage adicional e swap futuro podem reduzir o lucro ou levar a perda.\n- F é o diagnóstico da C50 em 2024, junto com a validação adicional de 2022 e 2023 e o Monte Carlo. Os dados de 2022 e 2023 são anteriores aos anos usados para escolher C50, mas já forneceram treino ao XGBoost da Gen 1.4. A presente comparação não utiliza XGBoost. Nenhum período constitui teste prospectivo.\n\nO disparo usa o lucro de liquidação no fechamento de cada M1. Uma alteração só vale no minuto seguinte. Em uma venda, o novo stop considera o preço executado de venda, o deslizamento previsto e o swap já debitado. O stop precisa ficar ao menos 22 pontos acima do preço de compra. Se não for possível proteger todo o valor nessa hora, o simulador espera. A proteção só pode apertar. R é o risco planejado até o stop inicial com deslizamento e eventual reserva de swap.\n\nA carteira tem US$ 10.000 no início de cada ano. O saldo passa de um trimestre para o seguinte. A comparação principal soma resultados de carteiras anuais independentes. O maior DD anual é o pior valor entre os cinco. O arquivo consolidado também traz lucro e DD encadeados, uma aproximação feita com os retornos percentuais de cada operação em ordem cronológica, sem recalcular os lotes. A sequência de sinais executados pode mudar quando uma saída libera espaço para a operação seguinte. Só há uma posição simultânea. Entradas das 02h às 19h UTC. Intervalos desde a entrada de 15 minutos, 30 após perda e 60 a partir da terceira perda consecutiva. Trava diária de 3% no saldo.\n\nO diagnóstico separa negócios pela saída, trimestre, horário UTC, pernoite e excursão favorável em R. A excursão inclui as marcações de liquidação no fechamento M1 e o preço de saída, sem o extremo intraminuto. Atribuição por timestamp distingue negócios compartilhados e exclusivos. Os grupos são descritivos, sem implicar causalidade. O resultado sem os três maiores negócios mantém o tamanho dos demais.\n\n## Custos, execução e risco\n\nO lote é arredondado para baixo em passos de 0,01. O risco planejado até o stop é no máximo 0,50% do saldo. Reserva para o swap quando o prazo pode chegar à virada, com cobrança apenas se mantida a posição. Spread do M1 anterior com piso de 0,8 pip, deslizamento a mercado de 0,1 pip por execução, sem comissão separada. Custos altos usam 1,5 vez o spread e o swap, e 0,3 pip por execução a mercado. Alvo executado no preço contratado. Custos descontados uma vez. Não há bid/ask tick a tick.\n\nUsamos o snapshot do MT5 da Deriv Demo com swap SELL estimado de US$ 2,64 por lote por virada, triplo às quartas, e virada às 17h de Nova York. A taxa histórica exata pode variar. Fechamento preventivo às sextas-feiras, 24/12 e 31/12 dez minutos antes da virada e liquidação nos cortes trimestrais. Se faltar a cotação de vencimento, usamos a próxima abertura. Em empate após a abertura, o stop tem prioridade. O DD considera o preço de liquidação no fechamento de cada M1 e a saída final. Extremos intraminuto podem ser maiores.\n\n## Monte Carlo\n\nPara cada regra, cenário e ano, reamostramos blocos circulares de cinco negócios consecutivos com reposição, mantendo o tamanho da amostra. Para os cinco anos em conjunto, também avaliamos blocos de um e dez. Cada simulação começa com US$ 10.000. No horizonte combinado, os retornos percentuais são compostos em sequência, sem reinício anual. São 10 mil trajetórias por combinação, com sementes fixas. O resultado de cada negócio já inclui os custos simulados. O DD aproveita o mínimo, o máximo e o DD interno do negócio na ordem dos blocos.\n\nA frequência negativa mede quantas trajetórias terminam abaixo do capital inicial. O DD P95 é o nível de queda máxima que 95% das trajetórias não excederam. A simulação condiciona os resultados às operações já observadas. Não recria sinais, liquidez, lotes mínimos, pausas, crises inéditas ou a incerteza de selecionar a melhor regra. Intervalos com poucos negócios tornam os percentis instáveis.\n\n## Reprodução\n\nNo repositório local, execute eur15_test.py, eur15.py, eur15_mc.py e eur15_report.py na ordem, com a raiz, docs/backtests e deployed/pilot/engine no PYTHONPATH. Os scripts requerem os históricos locais, o cache data.pkl da Gen 1.4 e os CSV de controle anteriores, o snapshot de especificações, os módulos e as dependências do projeto. Os arquivos de fontes contêm os hashes do histórico. O pacote inclui código e resultados derivados, sem credenciais.")
