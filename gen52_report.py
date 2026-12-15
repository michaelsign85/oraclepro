"""Local comparison of QuantLab exits. No network, brokerage or model access."""
import json
from pathlib import Path
import sys

from gen52_audit import verify

PAGE = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gen __VERSION__ · BTCUSD Deriv</title>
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
</style>
<main><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB __VERSION__ &nbsp; / &nbsp; DERIV</small>
<h1>BTCUSD · Gestão da posição</h1>
<p>Compras de tendência H4 com XGBoost e limite de 24 h. Vendas por rompimento técnico com limite de 12 h. Uma posição por vez. Capital inicial de US$ 10 mil.</p>
<header><label>Período e gestão<select id="stage"><option value="test">2026 até 14/dez · M15</option><option value="hourly">2026 até 14/dez · H1</option><option value="validation">2025 · H1</option>__EXTRA__</select></label>
<label>Custos<select id="cost"><option value="base">Base estimada</option><option value="stress">Estresse</option></select></label>
<label>Gráfico<select id="metric"><option value="net">Resultado acumulado</option><option value="dd">Recuo desde o pico diário</option></select></label></header>
<h2>Resultado por saída</h2>__INTRO__
<div class="box"><table><thead><tr><th>Variante</th><th>Operações</th><th>Com ajuste</th><th>Com lacuna</th><th>Custo</th><th>Líquido</th><th>Δ líquido</th><th>DD máximo</th><th>DD %</th><th>P5</th></tr></thead><tbody id="grid"></tbody></table></div>
<p>Valores em dólares. O líquido já inclui custos. A diferença é relativa à saída original. O DD considera também posições abertas. “Com lacuna” conta posições que atravessaram intervalos sem cotação. Não é possível saber se o stop ou o alvo foi atingido nesses intervalos. P5 é o percentil 5 do líquido em 10 mil reamostragens por blocos de dois dias.</p>
__SENSITIVITY__
<h2>Fechamentos diários</h2>
<div class="box chart"><div id="figure"></div><div id="labels"></div></div>
<p>O gráfico acompanha o resultado realizado a cada dia, inclusive parciais. O recuo diário pode ser menor que o drawdown da tabela.</p>
<h2>Contribuição dos dois lados e despesas</h2>
<div class="box"><table><thead><tr><th>Variante</th><th>Compras</th><th>Líquido BUY</th><th>Vendas</th><th>Líquido SELL</th><th>Spread</th><th>Derrapagem</th><th>Comissão</th><th>Swap pago</th></tr></thead><tbody id="fees"></tbody></table></div>
<footer><p>O gatilho é 1R, a distância da entrada ao stop inicial. Breakeven cobre custos estimados acumulados. Trailing segue a 0,5R do fechamento mais favorável. Os dois ajustam o stop para a próxima barra. __EXIT_NOTE__</p>
<p>O cenário alto inclui spread mínimo de US$ 25 por BTC, US$ 2 por BTC de derrapagem a mercado e US$ 6 por lote de ida e volta. A taxa de swap é uma aproximação. Pesquisa retrospectiva sem integração com a conta demo.</p></footer></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id);
const variants=d.filters ? {ORIGINAL:'Sem trailing',SELL_TRAIL:'Sem filtro',TREND:'Tendência',VOL:'Volatilidade',STRENGTH:'Força (ADX)'} :
 d.exits ? {ORIGINAL:'Original / Original',TRAIL:'Trailing / Trailing',SELL_TRAIL:'Original / Trailing',BE_SELL_TRAIL:'Breakeven / Trailing'} : {ORIGINAL:'Original',BE:'Breakeven',TRAIL:'Trailing',PARTIAL:'Parcial'};
const palette={ORIGINAL:'#8dacf9',BE:'#f5c476',TRAIL:'#69e0bc',PARTIAL:'#da9cf8',SELL_TRAIL:'#f5c476',BE_SELL_TRAIL:'#da9cf8',TREND:'#69e0bc',VOL:'#da9cf8',STRENGTH:'#ff9991'};
const fmt=x=>x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const td=x=>'<td>'+x+'</td>',money=x=>td(fmt(x)),pnl=x=>'<td class="'+(x>0?'pos':x<0?'neg':'')+'">'+fmt(x)+'</td>';
function draw(){
 const stage=$('stage').value,cost=$('cost').value,mode=$('metric').value;
 const orig=d[stage]['ORIGINAL/'+cost].net;
 const curves={},values=[0];let rows='',fees='';
 for(const [k,title] of Object.entries(variants)){
  const a=d[stage][k+'/'+cost],name=td(title);
  rows+='<tr>'+name+td(a.n)+td(a.changed)+td(a.gaps)+money(a.cost)+pnl(a.net)+pnl(a.net-orig)+money(a.dd)+td(fmt(a.dd_pct)+'%')+money(a.p05)+'</tr>';
  fees+='<tr>'+name+td(a.buy)+pnl(a.buy_net)+td(a.n-a.buy)+pnl(a.sell_net)+money(a.spread)+money(a.slippage)+money(a.commission)+money(-a.swap)+'</tr>';
  let top=0;
  curves[k]=d.curves[stage][k+'/'+cost].map(x=>{top=Math.max(x,top);return mode==='net'?x:x-top});
  values.push(...curves[k]);
 }
 $('grid').innerHTML=rows;$('fees').innerHTML=fees;
 if(d.exits){
  const a=d[stage]['SELL_TRAIL/'+cost],b=d[stage]['BE_SELL_TRAIL/'+cost];
  if(d.filters){
   $('effect').textContent='Diferença no lucro contra o trailing sem filtro, em US$, com faixa central de 90% por reamostragem.';
   $('effects').innerHTML=Object.keys(d.filters).map(k=>{
    const v=d[stage][k+'/'+cost], bounds=v.vs_sell_trail;
    return '<tr>'+td(variants[k])+pnl(v.net-a.net)+money(bounds[0])+money(bounds[1])+money(v.dd-a.dd)+'</tr>';
   }).join('');
  }else{
   $('effect').textContent='Trocar a saída original da compra por breakeven altera o lucro em US$ '+fmt(b.net-a.net)+' e o DD em US$ '+fmt(b.dd-a.dd)+'. A faixa central de 90% da diferença de lucro vai de US$ '+fmt(b.vs_sell_trail[0])+' a US$ '+fmt(b.vs_sell_trail[1])+'.';
  }
  $('count').textContent='Horários de entrada excluídos em comum · '+d.excluded[stage].length+'. A carteira foi recalculada sem entradas que atravessaram lacunas em qualquer cenário. Esta verificação usa informação retrospectiva.';
  $('sensitivity').innerHTML=Object.entries(variants).map(([k,title])=>{
   const v=d[stage][k+'/'+cost].clean;
   return '<tr>'+td(title)+td(v.n)+money(v.cost)+pnl(v.net)+money(v.dd)+'</tr>';
  }).join('');
 }
 const lo=Math.min(...values),hi=Math.max(...values),y=n=>20+200*(hi-n)/Math.max(1,hi-lo);
 let svg='<svg viewBox="0 0 960 250" role="img" aria-label="Comparação diária">';
 for(const v of new Set([hi,0,lo]))svg+='<path stroke="#385273" d="M90 '+y(v)+' H940"/><text fill="#bed0e8" font-size="12" y="'+(y(v)+4)+'" x="4">'+fmt(v)+'</text>';
 for(const [k,xs] of Object.entries(curves))svg+='<polyline fill="none" stroke="'+palette[k]+'" stroke-width="2" points="'+xs.map((x,i)=>(90+850*i/(xs.length-1))+','+y(x)).join(' ')+'"/>';
 $('figure').innerHTML=svg+'<text x="90" y="240" fill="#b6c9df">Jan</text><text x="906" y="240" fill="#b6c9df">Dez</text></svg>';
 $('labels').innerHTML=Object.keys(variants).map(k=>'<span style="color:'+palette[k]+'">'+variants[k]+'</span>').join(' &nbsp; &nbsp; ');
}
for(const id of ['stage','cost','metric'])$(id).onchange=draw;draw();
</script></html>"""


SENSITIVITY = """<p id="effect"></p>
<h2>Simulação sem os horários afetados por lacunas</h2><p id="count"></p>
<div class="box"><table><thead><tr><th>BUY / SELL</th><th>Operações</th><th>Custo</th><th>Líquido</th><th>DD máximo</th></tr></thead><tbody id="sensitivity"></tbody></table></div>"""


def render(data, target):
    more = '<option value="extra">2025 · M15 (adicional)</option>' if 'extra' in data else ''
    hybrid = 'exits' in data
    if hybrid:
        more = more.replace(' (adicional)', '')
    intro = '<p>Leia as saídas na ordem <strong>BUY / SELL</strong>. As duas últimas linhas mantêm o trailing nas vendas e variam apenas a gestão das compras.</p>'
    note = 'Na parcial, até metade sai em 1R e o restante preserva o stop e o alvo de 1,5R.'
    sensitivity = SENSITIVITY
    if 'filters' in data:
        intro = ('<p><strong>BUY original em todas as linhas.</strong> No SELL, cada condição usa o último H1 fechado. '
                 'Tendência exige EMA20 abaixo da EMA50. Volatilidade exige ATR14 relativo acima da mediana dos 30 dias anteriores. '
                 'Força exige ADX14 de pelo menos 25. A coluna “Com ajuste” conta vendas com trailing ativado.</p>')
        table = """<div class="box"><table><thead><tr><th>Filtro</th><th>Δ líquido</th><th>P5 da diferença</th><th>P95 da diferença</th><th>Δ DD</th></tr></thead><tbody id="effects"></tbody></table></div>"""
        sensitivity = sensitivity.replace('BUY / SELL', 'Venda').replace('<h2>Simulação', table+'<h2>Simulação')
    page = (PAGE.replace('__VERSION__', data['version']).replace('__EXTRA__', more)
            .replace('__INTRO__', intro if hybrid else '')
            .replace('__SENSITIVITY__', sensitivity if hybrid else '')
            .replace('__EXIT_NOTE__', 'O alvo permanece em 1,5R.' if hybrid else note))
    if 'filters' in data:
        page = page.replace('Breakeven cobre custos estimados acumulados. ', '').replace(
            'Os dois ajustam o stop para a próxima barra.', 'Uma vez ativado, o trailing continua e os ajustes valem na barra seguinte.')
    target.write_text(page.replace('__DATA__', json.dumps(data,allow_nan=False)), encoding='utf8')


if __name__=='__main__':
    path = Path(sys.argv[1])
    if path.is_dir():
        summary, curves = verify(path)
        result = dict(**summary, curves=curves)
        (path/'dashboard.json').write_text(json.dumps(result,allow_nan=False,indent=1)+'\n',encoding='utf8')
        render(result,path/'report.html')
    else:
        render(json.loads(path.read_text(encoding='utf8')),Path(sys.argv[2]))
