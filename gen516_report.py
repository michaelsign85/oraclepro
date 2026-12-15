"""Create a portable Gen 5.16 comparison with no network dependencies."""
import json
from pathlib import Path
import sys

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.16</title>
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
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.16 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Breakeven e controle de perdas</h1>
<p>Capital inicial de US$ 10.000 por ano. 2026 até 14/12, UTC. EV de US$ 0,75 com ajuste por volatilidade de 25%. A referência é o breakeven (BE) em 0,5R da Gen 5.15. Todos os ajustes abaixo partem dessa referência.</p>
<header><label>Período<select id="year"><option>2026</option><option>2025</option></select></label>
<label>Custos<select id="cost"><option value="base">Referência</option><option value="stress">Altos</option></select></label>
<label>Ajuste isolado<select id="arm"><option value="NEUTRAL">Zero neutro</option><option value="RECOVER">Retomada com lucro</option><option value="SPLIT">Contadores separados</option><option value="VOL">Volatilidade alta</option><option value="EARLY">Saída antecipada</option></select></label></header>
<div id="cards" class="cards"></div><p id="rule"></p>
<h2>Carteira completa · US$</h2>
<div class="box"><table><thead><tr><th>Variação</th><th>Compras</th><th>Perdas BUY</th><th>Líq. BUY</th><th>Líq. SELL</th><th>Custos</th><th>Líquido</th><th>Δ líquido</th><th>DD máx.</th><th>DD %</th></tr></thead><tbody id="totals"></tbody></table></div>
<p id="explain"></p><h2>Como o risco mudou?</h2>
<p>Por carteira, número de saídas pelo breakeven, quantas delas ficaram em zero ao centavo, saídas antecipadas e entradas com limites reduzidos pela sequência de perdas.</p>
<div class="box"><table><thead><tr><th>Variação</th><th>Saídas por BE</th><th>BE no zero</th><th>Antecipadas</th><th>BUY reduzido</th><th>SELL reduzido</th></tr></thead><tbody id="fixed"></tbody></table></div>
<h2>Resultado realizado pelo mês de saída</h2><div class="box"><table><thead><tr><th>Mês</th><th>Referência</th><th>Selecionada</th><th>Diferença</th><th>Δ líquido</th><th>Δ custos</th><th>DD local ref.</th><th>DD local sel.</th></tr></thead><tbody id="months"></tbody></table></div>
<p>DD local em US$ desde o pico dentro do mês, incluindo patrimônio flutuante em M15. O DD máximo da carteira pode atravessar vários meses.</p>
<h2>Incerteza da diferença em US$</h2><p id="ci"></p>
<footer><p>Faixas centrais de 90% em 10 mil reamostragens pareadas de blocos de dias. Os custos já estão descontados. A escolha da referência usou estes mesmos anos. Estudo histórico local.</p></footer></main>
<script>
const d=__DATA__, $=k=>document.getElementById(k), f=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}),pct=x=>f(x)+'%';
const names={BASE:'Gen 5.14 sem BE',BE50:'BE 0,5R',NEUTRAL:'Zero neutro',RECOVER:'Retomada com lucro',SPLIT:'Contadores separados',VOL:'Volatilidade alta',EARLY:'Saída antecipada'};
const notes={NEUTRAL:'Um resultado de zero ao centavo preserva a sequência de perdas, inclusive antes do corte.',RECOVER:'Após três perdas, os limites só voltam ao normal com um lucro líquido positivo ao centavo.',SPLIT:'Compras e vendas têm contadores de perdas separados e continuam compartilhando saldo e vagas.',VOL:'Compra apenas quando a volatilidade das últimas 24 horas supera a mediana histórica.',EARLY:'Após duas quedas seguidas nos fechamentos M15 e perda de pelo menos 0,5R, sai na próxima abertura disponível.'};
const months='Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez'.split(' ');
const tr=v=>'<tr>'+v.map(x=>'<td>'+x+'</td>').join('')+'</tr>',sign=x=>'<span class="'+(x<0?'neg':'pos')+'">'+f(x)+'</span>';
function draw(){
 const [y,c,b]=['year','cost','arm'].map(k=>$(k).value),h=i=>d[y].metrics[i+'/'+c],a=h('BE50'),r=h(b);
 $('rule').textContent=(notes[b]||'Após o fechamento M15 no limiar, o stop cobre a entrada e os custos conhecidos. Gaps e swap posterior podem gerar perdas.')+' R é a distância inicial ao stop.';
 $('cards').innerHTML=['BE50',b].map((i,j)=>'<article style="--accent:'+(j?'#74e6c2':'#86baff')+'">'+names[i]+'<strong>US$ '+f(h(i).net)+'</strong>Custos '+f(h(i).cost)+' · DD '+pct(h(i).dd_pct)+'<p>'+h(i).positive+' meses positivos · '+h(i).n+' operações</p></article>').join('');
 const label=i=>i===b?'<b>'+names[i]+'</b>':names[i];
 $('totals').innerHTML=d.arms.map(i=>{const x=h(i);return tr([label(i),x.buy,x.buy_losses,f(x.buy_net),f(x.sell_net),f(x.cost),f(x.net),sign(x.delta),f(x.dd),pct(x.dd_pct)])}).join('');
 $('explain').textContent='Variação do resultado nas compras de US$ '+f(r.buy_net-a.buy_net)+' e nas vendas de US$ '+f(r.sell_net-a.sell_net)+'. As direções compartilham o saldo e as vagas.';
 $('fixed').innerHTML=d.arms.slice(1).map(i=>{const x=h(i);return tr([label(i),x.be,x.flat_be,x.early,x.half_buy,x.half_sell])}).join('');
 const delta=r.months.map((x,j)=>x.net-a.months[j].net),max=Math.max(1,...delta.map(Math.abs));
 $('months').innerHTML=r.months.map((x,j)=>{
 const z=a.months[j],v=delta[j],w=50*Math.abs(v)/max;
 return tr([months[j]+(y==='2026'&&j===11?' até 14':''),f(z.net),f(x.net),'<div class="bar"><i style="width:'+w+'%;margin-left:'+(v<0?50-w:50)+'%;background:'+(v<0?'#ffafa1':'#74e6c2')+'"></i></div>',sign(v),f(x.cost-z.cost),f(z.dd),f(x.dd)])
 }).join('');
 $('ci').textContent=[7,28].map(n=>'Blocos de '+n+' dias, de US$ '+f(r['lo_'+n])+' a US$ '+f(r['hi_'+n])+'.').join(' ');
}
for(const k of ['year','cost','arm'])$(k).onchange=draw;
draw();
</script></html>"""


if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(PAGE.replace('__DATA__',json.dumps(data,allow_nan=False)),encoding='utf8')
