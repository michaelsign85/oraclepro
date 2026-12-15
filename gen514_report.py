"""Create a portable Gen 5.14 comparison with no network dependencies."""
import json
from pathlib import Path
import sys

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.14</title>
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

.bar{display:flex;height:22px;align-items:center;background:linear-gradient(90deg,transparent 49.8%,#aebcd4 50%,transparent 50.2%);min-width:110px}.bar i{display:block;border-radius:3px;height:10px}
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.14 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Quanto as compras acrescentam?</h1>
<p>EV mínimo de US$ 0,75 e ajuste de volatilidade de 25% apenas no BUY. Capital de US$ 10.000 por ano. 2026 até 14 de dezembro, UTC.</p>
<header><label>Histórico<select id="year"><option>2026</option><option>2025</option></select></label>
<label>Custos<select id="cost"><option value="base">Referência</option><option value="stress">Altos</option></select></label>
<label>Comparar com<select id="other"><option value="sell">Só SELL</option><option value="prior">EV 1,00 sem ajuste</option></select></label>
<label>Resultado mensal<select id="mode"><option value="net">Realizado por saída</option><option value="equity_change">Variação patrimonial</option></select></label></header>
<div id="cards" class="cards"></div>
<h2 id="title"></h2><p id="caption"></p>
<div class="box"><table><thead><tr><th>Mês</th><th>BUY líquido</th><th>Candidata</th><th>Comparação</th><th>Diferença</th><th>Δ em US$</th><th>Custo A</th><th>Custo B</th><th>DD A</th><th>DD B</th></tr></thead><tbody id="rows"></tbody></table></div>
<p>A é a candidata e B é a carteira de comparação. O DD mensal parte do patrimônio no início do mês e inclui oscilações M15. BUY e custos seguem o mês da saída mesmo na visão patrimonial.</p>
<h2>Compras da candidata · perdas e custos</h2><p id="loss"></p>
<div class="box"><table><thead><tr><th>Grupo</th><th>Compras</th><th>Perdas</th><th>Perdas em US$</th><th>Alcançaram 0,5R</th><th>Alcançaram 1R</th><th>Custos</th><th>Líquido</th></tr></thead><tbody id="groups"></tbody></table></div>
<p>Os grupos se sobrepõem. Os níveis de risco inicial contam somente as compras perdedoras que atingiram a marca em uma vela anterior à saída. A volatilidade alta supera a mediana histórica.</p>
<h2>Monte Carlo · 10.000 trajetórias pareadas</h2>
<header><label>Amostra para o sorteio, independente do ano selecionado acima<select id="source"><option value="pool_14">Dois anos · blocos de 14 dias</option><option value="pool_7">Dois anos · 7 dias</option><option value="pool_28">Dois anos · 28 dias</option><option value="2025_7">2025 · 7 dias</option><option value="2026_7">2026 · 7 dias</option></select></label></header>
<p id="mcText"></p>
<div class="box"><table><thead><tr><th>Carteira</th><th>Custo mediano</th><th>Líquido P5</th><th>Mediana</th><th>Líquido P95</th><th>DD mediano</th><th>DD P95</th><th>Prejuízo</th><th>DD ≥ 10%</th></tr></thead><tbody id="mc"></tbody></table></div>
<footer><p>Valores em US$. O P95 do DD é o nível de queda máxima que só 5% das trajetórias superaram. Reamostragem de dias históricos com custos embutidos, sem recalcular entradas. As frequências dependem da amostra e não preveem o retorno futuro.</p></footer>
</main><script>
const d=__DATA__, $=k=>document.getElementById(k), f=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}),pct=x=>f(x)+'%';
const names={sell:'Só SELL',candidate:'EV 0,75 · 25%',prior:'EV 1,00 · 0%'};
const months='Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez'.split(' ');
const tr=v=>'<tr>'+v.map(x=>'<td>'+x+'</td>').join('')+'</tr>',sign=x=>'<span class="'+(x<0?'neg':'pos')+'">'+f(x)+'</span>';
function draw(){
 const [y,c,b,m,src]=['year','cost','other','mode','source'].map(k=>$(k).value);
 const ids=['candidate',b],h=i=>d.history[y][i+'/'+c],[a,r]=ids.map(h);
 $('cards').innerHTML=ids.map((i,j)=>'<article style="--accent:'+(j?'#86baff':'#74e6c2')+'">'+names[i]+'<strong>US$ '+f(h(i).net)+'</strong>Custos '+f(h(i).cost)+' · DD '+pct(h(i).dd_pct)+'<p>'+h(i).positive+' meses com lucro realizado · '+h(i).n+' operações</p></article>').join('');
 const delta=a.months.map((x,j)=>x[m]-r.months[j][m]),max=Math.max(1,...delta.map(Math.abs));
 $('title').textContent=y+' · vantagem em '+delta.filter(x=>x>0).length+' de 12 meses';
 $('caption').textContent='Diferença de US$ '+f(a.net-r.net)+' no período. As compras renderam US$ '+f(a.buy_net)+' e as vendas renderam US$ '+f(a.sell_net)+'.';
 $('rows').innerHTML=a.months.map((x,j)=>{
 const z=r.months[j],v=delta[j],w=50*Math.abs(v)/max;
 return tr([months[j]+(y==='2026'&&j===11?' até 14':''),sign(x.buy_net),f(x[m]),f(z[m]),'<div class="bar"><i style="width:'+w+'%;margin-left:'+(v<0?50-w:50)+'%;background:'+(v<0?'#ffafa1':'#74e6c2')+'"></i></div>',sign(v),f(x.cost),f(z.cost),pct(x.dd_pct),pct(z.dd_pct)])
 }).join('');
 const g=d.buy[y+'/'+c],l=g.all;
 $('loss').textContent=l.loss+' perdas em '+l.n+' compras. Custos nas perdas de US$ '+f(l.loss_cost)+'. Em '+l.flipped+' dessas perdas, o resultado bruto era não negativo.';
 const labels={all:'Total',reason_SL:'Stop',reason_TIME:'Prazo',reason_TP:'Alvo',trend_up:'H1 alta',trend_range:'H1 lateral',trend_down:'H1 baixa',vol_high:'Volatilidade alta',vol_normal:'Volatilidade normal','bucket_<1':'EV abaixo de 1','bucket_1-1.5':'EV de 1 a < 1,50','bucket_>=1.5':'EV ≥ 1,50'};
 $('groups').innerHTML=Object.keys(labels).filter(k=>g[k]).map(k=>{const o=g[k];return tr([labels[k],o.n,o.loss,f(o.lost),o.half,o.one,f(o.cost),sign(o.net)])}).join('');
 const q=d.mc[src],p=q.paired[b+'/'+c];
 $('mcText').textContent='Em '+q.days+' dias simulados, a candidata superou '+names[b]+' em lucro em '+pct(p.more)+' das trajetórias. Em '+pct(p.both)+' também teve DD menor. Diferença de lucro entre P5 e P95 de US$ '+f(p.delta[0])+' a US$ '+f(p.delta[2])+'.';
 $('mc').innerHTML=ids.map(i=>{const o=q.metrics[i+'/'+c];return tr([names[i],f(o.cost[1]),...o.net.map(f),pct(o.dd[1]),pct(o.dd[2]),pct(o.negative),pct(o.dd10)])}).join('');
}
for(const k of ['year','cost','other','mode','source'])$(k).onchange=draw;
draw();
</script></html>"""


if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(PAGE.replace('__DATA__',json.dumps(data,allow_nan=False)),encoding='utf8')
