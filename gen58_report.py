"""Create a portable Gen 5.8 comparison with no network dependencies."""
import json
from pathlib import Path
import sys

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.8</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#edf6ff;background:#0a1321;font:15px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1190px;margin:28px auto;padding:0 22px}small{color:#63ddc4;letter-spacing:.13em;font-weight:700}
h1{font-size:clamp(24px,4vw,38px);margin:3px 0;letter-spacing:-.035em}h2{font-size:19px;margin:22px 0 6px}
p{color:#b9cae1;margin:6px 0 12px}header,.box{background:#121f33;border-radius:12px;border:1px solid #293e56;overflow:auto}
header,.cards{display:flex;flex-wrap:wrap;gap:12px;padding:14px}label{color:#b9cae1;flex:1;min-width:175px;font-size:13px}
select{width:100%;margin-top:4px;background:#0a1627;border:1px solid #39516b;padding:9px;border-radius:6px;color:white;font-size:14px}
table{width:100%;border-collapse:collapse;text-align:right;font-size:14px;white-space:nowrap}td,th{padding:8px 12px;border-bottom:1px solid #283c56}th{color:#b9cae1}
tr>*:first-child{text-align:left;position:sticky;left:0;background:#121f33}
.cards{padding:14px 0 0}.cards article{flex:1;min-width:240px;padding:14px;border-top:3px solid var(--accent);background:#121f33;border-radius:8px}
article strong{font-size:21px;display:block;color:var(--accent)}article p{font-size:13px;margin-bottom:0}
.pos{color:#74e6c2;background:#123036}.neg{color:#ffafa1;background:#331f30}
#curve svg{display:block;width:100%;min-width:580px}footer{font-size:13px}#monthTitle{font-weight:600}b{color:#f9d395}
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.8 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Lucros, perdas e recuperação</h1>
<p>US$ 10.000 no início de cada período. 2025 completo e 2026 até 14 de dezembro, em UTC. Até duas posições com exposição compartilhada. O lucro já desconta custos.</p>
<header>
<label>Ano para curva e perdas<select id="year"><option>2026</option><option>2025</option></select></label>
<label>Custos em todas as tabelas<select id="cost"><option value="base">Base estimada</option><option value="stress">Custos altos</option></select></label>
<label>Comparação mensal<select id="metric"><option value="net">Lucro líquido realizado</option><option value="equity_change">Variação patrimonial</option><option value="cost">Custos</option><option value="dd">DD dentro do mês</option><option value="n">Operações</option><option value="max_losses">Perdas seguidas no mês</option></select></label>
<label>Curva diária<select id="chart"><option value="net">Patrimônio menos capital inicial</option><option value="dd">Queda desde o pico diário</option></select></label>
</header>
<div class="cards" id="cards"></div>
<h2 id="heading"></h2>
<div class="box" id="curve"></div>
<p>Fechamentos diários em USD. A tabela de recuperação usa também marcações dentro do dia e pode mostrar quedas maiores.</p>
<h2>Comparação mês a mês</h2>
<p id="monthTitle"></p>
<div class="box"><table><thead><tr><th>Mês</th><th colspan="3">2025</th><th colspan="3">2026 até 14/dez</th></tr>
<tr><th>UTC</th><th>Conservador</th><th>Moderado</th><th>Agressivo</th><th>Conservador</th><th>Moderado</th><th>Agressivo</th></tr></thead><tbody id="monthly"></tbody></table></div>
<p>O realizado usa o mês da saída. A variação patrimonial inclui posições abertas. O DD mensal começa no patrimônio inicial do mês. A contagem mensal de perdas reinicia em cada mês.</p>
<h2>Sequências de perdas no ano selecionado</h2>
<div class="box"><table><thead><tr><th>Perfil</th><th>Máximo</th><th>Saídas</th><th>Perda em USD</th><th>BUY / SELL</th><th>Séries de 3+</th><th>Séries de 5+</th></tr></thead><tbody id="loss"></tbody></table></div>
<h2>Recuperação da maior queda em dólares</h2>
<div class="box"><table><thead><tr><th>Perfil</th><th>DD em USD</th><th>DD máximo %</th><th>Pico</th><th>Fundo</th><th>Recuperação</th><th>Dias desde o pico</th><th>Dias desde o fundo</th><th>Abaixo do pico no fim</th></tr></thead><tbody id="recovery"></tbody></table></div>
<p>As datas são aproximadas pela barra de 15 minutos. A queda que ainda estiver aberta no último dia não conta como recuperada.</p>
<h2>Monte Carlo</h2>
<header><label>Amostra e tamanho de bloco<select id="source"><option value="pool_7">Ambos os anos · 7 dias</option><option value="pool_14">Ambos os anos · 14 dias</option><option value="pool_28">Ambos os anos · 28 dias</option><option value="2025_7">Só 2025 · 7 dias</option><option value="2026_7">Só 2026 · 7 dias</option></select></label></header>
<p id="mcInfo"></p>
<div class="box"><table><thead><tr><th>Perfil</th><th>Lucro P5</th><th>Mediana</th><th>Lucro P95</th><th>Prejuízo</th><th>DD mediano</th><th>DD P95</th><th>DD ≥ 20%</th><th>Perdas seguidas P95</th></tr></thead><tbody id="mc"></tbody></table></div>
<footer><p>P5 e P95 delimitam os 90% centrais dos resultados simulados. “Prejuízo” é a fração de trajetórias que terminaram abaixo de US$ 10.000. O DD P95 foi excedido em cerca de 5% das trajetórias. São frequências condicionadas ao histórico e ao método escolhido.</p>
<p>Os blocos preservam a ordem dos dias e as oscilações observadas dentro de cada dia. A carteira é composta pelos retornos diários reamostrados, sem refazer sinais e lotes. Sem ticks, quedas intrabar podem ser maiores. A simulação é retrospectiva e a demo ficou inalterada.</p></footer></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id), ids=['C','M','A'], years=['2025','2026'];
const names={C:'Conservador',M:'Moderado',A:'Agressivo'},colors={C:'#67e3ba',M:'#78acff',A:'#ffbf7d'};
const months=['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'];
const date=t=>t==null?'Em aberto':new Date(t*1000).toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit',timeZone:'UTC'});
const fmt=(x,n=2)=>x.toLocaleString('pt-BR',{minimumFractionDigits:n,maximumFractionDigits:n}),pct=x=>fmt(x)+'%';
const td=x=>'<td>'+x+'</td>',tr=x=>'<tr>'+x+'</tr>',money=x=>td(fmt(x));
function draw(){
 const y=$('year').value,c=$('cost').value,metric=$('metric').value,chart=$('chart').value,source=$('source').value;
 const h=(i,year=y)=>d.history[year][i+'/'+c];
 $('cards').innerHTML=ids.map(i=>{
  const a=h(i),plan=d.plans[i];
  return '<article style="--accent:'+colors[i]+'">'+names[i]+' · '+y+'<strong>US$ '+fmt(a.net)+'</strong>'+a.positive+' meses positivos · '+a.n+' operações<p>Risco '+pct(plan.risk*100)+' · Teto '+pct(plan.limit*100)+'<br>Custos US$ '+fmt(a.cost)+' · DD '+pct(a.dd_pct)+'</p></article>';
 }).join('');
 $('heading').textContent=(chart==='dd'?'Recuo desde o pico diário':'Resultado acumulado')+' · '+y;
 const curves=ids.map(i=>{let top=0;return [0,...h(i).curve].map(v=>{top=Math.max(top,v);return chart==='dd'?v-top:v})});
 const all=curves.flat(),lo=Math.min(...all),hi=Math.max(...all),Y=v=>20+208*(hi-v)/Math.max(1,hi-lo);
 let svg='<svg viewBox="0 0 980 266" role="img" aria-label="Evolução diária por perfil">';
 for(const v of new Set([hi,0,lo]))svg+='<path stroke="#40536f" d="M100 '+Y(v)+' H960"/><text x="8" y="'+(Y(v)+5)+'" fill="#c0cce4" font-size="13">'+fmt(v)+'</text>';
 curves.forEach((a,j)=>{svg+='<polyline stroke="'+colors[ids[j]]+'" stroke-width="2" fill="none" points="'+a.map((v,i)=>(100+860*i/(a.length-1))+','+Y(v)).join(' ')+'"/>'});
 months.forEach((m,j)=>{const day=(Date.UTC(+y,j,1)-Date.UTC(+y,0,1))/86400000;svg+='<text x="'+(100+day*860/h('C').curve.length)+'" y="252" font-size="12" text-anchor="middle" fill="#b4c7e0">'+m+'</text>'});
 $('curve').innerHTML=svg+'</svg>';
 const counted=['n','max_losses'].includes(metric),signed=['net','equity_change'].includes(metric);
 $('monthTitle').textContent=$('metric').selectedOptions[0].textContent+(counted?'':' · USD');
 $('monthly').innerHTML=months.map((m,j)=>tr(td(m)+years.map(yr=>ids.map(i=>{
  const v=h(i,yr).months[j][metric];return '<td class="'+(signed?(v<0?'neg':'pos'):'')+'">'+fmt(v,counted?0:2)+'</td>'
 }).join('')).join(''))).join('');
 $('loss').innerHTML=ids.map(i=>{const a=h(i).losses,t=a.longest;return tr(td(names[i])+td(t.n)+td(date(t.start)+' – '+date(t.end))+money(t.loss)+td(t.buy+' / '+(t.n-t.buy))+td(a.three_plus)+td(a.five_plus))}).join('');
 $('recovery').innerHTML=ids.map(i=>{const a=h(i),v=a.drawdowns.deepest;return tr(td(names[i])+money(a.dd)+td(pct(a.dd_pct))+td(date(v.peak))+td(date(v.trough))+td(date(v.recovered))+td(fmt(v.underwater,1))+td(fmt(v.from_low,1))+money(a.final_underwater))}).join('');
 const mc=i=>d.mc[source][i+'/'+c];
 $('mcInfo').textContent='10.000 trajetórias por perfil com '+mc('A').days+' dias e blocos de '+mc('A').block+' dias. A fonte do Monte Carlo é independente do seletor de ano acima.';
 $('mc').innerHTML=ids.map(i=>{const r=mc(i);return tr(td(names[i])+r.net.map(money).join('')+td(pct(r.negative))+td(pct(r.dd[1]))+td(pct(r.dd[2]))+td(pct(r.dd20))+td(r.streak[2]))}).join('');
}
for(const id of ['year','cost','metric','source','chart'])$(id).onchange=draw;
draw();
</script></html>"""


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    Path(sys.argv[2]).write_text(PAGE.replace('__DATA__',json.dumps(data,allow_nan=False)),encoding='utf8')
