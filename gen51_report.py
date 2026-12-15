"""Build the local comparison from an audited QuantLab 5.1 report."""
from pathlib import Path
import json
import sys

from gen51_audit import verify

HTML = """<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>BTCUSD · QuantLab 5.1</title>
<style>
*{box-sizing:border-box}body{background:#0a1320;color:#ecf3ff;font:15px/1.55 system-ui;margin:0}
main{max-width:1200px;margin:auto;padding:30px 3%}small{color:#6edbc8;letter-spacing:.14em;font-weight:700}
h1,h2{letter-spacing:-.025em;margin:6px 0}h1{font-size:clamp(26px,4vw,40px)}h2{font-size:20px;margin-top:22px}
p,label{color:#b5c6de;margin:4px 0 12px}header,.box,article{background:#121f33;border:1px solid #2b3b53;border-radius:12px}
header,.flex{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}header,article{padding:14px}
article,label{flex:1;min-width:162px;font-size:13px;color:#b7c8e0}label{margin:0}
select{font:inherit;font-size:14px;display:block;margin-top:4px;width:100%;border-radius:6px;padding:9px;background:#0b1626;border:1px solid #425771;color:white}
.box{overflow:auto;margin:12px 0}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px;white-space:nowrap;text-align:right}
th,td{border-bottom:1px solid #2a3a50;padding:9px}th{color:#a7c5ef}tr>*:first-child{position:sticky;left:0;text-align:left;background:#132138}
tr:hover td{background:#213954}.pos{color:#75e3bc}.neg{color:#ff9d93}b{display:block;color:white;font-size:22px}
.bar{background:#263751;width:100%;height:5px;margin-top:8px}.bar div{background:#ecba70;height:5px}
footer{font-size:14px;margin-top:24px;border-top:1px solid #304158;padding-top:10px}
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.1 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Quanto custa esperar?</h1>
<p id="choice"></p>
<header>
<label>Janela<select id="stage"><option value="test">2026 até 14/dez</option><option value="validation">2025 · validação</option></select></label>
<label>Estratégia<select id="family"><option value="BREAKOUT">Rompimento</option><option value="REVERSION">Reversão</option><option value="TREND_4H">Tendência H4</option></select></label>
<label>Direção<select id="side"><option value="SELL">Só vendas</option><option value="BUY">Só compras</option><option value="BOTH">Ambos</option></select></label>
<label>Custos<select id="cost"><option value="base">Base estimada</option><option value="stress">Estresse</option></select></label>
<label>Filtro de IA<select id="mode"><option value="">Ganho previsto ≥ US$ 1</option><option value="_R80">Ranking · diagnóstico</option></select></label>
</header>
<h2>Swap pago pela técnica pura</h2><div id="cards" class="flex"></div>
<h2>Prazo máximo e modelos</h2>
<p id="modeText"></p>
<div class="box"><table><thead><tr><th>Modelo</th><th>Limite</th><th>Operações</th><th>Com swap</th><th>Swap pago</th><th>Custo total</th><th>Líquido</th><th>DD máx.</th><th>DD %</th><th>P5</th></tr></thead><tbody id="grid"></tbody></table></div>
<p>Valores em US$. Cada linha começa com US$ 10 mil. O líquido inclui os custos. DD acompanha o patrimônio com posições abertas e fechadas. P5 é o percentil 5 do líquido em 10 mil reamostragens de blocos de dois dias. Traço indica ausência de operações.</p>
<h2>Comparação das direções</h2>
<p>O prazo nesta tabela é independente do quadro acima. As direções são simuladas em carteiras separadas.</p>
<label>Prazo máximo<select id="hours" style="max-width:200px"><option>4</option><option>12</option><option>24</option><option selected>48</option></select></label>
<div class="box"><table><thead><tr><th>Modelo</th><th>Direção</th><th>Operações</th><th>Acertos</th><th>Spread</th><th>Comissão</th><th>Derrapagem</th><th>Swap pago</th><th>Líquido</th><th>DD máx.</th></tr></thead><tbody id="sides"></tbody></table></div>
<footer><p>Modelos independentes de compra e venda. Treino em 2022–2023, calibração em 2024, escolha em 2025 e teste posterior em 2026. Sinais H1, execução H1 em 2025 e M15 em 2026. A duração máxima inclui o tempo desde a entrada. Stop e alvo podem encerrar antes.</p>
<p>Spread da vela anterior e swap estimado com a taxa exportada. No estresse, spread mínimo de US$ 25 por BTC, derrapagem de US$ 2 por BTC a mercado e comissão de US$ 6 por lote completo. Estudo local sem conexão com o MT5.</p></footer></main>
<script>
const d=__JSON__, $=id=>document.getElementById(id), fmt=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const td=x=>'<td>'+x+'</td>',num=x=>td(fmt(x)),net=x=>'<td class="'+(x>0?'pos':x<0?'neg':'')+'">'+fmt(x)+'</td>';
function draw(){
 const mode=$('mode').value, stages=d[$('stage').value];
 const names={CONTROL:'Técnica pura',GB:'Gradient Boosting',XGB:'XGBoost'};
 const get=(h,m,s=$('side').value)=>stages[[h,$('family').value,s,m+(m==='CONTROL'?'':mode),$('cost').value].join('/')];
 const hrs=[4,12,24,48], costs=hrs.map(h=>-get(h,'CONTROL').swap);
 $('choice').textContent='Decisão congelada em 2025 · '+(d.choice==='CASH'?'Ficar fora do mercado':d.choice)+'. As simulações abaixo incluem alternativas rejeitadas.';
 $('cards').innerHTML=hrs.map((h,i)=>'<article>Até '+h+' horas<b>US$ '+fmt(costs[i])+'</b>'+get(h,'CONTROL').overnight+' operações com swap<div class="bar"><div style="width:'+100*costs[i]/Math.max(.01,...costs)+'%"></div></div></article>').join('');
 $('modeText').textContent=mode?'Diagnóstico sem aprovação para execução. Cada modelo filtra pelo percentil 80 de sua nota bruta em 2024, mesmo com retorno previsto negativo.':'A IA permite entradas apenas com previsão calibrada de pelo menos US$ 1 líquido sob estresse.';
 let grid='',sides='';
 for(const h of hrs)for(const [m,n] of Object.entries(names)){
  const t=get(h,m);
  grid+='<tr>'+td(n)+td(h+' h')+td(t.n)+(t.n?td(t.overnight)+num(-t.swap)+num(t.cost)+net(t.net)+num(t.dd)+td(fmt(t.dd_pct)+'%')+num(t.p05):td('—').repeat(7))+'</tr>';
 }
 for(const [s,side] of Object.entries({BUY:'Compras',SELL:'Vendas',BOTH:'Ambos'}))for(const [m,n] of Object.entries(names)){
  const t=get($('hours').value,m,s);
  sides+='<tr>'+td(n)+td(side)+td(t.n)+(t.n?td(fmt(t.wins*100/t.n)+'%')+num(t.spread)+num(t.commission)+num(t.slippage)+num(-t.swap)+net(t.net)+num(t.dd):td('—').repeat(7))+'</tr>';
 }
 $('grid').innerHTML=grid;$('sides').innerHTML=sides;
}
for(const id of ['stage','family','side','cost','mode','hours'])$(id).onchange=draw;draw();
</script></html>"""


def render(data, target):
    target.write_text(HTML.replace('__JSON__',json.dumps(data,allow_nan=False)),encoding='utf8')


if __name__=='__main__':
    path = Path(sys.argv[1])
    if path.is_dir():
        render(verify(path),path/'report.html')
    else:
        render(json.loads(path.read_text(encoding='utf8')),Path(sys.argv[2]))
