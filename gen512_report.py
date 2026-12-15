"""Create a portable Gen 5.12 comparison with no network dependencies."""
import json
from pathlib import Path
import sys

NAMES = {
    'XGB': ('XGBoost','Referência da Gen 5.11. O XGBoost seleciona as compras técnicas de tendência H4.'),
    'TECH': ('Técnica pura','Compras técnicas de tendência H4 sem XGBoost.'),
    'TECH_UP': ('Técnica + H1','Compras técnicas H4 condicionadas à alta com eficiência H1 de pelo menos 20%.'),
    'XGB_UP': ('XGBoost + H1','Compras técnicas selecionadas pelo XGBoost e confirmadas pela alta com eficiência H1 de pelo menos 20%.'),
    'SELL_ONLY': ('Só vendas','Nenhuma compra. A estratégia de venda e a gestão de risco são preservadas.'),
    'VOL': ('XGBoost + vol.','Experimento separado. Reduz risco e exposição das novas entradas nos dois lados quando a volatilidade de 24h supera a mediana recente.'),
    'VOL_BUY': ('Vol. só BUY','Diagnóstico exploratório com redução de risco e exposição só para novas compras.'),
    'VOL_SELL': ('Vol. só SELL','Diagnóstico exploratório com redução de risco e exposição só para novas vendas.')
}

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.12</title>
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
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.12 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Compras e volatilidade</h1>
<p>US$ 10.000 no início de cada período. 2025 completo e 2026 até 14 de dezembro, em UTC. Backtest local com custos descontados e até duas posições.</p>
<header><label>Período<select id="year"><option>2026</option><option>2025</option></select></label>
<label>Custos<select id="cost"><option value="base">Referência</option><option value="stress">Altos</option></select></label>
<label>Referência<select id="manager"><option value="XGB">Gen 5.11 · XGBoost</option><option value="SELL_ONLY">Só vendas</option></select></label>
<label>Variante<select id="arm">__OPTIONS__</select></label>
<label>Curva diária<select id="chart"><option value="net">Resultado acumulado</option><option value="dd">Queda desde o pico diário</option></select></label></header>
<p>Vendas por rompimento com eficiência H1 de 20%. Após três perdas, risco e exposição caem pela metade. As colunas BUY e SELL separam os resultados por direção. A diferença compara cada carteira com a referência selecionada.</p><p id="rule"></p>
<div class="cards" id="cards"></div>
<h2 id="heading"></h2><div class="box" id="curve"></div>
<p>Curva de fechamento diário em US$. A tabela também considera posições abertas dentro do dia, por isso pode mostrar quedas maiores.</p>
<h2>Resultados por estratégia · resultados líquidos em US$</h2>
<div class="box"><table><thead><tr><th>Ajuste</th><th>BUY / SELL</th><th>BUY US$</th><th>SELL US$</th><th>Custos</th><th>Líquido</th><th>Diferença</th><th>DD US$</th><th>DD %</th><th>Dias pico</th><th>Dias fundo</th><th>Maior prazo</th><th>Perdas seguidas</th></tr></thead><tbody id="results"></tbody></table></div>
<p>Dias desde o pico e desde o fundo até recuperar a maior queda percentual. “Maior prazo” inclui todos os períodos abaixo do pico. O sinal ≥ indica queda ainda aberta. Os máximos em US$ e % podem ocorrer em datas diferentes.</p>
<h2>Resultado realizado por mês · US$</h2>
<div class="box"><table><thead><tr><th>Mês de saída</th><th id="left"></th><th id="right"></th><th>Diferença</th><th>Custos 1</th><th>Custos 2</th></tr></thead><tbody id="monthly"></tbody></table></div>
<h2>Estabilidade da diferença de lucro</h2><p id="paired"></p>
<footer><p>Faixas centrais de 90% em 10 mil reamostragens dos mesmos dias para as duas carteiras. Se a faixa cruza zero, a amostra também admite uma inversão da vantagem. Os resultados são históricos e a demo permanece inalterada.</p></footer></main>
<script>
const d=__DATA__, names=__NAMES__, $=id=>document.getElementById(id);
const colors=['#78acff','#67e3ba'];
const months=['Jan','Fev','Mar','Abr','Mai','Jun','Jul','Ago','Set','Out','Nov','Dez'];
const date=t=>t==null?'Em aberto':new Date(t*1000).toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit',timeZone:'UTC'});
const fmt=(x,n=2)=>x.toLocaleString('pt-BR',{minimumFractionDigits:n,maximumFractionDigits:n}),pct=x=>fmt(x)+'%';
const td=x=>'<td>'+x+'</td>',tr=x=>'<tr>'+x+'</tr>',money=x=>td(fmt(x));

function draw(){
 const y=$('year').value,c=$('cost').value,m=$('manager').value,v=$('arm').value,chart=$('chart').value;
 const base=m,arm=v,ids=[base,arm];
 const h=i=>d[y].metrics[i+'/'+c],title=i=>names[i][0];
  $('left').textContent=title(base);$('right').textContent=title(arm);
 const days=(z,k)=>(z.recovered?'':'≥ ')+fmt(z[k],1);
 const delta=x=>'<td class="'+(x>=0?'pos':'neg')+'">'+fmt(x)+'</td>';
 $('rule').textContent=names[arm][1];
 $('cards').innerHTML=ids.map((i,j)=>{
  const a=h(i),z=a.drawdowns.largest_pct;
  return '<article style="--accent:'+colors[j]+'">'+title(i)+'<strong>US$ '+fmt(a.net)+'</strong>DD '+pct(a.dd_pct)+' · '+a.positive+' meses positivos · '+fmt(a.drawdowns.longest.underwater,1)+' dias de espera máxima<p>Pico '+date(z.peak)+' · Fundo '+date(z.trough)+' · Recuperação '+date(z.recovered)+'</p></article>'
 }).join('');
 $('heading').textContent=(chart==='dd'?'Recuo desde o pico diário':'Resultado acumulado')+' · '+y;
 const curves=ids.map(i=>{let top=0;return [0,...h(i).curve].map(v=>{top=Math.max(top,v);return chart==='dd'?v-top:v})});
 const all=curves.flat(),lo=Math.min(...all),hi=Math.max(...all),Y=v=>20+208*(hi-v)/Math.max(1,hi-lo);
 let svg='<svg viewBox="0 0 980 266" role="img" aria-label="Evolução diária por perfil">';
 for(const v of new Set([hi,0,lo]))svg+='<path stroke="#40536f" d="M100 '+Y(v)+' H960"/><text x="8" y="'+(Y(v)+5)+'" fill="#c0cce4" font-size="13">'+fmt(v)+'</text>';
 curves.forEach((a,j)=>{svg+='<polyline stroke="'+colors[j]+'" stroke-width="2" fill="none" points="'+a.map((v,i)=>(100+860*i/(a.length-1))+','+Y(v)).join(' ')+'"/>'});
 months.forEach((m,j)=>{const day=(Date.UTC(+y,j,1)-Date.UTC(+y,0,1))/86400000;svg+='<text x="'+(100+day*860/h(base).curve.length)+'" y="252" font-size="12" text-anchor="middle" fill="#b4c7e0">'+m+'</text>'});
 $('curve').innerHTML=svg+'</svg>';

 $('results').innerHTML=d.arms.map(i=>{
  const a=h(i),z=a.drawdowns.largest_pct;
  return tr(td(ids.includes(i)?'<b>'+title(i)+'</b>':title(i))+td(a.buy+' / '+(a.n-a.buy))+money(a.buy_net)+money(a.sell_net)+money(a.cost)+money(a.net)+delta(a.net-h(base).net)+money(a.dd)+td(pct(a.dd_pct))+td(days(z,'underwater'))+td(days(z,'from_low'))+td(days(a.drawdowns.longest,'underwater'))+td(a.losses.longest.n))
 }).join('');
 $('monthly').innerHTML=months.map((m,j)=>{
  const [a,b]=ids.map(i=>h(i).months[j]);
  return tr(td(m+(j===11&&y==='2026'?' até 14/12':''))+money(a.net)+money(b.net)+delta(b.net-a.net)+money(a.cost)+money(b.cost))
 }).join('');
 $('paired').textContent=arm===base?'As duas séries são idênticas.':h(arm).paired[base].map(x=>'Com blocos de '+x.block+' dias, de US$ '+fmt(x.p05)+' a US$ '+fmt(x.p95)+'.').join(' ');
}
for(const id of ['year','cost','arm','chart','manager'])$(id).onchange=draw;
draw();
</script></html>"""


def render(data):
    options = ''.join(f'<option value="{v}"{" selected" if v=="TECH_UP" else ""}>{label}</option>'
                      for v,(label,_) in NAMES.items())
    return PAGE.replace('__DATA__',json.dumps(data,allow_nan=False)).replace(
        '__NAMES__',json.dumps(NAMES)).replace('__OPTIONS__',options)


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(render(data),encoding='utf8')
