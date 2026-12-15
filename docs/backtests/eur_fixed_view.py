"""Build a standalone viewer from aggregate results, without trading libraries."""
from pathlib import Path
import sys

PAGE = """<!doctype html>
<html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>EURUSD · Risco e saídas</title>
<style>
*{box-sizing:border-box} body{background:#0b1321;color:#e3eaf6;font:15px/1.5 system-ui,sans-serif;margin:0}
main{max-width:1300px;margin:auto;padding:32px 3%}h1,h2{letter-spacing:-.03em;margin:.3em 0}h1{font-size:clamp(26px,4vw,42px)}
h2{font-size:21px;margin-top:28px}p{color:#aebed7;margin:.5em 0}small,label{font-size:13px;color:#abc1e0}
small{letter-spacing:.14em;color:#73e6d0;font-weight:bold}
header,section,.scroll{border:1px solid #283952;background:#121f33;border-radius:12px}
header{padding:16px;display:flex;flex-wrap:wrap;gap:14px;margin:24px 0}label{flex:1;min-width:180px}
select{border:1px solid #405577;color:#f2f7ff;border-radius:7px;font:inherit;font-size:15px;background:#0d1728;width:100%;padding:10px;margin-top:5px}
select:disabled{opacity:.6}.scroll{overflow:auto;margin:14px 0}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;white-space:nowrap;text-align:right;font-size:14px}
td,th{padding:10px;border-bottom:1px solid #243650}th{font-size:13px;color:#adc6e8;background:#162740}
tr>*:first-child{text-align:left;position:sticky;left:0;background:#142238}
.group{text-align:center;border-left:1px solid #395276}.matrix td:nth-child(4n+2){border-left:1px solid #395276}
tbody tr:hover td,.focus td{background:#1c3450}.up{color:#5ee4ba}.down{color:#ff9892}
.bar{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0}section{padding:14px 16px;flex:1;min-width:140px;color:#b9c8dd}b{display:block;font-size:23px;color:white}
footer{border-top:1px solid #344359;margin-top:26px;padding-top:10px;font-size:14px}
</style>
<main><small>ORACLE PRO &nbsp; / &nbsp; ESTUDO HISTÓRICO &nbsp; / &nbsp; 2026</small>
<h1>EURUSD · Risco e saídas</h1>
<p>Reteste M15 confirmado no M1. Stop estrutural mantido até a saída. Capital inicial de US$ 10 mil. Valores em dólares.</p>
<header>
<label>Período<select id="period"><option value="full">Setembro a 14/dez</option><option value="without_nov">Sem novembro (set–dez)</option><option value="recent">Novembro a 14/dez</option><option value="aug_dec">3/ago a 14/dez</option><option value="aug">Agosto desde dia 3</option><option value="sep">Setembro</option><option value="oct">Outubro até dia 30</option><option value="nov">Novembro</option><option value="dec">Dezembro até dia 14</option></select></label>
<label>Custos<select id="cost"><option value="quotes">Calibrados</option><option value="stress">Altos</option></select></label>
<label>Posição<select id="size"><option value="fixed">Até US$ 10 · lotes de 0,01</option><option value="exact">US$ 10 exatos · teórico</option><option value="lot">Lote fixo de 0,10</option></select></label>
<label>Prazo de saída<select id="cap"><option value="">Sem limite de tempo</option><option value="-cap">Até 60 min · risco fixo</option></select></label>
</header>
<h2>Vendas com ADX ≥ 25 e parcial em 1R</h2>
<div class="bar" id="summary"></div><p id="impact"></p>
<h2>Quanto muda com cada filtro?</h2>
<p>Em todas as linhas, o alvo final é 2,5R. A parcial realiza até metade em 1R. DD é o maior recuo do patrimônio, incluindo posições abertas.</p>
<div class="scroll"><table class="matrix"><thead><tr><th>Entrada e saída</th>
<th class="group" colspan="4">Só compras</th><th class="group" colspan="4">Só vendas</th><th class="group" colspan="4">Ambas as direções</th></tr>
<tr><th>ADX (14) no M15</th><th>N</th><th>Custo</th><th>Líquido</th><th>DD</th><th>N</th><th>Custo</th><th>Líquido</th><th>DD</th><th>N</th><th>Custo</th><th>Líquido</th><th>DD</th></tr></thead>
<tbody id="matrix"></tbody></table></div>
<p>São três simulações independentes. Os intervalos após perdas e as posições simultâneas podem mudar as entradas. As colunas de compra e venda não devem ser somadas. O líquido já inclui os custos.</p>
<h2>Vendas com ADX ≥ 25 ao longo dos meses</h2><p>Todos os meses disponíveis, com o custo, tamanho e prazo selecionados acima.</p>
<div class="scroll"><table><thead><tr><th>Mês</th><th>N integral</th><th>Líquido integral</th><th>DD integral</th><th>N parcial</th><th>Atingiram 1R</th><th>Líquido parcial</th><th>DD parcial</th></tr></thead><tbody id="months"></tbody></table></div>
<footer><p>ADX crescente exige que o último ADX fechado supere o anterior. A parcial arredonda a primeira saída para baixo no passo permitido. O stop original continua ativo no saldo. O risco planejado pode ser ultrapassado em saltos de preço.</p>
<p>Base calibrada com quatro pontos extras de spread. O cenário alto amplia o spread calibrado em 50% e acrescenta dois pontos por execução a mercado e US$ 6 por lote de ida e volta. Ambos incluem swap. Cada mês inicia sem posições. Agosto é uma janela adicional.</p>
<p>Simulação histórica local com amostra pequena e períodos já analisados. Nenhuma conexão com a conta demo.</p></footer>
</main>
<script>
const data=__DATA__;
const $=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const clr=n=>n>0?'up':n<0?'down':'';
const val=n=>'<td class="'+clr(n)+'">'+fmt(n)+'</td>';
const arms={none:'Sem filtro',rising:'Crescente',adx25:'≥ 25',both:'≥ 25 e crescente',adx24:'≥ 24',adx26:'≥ 26'};
function draw(){
 const size=$('size').value;
 $('cap').disabled=size!=='fixed';
 if($('cap').disabled)$('cap').value='';
 const get=(f,mode,side,period=$('period').value)=>data[$('cost').value][period][[size,f,mode,side].join('-')+$('cap').value];
 let rows='';
 for(const [key,label] of Object.entries(arms))for(const mode of ['whole','partial']){
  rows+='<tr class="'+(key==='adx25'?'focus':'')+'"><td>'+label+' · '+(mode==='whole'?'integral':'parcial')+'</td>';
  for(const side of ['buy','sell','all']){
   const t=get(key,mode,side);
   rows+=t.n?'<td>'+t.n+'</td><td>'+fmt(t.cost)+'</td>'+val(t.net)+'<td>'+fmt(t.dd)+'</td>':'<td>0</td><td>—</td><td>—</td><td>—</td>';
  }
  rows+='</tr>';
 }
 $('matrix').innerHTML=rows;
 const t=get('adx25','partial','sell'),w=get('adx25','whole','sell');
 const box=(label,x,color='')=>'<section>'+label+'<b class="'+color+'">'+x+'</b></section>';
 $('summary').innerHTML=t.n?box('Operações',t.n)+box('Risco médio',fmt(t.risk))+box('Custos',fmt(t.cost))+box('Líquido',fmt(t.net),clr(t.net))+box('DD máximo',fmt(t.dd))+box('Sem a melhor',fmt(t.without_best),clr(t.without_best)):'Sem operações';
 $('impact').textContent=t.n?t.partial+' atingiram 1R e '+t.givebacks+' depois tocaram o stop. Com saída integral, o líquido foi US$ '+fmt(w.net)+' e o DD foi US$ '+fmt(w.dd)+'.':'';
 $('months').innerHTML=Object.entries({aug:'Ago',sep:'Set',oct:'Out',nov:'Nov',dec:'Dez'}).map(([m,label])=>{
  const a=get('adx25','whole','sell',m),b=get('adx25','partial','sell',m);
  return '<tr><td>'+label+'</td><td>'+a.n+'</td>'+(a.n?val(a.net)+'<td>'+fmt(a.dd)+'</td>':'<td>—</td><td>—</td>')+'<td>'+b.n+'</td><td>'+(b.partial||0)+'</td>'+(b.n?val(b.net)+'<td>'+fmt(b.dd)+'</td>':'<td>—</td><td>—</td>')+'</tr>';
 }).join('');
}
for(const id of ['period','cost','size','cap'])$(id).onchange=draw;
draw();
</script></html>"""

if __name__ == '__main__':
    source = Path(__file__).with_name('eurusd-risco-fixo-2026.json')
    Path(sys.argv[1]).write_text(PAGE.replace('__DATA__', source.read_text(encoding='utf8')), encoding='utf8')
