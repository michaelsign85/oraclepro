"""Audit local ledgers and render a self-contained BTCUSD parameter comparison."""
import json
from pathlib import Path
import sys
from gen52_audit import verify


PAGE = r"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.5</title>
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
button{width:100%;border:1px solid transparent;border-radius:6px;padding:12px;color:inherit;cursor:pointer;font:inherit;font-weight:650}
button:hover,button:focus-visible{border-color:white}button[aria-pressed=true]{outline:2px solid #ffcc80}
#matrix td{padding:5px}#matrix th{text-align:center}#matrix th:first-child{text-align:left}
#matrix td:first-child{padding:12px}strong{color:#ffcf8d}h3{font-size:15px;color:#cbdbf2}
label:first-child{flex:1.6}footer{font-size:13px}#info{border-left:3px solid #ffcf8d;padding:8px 14px;background:#172339}
</style>
<main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.5 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Trailing nas vendas</h1>
<p>Compra XGBoost de até 24 h com saída original. Venda técnica de até 12 h. Uma posição por vez, capital inicial de US$ 10.000 em cada simulação. Valores em dólares.</p>
<header>
<label>Janela · cotações · gestão<select id="period">
<option value="test">2026 · M15 · M15</option><option value="extra">2025 · M15 · M15</option>
<option value="m5_15">2026 · M5 · M15</option><option value="m5_5">2026 · M5 · M5</option>
<option value="m1_15">Out–dez 2026 · M1 · M15</option><option value="m1_5">Out–dez 2026 · M1 · M5</option><option value="m1_1">Out–dez 2026 · M1 · M1</option>
</select></label>
<label>Custos<select id="cost"><option value="base">Base estimada</option><option value="stress">Custos altos</option></select></label>
<label>Mapa<select id="metric"><option value="net">Lucro líquido</option><option value="dd">Drawdown máximo</option><option value="cost">Custos totais</option><option value="clean">Líquido sem lacunas</option></select></label>
</header>
<p id="periodInfo"></p>
<h2>Ativação por distância</h2>
<p>Escolha uma célula para acompanhar a mesma regra em todas as janelas. Tons verdes indicam valores mais favoráveis na métrica exibida. O contorno destaca sua seleção.</p>
<div class="box"><table id="matrix"><thead><tr><th>Ativação ↓ &nbsp; Distância →</th><th>0,25R</th><th>0,50R</th><th>0,75R</th><th>1,00R</th></tr></thead><tbody id="heat"></tbody></table></div>
<p id="info"></p>
<h2>Comparação na janela selecionada</h2>
<div class="box"><table><thead><tr><th>Ativação / distância</th><th>Operações</th><th>Vendas</th><th>Com ajuste</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>DD %</th><th>Com lacuna</th><th>Líquido sem lacunas</th></tr></thead><tbody id="detail"></tbody></table></div>
<p id="fees"></p>
<h2>Mesma regra em todas as janelas</h2>
<p>Compare frequências de gestão dentro do mesmo grupo de cotações. As janelas se sobrepõem e os lucros não devem ser somados.</p>
<div class="box"><table><thead><tr><th>Período</th><th>Cotações</th><th>Gestão</th><th>Operações</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>Δ vs. referência</th><th>DD sem lacunas</th></tr></thead><tbody id="all"></tbody></table></div>
<footer><h3>Como ler os resultados</h3>
<p>1R corresponde à distância da entrada ao stop inicial. O trailing acompanha o fechamento mais favorável depois da ativação. Cada mudança entra em vigor na próxima barra de execução. Distância maior que a ativação pode deixar o stop inicial ajustado em prejuízo. O alvo permanece em 1,5R.</p>
<p>Todos os líquidos já descontam spread, derrapagem, comissão e swap estimado. O cenário alto adota spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 por BTC a mercado e US$ 6 por lote de ida e volta. O DD considera o patrimônio em aberturas, fechamentos e execuções. A simulação sem lacunas exclui horários de entrada afetados em qualquer regra da janela e recalcula a carteira. Essa verificação é retrospectiva.</p>
<p>A seleção de 2025 maximiza o líquido com custos altos entre os ajustes que mantiveram ou melhoraram o líquido e o DD da referência nos dois cenários. Os anos já foram estudados em etapas anteriores. A análise não altera a demo.</p></footer></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id);
const keys=Object.keys(d.params).filter(k=>d.params[k]),REF='SELL_TRAIL';
const fmt=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const rule=k=>d.params[k]?d.params[k].map(x=>fmt(x)+'R').join(' / '):'Sem trailing';
const td=x=>'<td>'+x+'</td>',money=x=>td(fmt(x)),tr=x=>'<tr>'+x+'</tr>';
const dates=w=>[w.start,w.end-1].map(t=>new Date(t*1000).toLocaleDateString('pt-BR',{timeZone:'UTC'})).join(' – ');
const order=['extra','test','m5_15','m5_5','m1_15','m1_5','m1_1'];
let current=d.choice;
function draw(){
 const p=$('period').value, cost=$('cost').value, metric=$('metric').value,w=d.windows[p];
 const row=(k,stage=p)=>d[stage][k+'/'+cost], value=k=>metric==='clean'?row(k).clean.net:row(k)[metric];
 const best=keys.reduce((a,b)=>row(a).net>=row(b).net?a:b);
 const scores=keys.map(value), low=Math.min(...scores), high=Math.max(...scores);
 $('periodInfo').textContent=dates(w)+' UTC · '+w.bars.toLocaleString('pt-BR')+' velas · '+w.missing+' intervalos ausentes · '+d.excluded[p].length+' horários de entrada excluídos na verificação sem lacunas.';
 let html='';
 for(const a of [.5,.75,1,1.25]){
  let cells=td(fmt(a)+'R');
  for(const offset of [.25,.5,.75,1]){
   const k=keys.find(n=>d.params[n][0]===a&&d.params[n][1]===offset);
   const val=value(k), rank=high===low ? .5 : (val-low)/(high-low);
   const score=['net','clean'].includes(metric)?rank:1-rank;
   cells+=td('<button aria-label="'+rule(k)+' · US$ '+fmt(val)+'" aria-pressed="'+(k===current)+'" style="background:hsl('+(6+score*159)+' 48% '+(19+score*8)+'%)" onclick="selectRule(\''+k+'\')">'+fmt(val)+'</button>');
  }
  html+=tr(cells);
 }
 $('heat').innerHTML=html;
 const v=row(current);
 $('info').innerHTML='<strong>'+rule(current)+'</strong> · US$ '+fmt(v.net)+' líquidos e DD de US$ '+fmt(v.dd)+'. Variação de US$ '+fmt(v.net-row(REF).net)+' frente à referência. '+(d.params[current][1]>d.params[current][0]?'A distância pode deixar a saída em prejuízo.':'');
 $('detail').innerHTML=[['Sem trailing','ORIGINAL'],['Referência',REF],['Seleção de 2025',d.choice],['Maior líquido com trailing',best],['Sua seleção',current]].map(([label,k])=>{
  const r=row(k);
  return tr(td(label+(k==='ORIGINAL'?'':' · '+rule(k)))+td(r.n)+td(r.n-r.buy)+td(r.changed)+money(r.cost)+money(r.net)+money(r.dd)+td(fmt(r.dd_pct)+'%')+td(r.gaps)+money(r.clean.net));
 }).join('');
 $('fees').textContent='Sua seleção em USD · Spread '+fmt(v.spread)+' · Derrapagem '+fmt(v.slippage)+' · Comissão '+fmt(v.commission)+' · Swap pago '+fmt(-v.swap)+' · Líquido BUY '+fmt(v.buy_net)+' · Líquido SELL '+fmt(v.sell_net);
 $('all').innerHTML=order.map(stage=>{
  const r=row(current,stage),win=d.windows[stage];
  return tr(td(dates(win))+td('M'+win.step/60)+td('M'+win.cadence/60)+td(r.n)+money(r.cost)+money(r.net)+money(r.dd)+money(r.net-row(REF,stage).net)+money(r.clean.dd));
 }).join('');
}
function selectRule(k){current=k;draw()}
for(const id of ['period','cost','metric'])$(id).onchange=draw;
draw();
</script></html>"""


def render(data, target):
    html = PAGE.replace('__DATA__', json.dumps(data, ensure_ascii=False, allow_nan=False))
    target.write_text(html, encoding='utf8')


if __name__ == '__main__':
    source = Path(sys.argv[1])
    if source.is_dir():
        data, _ = verify(source)
        render(data, source/'report.html')
    else:
        render(json.loads(source.read_text(encoding='utf8')), Path(sys.argv[2]))
