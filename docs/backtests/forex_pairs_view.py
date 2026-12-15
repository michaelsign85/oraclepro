"""Build an offline interactive comparison using the published aggregate file."""
import json
from pathlib import Path
import sys

PAGE="""<!doctype html>
<html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle Pro · Forex por par</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1160px;padding:4vw 3vw;color:#eaf2ff;background:#0a111d;font:15px/1.45 system-ui,sans-serif}
h1{font-size:clamp(27px,4vw,44px);letter-spacing:-.04em;line-height:1.1;margin:14px 0 8px}
header{color:#81d6fb;font-size:12px;font-weight:700;letter-spacing:.15em}p,small,summary{color:#b2c4de}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:24px 0 16px}
button,select{font:inherit;color:#deebff;background:#132139;border:1px solid #344a64;padding:9px 14px;border-radius:8px;cursor:pointer}
button[aria-pressed=true]{color:#0b1521;background:#88deff;font-weight:700}
label{display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap;margin:0 15px 12px 0}
section{margin:14px 0;background:#101e31;border:1px solid #2b3c56;border-radius:14px;padding:16px}
article{overflow-x:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{padding:12px 10px;text-align:right;border-bottom:1px solid #273951;font-size:14px}
th{color:#a3bbd9;font-size:12px}td:first-child,th:first-child{text-align:left}
td:first-child{font-weight:600}td.bar{min-width:140px;width:22%}
.track{height:14px;position:relative;background:linear-gradient(90deg,transparent 49.7%,#63758d 49.7%,#63758d 50.3%,transparent 50.3%)}
i{position:absolute;top:3px;height:8px;border-radius:2px}
.up{color:#66ebc0}.down{color:#ff958a}.quiet{color:#98abc7}h2{font-size:18px;margin:2px 0 12px}
#note{margin-bottom:4px}summary{cursor:pointer}details{margin-top:22px}
</style>
<header>ORACLE PRO &nbsp; / &nbsp; DERIV DEMO &nbsp; / &nbsp; 15 DEZ 2026</header>
<h1>Forex por par</h1>
<p>Simulação histórica · 0,10 lote · valores em US$ após custos</p>
<nav aria-label="Mercado"><button>EURUSD</button><button>GBPUSD</button><button>USDJPY</button><button>Carteira</button></nav>
<label>Período <select id="period"><option value="all">2 nov – 14 dez</option><option value="oct">1–30 out</option><option value="nov">2–30 nov</option><option value="dec">1–14 dez</option></select></label>
<label>Custos <select id="cost"><option value="quotes">Calibrados</option><option value="stress">Altos</option></select></label>
<section aria-live="polite"><h2 id="heading"></h2><article><table>
<thead><tr><th>Modelo e regra</th><th>Ordens</th><th>Acertos</th><th>Custos</th><th></th><th>Líquido</th><th>DD máx.</th><th>Sem o melhor dia</th></tr></thead>
<tbody id="rows"></tbody></table></article>
<p id="note"></p><small>As barras partem do zero central e usam a escala da seleção. Traço indica ausência de operações. DD é a maior queda do patrimônio desde um pico anterior.</small></section>
<details open><summary>Como interpretar as regras</summary>
<p>O modelo compartilhado usa os três pares. O individual aprende só com o próprio par. Ambos escolhem entre rompimento, reversão, pullback e ficar de fora. “Margem” exige que a previsão antes dos custos supere o dobro do custo previsto. As três linhas de estratégia isolada restringem as escolhas do modelo individual.</p>
<p>Na combinação de outubro, o EURUSD usa pullback, o GBPUSD usa reversão e o USDJPY fica de fora. A combinação foi escolhida em outubro e avaliada nos dois períodos seguintes. Nenhum dos três passou no teste de dez entradas com lucro sem o melhor dia.</p>
<p>Entradas M15 para euro e libra e M5 para iene. O custo alto aumenta o spread em 50%, adiciona dois pontos por ordem a mercado e US$ 6 por lote de ida e volta. O cenário pode mudar as entradas. O DD considera marcação por minuto. Cada linha é uma simulação distinta.</p></details>
<script>
const data=DATA_HERE;
const $=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString('pt-BR',{maximumFractionDigits:2,minimumFractionDigits:2});
const names={router:'Compartilhado',reserve:'Compartilhado + margem',individual:'Individual',margin:'Individual + margem',breakout:'Rompimento',reversal:'Reversão',pullback:'Pullback',frozen:'Combinação de outubro'};
const buttons=[...document.querySelectorAll('button')];
let pair='EURUSD';
function draw(){
 const period=$('period').value,market=pair==='Carteira'?'total':pair;
 const entries=Object.entries(data[$('cost').value]).filter(([,m])=>m[period]).map(([id,m])=>[names[id],m[period][market]]);
 const scale=Math.max(1,...entries.map(([,s])=>Math.abs(s.net)));
 $('heading').textContent=pair+' · '+$('period').selectedOptions[0].textContent;
 buttons.forEach(b=>b.setAttribute('aria-pressed',b.textContent===pair));
 $('rows').innerHTML=entries.map(([name,s])=>{
   if(!s.trades)return '<tr class="quiet"><td>'+name+'</td><td>0</td><td colspan="6">—</td></tr>';
   const v=s.net,w=50*Math.abs(v)/scale,cls=v<0?'down':v>0?'up':'quiet';
   return '<tr><td>'+name+'</td><td>'+s.trades+'</td><td>'+s.wins+'</td><td>'+fmt(s.cost)+'</td><td class="bar"><div class="track"><i class="'+cls+'" style="background:currentColor;left:'+(v<0?50-w:50)+'%;width:'+w+'%"></i></div></td><td class="'+cls+'"><b>'+fmt(v)+'</b></td><td>'+fmt(s.dd)+'</td><td>'+fmt(s.without_best_day)+'</td></tr>';
 }).join('');
 const n=entries.filter(([,s])=>s.trades>0).length,positive=entries.filter(([,s])=>s.net>0).length;
 $('note').textContent=n?positive+' de '+n+' variantes com operações terminaram em lucro.':'Nenhuma entrada neste cenário.';
}
buttons.forEach(b=>b.onclick=()=>{pair=b.textContent;draw()});
$('period').onchange=$('cost').onchange=draw;
draw();
</script></html>"""

if __name__=='__main__':
    report=json.loads(Path(__file__).with_name('forex-pares-2026.json').read_text(encoding='utf8'))
    payload=json.dumps(report['results'],allow_nan=False,separators=(',',':'))
    Path(sys.argv[1]).write_text(PAGE.replace('DATA_HERE',payload),encoding='utf8')
