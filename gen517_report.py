"""Create a portable Gen 5.17 comparison with no network dependencies."""
import json
from pathlib import Path
import sys

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.17</title>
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
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.17 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Seis combinações de gestão e saída</h1>
<p>Capital inicial de US$ 10.000 por ano. 2026 até 14/12, UTC. EV de US$ 0,75 com ajuste por volatilidade de 25%. Todas as carteiras usam breakeven a 0,5R nas compras. E e F foram selecionadas com os dados de 2025 por lucro e drawdown, respectivamente.</p>
<header><label>Período<select id="year"><option>2026</option><option>2025</option></select></label>
<label>Custos<select id="cost"><option value="base">Referência</option><option value="stress">Altos</option></select></label>
<label>Candidata<select id="arm"><option value="A">A · Neutro + vol.</option><option value="B">B · Neutro + saída</option><option value="C">C · Neutro + ambas</option><option value="D">D · Retomada + vol.</option><option value="E" selected>E · Retomada + saída</option><option value="F">F · Retomada + ambas</option></select></label><label>Referência<select id="ref"><option value="BE50">BE 0,5R</option><option value="VOL">BE + vol.</option><option value="EARLY">BE + saída</option><option value="A">A · Neutro + vol.</option><option value="B">B · Neutro + saída</option><option value="C">C · Neutro + ambas</option><option value="D">D · Retomada + vol.</option><option value="E">E · Retomada + saída</option><option value="F">F · Retomada + ambas</option></select></label></header>
<div id="cards" class="cards"></div><p id="rule"></p>
<h2>Carteira completa · US$</h2>
<div class="box"><table><thead><tr><th>Variação</th><th>Compras</th><th>Perdas BUY</th><th>Líq. BUY</th><th>Líq. SELL</th><th>Custos</th><th>Líquido</th><th>Δ líquido</th><th>DD máx.</th><th>DD %</th></tr></thead><tbody id="totals"></tbody></table></div>
<p id="explain"></p><h2>Monte Carlo · 10.000 trajetórias pareadas</h2>
<header><label>Amostra de retornos, independente do período histórico acima<select id="sample"><option value="2">Dois anos · blocos de 7 dias</option><option value="3" selected>Dois anos · blocos de 14 dias</option><option value="4">Dois anos · blocos de 28 dias</option><option value="0">2025 · 7 dias</option><option value="1">2026 · 7 dias</option></select></label></header>
<p id="paired"></p>
<div class="box"><table><thead><tr><th>Carteira</th><th>Custo mediano</th><th>Líquido P5</th><th>Mediana</th><th>Líquido P95</th><th>DD mediano</th><th>DD P95</th><th>Prejuízo</th><th>DD ≥ 10%</th></tr></thead><tbody id="mc"></tbody></table></div>
<p>O intervalo de P5 a P95 contém os 90% centrais. O DD máximo superou o P95 em cerca de 5% das trajetórias. As frequências descrevem o histórico reamostrado e não preveem o futuro.</p>
<h2>Como o risco mudou?</h2>
<p>Por carteira, número de saídas pelo breakeven, quantas delas ficaram em zero ao centavo, saídas antecipadas e entradas com limites reduzidos pela sequência de perdas.</p>
<div class="box"><table><thead><tr><th>Variação</th><th>Saídas por BE</th><th>BE no zero</th><th>Antecipadas</th><th>BUY reduzido</th><th>SELL reduzido</th></tr></thead><tbody id="fixed"></tbody></table></div>
<h2>Resultado realizado pelo mês de saída</h2><div class="box"><table><thead><tr><th>Mês</th><th>Referência</th><th>Selecionada</th><th>Diferença</th><th>Δ líquido</th><th>Δ custos</th><th>DD local ref.</th><th>DD local sel.</th></tr></thead><tbody id="months"></tbody></table></div>
<p>DD local em US$ desde o pico dentro do mês, incluindo patrimônio flutuante em M15. O DD máximo da carteira pode atravessar vários meses.</p>
<h2>Incerteza da diferença frente ao BE 0,5R sozinho em US$</h2><p id="ci"></p>
<footer><p>Faixas centrais de 90% em 10 mil reamostragens pareadas de blocos de dias. Os custos já estão descontados. A escolha da referência usou estes mesmos anos. Estudo histórico local.</p></footer></main>
<script>
const d=__DATA__, $=k=>document.getElementById(k), f=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}),pct=x=>f(x)+'%';
const names={"BE50":"BE 0,5R","VOL":"BE + vol.","EARLY":"BE + saída","A":"A · Neutro + vol.","B":"B · Neutro + saída","C":"C · Neutro + ambas","D":"D · Retomada + vol.","E":"E · Retomada + saída","F":"F · Retomada + ambas"};
const months='Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez'.split(' ');
const tr=v=>'<tr>'+v.map(x=>'<td>'+x+'</td>').join('')+'</tr>',sign=x=>'<span class="'+(x<0?'neg':'pos')+'">'+f(x)+'</span>';
function draw(){
 const [y,c,b]=['year','cost','arm'].map(k=>$(k).value),h=i=>d[y].metrics[i+'/'+c],ref=$('ref').value,a=h(ref),r=h(b);
 const [counter,vol,early]=d.cases[b];
 $('rule').textContent=(counter==='NEUTRAL'?'O zero preserva a sequência de perdas.':'Após o corte, só um lucro ao centavo restaura o risco.')+(vol?' Compra somente acima da mediana de volatilidade.':'')+(early?' Após dois recuos M15 seguidos e perda de pelo menos 0,5R, sai na próxima abertura.':'');
 const g=d.mc[+$('sample').value],p=g.metrics[b+'/'+c].paired[ref];
 $('paired').textContent=b===ref?'As carteiras são iguais.':g.days+' dias simulados. '+names[b]+' lucrou mais que '+names[ref]+' em '+pct(p.more)+' das trajetórias e teve DD menor em '+pct(p.lower)+'. Ambas as melhorias ocorreram em '+pct(p.both)+'. A diferença de lucro entre P5 e P95 variou de US$ '+f(p.delta[0])+' a US$ '+f(p.delta[2])+'.';
 $('cards').innerHTML=[ref,b].map((i,j)=>'<article style="--accent:'+(j?'#74e6c2':'#86baff')+'">'+names[i]+'<strong>US$ '+f(h(i).net)+'</strong>Custos '+f(h(i).cost)+' · DD '+pct(h(i).dd_pct)+'<p>'+h(i).positive+' meses positivos · '+h(i).n+' operações</p></article>').join('');
 const label=i=>i===b?'<b>'+names[i]+'</b>':names[i];
 $('totals').innerHTML=d.arms.map(i=>{const x=h(i);return tr([label(i),x.buy,x.buy_losses,f(x.buy_net),f(x.sell_net),f(x.cost),f(x.net),sign(x.net-a.net),f(x.dd),pct(x.dd_pct)])}).join('');
 $('explain').textContent='Variação do resultado nas compras de US$ '+f(r.buy_net-a.buy_net)+' e nas vendas de US$ '+f(r.sell_net-a.sell_net)+'. As direções compartilham o saldo e as vagas.';
 $('mc').innerHTML=d.arms.map(i=>{const o=g.metrics[i+'/'+c];return tr([label(i),f(o.cost[1]),...o.net.map(f),pct(o.dd[1]),pct(o.dd[2]),pct(o.negative),pct(o.dd10)])}).join('');
 $('fixed').innerHTML=d.arms.map(i=>{const x=h(i);return tr([label(i),x.be,x.flat_be,x.early,x.half_buy,x.half_sell])}).join('');
 const delta=r.months.map((x,j)=>x.net-a.months[j].net),max=Math.max(1,...delta.map(Math.abs));
 $('months').innerHTML=r.months.map((x,j)=>{
 const z=a.months[j],v=delta[j],w=50*Math.abs(v)/max;
 return tr([months[j]+(y==='2026'&&j===11?' até 14':''),f(z.net),f(x.net),'<div class="bar"><i style="width:'+w+'%;margin-left:'+(v<0?50-w:50)+'%;background:'+(v<0?'#ffafa1':'#74e6c2')+'"></i></div>',sign(v),f(x.cost-z.cost),f(z.dd),f(x.dd)])
 }).join('');
 $('ci').textContent=[7,28].map(n=>'Blocos de '+n+' dias, de US$ '+f(r['lo_'+n])+' a US$ '+f(r['hi_'+n])+'.').join(' ');
}
for(const k of ['year','cost','arm','sample','ref'])$(k).onchange=draw;
draw();
</script></html>"""


if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(PAGE.replace('__DATA__',json.dumps(data,allow_nan=False)),encoding='utf8')
