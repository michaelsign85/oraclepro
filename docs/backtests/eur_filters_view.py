"""Render the public metrics only, without market data or individual orders."""
from pathlib import Path
import json
import sys

PAGE="""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>EURUSD · Filtros e alvos</title>
<style>
*{box-sizing:border-box}body{background:#0a1424;color:#edf4ff;font:15px/1.5 system-ui,sans-serif;max-width:1160px;margin:auto;padding:3vw}header{color:#82d5ff;letter-spacing:.15em;font-size:12px;font-weight:700}
h1{margin:12px 0 6px;font-size:clamp(24px,4vw,42px);line-height:1.12;letter-spacing:-.04em}h2{font-size:19px;margin:0 0 10px}small,p{color:#bed0e8}
section{background:#112138;border:1px solid #304461;border-radius:14px;padding:16px;margin:14px 0}
select{background:#183050;color:inherit;padding:8px 11px;border:1px solid #3e5777;border-radius:7px;font:inherit;margin:5px 13px 8px 4px}
article{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}td,th{text-align:right;padding:9px;border-bottom:1px solid #293e59}td:first-child,th:first-child{text-align:left}th{font-size:12px;color:#a5bcdc}.up{color:#64ebc1}.down{color:#ff9b95}
tbody tr:hover{background:#213b5b}tr.group td{border-top:2px solid #557293}
#months{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin-top:10px}
#months div{background:#0b192c;border-radius:10px;padding:12px}b{display:block;font-size:21px}
</style>
<header>ORACLE PRO &nbsp; / &nbsp; DERIV DEMO &nbsp; / &nbsp; 15 DEZ 2026</header>
<h1>EURUSD · Filtros e alvos</h1>
<p>Reteste M15 com confirmação M1 · 0,10 lote · stop estrutural · sem IA · US$ líquidos</p>
<label>Custos <select id="cost"><option value="quotes">Calibrados</option><option value="stress">Altos</option></select></label>
<label>Saída <select id="exit"><option value="">Stop ou alvo</option><option value="-cap">Até 60 min</option></select></label>
<section><h2>Comparação das 12 combinações</h2>
<label>Janela <select id="window"><option value="full">Setembro a dezembro</option><option value="recent">Novembro e dezembro</option><option value="without_nov">Setembro a dezembro sem novembro</option><option value="aug_dec">Agosto a dezembro</option><option value="aug">Agosto</option><option value="sep">Setembro</option><option value="oct">Outubro</option><option value="nov">Novembro</option><option value="dec">Dezembro</option></select></label>
<article><table><thead><tr><th>Filtro</th><th>Alvo</th><th>Entradas</th><th>Acertos</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>Sem o melhor trade</th><th>Soma em R</th></tr></thead><tbody id="matrix"></tbody></table></article>
<p id="note"></p><small>DD é a maior queda do patrimônio desde um pico. R é a distância ao stop inicial convertida em dólares. A soma em R normaliza o resultado de cada negócio pelo seu risco. O cálculo sem o melhor trade remove a maior contribuição da lista, sem repetir o replay.</small></section>
<section><h2>Resultado por mês</h2>
<label>Filtro <select id="filter"><option value="adx">ADX 25</option><option value="base">Sem filtro</option><option value="atr">ATR</option><option value="h1">Tendência H1</option><option value="adx24">ADX 24</option><option value="adx26">ADX 26</option></select></label>
<label>Alvo <select id="rr"><option value="2.5">2,5 R</option><option value="2">2 R</option><option value="1.5">1,5 R</option></select></label>
<div id="months"></div>
<p id="compare"></p></section>
<section><h2>Por que novembro se destacou?</h2>
<p>Referência fixa sem filtro a 2R, custos calibrados, sem limite de tempo. Em novembro, 12 das 22 entradas foram vencedoras. Nos demais períodos desde setembro, foram 9 de 50. Quatro vendas de 10 a 13 de novembro atravessaram o rollover e somaram US$ 141,34 dos US$ 183,94 líquidos do mês.</p>
<p>Os filtros são independentes. ADX de 14 períodos precisa alcançar 25. ATR de 14 períodos deve superar a mediana das 1.920 barras M15 anteriores. A tendência H1 exige alinhamento e inclinação das médias conforme o motor. Os limites 24 e 26 servem para verificar sensibilidade.</p>
<small>Janelas de 2026 em UTC. Agosto começa no dia 3. Outubro termina dia 30 às 20h45. Novembro começa dia 2 e dezembro termina dia 14. Valores simulados com custos já descontados. O cenário alto amplia o spread em 50%, acrescenta dois pontos de derrapagem por ordem a mercado e US$ 6 por lote de ida e volta.</small></section>
<script>
const db=DATA_HERE,$=id=>document.getElementById(id);
const fmt=n=>n==null?'—':n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const amt=v=>'<span class="'+(v>0?'up':v<0?'down':'')+'">'+fmt(v)+'</span>';
const names={base:'Sem filtro',adx:'ADX 25',atr:'ATR',h1:'Tendência H1'};
function draw(){
 const d=db[$('cost').value],suffix=$('exit').value,g=$('window').value;
 let body='';
 for(const rr of ['1.5','2','2.5'])for(const [f,label] of Object.entries(names)){
   const t=d[g][f+'-'+rr+suffix];
   body+='<tr class="'+(f==='base'?'group':'')+'"><td>'+label+'</td><td>'+rr.replace('.',',')+' R</td><td>'+t.n+'</td>'+
    (t.n?[t.wins,fmt(t.cost),amt(t.net),fmt(t.dd),amt(t.without_best),amt(t.net_R)].map(v=>'<td>'+v+'</td>').join(''):'<td colspan="6">Sem entradas</td>')+'</tr>';
 }
 $('matrix').innerHTML=body;
 $('note').textContent=suffix?'A saída ocorre na primeira cotação disponível após uma hora se o stop ou o alvo ainda não tiver sido atingido. As duas últimas métricas são exclusivas do teste sem limite de tempo.':'O cenário principal mantém stop e alvo fixos até a saída ou o fim da janela mensal.';
 const key=$('filter').value+'-'+$('rr').value+suffix;
 $('months').innerHTML=Object.entries({aug:'Agosto',sep:'Setembro',oct:'Outubro',nov:'Novembro',dec:'Dezembro'}).map(([m,label])=>{
    const t=d[m][key];return '<div>'+label+'<b>'+(t.n?amt(t.net):'—')+'</b><small>'+t.n+' entradas · DD '+fmt(t.dd)+'</small></div>'
 }).join('');
 $('compare').innerHTML='Setembro a dezembro '+amt(d.full[key].net)+' &nbsp; · &nbsp; Sem novembro '+amt(d.without_nov[key].net);
}
for(const id of ['window','cost','exit','filter','rr'])$(id).onchange=draw;
draw();
</script></html>"""


if __name__=='__main__':
    data=json.loads(Path(__file__).with_name('eurusd-filtros-2026.json').read_text(encoding='utf8'))
    raw=json.dumps(data['results'],allow_nan=False,separators=(',',':'))
    Path(sys.argv[1]).write_text(PAGE.replace('DATA_HERE',raw),encoding='utf8')
