"""Create a portable Gen 5.18 comparison with no network dependencies."""
import json
from pathlib import Path
import sys

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTCUSD · QuantLab 5.18</title>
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

.bar{display:flex;height:22px;align-items:center;background:linear-gradient(90deg,transparent 49.8%,#aebcd4 50%,transparent 50.2%);min-width:110px}.bar i{display:block;border-radius:3px;height:10px}
</style><main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB 5.18 &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · O que resiste ao retreino?</h1>
<p>US$ 10.000 no início de cada período. 2024 a partir de 08/02, 2025 completo e 2026 até 14/12, UTC. Valores líquidos em US$.</p>
<header><label>Período<select id="year"><option>2026</option><option>2025</option><option>2024</option></select></label>
<label>Custo<select id="cost"><option value="base">Referência</option><option value="stress">Alto</option><option value="extreme">Extremo</option></select></label>
<label>Perfil<select id="arm"><option>F</option><option>E</option><option>B</option><option value="SELL">Só SELL</option></select></label></header>
<p id="rule"></p>
<div id="cards" class="cards"></div><p id="story"></p>
<h2>Carteira por período · risco e dependência dos grandes ganhos</h2>
<div class="box"><table><thead><tr><th>Modelo</th><th>BUY / SELL</th><th>BUY líquido</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>10 maiores</th><th>Sem as 10</th><th>Recálculo</th><th>DD recalculado</th></tr></thead><tbody id="table"></tbody></table></div>
<p>“Sem as 10” subtrai os dez maiores ganhos líquidos anuais. “Recálculo” proíbe as dez entradas originais e simula novamente o saldo, o risco, as vagas e as ordens seguintes. Ambos são testes retrospectivos de concentração.</p>
<h2>Janelas de teste · líquido pelo trimestre de saída</h2>
<div class="box"><table><thead><tr><th>Início</th><th>BUY aprovados¹</th><th>Máximo EV</th><th>BUY executados²</th><th>Custos</th><th>Walk-forward</th><th>Congelado</th><th>Variação</th></tr></thead><tbody id="windows"></tbody></table></div>
<p>¹ Sinais do XGBoost com EV de pelo menos US$ 0,75 antes de filtros e lotes. ² Compras da carteira walk-forward fechadas na janela. O modelo de 2025 utilizou 2024 na calibração e foi excluído da comparação naquele ano.</p>
<h2>Perfil selecionado · todos os cenários de custo</h2>
<div class="box"><table><thead><tr><th>Ano · modelo</th><th>Base</th><th>DD</th><th>Alto</th><th>DD</th><th>Extremo</th><th>DD</th></tr></thead><tbody id="all"></tbody></table></div>
<h2>Concentração nos maiores ganhos do período selecionado</h2>
<div class="box"><table><thead><tr><th>Ordem</th><th>Entrada UTC</th><th>Direção</th><th>Retreino</th><th>Entrada UTC</th><th>Direção</th><th>Congelado</th></tr></thead><tbody id="top"></tbody></table></div>
<footer><p>As três candidatas usam breakeven em 0,5R e saída antecipada. B preserva sequências parciais de perdas após um zero. E e F exigem lucro para restaurar o risco após o corte. F só compra em alta volatilidade. Custos extremos são um teste hipotético. Os períodos foram usados em pesquisa anterior. Não houve implantação.</p></footer></main>
<script>
const d=__DATA__, $=k=>document.getElementById(k), f=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}),pct=x=>f(x)+'%';
const tr=v=>'<tr>'+v.map(x=>'<td>'+x+'</td>').join('')+'</tr>',sign=x=>'<span class="'+(x<0?'neg':'pos')+'">'+f(x)+'</span>';
function draw(){
 const [y,c,a]=['year','cost','arm'].map(k=>$(k).value);
 const models=y==='2024'?['wf']:['wf','frozen'],title={wf:'Walk-forward',frozen:'Congelado'};
 const get=(id,arm=a,yr=y,cc=c)=>d[id].history[yr][arm+'/'+cc],arms=['B','E','F','SELL'];
 $('rule').textContent=({base:'Spread histórico defasado, sem comissão.',stress:'Piso de spread US$ 25, derrapagem US$ 2 e comissão US$ 6 por lote completo.',extreme:'Piso de spread US$ 75, derrapagem US$ 6, comissão US$ 18 por lote completo e swap dobrado.'})[c];
 $('cards').innerHTML=models.map((id,j)=>{const z=get(id);return '<article style="--accent:'+(j?'#86baff':'#74e6c2')+'">'+title[id]+' · '+a+'<strong>US$ '+f(z.net)+'</strong>DD '+pct(z.dd_pct)+' · '+z.buy+' compras · '+(z.n-z.buy)+' vendas<p>'+f(z.share_win)+'% dos ganhos das vencedoras vieram das dez maiores.</p></article>'}).join('');
 const wf=get('wf'),old=y==='2024'?null:get('frozen');
 $('story').textContent='Diferença da carteira retreinada frente às vendas isoladas de US$ '+f(wf.net-get('wf','SELL').net)+'. '+(old?'Diferença frente ao modelo congelado de US$ '+f(wf.net-old.net)+'.':'O teste usa somente modelos calibrados antes de cada janela.');
 $('table').innerHTML=models.map(id=>arms.map(i=>{const z=get(id,i);return tr([(i===a?'<b>'+i+'</b>':i)+' · '+title[id],z.buy+' / '+(z.n-z.buy),sign(z.buy_net),f(z.cost),sign(z.net),pct(z.dd_pct),f(z.top10),sign(z.minus10),sign(z.replay_net),pct(z.replay_dd)])}).join('')).join('');
 $('windows').innerHTML=wf.windows.map((w,i)=>{const k=d.scores.find(x=>x.start===w.start);return tr([w.start,k.passed,f(+k.ev_max),w.buy,f(w.cost),sign(w.net),old?sign(old.windows[i].net):'—',old?sign(w.net-old.windows[i].net):'—'])}).join('');
 $('all').innerHTML=['2024','2025','2026'].map(yr=>(yr==='2024'?['wf']:['wf','frozen']).map(id=>tr([yr+' · '+title[id],...['base','stress','extreme'].flatMap(cc=>{const z=get(id,a,yr,cc);return [sign(z.net),pct(z.dd_pct)]})])).join('')).join('');
 const leg=t=>t?[new Date(t.at*1000).toISOString().slice(0,16).replace('T',' '),t.side===1?'BUY':'SELL',f(t.net)]:['—','—','—'];
 $('top').innerHTML=wf.top.map((t,i)=>tr([i+1,...leg(t),...leg(old?old.top[i]:null)])).join('');
}
for(const k of ['year','cost','arm'])$(k).onchange=draw;
draw();
</script></html>"""


if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(PAGE.replace('__DATA__',json.dumps(data,allow_nan=False)),encoding='utf8')
