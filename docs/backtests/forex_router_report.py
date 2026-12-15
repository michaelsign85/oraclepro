"""Self-contained, offline view of the strategy comparison and selector mix."""
from pathlib import Path
import sys
import json

HTML="""<!doctype html>
<html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle Pro | Seleção de estratégias</title>
<style>
*{box-sizing:border-box}body{background:#0c1524;color:#ebf2fb;font:16px/1.5 system-ui,sans-serif;margin:auto;padding:3vw;max-width:1160px}
header{letter-spacing:.12em;color:#80e9db;font-size:13px;font-weight:700}h1,h2{margin:10px 0;line-height:1.2}h1{font-size:clamp(27px,4vw,42px)}h2{font-size:19px}
select,section,details{background:#152239;color:inherit;border:1px solid #34445e;border-radius:12px}
section,details{margin-top:18px;padding:16px}select{padding:8px;font:inherit}label{display:inline-block;margin:5px 16px 5px 0}
p,small,th{color:#bccde4}b{color:white}input{accent-color:#87e7d0}summary{cursor:pointer}article{overflow-x:auto}
table{width:100%;white-space:nowrap;font-size:14px;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{padding:10px 8px;text-align:right;border-bottom:1px solid #35445c}td:first-child,th:first-child{text-align:left}
tr:last-child td{border:none}svg{min-width:550px;width:100%}.highlight{background:#213653}
</style>
<header>ORACLE PRO &nbsp; / &nbsp; FOREX &nbsp; / &nbsp; DERIV DEMO</header>
<h1>Seleção de estratégias no Forex</h1>
<p>Simulação de 2 de novembro a 14 de dezembro de 2026 · US$ 10.000 iniciais · 0,10 lote por operação</p>
<label>Período &nbsp;<select id="period"><option value="all">Completo</option><option value="nov">Novembro</option><option value="dec">1 a 14 de dezembro</option></select></label>
<label>Mercado &nbsp;<select id="pair"><option value="total">Carteira</option><option>EURUSD</option><option>GBPUSD</option><option>USDJPY</option></select></label>
<label>Custos &nbsp;<select id="cost"><option value="quotes">Calibrados</option><option value="stress">Estresse</option></select></label>
<section><h2>Patrimônio acumulado acima ou abaixo do saldo inicial</h2>
<div id="legend"></div><article id="graph"></article>
<small>Valores em US$ no fechamento de cada dia em UTC. Desmarque linhas para ampliar as demais. O drawdown usa a curva por minuto.</small></section>
<section><h2>Resultados líquidos em US$</h2><article><table><thead><tr>
<th>Entrada</th><th>Operações</th><th>Acertos</th><th>Custos</th><th>Líquido</th><th>Média</th><th>DD máx.</th><th>Sem o melhor dia</th>
</tr></thead><tbody id="rows"></tbody></table></article><p id="compare"></p></section>
<section><h2>Quais estratégias geraram as operações?</h2>
<article><table><thead><tr><th>Seleção</th><th>Rompimento</th><th>Reversão</th><th>Pullback</th></tr></thead><tbody id="mix"></tbody></table></article>
<small>Cada célula mostra a quantidade de operações e o resultado líquido das posições encerradas. O melhor dia da tabela anterior é calculado pela variação diária do patrimônio.</small></section>
<details open><summary>Critérios da simulação</summary>
<p><b>Atual</b> aproxima a regra M5 da demo no primeiro preço da vela. <b>Mista</b> exige sinais fechados com veto neural. As demais alternativas usam novas entradas técnicas em EURUSD e GBPUSD no M15 e USDJPY no M5. O limite de spread e os controles de exposição continuam ativos.</p>
<p><b>Regras</b> usa tendência para rompimentos e pullbacks, lateralização para reversões e aguarda na transição. <b>IA</b> compara o resultado líquido esperado dos sinais disponíveis e pode recusar todos. O XGBoost treinou em agosto, setembro e outubro. O monitoramento das posições continua por minuto e os stops e alvos são verificados por cotação.</p>
<p>O resultado já inclui spread, comissão, derrapagem e swap. O estresse amplia o spread em 50% com arredondamento para fora, adiciona dois pontos por execução a mercado e US$ 6 por lote de ida e volta. Cada mês começa sem posições. A curva completa transporta o resultado financeiro de novembro.</p></details>
<script>
const db=DATA_HERE;
const el=id=>document.getElementById(id),fmt=n=>n==null?'—':n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const lines=[['current','Atual','#fa927c'],['mixed','Mista','#91baff'],['breakout','Rompimento','#f8ca68'],['reversal','Reversão','#d69afc'],['pullback','Pullback','#62d4fb'],['rules','Regras','#f1f5ff'],['router','IA','#5ef0bb']];
el('legend').innerHTML=lines.map(([id,label,color])=>'<label style="color:'+color+'"><input id="'+id+'" type="checkbox" checked> '+label+'</label>').join('');
function draw(){
 const period=el('period').value,p=el('pair').value,c=el('cost').value;
 const all=lines.map(([id,label,color])=>({...db[id+'-'+c][period][p],id,label,color})),shown=all.filter(s=>el(s.id).checked);
 const vals=shown.flatMap(r=>r.curve),hi=Math.max(0,...vals),lo=Math.min(0,...vals),n=all[0].curve.length-1;
 const x=i=>90+690*i/n,y=v=>20+214*(hi-v)/(hi-lo||1);
 const date=i=>period==='dec'?i+'/12':i<=29?(i+1)+'/11':(i-29)+'/12';
 let g='<svg viewBox="0 0 812 274" role="img" aria-label="Resultado líquido acumulado">';
 for(let i=0;i<=(hi===lo?0:5);i++){let v=hi+(lo-hi)*i/5;g+='<path stroke="#394c65" d="M90 '+y(v)+' H780"/><text fill="#bdcbe0" text-anchor="end" x="82" y="'+(y(v)+5)+'">'+fmt(v)+'</text>'}
 for(let i=0;i<=6;i++){let j=1+Math.round(i*(n-1)/6);g+='<text fill="#bdcbe0" text-anchor="middle" x="'+x(j)+'" y="258">'+date(j)+'</text>'}
 for(let s of shown){
   g+='<polyline fill="none" stroke="'+s.color+'" stroke-width="2.5" points="'+s.curve.map((v,i)=>x(i)+','+y(v)).join(' ')+'"/>';
   s.curve.forEach((v,i)=>{if(i)g+='<circle cx="'+x(i)+'" cy="'+y(v)+'" r="3" fill="'+s.color+'"><title>'+s.label+' · '+date(i)+' · US$ '+fmt(v)+'</title></circle>'})
 }
 el('graph').innerHTML=shown.length?g+'</svg>':'<p>Selecione uma série.</p>';
 el('rows').innerHTML=all.map(s=>'<tr class="'+(s.id==='router'?'highlight':'')+'"><td style="color:'+s.color+'">'+s.label+'</td>'+[s.trades,s.wins,fmt(s.cost),fmt(s.net),fmt(s.average),fmt(s.dd),fmt(s.without_best_day)].map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('');
 const rules=all[5],ai=all[6];
 el('compare').textContent='A IA teve mais de um sinal em '+ai.multiple_signals+' de '+ai.trades+' entradas. Ganho médio de US$ '+fmt(ai.average_win)+' e perda média de US$ '+fmt(ai.average_loss)+'. A diferença de resultado em relação à seleção por regras foi de US$ '+fmt(ai.net-rules.net)+'.';
 el('mix').innerHTML=[rules,ai].map(s=>'<tr><td>'+s.label+'</td>'+['breakout','reversal','pullback'].map(k=>{let r=s.strategies[k];return '<td>'+(r?r.n+' · US$ '+fmt(r.net):'—')+'</td>'}).join('')+'</tr>').join('');
}
for(let id of ['period','cost','pair',...lines.map(t=>t[0])])el(id).onchange=draw;
draw();
</script></html>"""


if __name__=='__main__':
    source=Path(sys.argv[1])
    results=json.loads(source.read_text(encoding='utf8'))['results']
    source.with_name('Forex-Estrategias.html').write_text(
        HTML.replace('DATA_HERE',json.dumps(results,allow_nan=False)),encoding='utf8')
