"""Rebuild the standalone 5.7 comparison from aggregates, without price or account access."""
import json
import sys
from pathlib import Path

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>BTCUSD · QuantLab 5.7</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#edf6ff;background:#0b1422;font:15px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1200px;margin:30px auto;padding:0 22px}small{color:#6bddc6;letter-spacing:.13em;font-weight:700}
h1{font-size:clamp(24px,4vw,38px);margin:4px 0;letter-spacing:-.035em}h2{font-size:18px;margin:20px 0 6px}
p{color:#b9cae1;margin:6px 0 14px}header,.box{background:#121f33;border-radius:12px;border:1px solid #2a3e56;overflow:auto}
header{display:flex;flex-wrap:wrap;gap:12px;padding:14px}label{color:#b9cae1;flex:1;min-width:180px;font-size:13px}
select,button{font:inherit;color:#fff;border-radius:6px;cursor:pointer}
select{margin-top:4px;background:#0a1627;border:1px solid #39516b;padding:9px;display:block;width:100%}
button{background:#223851;padding:9px;border:1px solid transparent}button:hover,button:focus-visible{border-color:#edf6ff}
[aria-pressed=true]{outline:2px solid #ffcd84;color:#ffdfad}
.line{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
@media(max-width:870px){.line{grid-template-columns:1fr}}
table{width:100%;border-collapse:collapse;text-align:right;font-size:14px;white-space:nowrap}
td,th{padding:10px;border-bottom:1px solid #283c56}th{color:#b9cae1}
tr>*:first-child{text-align:left;position:sticky;left:0;background:#121f33}
.line td{padding:6px}.line button{width:100%;font-weight:650}.line th{text-align:center}
strong{color:#ffcd84}#chosen{padding:12px 16px;background:#17263b;border-left:3px solid #ffcd84}
footer{font-size:13px}.actions{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}
</style>
<main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.7 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Risco e exposição</h1>
<p>40 combinações e uma referência. Cada carteira começa com US$ 10.000. A gestão M15 usa as mesmas entradas e saídas da Gen 5.6. Valores monetários em dólares.</p>
<header>
<label>Período<select id="year"><option value="2026">2026 até 14/dez</option><option value="2025">2025 completo</option></select></label>
<label>Custos<select id="cost"><option value="base">Base estimada</option><option value="stress">Custos altos</option></select></label>
<label>Indicador<select id="metric"><option value="net">Lucro líquido</option><option value="dd">Drawdown máximo</option><option value="factor">Líquido / drawdown</option><option value="cost">Custo total</option><option value="n">Operações</option></select></label>
<label>Dados<select id="gaps"><option value="full">Todas as operações</option><option value="clean">Excluir horários com lacunas</option></select></label>
</header>
<h2>Risco por entrada e limite total de exposição</h2>
<p id="hint"></p>
<div class="line"><section><h2>Uma posição</h2><div class="box"><table id="one"></table></div></section>
<section><h2>Até duas posições</h2><div class="box"><table id="two"></table></div></section></div>
<div class="actions"><button id="profit">Maior lucro com custos altos em 2025</button><button id="recovery">Melhor relação lucro / DD em 2025</button></div>
<p id="chosen"></p>
<h2>Comparação no período selecionado</h2>
<div class="box"><table><thead><tr><th>Perfil</th><th>Risco</th><th>Teto</th><th>Posições</th><th>Op.</th><th>Custos</th><th>Líquido</th><th>DD</th><th>DD %</th><th>Líquido / DD</th></tr></thead><tbody id="comparison"></tbody></table></div>
<h2>Configuração selecionada nos dois períodos</h2>
<div class="box"><table><thead><tr><th>Período</th><th>Custos</th><th>Op.</th><th>Despesa</th><th>Líquido</th><th>Retorno</th><th>DD</th><th>DD %</th><th>Δ líquido vs. referência</th></tr></thead><tbody id="years"></tbody></table></div>
<h2>Como o saldo foi usado</h2>
<p>Detalhes da simulação completa. O risco médio é o valor planejado até o stop como fração do saldo. A exposição é o valor bruto de todas as posições abertas no instante de cada entrada.</p>
<div class="box"><table><thead><tr><th>Período</th><th>Risco médio</th><th>Exposição média</th><th>Pico na entrada</th><th>2ª posição aberta</th><th>Vendas + compras simultâneas</th><th>Sem espaço para o lote mínimo</th><th>Com lacuna</th></tr></thead><tbody id="detail"></tbody></table></div>
<footer><h2>Leitura do teste</h2>
<p>O controle usa 0,30% por entrada, teto de 25% e uma posição. Cada nova posição exige um novo sinal e divide o limite de exposição. A segunda posição tem seu próprio limite de risco. Os dois perfis de 2025 foram selecionados entre as 40 combinações antes da simulação de 2026. A relação lucro / DD usa o resultado menos favorável dos dois cenários de custo em 2025.</p>
<p>O lucro já desconta spread, derrapagem, comissão e swap estimado. No cenário alto, o spread mínimo é US$ 25 por BTC, a derrapagem a mercado é US$ 2 por BTC e a comissão é US$ 6 por lote completo. O drawdown considera posições abertas, fechamentos e execuções, sem resolução de ticks. Excluir horários afetados por lacunas é uma verificação retrospectiva. Estes períodos já foram estudados antes.</p></footer></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id), Y=['2025','2026'], C=['base','stress'];
const fmt=(v,n=2)=>v.toLocaleString('pt-BR',{minimumFractionDigits:n,maximumFractionDigits:n});
const pct=v=>fmt(v)+'%',tr=v=>'<tr>'+v+'</tr>',td=v=>'<td>'+v+'</td>',money=v=>td(fmt(v));
const keys=Object.keys(d.plans).filter(k=>k!=='BASE');
const label=k=>pct(d.plans[k].risk*100)+' / '+Math.round(d.plans[k].limit*100)+'% / '+d.plans[k].slots;
let current=d.selection.recovery;
function draw(){
 const year=$('year').value,cost=$('cost').value,metric=$('metric').value,clean=$('gaps').value==='clean';
 const raw=(k,y=year,c=cost)=>d[y].metrics[k+'/'+c];
 const row=(k,y=year,c=cost)=>clean?raw(k,y,c).clean:raw(k,y,c);
 const value=k=>metric==='factor'?row(k).net/row(k).dd:row(k)[metric];
 const values=keys.map(value),min=Math.min(...values),max=Math.max(...values);
 const ordered=(a,b)=>value(b)-value(a);
 const first=keys.slice().sort(ordered)[['cost','dd'].includes(metric)?keys.length-1:0];
 const number=v=>fmt(v,metric==='n'?0:2);
 $('hint').textContent='Linhas indicam risco por entrada. Colunas indicam o teto compartilhado. '+(metric==='n'?'Verde indica mais operações.':'Verde indica o valor mais favorável da métrica.')+' As duas tabelas usam a mesma escala. Escolha uma célula para ver os detalhes.';
 for(const slots of [1,2]){
  let html='<thead><tr><th>Risco</th><th>25%</th><th>50%</th><th>75%</th><th>100%</th></tr></thead><tbody>';
  for(const r of [50,75,100,150,200]){
   let cells=td(pct(r/100));
   for(const e of [25,50,75,100]){
    const k='R'+r+'E'+e+'P'+slots;
    const rank=max===min ? 0.5 : (value(k)-min)/(max-min);
    const t=['cost','dd'].includes(metric)?1-rank:rank;
    cells+=td('<button data-key="'+k+'" aria-label="'+label(k)+' · '+number(value(k))+'" aria-pressed="'+(k===current)+'" style="background:hsl('+(6+158*t)+' 45% '+(20+6*t)+'%)">'+number(value(k))+'</button>');
   }
   html+=tr(cells);
  }
  $(slots===1?'one':'two').innerHTML=html+'</tbody>';
 }
 const k=current,other=k.slice(0,-1)+(d.plans[k].slots===1?'2':'1');
 const one=row(k.slice(0,-1)+'1'),two=row(k.slice(0,-1)+'2');
 $('chosen').innerHTML='<strong>'+label(k)+'</strong> · Risco / teto / posições. Para esse risco e teto, passar de uma para duas posições muda o lucro em US$ '+fmt(two.net-one.net)+' e o drawdown em US$ '+fmt(two.dd-one.dd)+'.';
 const selected=[['Referência','BASE'],['Maior lucro sob estresse em 2025',d.selection.profit],['Melhor relação em 2025',d.selection.recovery],['Destaque da métrica',first],['Sua seleção',k],['Outra quantidade de posições',other]];
 $('comparison').innerHTML=selected.map(([title,name])=>{
  const r=row(name),p=d.plans[name];
  return tr(td(title)+td(pct(100*p.risk))+td(pct(100*p.limit))+td(p.slots)+td(r.n)+money(r.cost)+money(r.net)+money(r.dd)+td(pct(r.dd_pct))+money(r.net/r.dd));
 }).join('');
 let total='',detail='';
 for(const y of Y){
  for(const c of C){
   const v=row(k,y,c);
   total+=tr(td(y)+td(c==='base'?'Base':'Altos')+td(v.n)+money(v.cost)+money(v.net)+td(pct(v.net/100))+money(v.dd)+td(pct(v.dd_pct))+money(v.net-row('BASE',y,c).net));
  }
  const s=raw(k,y);
  detail+=tr(td(y+(cost==='base'?' · Base':' · Altos'))+td(fmt(s.avg_risk,3)+'%')+td(pct(s.avg_exposure))+td(pct(s.max_exposure))+td(s.overlaps)+td(s.opposite)+td(s.no_room)+td(s.gaps));
 }
 $('years').innerHTML=total;$('detail').innerHTML=detail;
}
for(const id of ['one','two']) $(id).onclick=e=>{if(e.target.dataset.key){current=e.target.dataset.key;draw()}};
for(const id of ['profit','recovery']) $(id).onclick=()=>{current=d.selection[id];draw()};
for(const id of ['year','cost','metric','gaps']) $(id).onchange=draw;
draw();
</script></html>"""


if __name__ == '__main__':
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    Path(sys.argv[2]).write_text(PAGE.replace('__DATA__', json.dumps(data,allow_nan=False)),encoding='utf8')
