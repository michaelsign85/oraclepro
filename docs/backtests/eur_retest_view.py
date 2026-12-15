"""Render the private trade ledger and public summary as a single offline file."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json
import sys

from eur_retest import OUT,FOLD

PAGE="""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Oracle Pro · Reteste EURUSD</title>
<style>
*{box-sizing:border-box}body{background:#0a1220;color:#eff5ff;font:15px/1.5 system-ui,sans-serif;max-width:1160px;padding:3vw;margin:auto}
header{letter-spacing:.16em;color:#80d3ff;font-size:12px;font-weight:bold}h1{font-size:clamp(26px,3.6vw,44px);letter-spacing:-.04em;margin:10px 0 0}h2{font-size:19px;margin:0 0 12px}p,small{color:#b7c7de}
section{background:#111f34;border:1px solid #293f5b;padding:17px;border-radius:16px;margin:12px 0 18px}
select{font:inherit;color:inherit;padding:7px 12px;margin:6px 14px 8px 4px;border-radius:9px;border:1px solid #3c587c;background:#192f4b}
article{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:11px 9px;border-bottom:1px solid #293e5c}th{font-size:12px;color:#a1b7d2}th:first-child,td:first-child{text-align:left}
.active{background:#193556}tbody tr:hover{background:#203b5c}.up{color:#60e7b8}.down{color:#ff928d}
#months{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px;margin:15px 0}
#months div{background:#0d192a;border:1px solid #304461;padding:12px;border-radius:10px}strong{display:block;font-size:21px;letter-spacing:-.02em}
#fills{max-height:450px}#fills th{position:sticky;top:0;background:#111f34}summary{cursor:pointer}
</style>
<header>ORACLE PRO &nbsp; / &nbsp; DERIV DEMO &nbsp; / &nbsp; BACKTEST 2026</header>
<h1>EURUSD · Reteste M15 e confirmação M1</h1>
<p>0,10 lote · stop estrutural · alvo de 2R · resultados simulados em US$</p>
<label>Período <select id="period"><option value="all">2 nov – 14 dez</option><option value="extended">1 set – 14 dez</option><option value="sep">Setembro</option><option value="oct">1–30 out</option><option value="nov">2–30 nov</option><option value="dec">1–14 dez</option></select></label>
<label>Custos <select id="cost"><option value="quotes">Calibrados</option><option value="stress">Altos</option></select></label>
<section><h2>Comparação</h2>
<article><table><thead><tr><th>Estratégia</th><th>Entradas</th><th>Acertos</th><th>Bruto estimado</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>DD M1</th></tr></thead><tbody id="summary"></tbody></table></article>
<p id="note"></p><small>O DD máximo acompanha o patrimônio a cada cotação. O DD M1 usa a última cotação de cada minuto. A simulação de 60 minutos é um controle adicional sem IA.</small></section>
<section><h2>Inspecionar uma estratégia</h2>
<label>Regra <select id="model"></select></label>
<div id="months"></div><p id="stats"></p>
<article id="fills"><table><thead><tr><th>Entrada · Manaus</th><th>Lado</th><th>Preço</th><th>Stop</th><th>Alvo</th><th>Duração</th><th>Saída</th><th>Custos</th><th>Líquido</th></tr></thead><tbody id="ledger"></tbody></table></article></section>
<details><summary>Premissas e limites</summary>
<p>A primeira vela M15 a tocar o nível rompido deve fechar do lado do rompimento em até quatro barras. Uma vela M1 direcional deve fechar além do extremo da anterior em até cinco minutos. Entrada na cotação seguinte, stop um ponto além do extremo do reteste e da confirmação, alvo a duas vezes a distância ao stop. O retorno financeiro pode ficar abaixo de 2R após custos.</p>
<p>O modelo anterior filtra o rompimento. O específico avalia o reteste confirmado. Ambos usam somente treino anterior à janela. Os custos altos incluem spread 50% maior com arredondamento, dois pontos de derrapagem por ordem a mercado e US$ 6 por lote de ida e volta. A calibração usa medidas de dezembro. Posições e limites são reiniciados a cada janela mensal. A série estendida combina os quatro períodos disponíveis, com intervalo entre outubro e novembro.</p></details>
<script>
const {results,orders}=DATA_HERE;
const $=id=>document.getElementById(id),fmt=v=>v.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const names={technical:'Sem IA',existing:'XGBoost de rompimento',retrained:'XGBoost de reteste',cap:'Sem IA · até 60 min',existing_fixed:'Rompimento · sinais fixos',retrained_fixed:'Reteste · sinais fixos'};
const labels={sep:'Setembro',oct:'1–30 de outubro',nov:'2–30 de novembro',dec:'1–14 de dezembro'};
const cash=v=>'<span class="'+(v>0?'up':v<0?'down':'')+'">'+fmt(v)+'</span>';
function draw(){
 const c=$('cost').value,w=$('period').value,d=results[c],key=$('model').value||'technical';
 const keys=Object.keys(d),rule=d[key]?key:'technical',s=d[rule][w];
 $('model').innerHTML=keys.map(k=>'<option value="'+k+'">'+names[k]+'</option>').join('');
 $('model').value=rule;
 $('summary').innerHTML=keys.map(k=>{
   const t=d[k][w];return '<tr class="'+(rule===k?'active':'')+'"><td>'+names[k]+'</td><td>'+t.n+'</td>'+
   (t.n?[t.wins,fmt(t.gross),fmt(t.cost),cash(t.net),fmt(t.dd),fmt(t.dd_m1)].map(v=>'<td>'+v+'</td>').join(''):'<td colspan="6">Sem operações</td>')+'</tr>';
 }).join('');
 $('note').textContent=c==='quotes'?'Os custos já estão descontados no líquido. O bruto repõe os custos estimados das operações executadas.':'Os modelos recalculam a seleção com custos altos. As linhas de sinais fixos preservam a seleção calibrada e reaplicam as condições de execução.';
 const months=w==='extended'?Object.keys(labels):w==='all'?['nov','dec']:[w];
 $('months').innerHTML=months.map(m=>{const t=d[rule][m];return '<div>'+labels[m]+'<strong>'+(t.n?cash(t.net):'—')+'</strong><small>'+t.n+' operações</small></div>'}).join('');
 const rows=months.flatMap(m=>orders[c][rule][m]);
 $('stats').textContent=s.n?'Duração mediana de '+fmt(s.median_minutes)+' min · Spread '+fmt(s.spread_cost)+' · Derrapagem '+fmt(s.slippage)+' · Comissão '+fmt(s.commission)+' · Swap '+fmt(s.swap):'Sem operações para esta seleção.';
 $('ledger').innerHTML=rows.map(r=>'<tr>'+r.map((v,i)=>'<td>'+(i===8?cash(v):i===7?fmt(v):v)+'</td>').join('')+'</tr>').join('');
}
for(const id of ['model','cost','period'])$(id).onchange=draw;
draw();
</script></html>"""


def ledger(cost,arm,month):
    rows=json.loads((OUT/f'fills-{month}-{cost}-{arm}.json').read_text())
    local=timezone(timedelta(hours=-4))
    for r in rows:
        duration=round((r['exit_ms']-r['entry_ms'])/60000)
        yield [datetime.fromtimestamp(r['entry_ms']/1000,local).strftime('%d/%m %H:%M'),
               'Compra' if r['side']==1 else 'Venda',
               *(f"{r[k]:.5f}" for k in ('entry','sl','tp')),
               f'{duration//60}h{duration%60:02d}',r['reason'],
               round(r['spread_cost']+r['commission']+r['slippage']-r['swap'],2),round(r['net'],2)]


if __name__=='__main__':
    data=json.loads(Path(__file__).with_name('eurusd-reteste-2026.json').read_text(encoding='utf8'))
    orders={c:{arm:{m:list(ledger(c,arm,m)) for m in FOLD} for arm in scenarios}
            for c,scenarios in data['results'].items()}
    payload=json.dumps(dict(orders=orders,results=data['results']),allow_nan=False)
    Path(sys.argv[1]).write_text(PAGE.replace('DATA_HERE',payload),encoding='utf8')
