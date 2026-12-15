"""Local Gen 5 dashboard. Reads only the local simulation ledgers and summary."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from gen5_audit import verify

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>QuantLab · BTCUSD Deriv</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0c1421;color:#eef4ff;font:15px/1.55 system-ui,sans-serif}
main{max-width:1150px;margin:28px auto;padding:0 22px}small{color:#67dec4;font-weight:700;letter-spacing:.15em}
h1{font-size:clamp(26px,4vw,40px);margin:5px 0;letter-spacing:-.04em}h2{font-size:19px;margin:18px 0 6px}
p{color:#b6c9df;margin:6px 0 15px}.box,header{border:1px solid #283950;background:#132136;border-radius:12px;margin:12px 0;overflow:auto}
header{display:flex;gap:14px;padding:14px;flex-wrap:wrap}label{flex:1;min-width:190px;color:#b6c9df;font-size:13px}
select{width:100%;padding:8px;font:inherit;font-size:15px;margin-top:4px;background:#091322;color:white;border:1px solid #425c7d;border-radius:6px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap;font-size:14px}
td,th{border-bottom:1px solid #283950;padding:9px}th{color:#b8c9e0}tr>*:first-child{text-align:left;position:sticky;left:0;background:#132136}
tr:hover td{background:#203552}.pos{color:#70e8c0}.neg{color:#ff9e95}.chart{padding:12px 16px}#figure{min-width:560px}
svg{display:block;width:100%}footer{font-size:14px}strong{color:#f7d696}
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB &nbsp; / &nbsp; GEN 5</small>
<h1>BTCUSD · Compras e vendas</h1>
<p>Simulação histórica com preços da Deriv. Capital de US$ 10.000 por cenário. Todos os resultados em dólares.</p>
<p id="verdict"></p>
<header><label>Janela<select id="stage"><option value="test">2026 até 14/dez · saídas M15</option><option value="hourly">2026 até 14/dez · saídas H1</option><option value="validation">Validação 2025 · saídas H1</option></select></label>
<label>Custos<select id="cost"><option value="base">Base estimada</option><option value="stress">Estresse</option></select></label>
<label>Curva de resultados<select id="rule"><option value="BREAKOUT">Rompimento</option><option value="REVERSION">Reversão</option><option value="TREND_4H">Tendência H4</option></select></label></header>
<h2>Regras técnicas sem filtro de IA</h2>
<div class="box"><table><thead><tr><th>Estratégia</th><th>Lado</th><th>Operações</th><th>Acertos</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>DD %</th><th>P5</th></tr></thead><tbody id="grid"></tbody></table></div>
<p>Cada linha simula uma carteira independente com até uma posição. O líquido já desconta os custos. P5 é o percentil 5 do resultado em 10 mil reamostragens de dias em blocos de dois.</p>
<h2 id="caption"></h2>
<div class="box chart"><div id="figure"></div><div id="labels"></div></div>
<p>Curvas acumuladas das operações encerradas. O drawdown da tabela também considera a posição aberta na abertura e no fechamento das velas e o preço de execução da saída.</p>
<h2>Composição dos custos da estratégia selecionada</h2><div class="box"><table><thead><tr><th>Lado</th><th>Spread</th><th>Derrapagem</th><th>Comissão</th><th>Swap líquido</th><th>Custo total</th></tr></thead><tbody id="fees"></tbody></table></div>
<footer><p>Stop de 2 ATR e alvo de 3 ATR. Risco planejado até 0,3% e exposição até 25%. Os preços de compra são estimados pelo spread anterior. O swap usa a taxa da especificação exportada e horário aproximado. O cenário de estresse é hipotético.</p>
<p>Histórico reutilizado em pesquisa. Sem envio de ordens e sem conexão com a conta.</p></footer></main>
<script>
const data=__DATA__, $=id=>document.getElementById(id);
const nameOf={BREAKOUT:'Rompimento',REVERSION:'Reversão',TREND_4H:'Tendência H4'};
const color={BOTH:'#73baff',BUY:'#70e8c0',SELL:'#ffbc74'}, sideOf={BOTH:'Ambos',BUY:'Compras',SELL:'Vendas'};
const fmt=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
function render(){
 const stage=$('stage').value, cost=$('cost').value, selected=$('rule').value;
 const series={}, all=[0]; let grid='',fees='',ev=0;
 for(const [r,label] of Object.entries(nameOf))for(const [s,side] of Object.entries(sideOf)){
  const a=data[stage][[r,s,'CONTROL',cost].join('/')];
  ev+=data[stage][[r,s,'EV',cost].join('/')].n;
  grid+='<tr><td>'+label+'</td><td>'+side+'</td><td>'+a.n+'</td><td>'+fmt(100*a.wins/a.n)+'%</td><td>'+fmt(a.cost)+'</td><td class="'+(a.net>0?'pos':'neg')+'">'+fmt(a.net)+'</td><td>'+fmt(a.dd)+'</td><td>'+fmt(a.dd_pct)+'%</td><td>'+fmt(a.p05)+'</td></tr>';
  if(r===selected){
   series[s]=a.curve; all.push(...a.curve);
   fees+='<tr><td>'+side+'</td>'+[a.spread,a.slippage,a.commission,a.swap,a.cost].map(x=>'<td>'+fmt(x)+'</td>').join('')+'</tr>';
  }
 }
 $('grid').innerHTML=grid;$('fees').innerHTML=fees;
 $('verdict').innerHTML='<strong>Seleção de 2025 · '+data.choice+'</strong> &nbsp; Operações com filtro de valor esperado nesta janela e cenário de custos · '+ev;
 $('caption').textContent=nameOf[selected]+' · líquido acumulado por dia';
 const lo=Math.min(...all), hi=Math.max(...all), y=v=>20+195*(hi-v)/Math.max(1,hi-lo);
 let svg='<svg viewBox="0 0 960 250" role="img" aria-label="Resultado diário acumulado">';
 for(const v of new Set([hi,0,lo]))svg+='<path stroke="#385273" d="M90 '+y(v)+' H940"/><text fill="#bed0e8" font-size="12" y="'+(y(v)+4)+'" x="4">'+fmt(v)+'</text>';
 for(const [s,ys] of Object.entries(series))svg+='<polyline fill="none" stroke="'+color[s]+'" stroke-width="2" points="'+ys.map((v,i)=>(90+850*i/(ys.length-1))+','+y(v)).join(' ')+'"/>';
 $('figure').innerHTML=svg+'<text x="90" y="240" fill="#b6c9df">Jan</text><text x="906" y="240" fill="#b6c9df">Dez</text></svg>';
 $('labels').innerHTML=Object.keys(color).map(s=>'<span style="color:'+color[s]+'">'+sideOf[s]+' &nbsp; '+fmt(series[s].at(-1))+'</span>').join(' &nbsp; &nbsp; ');
}
for(const id of ['cost','rule','stage'])$(id).onchange=render;render();
</script></html>"""


def build(folder):
    report = verify(folder)
    data = {'choice':report['choice']}
    for stage, prefix in [('test','test'), ('hourly','test-h1'), ('validation','validation')]:
        data[stage] = report[stage]
        trades = json.loads((folder/(prefix+'-trades.json')).read_text())
        validation = stage == 'validation'
        start = int(datetime(2025 if validation else 2026,1,1,tzinfo=timezone.utc).timestamp())
        for key,rows in trades.items():
            curve = [0.]*(366 if validation else 349)
            for row in rows:
                curve[1+(row['close_at']-start)//86400] += row['net']
            for i in range(1,len(curve)):
                curve[i] += curve[i-1]
            assert abs(curve[-1]-data[stage][key]['net'])<.00501
            data[stage][key]['curve'] = [round(x,2) for x in curve]
    (folder/'report.html').write_text(PAGE.replace('__DATA__',json.dumps(data)),encoding='utf8')


if __name__=='__main__':
    build(Path(sys.argv[1]))
