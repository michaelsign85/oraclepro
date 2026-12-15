"""Create a local, self-contained viewer. Keep individual simulated fills out of Git."""
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
import sys

from eur_results import OUT,simulation

PAGE="""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>EURUSD · Oracle Pro</title>
<style>
*{box-sizing:border-box}body{background:#0b1423;color:#edf5ff;font:15px/1.5 system-ui,sans-serif;margin:auto;padding:3vw;max-width:1160px}header{color:#75cef5;font-size:13px;font-weight:700;letter-spacing:.12em}
h1{font-size:clamp(25px,4vw,44px);margin:10px 0;letter-spacing:-.04em;line-height:1.1}
h2{font-size:20px;margin:0 0 12px}small,p{color:#c0cfe3}section{background:#121f32;border:1px solid #2c405d;border-radius:16px;margin:18px 0;padding:18px}
article{overflow:auto}table{border-collapse:collapse;white-space:nowrap;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:10px;border-bottom:1px solid #2b405d}
td:first-child,th:first-child{text-align:left}th{color:#98aecb;font-size:12px}tr:hover{background:#20314b}
select{border-radius:8px;color:inherit;background:#1b2e48;border:1px solid #3e5572;padding:8px;font:inherit;margin:0 14px 12px 4px}
.pos{color:#63e9c2}.neg{color:#ff9d95}.rail{min-width:175px;width:24%}.line{position:relative;height:14px;background:linear-gradient(to right,transparent 49.8%,#b7cbde 49.8% 50.2%,transparent 50.2%)}
i{position:absolute;top:4px;height:6px}b.tick{position:absolute;height:14px;top:0;width:3px;background:white;border-radius:4px}
</style>
<header>ORACLE PRO &nbsp; / &nbsp; FOREX &nbsp; / &nbsp; ESTUDO DE 15 DEZ 2026</header>
<h1>EURUSD · Rompimentos no M15</h1>
<p>Simulação histórica com 0,10 lote. Valores em US$ após custos. A referência isolada inclui duas entradas adicionais por retirar a restrição conjunta com a libra.</p>
<section><h2>Comparação de estratégias</h2>
<label>Período <select id="period"><option value="all">2 nov – 14 dez</option><option value="nov">Novembro</option><option value="dec">1–14 dez</option><option value="oct">1–30 out</option><option value="sep">Setembro</option></select></label>
<label>Custos <select id="cost"><option value="quotes">Calibrados</option><option value="stress">Altos</option></select></label>
<article><table><thead><tr><th>Teste</th><th>Entradas</th><th>Acertos</th><th>Custos</th><th>Líquido</th><th>DD máx.</th><th>Sem o melhor dia</th></tr></thead><tbody id="compare"></tbody></table></article>
<p id="description"></p><small>DD é a maior queda do patrimônio marcado a cada minuto. A coluna final desconta a maior variação diária em UTC. São exibidos apenas os testes realizados no período.</small></section>
<section><h2>As 33 operações originais</h2>
<p>Referência fixa de 2 de novembro a 14 de dezembro com custos calibrados. Horários de entrada em Manaus. A barra vai da maior queda à maior alta observada durante a operação. A marca branca mostra o resultado final. As barras incluem o spread e usam o mesmo eixo em US$.</p>
<label>Filtrar <select id="side"><option value="all">Todas</option><option value="loss" selected>Perdas</option><option value="win">Ganhos</option></select></label>
<article><table><thead><tr><th>Entrada</th><th>Direção</th><th>Pior</th><th>Excursão</th><th>Melhor</th><th>Líquido</th><th>Vela forte¹</th><th>Saída IA¹</th><th>Corte 5 min¹</th></tr></thead><tbody id="detail"></tbody></table></article>
<p id="counts"></p><small>¹ Líquido da variante quando houve entrada no mesmo minuto e direção. Traço indica que não houve entrada equivalente. As operações adicionais da simulação isolada estão incluídas apenas na primeira tabela.</small></section>
<script>
const {results,trades}=REPLACE_DATA;
const names={original:'Referência com GBPUSD',base:'EURUSD isolado',strong:'Vela forte + IA',technical:'Rompimento sem IA de entrada',strong_technical:'Vela forte sem IA de entrada',hold:'Esperar mais um M15',tight:'Stop de 1,2 ATR',target:'Alvo de 2 R',london:'Londres',ny:'Nova York',overlap:'Sobreposição',failed:'Volta à faixa',ai_exit:'Reavaliação com IA',timeout:'Corte em 5 minutos',stress_gate:'IA recalculada com custo alto'};
const $=id=>document.getElementById(id),fmt=x=>x==null?'—':x.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
const usd=x=>'<td class="'+(x<0?'neg':x>0?'pos':'')+'">'+fmt(x)+'</td>';
function render(){
 const cost=$('cost').value,period=$('period').value;
 $('compare').innerHTML=Object.entries(names).map(([id,label])=>{
  const r=results[cost][id]?.[period];if(!r)return '';
  return '<tr><td>'+label+'</td><td>'+r.trades+'</td>'+(r.trades?'<td>'+r.wins+'</td><td>'+fmt(r.cost)+'</td>'+usd(r.net)+'<td>'+fmt(r.dd)+'</td>'+usd(r.without_best_day):'<td colspan="5">Sem operações</td>')+'</tr>';
 }).join('');
 $('description').textContent=cost==='stress'?'O teste de custo alto conserva os sinais calibrados e reaplica custos, spread e limites. A última linha recalcula a IA já com o custo alto.':'A IA de entrada usa um XGBoost exclusivo para EURUSD. Todas as linhas preservam as proteções existentes.';
 const sel=$('side').value,shown=trades.filter(t=>sel==='all'||(t.net>0?'win':'loss')===sel);
 const scale=49/Math.max(...trades.flatMap(t=>[Math.abs(t.mae),t.mfe,Math.abs(t.net)]));
 $('detail').innerHTML=shown.map(t=>'<tr><td>'+t.at+'</td><td>'+t.dir+'</td>'+usd(t.mae)+'<td class="rail"><div class="line"><i style="right:50%;background:#e97676;width:'+(-t.mae*scale)+'%"></i><i style="left:50%;background:#30ba9c;width:'+(t.mfe*scale)+'%"></i><b class="tick" style="left:'+(50+t.net*scale)+'%"></b></div></td>'+usd(t.mfe)+usd(t.net)+usd(t.strong)+usd(t.ai_exit)+usd(t.timeout)+'</tr>').join('');
 $('counts').textContent=shown.length+' operações · líquido de US$ '+fmt(shown.reduce((s,t)=>s+t.net,0));
}
for(const id of ['period','cost','side'])$(id).onchange=render;
render();
</script></html>"""


def fills():
    def rows(arm):
        return {(t['entry_at'],t['sign']):t for month in ('nov','dec')
                for t in simulation(month,arm,'quotes')}
    base=rows('original')
    variants={arm:rows(arm) for arm in ('strong','ai_exit','timeout')}
    local=timezone(timedelta(hours=-4))
    for key,t in sorted(base.items()):
        info={arm:round(data[key]['net'],2) if key in data else None for arm,data in variants.items()}
        yield dict(at=datetime.fromtimestamp(key[0],local).strftime('%d/%m %H:%M'),
                   dir='Compra' if key[1]==1 else 'Venda',
                   **{k:round(t[k],2) for k in ('net','mfe','mae')},**info)


if __name__=='__main__':
    payload=dict(trades=list(fills()),results=json.loads(OUT.read_text(encoding='utf8')))
    Path(sys.argv[1]).write_text(PAGE.replace('REPLACE_DATA',json.dumps(payload,allow_nan=False)),
                                 encoding='utf8')
