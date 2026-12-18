"""Build the local interactive comparison and reproducibility bundle."""
import json,html,hashlib,zipfile
import pandas as pd
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]
OUT=BASE/'quantlab-results'/'eurusd-17'
a,mc,q,t=[pd.read_csv(OUT/(k+'.csv')) for k in ['comparacao','monte_carlo','trimestral','operacoes']]
keys=a.modelo.unique()
effects=pd.read_csv(OUT/'vetos.csv')
quality=pd.read_csv(OUT/'avaliacao_ia.csv')
tot=pd.read_csv(OUT/'consolidado.csv')
deps=pd.read_csv(OUT/'dependencia.csv')
a['sem3']=a.set_index(['modelo','cenario','ano']).index.map(deps.set_index(['modelo','cenario','ano']).sem_3)
def summary(cost):
    lines=['| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k in keys:
        z=tot[(tot.modelo==k)&(tot.cenario==cost)].iloc[0]
        lines.append(f'| {k} · {names[k]} | {z.n} | {val(z.custos)} | {val(z.novos)} | {val(z.estudados)} | {val(z.liquido)} | {val(z.dd_anual_max)}% | {z.anos_positivos}/5 | {z.trimestres_positivos}/20 |')
    lines+=['','### Efeito dos filtros sobre as entradas da C50','',
            '| Regra | Perdas vetadas | Ganhos vetados | Perdas evitadas | Ganhos descartados | Efeito direto | Variação total |',
            '|---|---:|---:|---:|---:|---:|---:|']
    for k,r in effects[effects.cenario==cost].groupby('modelo').sum(numeric_only=True).iterrows():
        lines.append(f'| {k} | {int(r.perdas_vetadas)} | {int(r.ganhos_vetados)} | {val(r.perdas_evitadas)} | {val(r.ganhos_descartados)} | {val(r.efeito_direto)} | {val(r.delta_total)} |')
    lines+=['','### Dependência dos melhores resultados','','| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in deps[(deps.cenario==cost)&(deps.ano==0)].itertuples():
        lines.append(f'| {r.modelo} | {val(r.sem_1)} | {val(r.sem_3)} | {val(r.sem_5)} | {val(r.sem_10)} | {val(r.sem_5pct)} | {val(r.pct_10)}% | {r.apaga} | {r.melhor_ano} | {val(r.sem_melhor_ano)} |')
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
    lines=['# EURUSD · Gen 1.7 · C50 SELL', notes]
    for cost,caption in [('base','Base'),('alto','Custos altos')]:
        lines.extend([f"## Total · {caption}",summary(cost)])
        for yr in [2022,2023,2024,2025,2026]:
            lines.extend([f'## {caption} · {yr}',table(cost,yr)])
        lines.extend([f'## {caption} · Monte Carlo · cinco anos em sequência',monte(cost)])
    lines.append(method)
    (OUT/'EURUSD-Gen-1.7.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EURUSD · Gen 1.7</title>
<style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:clamp(12px,3vw,42px);background:#0c1422;color:#e3edf8;font:15px/1.6 system-ui}
small{letter-spacing:1.6px;color:#79dcca}h1{font-size:34px;margin:8px 0}h2{font-size:21px}p{color:#c0cfe0;max-width:1080px}
select{border:1px solid #425986;background:#15263d;color:#fff;border-radius:6px;padding:8px 14px;margin:4px 15px 4px 6px;font:inherit}
section{overflow:auto;border:1px solid #293952;border-radius:10px}
table{border-collapse:collapse;font-size:14px;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 13px;border-bottom:1px solid #202e45}th{background:#1c3149}th:first-child,td:first-child{text-align:left}
tbody tr:first-child{background:#162945}tbody tr:hover{background:#243a58}.pos{color:#6be2c3}.neg{color:#ff9d91}summary{color:#98ccff;cursor:pointer}details{margin:24px 0}
</style><small>ORACLE PRO &nbsp; / &nbsp; PESQUISA LOCAL &nbsp; / &nbsp; GEN 1.7</small>
<h1>EURUSD · SELL H1/H4</h1><p>2022 até 18 de dezembro de 2026 às 17h UTC · US$ 10.000 por carteira anual · 0,50% de risco planejado</p>"""
    page+=''.join('<p>'+html.escape(x)+'</p>' for x in notes.splitlines())
    page+="""
<label>Cenário<select id="cost"><option value="base">Base</option><option value="alto">Custos altos</option></select></label>
<label>Período<select id="year"><option value="0">Cinco anos</option><option>2022</option><option>2023</option><option>2024</option><option>2025</option><option>2026</option></select></label>
<h2>Resultado por regra</h2><p>Valores líquidos em US$ após custos. DD é a maior queda desde o pico, considerando as posições abertas. Anos independentes. Na visão de cinco anos, somamos os resultados anuais sem capitalização e mostramos o maior DD anual. Selecione um ano para ver os custos e a queda naquele período.</p>
<section><table><thead id="th"></thead><tbody id="annual"></tbody></table></section>
<h2>Quanto sobra sem as maiores vitórias?</h2>
<p>Retiramos os maiores ganhos sem alterar as outras operações. O corte de 5% ajusta a comparação ao tamanho de cada amostra. O peso das dez maiores é a participação delas na soma dos ganhos. A última coluna exclui o ano mais lucrativo somente na visão de cinco anos.</p>
<section><table><thead><tr><th>Regra</th><th>Sem 1</th><th>Sem 3</th><th>Sem 5</th><th>Sem 10</th><th>Sem 5%</th><th>Peso das 10</th><th>Vitórias que zeram o lucro</th><th>Sem o melhor ano</th></tr></thead><tbody id="deps"></tbody></table></section>
<h2>O que cada filtro deixou de operar</h2>
<p>Comparação com as entradas da C50 no período selecionado. O efeito direto subtrai os ganhos descartados das perdas evitadas. A variação total também inclui novas entradas, posições deslocadas e mudanças de lote.</p>
<section><table><thead><tr><th>Filtro</th><th>Perdas vetadas</th><th>Ganhos vetados</th><th>Perdas evitadas</th><th>Ganhos descartados</th><th>Efeito direto</th><th>Entradas novas</th><th>Δ líquido</th></tr></thead><tbody id="veto"></tbody></table></section>
<h2>Monte Carlo · 10 mil trajetórias por variante</h2>
<label>Bloco<select id="block"><option value="5">5 operações</option><option value="1">1 operação</option><option value="10">10 operações</option></select></label>
<p>Nos cinco anos, o horizonte é o número total de operações da regra em uma única trajetória. Nos anos individuais, usamos blocos de cinco. A frequência de perdas descreve a amostra reordenada, sem prever a probabilidade futura.</p>
<section><table><thead><tr><th>Variante</th><th>N</th><th>Fim negativo</th><th>Líquido P5</th><th>Mediana</th><th>Líquido P95</th><th>DD P95</th><th>DD P99</th><th>Perdas seguidas P95</th></tr></thead><tbody id="mc"></tbody></table></section>
<details><summary>Método e limitações</summary>"""
    page+=''.join(('<h2>'+html.escape(p[3:])+'</h2>') if p.startswith('## ') else '<p>'+html.escape(p)+'</p>' for p in method.splitlines() if p)
    page+='</details><script>const a='+a.to_json(orient='records')+', mc='+mc.to_json(orient='records')+', keys='+json.dumps(list(keys))+', totals='+tot.to_json(orient='records')+', dep='+deps.to_json(orient='records')+', veto='+effects.to_json(orient='records')+';'
    page+="""
const el=id=>document.getElementById(id), fmt=n=>n==null?'—':n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
function render(){
 const y=+el('year').value,c=el('cost').value;
 el('block').disabled=y!==0; if(y)el('block').value='5';
 const years=y?[y]:[2022,2023,2024,2025,2026];
 for(const id of ['th','annual','mc','veto','deps'])el(id).replaceChildren();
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
   if(k!=='C50'){
    const rejected=veto.filter(z=>z.modelo===k&&z.cenario===c&&years.includes(z.ano));
    const sum=f=>rejected.reduce((acc,z)=>acc+z[f],0);
    const v=el('veto').insertRow(); put(v,k+' · '+arr[0].regra);
    put(v,sum('perdas_vetadas'));put(v,sum('ganhos_vetados'));
    for(const key of ['perdas_evitadas','ganhos_descartados','efeito_direto','qtd_novas','delta_total']){
     const num=sum(key);
     put(v,key==='qtd_novas'?num:fmt(num),['efeito_direto','delta_total'].includes(key)?(num>=0?'pos':'neg'):'');
    }
   }
   const w=dep.find(v=>v.modelo===k&&v.cenario===c&&v.ano===y);
   if(w){
    const row=el('deps').insertRow();put(row,k);
    for(const f of ['sem_1','sem_3','sem_5','sem_10','sem_5pct'])put(row,fmt(w[f]),w[f]>0?'pos':'neg');
    put(row,fmt(w.pct_10)+'%');put(row,w.apaga||'—');put(row,y?'—':fmt(w.sem_melhor_ano)+' ('+w.melhor_ano+')');
   }
   const r=mc.find(v=>v.modelo===k&&v.cenario===c&&v.ano===y&&v.bloco===+el('block').value);
   if(!r)continue;
   const row=el('mc').insertRow();
   for(const f of [k,r.n,fmt(r.p_perda)+'%',fmt(r.pnl_p05),fmt(r.pnl_p50),fmt(r.pnl_p95),fmt(r.dd_p95)+'%',fmt(r.dd_p99)+'%',r.sequencia_p95])put(row,f)
 }
}
for(const sel of document.querySelectorAll('select'))sel.onchange=render;render();</script></html>"""
    (OUT/'EURUSD-Gen-1.7.html').write_text(page,encoding='utf-8')
    paths=[OUT/'origens.txt',*sorted(OUT.glob('*.csv')),OUT/'EURUSD-Gen-1.7.md',OUT/'EURUSD-Gen-1.7.html']
    scripts=Path(__file__).parent
    paths.extend(scripts/k for k in ['eur17.py','eur17_mc.py','eur17_report.py','eur14_prep.py','eur14.py','eur15.py','eur16.py','eur16_mc.py','eur16_report.py','eur13_prep.py','eur13.py','eur12.py','eur11.py','eur11_cnn.py','eur11_data.py'])
    archive=OUT/'EURUSD-Gen-1.7.zip'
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
    comb=list('ABCDEF')
    n=base.loc[comb].liquido.idxmax()
    stable=stress.loc[comb].liquido.idxmax()
    single=base.loc[['ADX','VOL','M15','XGB']].liquido.idxmax()
    risk=sim.xs('base',level='cenario').loc[comb].p_perda.idxmin()
    estimates=quality[quality.ano==0].iloc[0]
    rows=[]
    rows.append('Nenhuma das seis combinações superou o lucro líquido da C50 no cenário base. Todas reduziram o pior drawdown anual. Todas ficaram negativas ao retirar as dez maiores vitórias. Como o número de operações varia, o corte proporcional de 5% também merece atenção.')
    rows.append('Na D, cada um dos 26 blocos circulares de cinco operações foi positivo no cenário base. Isso favorece a simulação em blocos. Sorteando uma operação por vez, 0,67% das trajetórias terminaram em perda na base e 2,63% com custos altos. A amostra tem apenas quatro a sete operações por ano.')
    rows.append('Na B, o cenário de custos altos mudou sete motivos de saída e acrescentou uma entrada. Duas saídas no breakeven passaram a atingir o alvo, em 26/03/2025 e 08/01/2026. Isso ajuda a explicar o aumento do líquido nesse cenário. O custo maior altera o momento em que a proteção é ativada. Em 2026 a B acumulou US$ 482,29 na base e nos quatro anos anteriores, juntos, US$ 124,89.')
    rows.append(f'Entre as seis combinações, {n} ({names[n]}) liderou no cenário base com US$ {val(base.at[n,"liquido"])} líquidos em {base.at[n,"n"]} operações. Com custos altos, {stable} ({names[stable]}) teve o maior líquido das seis, US$ {val(stress.at[stable,"liquido"])}.')
    rows.append(f'A C50 somou US$ {val(base.at["C50","liquido"])} líquidos. O filtro individual com maior lucro base foi {single} ({names[single]}), com US$ {val(base.at[single,"liquido"])}. A menor frequência negativa entre combinações no Monte Carlo base foi de {val(sim.loc[(risk,"base"),"p_perda"])}% na regra {risk}, com DD P95 de {val(sim.loc[(risk,"base"),"dd_p95"])}%.')
    h=deps[(deps.ano==0)&(deps.cenario=='base')].set_index('modelo').loc[n]
    rows.append(f'Sem as cinco maiores vitórias, {n} terminaria com US$ {val(h.sem_5)}. Sem as dez maiores, US$ {val(h.sem_10)}. Excluir apenas o ano de {int(h.melhor_ano)} deixaria US$ {val(h.sem_melhor_ano)}. O histórico já foi estudado nas gerações anteriores.')
    rows.append(f'O XGBoost aceitou {int(estimates.aprovados)} de {int(estimates.n)} sinais. Entre os aceitos, {val(estimates.taxa_aprovados*100)}% atingiram 0,50R. Entre os rejeitados, {val(estimates.taxa_rejeitados*100)}% atingiram o mesmo nível.')
    rows.append(f'As {len(t)} execuções incluem repetições entre variantes e custos. Em {int((t.retorno<-.00500001).sum())}, a perda passou de 0,50%. A pior perda foi de {val(-100*t.retorno.min())}%. Os testes são locais, sem alteração da conta demo ou dos serviços do QuantLab.')
    return '\n\n'.join(rows)
if __name__=='__main__':
    export(narrative(),"## Referência e período\n\nA C50 SELL vende EURUSD em H1 com confirmação H4, limite de oito horas e breakeven acionado quando o lucro de liquidação no fechamento de uma M1 alcança 0,50R. O stop só muda no minuto seguinte, com distância mínima de 22 pontos e provisão de deslizamento e swap já pago. Saltos e swap posterior ainda podem gerar perdas. R inclui risco até o stop inicial, deslizamento projetado de saída e eventual reserva de swap.\n\nOs testes usam 403 candidatos técnicos de 01/01/2022 até 18/12/2026 às 17h UTC. Dados M1 da Deriv Demo a partir de maio de 2021 servem para aquecimento e treino inicial. Os 20 trimestres avançam em ordem e o último é parcial. Compras e outros ativos ficaram de fora. Mantivemos os preços e o dimensionamento da Gen 1.6. Há uma posição por vez, com entradas das 02h às 19h UTC. Desde a entrada aguardamos no mínimo 15 minutos, 30 após perda e 60 após a terceira perda seguida. Pausa diária ao perder 3% no saldo.\n\n## Seis combinações de entrada\n\nRepetimos a simulação a partir dos sinais da C50. Cada combinação exige que todos os filtros indicados passem na mesma oportunidade. As ordens elegíveis voltam a disputar a única vaga da carteira. Isso permite que uma operação vetada libere a entrada seguinte. Mantivemos as regras de saída e congelamos as leituras e previsões trimestrais da Gen 1.6.\n\n- ADX crescente exige ADX14 H1 acima do valor de três H1 atrás, sem piso de 20.\n- VOL exige ATR14 H1 entre 75% e 125% da mediana das 480 leituras anteriores.\n- M15 exige pelo menos uma vela de alta nas duas M15 anteriores, seguida de uma M15 de baixa que feche abaixo da mínima anterior.\n- XGB exige probabilidade estimada de pelo menos 50% de alcançar 0,50R líquido antes do encerramento ou na saída. O classificador estima esse evento, que pode ocorrer mesmo em um negócio que termina em prejuízo.\n\nA combina ADX e VOL. B combina ADX e XGB. C combina VOL e XGB. D combina M15 e VOL. E combina M15 e ADX. F combina ADX, VOL e XGB. Os quatro filtros isolados e a C50 foram confrontados com o histórico de operações da Gen 1.6.\n\n## Validação do XGBoost\n\nCada candidato técnico recebe um rótulo isolado a partir da trajetória da C50 com custos base, mesmo quando a carteira não poderia executar duas posições simultâneas. Os rótulos podem se sobrepor. Para cada trimestre, usamos janela expansiva, excluindo entradas das oito horas anteriores ao início e operações cujo encerramento ainda seria desconhecido. Cada modelo usa 48 árvores de profundidade até dois, parâmetros fixos e semente 1601. Os atributos incluem os indicadores técnicos de H1/H4, custo/ATR, horário, ADX, inclinação das médias, distância da mínima, sinal M15 e volatilidade. O XGBoost pode aprender interações entre esses atributos. As estimativas se mantêm no cenário de estresse.\n\nA pontuação de Brier é a média dos erros quadráticos das probabilidades. Quanto menor, melhor. A referência usa a frequência do evento no treino anterior a cada trimestre. As taxas de alcance de 0,50R consideram oportunidades elegíveis, e não só as posições efetivamente executadas. O escore de 50% não implica expectativa de lucro positiva.\n\n## Comparabilidade\n\nCada carteira anual começa com US$ 10.000. O saldo passa entre trimestres. A comparação principal soma os resultados anuais sem capitalização e mostra o pior DD anual. O consolidado também encadeia os retornos percentuais sem redimensionar operações, como aproximação de uma carteira contínua. O histórico já foi examinado em estudos anteriores. Os resultados são retrospectivos e a escolha entre filtros está sujeita a viés de seleção.\n\nEm vetos.csv, perdas evitadas e ganhos descartados correspondem às entradas efetivas da C50 rejeitadas pelo filtro. A diferença é o efeito direto mantendo os lotes originais. Ao repetir a execução, também podem surgir novas entradas, deslocamento de posições e mudanças no lote. Por isso o efeito direto pode divergir da variação final. As métricas sem as melhores operações apenas retiram seus resultados e mantêm os lotes seguintes.\n\n## Custos, execução e risco\n\nO lote é arredondado para baixo em passos de 0,01. O risco planejado até o stop é no máximo 0,50% do saldo. Reserva para o swap quando o prazo pode chegar à virada, com cobrança apenas se mantida a posição. Spread do M1 anterior com piso de 0,8 pip, deslizamento a mercado de 0,1 pip por execução, sem comissão separada. Custos altos usam 1,5 vez o spread e o swap, e 0,3 pip por execução a mercado. Alvo executado no preço contratado. Custos descontados uma vez. Não há bid/ask tick a tick.\n\nUsamos o snapshot do MT5 da Deriv Demo com swap SELL estimado de US$ 2,64 por lote por virada, triplo às quartas, e virada às 17h de Nova York. A taxa histórica exata pode variar. Fechamento preventivo às sextas-feiras, 24/12 e 31/12 dez minutos antes da virada e liquidação nos cortes trimestrais. Se faltar a cotação de vencimento, usamos a próxima abertura. Em empate após a abertura, o stop tem prioridade. O DD considera o preço de liquidação no fechamento de cada M1 e a saída final. Extremos intraminuto podem ser maiores.\n\n## Dependência dos ganhos\n\nRetiramos os maiores ganhos líquidos positivos, em ordem decrescente, mantendo os lotes e as demais operações. O corte proporcional usa 5% do total de negócios, arredondado para cima e limitado às vitórias. A concentração mede o peso dos dez maiores ganhos sobre a soma dos resultados positivos. O campo apaga indica quantas vitórias bastam para zerar ou inverter o lucro. Zero indica saldo já não positivo. A exclusão do melhor ano é outra simulação independente. Esses testes medem concentração e não simulam um filtro capaz de antecipar os resultados.\n\n## Monte Carlo\n\nPara cada regra, cenário e ano, reamostramos blocos circulares de cinco negócios consecutivos com reposição, mantendo o tamanho da amostra. Para os cinco anos em conjunto, também avaliamos blocos de um e dez. Cada simulação começa com US$ 10.000. No horizonte combinado, os retornos percentuais são compostos em sequência, sem reinício anual. São 10 mil trajetórias por combinação, com sementes fixas. O resultado de cada negócio já inclui os custos simulados. O DD aproveita o mínimo, o máximo e o DD interno do negócio na ordem dos blocos.\n\nA frequência negativa mede quantas trajetórias terminam abaixo do capital inicial. O DD P95 é o nível de queda máxima que 95% das trajetórias não excederam. A simulação condiciona os resultados às operações já observadas. Não recria sinais, liquidez, lotes mínimos, pausas, crises inéditas ou a incerteza de selecionar a melhor regra. Intervalos com poucos negócios tornam os percentis instáveis.\n\n## Reprodução\n\nNo repositório local, execute eur17.py, eur17_mc.py e eur17_report.py na ordem, com a raiz, docs/backtests e deployed/pilot/engine no PYTHONPATH. Os scripts requerem os históricos locais, o cache data.pkl da Gen 1.4 e os CSV de controle anteriores, o snapshot de especificações, os módulos e as dependências do projeto. Os arquivos de fontes contêm os hashes do histórico. O pacote inclui código e resultados derivados, sem credenciais.")
    print(narrative())
    z=deps.query('ano==0').merge(tot,on=['modelo','cenario'],suffixes=('','_extra')).merge(mc.query('ano==0 and bloco==5'),on=['modelo','cenario'],suffixes=('','_mc'))
    print(z[['modelo','cenario','n','custos','liquido','dd_anual_max','dd_encadeado','anos_positivos','p_perda','dd_p95','sem_3','sem_5','sem_10','sem_5pct','pct_10','apaga','melhor_ano','sem_melhor_ano']].round(2).to_string(index=False))
