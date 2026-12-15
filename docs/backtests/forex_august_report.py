"""Build a self-contained, offline report using daily samples of each equity curve."""
import json
import pandas as pd
import numpy as np
from forex_august_summary import PAIRS, VARIANTS, ROOT


def render():
    data=json.loads((ROOT/'metrics.json').read_text())
    for key in VARIANTS:
        paths={}
        for pair in PAIRS:
            a=np.load(ROOT/f'{key}-{pair}.npy')
            paths[pair]=pd.Series(a[:,1],index=pd.to_datetime(a[:,0]-1,unit='s',utc=True))
        days=pd.concat(paths,axis=1).sort_index().ffill().fillna(0).resample('D').last().ffill()
        days['total']=days.sum(axis=1)
        for pair in (*PAIRS,'total'):
            line=[0]+days[pair].round(2).tolist()
            line[-1]=data[key][pair]['net']
            data[key][pair]['curve']=line
    return HTML.replace('DATA_HERE',json.dumps(data,ensure_ascii=False,allow_nan=False))


HTML="""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Oracle Pro · Forex em agosto de 2026</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;background:#0d1422;color:#edf2fa;margin:auto;padding:4vw;max-width:1100px}
h1{font-size:clamp(28px,4vw,46px);line-height:1.15;margin:.35em 0}h2{font-size:20px;margin:0 0 12px}
p,small,summary{color:#b6c5d8}header{color:#67dfcf;font-size:13px;font-weight:bold;letter-spacing:.12em}
section,details{background:#141f31;border:1px solid #2b394d;border-radius:12px;padding:18px;margin-top:18px}
select{color:#f7f9ff;background:#1b2941;padding:9px;font-size:16px;border:1px solid #51627e;border-radius:7px}
label{display:inline-block;margin:6px 16px 6px 0}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
th,td{border-bottom:1px solid #36435a;padding:11px 9px;text-align:right}th{font-size:13px;color:#c4d2e4}td:first-child,th:first-child{text-align:left}
svg{width:100%;min-width:550px}article{overflow-x:auto}summary{cursor:pointer}b{color:#fbfcff}
</style><header>ORACLE PRO &nbsp; / &nbsp; DERIV DEMO</header><h1>Forex em agosto de 2026</h1>
<p>De 3 a 31 de agosto, em UTC. Resultados simulados em dólares com saldo inicial de US$ 10.000.</p>
<label>Mercado &nbsp;<select id="pair"><option value="total">Carteira Forex</option><option>EURUSD</option><option>GBPUSD</option><option>USDJPY</option></select></label>
<label>Custos &nbsp;<select id="cost"><option value="quotes">Calibrados pela demo</option><option value="stress">Estresse</option></select></label>
<section><h2>Resultado líquido acumulado</h2><div id="legend"></div><article id="graph"></article>
<small>Fechamento de cada dia, com posições abertas marcadas a mercado. O drawdown usa a curva por minuto.</small></section>
<section><h2>Comparação das estratégias</h2><article><table><thead><tr><th>Estratégia</th><th>Operações</th><th>Custos</th><th>Líquido</th><th>Por operação</th><th>Drawdown máx.</th></tr></thead><tbody id="rows"></tbody></table></article>
<p id="notes"></p></section>
<details open><summary>Como interpretar</summary>
<p><b>Atual</b> aproxima o sinal em formação pelo primeiro preço da vela. <b>Velas fechadas</b> isola a mudança de horário. <b>Combinada</b> usa velas fechadas, veto da rede quando contrária à entrada e spread de até 20% da distância ao stop. EURUSD e GBPUSD compartilham uma posição por direção. O USDJPY também utiliza XGBoost para avaliar saídas em prejuízo.</p>
<p>Os custos incluem o spread estimado nas duas pontas, derrapagem e comissão, descontando o swap recebido. Já estão refletidos no líquido. O estresse amplia o spread calibrado em 50%, arredonda para fora e adiciona dois pontos de derrapagem por execução a mercado e US$ 6 por lote de ida e volta.</p>
<p>A simulação usa a sequência de ticks para stops e alvos. A gestão é reavaliada por minuto. A execução ao vivo pode divergir. O modelo de saída treinou em junho e julho e os custos foram calibrados com amostras de dezembro. Não houve alteração na VPS.</p></details>
<script>
const data=DATA_HERE;
const get=id=>document.getElementById(id), money=n=>n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
function draw(){
const p=get('pair').value,c=get('cost').value;
const series=[['current','Atual','#ffb26a'],['closed','Velas fechadas','#a5bfff'],['combined','Combinada','#5de1c6']].filter(([id])=>data[id+'-'+c]).map(([id,label,color])=>({...data[id+'-'+c][p],label,color}));
const values=series.flatMap(s=>s.curve),top=Math.max(...values,0),bottom=Math.min(...values,0),y=v=>20+225*(top-v)/(top-bottom||1),x=i=>73+718*i/29;
let graph='<svg viewBox="0 0 810 286" role="img" aria-label="Evolução líquida por dia">';
for(let i=0;i<=5;i++){let v=top+(bottom-top)*i/5;graph+='<path stroke="#36435a" d="M73 '+y(v)+' H791"/><text fill="#b6c5d8" text-anchor="end" x="64" y="'+(y(v)+5)+'">'+Math.round(v)+'</text>'}
graph+='<path stroke="#8598b1" stroke-dasharray="5 5" d="M73 '+y(0)+' H791"/>';
for(let i of [1,8,15,22,29])graph+='<text text-anchor="middle" fill="#b6c5d8" x="'+x(i)+'" y="274">'+(i+2)+'/8</text>';
for(let s of series){graph+='<polyline fill="none" stroke="'+s.color+'" stroke-width="2.8" points="'+s.curve.map((v,i)=>x(i)+','+y(v)).join(' ')+'"/>';
s.curve.forEach((v,i)=>{if(i)graph+='<circle fill="'+s.color+'" cx="'+x(i)+'" cy="'+y(v)+'" r="3"><title>'+s.label+' · '+(i+2)+'/8 · US$ '+money(v)+'</title></circle>'})}
get('graph').innerHTML=graph+'</svg>';
get('legend').innerHTML=series.map(s=>'<span style="color:'+s.color+'">● '+s.label+'</span>').join(' &nbsp; ');
get('rows').innerHTML=series.map(s=>'<tr><td style="color:'+s.color+'">'+s.label+'</td><td>'+s.trades+'</td><td>'+money(s.estimated_cost)+'</td><td>'+money(s.net)+'</td><td>'+money(s.net/s.trades)+'</td><td>'+money(s.max_drawdown??s.drawdown)+'</td></tr>').join('');
const d=series.at(-1).net-series[0].net;
get('notes').textContent='A versão combinada variou '+(d>=0?'+':'−')+'US$ '+money(Math.abs(d))+' em relação à atual. '+(c==='stress'?'O teste de estresse compara as duas versões principais.':'');
}
get('pair').onchange=get('cost').onchange=draw;draw();
</script></html>"""

if __name__=='__main__':
    (ROOT/'Forex-Agosto-2026.html').write_text(render(),encoding='utf8')
