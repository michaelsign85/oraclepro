"""Render an offline report from the public aggregate file or local results."""
from pathlib import Path
import json
import sys


def render(metrics):
    nov='barriers' in metrics
    html=HTML.replace('MONTH_NAME','novembro' if nov else 'outubro')
    html=html.replace('FIRST_DAY','2' if nov else '1')
    return html.replace('DATA_HERE',json.dumps(metrics,allow_nan=False))


HTML="""<!doctype html>
<html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle Pro | Forex em MONTH_NAME</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:3vw;max-width:1200px;background:#0a1320;color:#e7efff;font:16px/1.55 system-ui,sans-serif}h1,h2{line-height:1.2;margin:12px 0}h1{font-size:clamp(28px,4vw,44px)}h2{font-size:20px}header{font-weight:bold;font-size:13px;letter-spacing:.12em;color:#64d9ce}small,p{color:#bdcbe0}b{color:white}
select,section{background:#132136;color:inherit;border:1px solid #33455f;border-radius:12px;padding:16px}select{font:inherit;padding:8px}label{display:inline-block;margin:4px 14px 4px 0}section{margin:18px 0}article{overflow-x:auto}
table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}td,th{padding:10px;text-align:right;border-bottom:1px solid #33455f}td:first-child,th:first-child{text-align:left}th{color:#aec1db}tr:last-child td{border-bottom:0}svg{min-width:560px;width:100%}input{accent-color:#52e1c2}summary{cursor:pointer}
</style>
<header>ORACLE PRO &nbsp; / &nbsp; ESTUDO FOREX</header>
<h1>O filtro de entrada melhora o resultado?</h1>
<p>FIRST_DAY a 30 de MONTH_NAME de 2026 · Deriv Demo · Simulação com US$ 10.000 e 0,10 lote por operação</p>
<label>Mercado &nbsp;<select id="pair"><option value="total">Carteira</option><option>EURUSD</option><option>GBPUSD</option><option>USDJPY</option></select></label>
<label>Custos &nbsp;<select id="cost"><option value="quotes">Calibrados</option><option value="stress">Estresse</option></select></label>
<section><h2>Resultado líquido acumulado em US$</h2>
<div id="legend"></div><article id="graph"></article>
<small>Marque as séries para comparar. O gráfico usa o fechamento diário em UTC. O drawdown considera o patrimônio por minuto.</small></section>
<section><h2>Resultado por regra em US$</h2><article><table><thead>
<tr><th>Regra</th><th>Ordens</th><th>Ganhos</th><th>Custos</th><th>1–15</th><th>16–30</th><th>Líquido</th><th>Por ordem</th><th>DD máx.</th></tr>
</thead><tbody id="rows"></tbody></table></article><p id="note"></p></section>
<section id="quality" hidden><h2>O modelo escolheu as melhores operações?</h2>
<p id="comparison"></p>
<p>Estas médias usam as mesmas entradas da regra mista. O erro absoluto mede a distância entre lucro previsto e realizado. A pontuação de Brier mede o erro da probabilidade de lucro. Quanto menor, melhor nos dois casos.</p></section>
<section id="schedule"><h2>Horários de entrada em Manaus</h2><p>Resultado líquido das entradas da regra mista antes do novo filtro. O intervalo em laranja foi escolhido para bloqueio com os dados de agosto e setembro. Cada célula mostra dólares e quantidade de operações.</p>
<article><table><thead><tr><th>Par</th><th>00h–04h</th><th>09h–13h</th><th>13h–17h</th><th>17h–24h</th></tr></thead><tbody id="slots"></tbody></table></article></section>
<details open><summary>Como ler o teste</summary>
<p><b>Atual</b> aproxima a decisão da demo no primeiro preço de cada M5. <b>M5 filtrado</b> usa velas fechadas, veto neural, limite de spread, exposição compartilhada de EURUSD e GBPUSD e XGBoost na saída do USDJPY. <b>Mista</b> passa EURUSD e GBPUSD ao M15 e mantém USDJPY em M5.</p>
<p id="newRules" hidden>Sobre a mista, <b>Previsão 30 min</b> usa o modelo de outubro. <b>Líquido</b> exige resultado líquido previsto positivo. <b>Probabilidade</b> pondera o ganho e a perda médios pela probabilidade prevista de lucro. As novas regras usam modelos conjuntos treinados de agosto a outubro, separados por cenário de custos. As saídas com gestão ativa permanecem iguais.</p>
<p id="oldRules">Sobre a mista, <b>Horário</b> exclui uma faixa por par e <b>XGBoost</b> exige movimento favorável previsto em 30 minutos acima do custo estimado. <b>Ambos</b> exige os dois filtros. O monitoramento por minuto e os stops por cotação são preservados.</p>
<p>O líquido inclui spread, derrapagem, comissão e swap. O cenário de estresse amplia o spread calibrado em 50%, arredondado para fora, e adiciona dois pontos por execução a mercado e US$ 6 por lote de ida e volta. Uma regra pode deixar de abrir operações. Um resultado zero sem operações não indica acerto.</p></details>
<script>
const db=DATA_HERE;
const get=id=>document.getElementById(id),f=n=>n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const nov=Boolean(db.barriers),month=nov?'11':'10';
get('quality').hidden=get('newRules').hidden=!nov;
get('schedule').hidden=get('oldRules').hidden=nov;
const flags=nov?[['current','Atual','#ff9e84'],['mixed','Mista','#ffda7d'],['model','Previsão 30 min','#76b9ff'],['net','Líquido','#66efd0'],['prob','Probabilidade','#e3a8ff']]:[['current','Atual','#ff9e84'],['m5','M5 filtrado','#76b9ff'],['mixed','Mista','#ffda7d'],['hours','Horário','#e3a8ff'],['model','XGBoost','#66efd0'],['both','Ambos','#f1f5ff']];
get('legend').innerHTML=flags.map(([id,name,color])=>'<label style="color:'+color+'"><input id="'+id+'" type="checkbox" checked> '+name+'</label>').join('');
function draw(){
const p=get('pair').value,c=get('cost').value;
const all=flags.map(([id,name,color])=>({...db.results[id+'-'+c][p],id,name,color})),shown=all.filter(s=>get(s.id).checked);
const vals=shown.flatMap(s=>s.curve),hi=Math.max(0,...vals),lo=Math.min(0,...vals),x=i=>80+23*i,y=v=>20+220*(hi-v)/(hi-lo||1);
let g='<svg viewBox="0 0 790 280" role="img" aria-label="Resultado acumulado por dia">';
for(let i=0;i<=(hi===lo?0:5);i++){let v=hi+(lo-hi)*i/5;g+='<path stroke="#33455f" d="M80 '+y(v)+' H770"/><text fill="#bdcbe0" text-anchor="end" x="70" y="'+(y(v)+5)+'">'+f(v)+'</text>'}
for(let i of [1,5,10,15,20,25,30])g+='<text fill="#bdcbe0" text-anchor="middle" x="'+x(i)+'" y="265">'+i+'/'+month+'</text>';
for(let s of shown){
 g+='<polyline stroke-width="2.5" fill="none" stroke="'+s.color+'" points="'+s.curve.map((v,i)=>x(i)+','+y(v)).join(' ')+'"/>';
 s.curve.forEach((v,i)=>{if(i)g+='<circle cx="'+x(i)+'" cy="'+y(v)+'" r="3" fill="'+s.color+'"><title>'+s.name+' · '+i+'/'+month+' · US$ '+f(v)+'</title></circle>'})
}
get('graph').innerHTML=shown.length?g+'</svg>':'<p>Selecione uma série.</p>';
get('rows').innerHTML=all.map(s=>'<tr><td style="color:'+s.color+'">'+s.name+'</td>'+[s.trades,s.wins,f(s.estimated_cost),f(s.first),f(s.second),f(s.net),s.trades?f(s.average_net):'—',f(s.max_drawdown??s.drawdown)].map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('');
if(nov){
 const r=all[2],q=db.quality[c][p];
 get('comparison').textContent='Erro absoluto médio de US$ '+f(q.mae)+' para o filtro de líquido e US$ '+f(q.zero_mae)+' para a previsão de zero. Brier de '+q.brier.toFixed(3)+' para o classificador e '+q.constant_brier.toFixed(3)+' para a taxa histórica de cada par.';
 get('note').textContent=r.trades?'Na previsão de 30 minutos, a soma das demais operações sem a melhor foi US$ '+f(r.without_best)+'.':'A previsão de 30 minutos não liberou operações.';
 return;
}
const a=all[2],b=all[4];
get('note').textContent='Ao adicionar o XGBoost à regra mista, o resultado variou em US$ '+f(b.net-a.net)+' e a quantidade de operações passou de '+a.trades+' para '+b.trades+'.';
get('slots').innerHTML=Object.keys(db.training).filter(k=>p==='total'||k===p).map(k=>'<tr><td>'+k+'</td>'+Object.entries(db.results['mixed-'+c][k].windows).map(([s,r])=>'<td style="color:'+(db.training[k].blocked===s?'#ffb073':'inherit')+'">'+f(r.net)+' · '+r.n+'</td>').join('')+'</tr>').join('');
}
for(let id of ['pair','cost',...flags.map(x=>x[0])])get(id).onchange=draw;
draw();
</script></html>"""


if __name__=='__main__':
    source=Path(sys.argv[1])
    data=json.loads(source.read_text(encoding='utf8'))
    filename='Forex-Liquido-Novembro.html' if 'barriers' in data else 'Forex-Entradas-Outubro.html'
    source.with_name(filename).write_text(render(data),encoding='utf8')
