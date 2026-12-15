"""Render the Gen 5.6 aggregate results locally, without account or model access."""
from pathlib import Path
import sys
import json

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.6</title>
<style>

*{box-sizing:border-box}body{margin:0;background:#0c1421;color:#eef4ff;font:15px/1.55 system-ui,sans-serif}
main{max-width:1150px;margin:28px auto;padding:0 22px}small{color:#67dec4;font-weight:700;letter-spacing:.15em}
h1{font-size:clamp(26px,4vw,40px);margin:5px 0;letter-spacing:-.04em}h2{font-size:19px;margin:18px 0 6px}
p{color:#b6c9df;margin:6px 0 15px}.box,header{border:1px solid #283950;background:#132136;border-radius:12px;margin:12px 0;overflow:auto}
header{display:flex;gap:14px;padding:14px;flex-wrap:wrap}label{flex:1;min-width:190px;color:#b6c9df;font-size:13px}
select{width:100%;padding:8px;font:inherit;font-size:15px;margin-top:4px;background:#091322;color:white;border:1px solid #425c7d;border-radius:6px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap;font-size:14px}
td,th{border-bottom:1px solid #283950;padding:9px}th{color:#b8c9e0}tr>*:first-child{text-align:left;position:sticky;left:0;background:#132136}
tr:hover td{background:#203552}.pos{color:#70e8c0}.neg{color:#ff9e95}
button{background:#1c3653;padding:7px 10px;border:1px solid #375574;border-radius:6px;color:#edf6ff;cursor:pointer;font:inherit}
button:hover,button:focus-visible{border-color:#ffcc80}
[aria-pressed=true]{color:#ffdb99;border-color:#ffcc80}
strong{color:#ffcf8d}#summary{border-left:3px solid #ffcf8d;background:#172339;padding:12px}
.bar{display:inline-block;height:9px;border-radius:2px;background:#70e8c0;margin-right:8px}
.draw{background:#ff9e95}footer{font-size:13px}.line{display:flex;gap:12px;flex-wrap:wrap}
.line>section{background:#132136;border:1px solid #283950;flex:1;min-width:200px;padding:14px;border-radius:12px}
section h2{margin:0 0 8px}section div{font-size:21px}section p{margin:5px 0}
</style>
<main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.6 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Tamanho das posições</h1>
<p>US$ 10.000 no início de cada período. BUY XGBoost de até 24 h e SELL técnico de até 12 h. Trailing nas vendas com ativação em 0,50R e distância de 0,25R, em M15.</p>
<header>
<label>Custos<select id="cost"><option value="base">Base estimada</option><option value="stress">Custos altos</option></select></label>
<label>Experimento<select id="group"><option value="all">Todos</option><option value="risk">Risco por operação</option><option value="limit">Teto de exposição</option><option value="slots">Posições simultâneas</option></select></label>
<label>Verificação de lacunas<select id="gaps"><option value="full">Todas as operações</option><option value="clean">Excluir horários afetados</option></select></label>
</header>
<p>Referência de 0,30% de risco por entrada, teto de exposição total de 25% e uma posição. Cada linha altera apenas um desses fatores. Selecione uma linha para comparar com a referência.</p>
<div class="box"><table><thead><tr><th>Variação</th><th colspan="4">2025 completo</th><th colspan="4">2026 até 14/dez</th></tr>
<tr><th>USD</th><th>Op.</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>Op.</th><th>Custos</th><th>Líquido</th><th>DD máx.</th></tr></thead>
<tbody id="grid"></tbody></table></div>
<p>Barras verdes indicam lucro líquido após todos os custos. Barras vermelhas indicam o drawdown máximo em dólares. Ambas usam a mesma escala. Os períodos são independentes.</p>
<h2 id="selection"></h2>
<div id="comparison" class="line"></div>
<p id="summary"></p>
<h2>Risco planejado na entrada</h2>
<p>Detalhamento da simulação completa, incluindo horários com lacunas. “Risco médio” usa a distância ao stop, o lote executável, a derrapagem de saída e a comissão. O risco planejado pode diferir da perda realizada.</p>
<div class="box"><table><thead><tr><th>Período</th><th>Risco configurado</th><th>Risco médio</th><th>Média USD</th><th>Exposição média</th><th>Exposição máx.</th><th>Lote médio</th><th>2ª entrada</th><th>Com lacuna</th></tr></thead><tbody id="risk"></tbody></table></div>
<footer><p>A exposição corresponde ao valor bruto das posições sobre o saldo realizado na entrada. Duas posições dividem o teto de 25%. “Mesmo sentido” impede compra e venda simultâneas. O DD considera posições abertas, execuções e fechamentos. Sem ticks, o pior recuo dentro da vela pode ser maior.</p>
<p>A base usa o spread da vela anterior e US$ 0,002 de derrapagem por BTC a mercado. O cenário alto usa spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 por BTC a mercado e comissão de US$ 6 por lote completo. Ambos incluem swap estimado. A exclusão retroativa de horários com lacunas recalcula as entradas posteriores. Os resultados são de pesquisa histórica.</p></footer></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id);
const labels={BASE:'Referência',R50:'Risco 0,50%',R100:'Risco 1%',R150:'Risco 1,50%',R200:'Risco 2%',E10:'Exposição 10%',E50:'Exposição 50%',E75:'Exposição 75%',E100:'Exposição 100%',TWO:'Duas posições',SAME:'Duas · mesmo sentido'};
const years=['2025','2026'],fmt=(x,n=2)=>x.toLocaleString('pt-BR',{minimumFractionDigits:n,maximumFractionDigits:n});
const td=x=>'<td>'+x+'</td>',tr=x=>'<tr>'+x+'</tr>',pct=x=>fmt(x)+'%';
let current='E75';
function draw(){
 const cost=$('cost').value,g=$('group').value,clean=$('gaps').value==='clean';
 const keys=Object.keys(labels).filter(k=>k==='BASE'||g==='all'||d.plans[k][g]!==d.plans.BASE[g]);
 if(!keys.includes(current))current='BASE';
 const full=(y,k)=>d[y].metrics[k+'/'+cost];
 const data=(y,k)=>clean?full(y,k).clean:full(y,k);
 const bar=(v,c)=>'<span class="bar '+c+'" style="width:'+Math.max(0,v/12)+'px"></span>'+fmt(v);
 $('grid').innerHTML=keys.map(k=>tr(td('<button data-key="'+k+'" aria-pressed="'+(k===current)+'">'+labels[k]+'</button>')+
  years.map(y=>{const r=data(y,k);return td(r.n)+td(fmt(r.cost))+td(bar(r.net,''))+td(bar(r.dd,'draw'))}).join(''))).join('');
 $('selection').textContent=labels[current]+' · diferença frente à referência';
 $('comparison').innerHTML=years.map(y=>{
  const a=data(y,current),b=data(y,'BASE');
  return '<section><h2>'+y+'</h2><div>US$ '+fmt(a.net)+' líquidos</div><p>Δ lucro US$ '+fmt(a.net-b.net)+' · Δ drawdown US$ '+fmt(a.dd-b.dd)+'</p>Retorno '+pct(a.net/100)+' · DD máximo '+pct(a.dd_pct)+'</section>';
 }).join('');
 const plan=d.plans[current];
 $('summary').textContent='Risco de '+pct(plan.risk*100)+' por entrada · Teto de '+pct(plan.limit*100)+' · '+(plan.slots===1?'Uma posição':plan.same_side?'Duas posições no mesmo sentido':'Duas posições independentes')+'. '+(clean?'Verificação retrospectiva com exclusão de '+d['2025'].excluded.length+' horários em 2025 e '+d['2026'].excluded.length+' em 2026.':'Valores em USD. Aumentar o teto permite lotes maiores quando ele limita o tamanho da posição.');
 $('risk').innerHTML=years.map(y=>{const s=full(y,current);return tr(td(y)+td(pct(100*plan.risk))+td(fmt(s.avg_risk,3)+'%')+td(fmt(s.avg_risk_usd))+td(pct(s.avg_exposure))+td(pct(s.max_exposure))+td(fmt(s.avg_lot,4))+td(s.overlaps)+td(s.gaps))}).join('');
}
$('grid').onclick=e=>{const key=e.target.dataset.key;if(key){current=key;draw()}};
for(const id of ['cost','group','gaps'])$(id).onchange=draw;
draw();
</script></html>"""


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    Path(sys.argv[2]).write_text(PAGE.replace('__DATA__', json.dumps(data,allow_nan=False)),encoding='utf8')
