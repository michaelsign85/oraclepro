"""Build the local interactive comparison and reproducibility bundle."""
import json,html,hashlib,zipfile
import pandas as pd
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]
OUT=BASE/'quantlab-results'/'eurusd-19'
a,mc,q,t=[pd.read_csv(OUT/(k+'.csv')) for k in ['comparacao','monte_carlo','trimestral','operacoes']]
keys=a.modelo.unique()
effects=pd.read_csv(OUT/'efeitos.csv')
paired=pd.read_csv(OUT/'pareado.csv')
tot=pd.read_csv(OUT/'consolidado.csv')
deps=pd.read_csv(OUT/'dependencia.csv')
a['sem3']=a.set_index(['modelo','cenario','ano']).index.map(deps.set_index(['modelo','cenario','ano']).sem_3)
diffs=pd.read_csv(OUT/'diferencas.csv')
def summary(cost):
    lines=['| Regra | N | Custo | Líquido 22–23 | Líquido 24–26 | Líquido total | DD anual máx. | Anos + | Trim. + |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for k in keys:
        z=tot[(tot.modelo==k)&(tot.cenario==cost)].iloc[0]
        lines.append(f'| {k} · {names[k]} | {z.n} | {val(z.custos)} | {val(z.novos)} | {val(z.estudados)} | {val(z.liquido)} | {val(z.dd_anual_max)}% | {z.anos_positivos}/5 | {z.trimestres_positivos}/20 |')
    lines+=['','### Variação frente ao controle · diferenças de percentuais em pontos percentuais','',
            '| Regra | Controle | Δ N | Δ custos | Δ líquido | Δ DD anual | Δ frequência negativa | Δ DD P95 |',
            '|---|---|---:|---:|---:|---:|---:|---:|']
    for r in diffs[diffs.cenario==cost].itertuples():
        lines.append(f'| {r.modelo} | {r.controle} | {int(r.n)} | {val(r.custos)} | {val(r.liquido)} | {val(r.dd_anual_max)} | {val(r.p_perda)} | {val(r.dd_p95)} |')
    lines+=['','### Comparação pareada com BD · 10 mil reamostragens de 124 sinais','',
            '| Variante | Vezes acima de BD | Δ US$ P5 | Δ mediano | Δ US$ P95 |',
            '|---|---:|---:|---:|---:|']
    for r in paired[paired.cenario==cost].itertuples():
        lines.append(f'| {r.modelo} | {val(r.melhor_pct)}% | {val(r.p05)} | {val(r.mediana)} | {val(r.p95)} |')
    lines+=['','### Eficiência do risco · comparação de totais','',
        '| Ajuste | Soma de riscos US$ | Líquido por US$ 100 arriscados | Pior resultado US$ | Stops móveis executados |','|---|---:|---:|---:|---:|']
    for r in efficiency[efficiency.cenario==cost].itertuples():
        lines.append(f'| {r.modelo} | {val(r.risco)} | {val(r.por_100)} | {val(r.pior)} | {r.trailing} |')
    lines+=['','### Dependência dos melhores resultados','','| Regra | Sem 1 | Sem 3 | Sem 5 | Sem 10 | Sem 5% | Peso das 10 | Quantas zeram o lucro | Melhor ano | Sem esse ano |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in deps[(deps.cenario==cost)&(deps.ano==0)].itertuples():
        lines.append(f'| {r.modelo} | {val(r.sem_1)} | {val(r.sem_3)} | {val(r.sem_5)} | {val(r.sem_10)} | {val(r.sem_5pct)} | {val(r.pct_10)}% | {r.apaga} | {r.melhor_ano} | {val(r.sem_melhor_ano)} |')
    return '\n'.join(lines)

names=dict(zip(a.modelo,a.regra))
def val(v):
    if pd.isna(v):return '—'
    return f'{v:,.2f}'.replace(',','_').replace('.',',').replace('_','.')
def table(cost,year):
    d=a[(a.cenario==cost)&(a.ano==year)]
    lines=['| Variante | N | Custos | Swap incluído | Líquido | DD US$ | DD % | Trim. +/ativos | Sem 3 melhores |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in d.itertuples():
        lines.append(f'| {r.modelo} · {r.regra} | {r.n} | {val(r.custos)} | {val(r.swap)} | {val(r.liquido)} | {val(r.dd_usd)} | {val(r.dd_pct)} | {r.positivos}/{r.ativos} | {val(r.sem3)} |')
    return '\n'.join(lines)
def monte(cost):
    d=mc[(mc.cenario==cost)&(mc.ano==0)&(mc.bloco==5)]
    lines=['| Variante | N | Negativos % | P5 líquido | Mediana | P95 líquido | DD P95 % | DD P99 % | Série de perdas P95 |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in d.itertuples():
        lines.append(f'| {r.modelo} | {r.n} | {val(r.p_perda)} | {val(r.pnl_p05)} | {val(r.pnl_p50)} | {val(r.pnl_p95)} | {val(r.dd_p95)} | {val(r.dd_p99)} | {int(r.sequencia_p95)} |')
    return '\n'.join(lines)

def export(notes,method):
    lines=['# EURUSD · Gen 1.9 · BD SELL', notes]
    for cost,caption in [('base','Base'),('alto','Custos altos')]:
        lines.extend([f"## Total · {caption}",summary(cost)])
        for yr in [2022,2023,2024,2025,2026]:
            lines.extend([f'## {caption} · {yr}',table(cost,yr)])
        lines.extend([f'## {caption} · Monte Carlo · cinco anos em sequência',monte(cost)])
    lines.append(method)
    (OUT/'EURUSD-Gen-1.9.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    page="""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EURUSD · Gen 1.9</title>
<style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:clamp(12px,3vw,42px);background:#0c1422;color:#e3edf8;font:15px/1.6 system-ui}
small{letter-spacing:1.6px;color:#79dcca}h1{font-size:34px;margin:8px 0}h2{font-size:21px}p{color:#c0cfe0;max-width:1080px}
select{border:1px solid #425986;background:#15263d;color:#fff;border-radius:6px;padding:8px 14px;margin:4px 15px 4px 6px;font:inherit}
section{overflow:auto;border:1px solid #293952;border-radius:10px}
table{border-collapse:collapse;font-size:14px;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 13px;border-bottom:1px solid #202e45}th{background:#1c3149}th:first-child,td:first-child{text-align:left}
tbody tr:first-child{background:#162945}tbody tr:hover{background:#243a58}.pos{color:#6be2c3}.neg{color:#ff9d91}summary{color:#98ccff;cursor:pointer}details{margin:24px 0}
</style><small>ORACLE PRO &nbsp; / &nbsp; PESQUISA LOCAL &nbsp; / &nbsp; GEN 1.9</small>
<h1>EURUSD · SELL H1/H4</h1><p>2022 até 18 de dezembro de 2026 às 17h UTC · US$ 10.000 por carteira anual · Risco de 0,50% ou 0,75% por sinal</p>"""
    page+=''.join('<p>'+html.escape(x)+'</p>' for x in notes.splitlines())
    page+="""
<label>Cenário<select id="cost"><option value="base">Base</option><option value="alto">Custos altos</option></select></label>
<label>Período<select id="year"><option value="0">Cinco anos</option><option>2022</option><option>2023</option><option>2024</option><option>2025</option><option>2026</option></select></label>
<h2>Resultado por regra</h2><p>Valores líquidos em US$ após custos. DD é a maior queda desde o pico, considerando as posições abertas. Anos independentes. Na visão de cinco anos, somamos os resultados anuais sem capitalização e mostramos o maior DD anual. Selecione um ano para ver os custos e a queda naquele período.</p>
<section><table><thead id="th"></thead><tbody id="annual"></tbody></table></section>
<h2>Quanto sobra sem as maiores vitórias?</h2>
<p>Retiramos os maiores ganhos sem alterar as outras operações. O corte de 5% ajusta a comparação ao tamanho de cada amostra. O peso das dez maiores é a participação delas na soma dos ganhos. A última coluna exclui o ano mais lucrativo somente na visão de cinco anos.</p>
<section><table><thead><tr><th>Regra</th><th>Sem 1</th><th>Sem 3</th><th>Sem 5</th><th>Sem 10</th><th>Sem 5%</th><th>Peso das 10</th><th>Vitórias que zeram o lucro</th><th>Sem o melhor ano</th></tr></thead><tbody id="deps"></tbody></table></section>
<h2>O que mudou em relação à BD da Gen 1.8?</h2>
<p>As entradas comuns permitem identificar se a variante fechou a posição em outro horário ou por outro motivo. A coluna de 0,75% conta todas as posições com risco ampliado. Os dois últimos valores mostram a diferença líquida em US$.</p>
<section><table><thead><tr><th>Ajuste</th><th>Comuns</th><th>Saída alterada</th><th>Novas</th><th>Omitidas</th><th>Risco 0,75%</th><th>Δ comuns</th><th>Δ total</th></tr></thead><tbody id="veto"></tbody></table></section>
<h2>Monte Carlo · 10 mil trajetórias por variante</h2>
<label>Bloco<select id="block"><option value="5">5 operações</option><option value="1">1 operação</option><option value="10">10 operações</option></select></label>
<p>Nos cinco anos, o horizonte é o número total de operações da regra em uma única trajetória. Nos anos individuais, usamos blocos de cinco. A frequência de perdas descreve a amostra reordenada, sem prever a probabilidade futura.</p>
<section><table><thead><tr><th>Variante</th><th>N</th><th>Fim negativo</th><th>Líquido P5</th><th>Mediana</th><th>Líquido P95</th><th>DD P95</th><th>DD P99</th><th>Perdas seguidas P95</th></tr></thead><tbody id="mc"></tbody></table></section>
<details><summary>Método e limitações</summary>"""
    page+=''.join(('<h2>'+html.escape(p[3:])+'</h2>') if p.startswith('## ') else '<p>'+html.escape(p)+'</p>' for p in method.splitlines() if p)
    page+='</details><h2>Vantagem sobre a BD nos cinco anos</h2><p>Mesmos sinais sorteados para a variante e a referência, em blocos de cinco. Os percentis mostram diferenças de lucro em US$. Os dois cenários ficam visíveis independentemente dos filtros.</p><section><table><thead><tr><th>Ajuste</th><th>Custos</th><th>Acima da BD</th><th>P5</th><th>Mediana</th><th>P95</th></tr></thead><tbody>'
    for r in paired.sort_values(['cenario','modelo'],ascending=[False,True]).itertuples():
        page+=f'<tr><td>{r.modelo}</td><td>{r.cenario}</td><td>{val(r.melhor_pct)}%</td><td>{val(r.p05)}</td><td>{val(r.mediana)}</td><td>{val(r.p95)}</td></tr>'
    page+='</tbody></table></section><script>const a='+a.to_json(orient='records')+', mc='+mc.to_json(orient='records')+', keys='+json.dumps(list(keys))+', totals='+tot.to_json(orient='records')+', dep='+deps.to_json(orient='records')+', veto='+effects.to_json(orient='records')+';'
    page+="""
const el=id=>document.getElementById(id), fmt=n=>n==null?'—':n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
function render(){
 const y=+el('year').value,c=el('cost').value;
 el('block').disabled=y!==0; if(y)el('block').value='5';
 const years=y?[y]:[2022,2023,2024,2025,2026];
 for(const id of ['th','annual','mc','veto','deps'])el(id).replaceChildren();
 const head=el('th').insertRow();
 function put(row,txt,style=''){const td=row===head?document.createElement('th'):row.insertCell(); if(row===head)row.appendChild(td); td.textContent=txt;td.className=style;}
 put(head,'Regra');
 if (!y) {
  for (const year of years)put(head,year);
  for(const label of ['N','Custos','Líquido','DD máx.','Anos +'])put(head,label);
 }else for(const f of ['N','Custo','Líquido','DD'])put(head,f);
 if(y)for(const field of ['Swap incluído','Δ líquido vs BD','Sem 3 melhores','Trim. +'])put(head,field);
 for(const k of keys){
   const arr=a.filter(r=>r.modelo===k&&r.cenario===c&&years.includes(r.ano)).sort((r,s)=>r.ano-s.ano);
   const tr=el('annual').insertRow();put(tr,k+' · '+arr[0].regra);
   if(!y){
    for(const r of arr)put(tr,fmt(r.liquido),r.liquido>0?'pos':'neg');
    const total=totals.find(v=>v.modelo===k&&v.cenario===c);
    put(tr,total.n);put(tr,fmt(total.custos));put(tr,fmt(total.liquido),total.liquido>0?'pos':'neg');put(tr,fmt(total.dd_anual_max)+'%');put(tr,total.anos_positivos+'/5');
   }else for(const r of arr){put(tr,r.n);put(tr,fmt(r.custos));put(tr,r.n?fmt(r.liquido):'—',r.liquido>0?'pos':r.liquido<0?'neg':'');put(tr,r.n?fmt(r.dd_pct)+'%':'—')}
   if(y){const r=arr[0];put(tr,fmt(r.swap));put(tr,fmt(r.delta));put(tr,fmt(r.sem3));put(tr,r.positivos+'/'+r.ativos)}
   if(k!=='BD'){
    const rejected=veto.filter(z=>z.modelo===k&&z.cenario===c&&years.includes(z.ano));
    const sum=f=>rejected.reduce((acc,z)=>acc+z[f],0);
    const v=el('veto').insertRow(); put(v,k+' · '+arr[0].regra);
    for(const key of ['comuns','alteradas','novas','omitidas','maior'])put(v,sum(key));
    for(const key of ['delta_comuns','delta_total'])put(v,fmt(sum(key)),sum(key)>=0?'pos':'neg');
   }
   const w=dep.find(v=>v.modelo===k&&v.cenario===c&&v.ano===y);
   if(w){
    const row=el('deps').insertRow();put(row,k);
    for(const f of ['sem_1','sem_3','sem_5','sem_10','sem_5pct'])put(row,fmt(w[f]),w[f]>0?'pos':'neg');
    put(row,fmt(w.pct_10)+'%');put(row,w.apaga||'—');put(row,y?'—':fmt(w.sem_melhor_ano)+' ('+w.melhor_ano+')');
   }
   const r=mc.find(v=>v.modelo===k&&v.cenario===c&&v.ano===y&&v.bloco===+el('block').value);
   if(!r)continue;
   const row=el('mc').insertRow();
   for(const f of [k,r.n,fmt(r.p_perda)+'%',fmt(r.pnl_p05),fmt(r.pnl_p50),fmt(r.pnl_p95),fmt(r.dd_p95)+'%',fmt(r.dd_p99)+'%',r.sequencia_p95])put(row,f)
 }
}
for(const sel of document.querySelectorAll('select'))sel.onchange=render;render();</script></html>"""
    (OUT/'EURUSD-Gen-1.9.html').write_text(page,encoding='utf-8')
    paths=[OUT/'origens.txt',*sorted(OUT.glob('*.csv')),OUT/'EURUSD-Gen-1.9.md',OUT/'EURUSD-Gen-1.9.html']
    scripts=Path(__file__).parent
    paths.extend(scripts/k for k in ['eur19.py','eur19_mc.py','eur19_report.py','eur18.py','eur18_mc.py','eur18_report.py','eur17.py','eur17_mc.py','eur17_report.py','eur14_prep.py','eur14.py','eur15.py','eur16.py','eur16_mc.py','eur16_report.py','eur13_prep.py','eur13.py','eur12.py','eur11.py','eur11_cnn.py','eur11_data.py'])
    archive=OUT/'EURUSD-Gen-1.9.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.name)
        z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in paths))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        print(archive,len(z.namelist()),archive.stat().st_size)

def sensitivity():
    rows=[]
    for k,g in t.groupby('modelo'):
        base=g[g.cenario=='base'].set_index('entrada')
        stress=g[g.cenario=='alto'].set_index('entrada')
        # Dollar value per point per lot is one. TP bears entry slippage only.
        slip=base.lote*(1+(base.motivo!='TP').astype(int))
        assert (base.execucao>=slip).all()
        fixed_cost=1.5*(base.custo-slip)+3*slip
        both=base.index.intersection(stress.index)
        extra=stress.index.difference(base.index)
        missing=base.index.difference(stress.index)
        same=(base.loc[both,'motivo']==stress.loc[both,'motivo']) & (base.loc[both,'saida']==stress.loc[both,'saida'])
        delta=stress.loc[both,'liquido']-base.loc[both,'liquido']
        new=stress.loc[extra,'liquido'].sum()-base.loc[missing,'liquido'].sum()
        assert abs(new+delta.sum()-(stress.liquido.sum()-base.liquido.sum()))<1e-6
        rows.append(dict(modelo=k,custo_fixo=fixed_cost.sum(),liquido_fixo=base.bruto.sum()-fixed_cost.sum(),
                comuns=len(both),mudou_saida=int((~same).sum()),delta_mesma_saida=delta[same].sum(),
                delta_outra_saida=delta[~same].sum(),extras=len(extra),ausentes=len(missing),delta_exclusivas=new))
    data=pd.DataFrame(rows).set_index('modelo')
    data.to_csv(OUT/'sensibilidade.csv',float_format='%.8f')
    print(data.round(2).to_string())
    return data.loc['BD']

if __name__=='__main__':
    sensitivity()
    efficiency=t.assign(trailing=t.motivo=='TRAIL').groupby(['modelo','cenario'],as_index=False).agg(
        risco=('risco','sum'),liquido=('liquido','sum'),pior=('liquido','min'),trailing=('trailing','sum'))
    efficiency['por_100']=100*efficiency.liquido/efficiency.risco
    efficiency.to_csv(OUT/'eficiencia.csv',index=False,float_format='%.8f')
    changes=[]
    for cost,g in t.groupby('cenario'):
        ref=g[g.modelo=='BD'].set_index('entrada')
        for code in 'ABCDEF':
            other=g[g.modelo==code].set_index('entrada')
            pair=ref[['motivo','saida','liquido']].join(other[['motivo','saida','liquido']],how='outer',lsuffix='_BD')
            pair['modelo']=code
            pair['cenario']=cost
            pair['delta']=pair.liquido.fillna(0.)-pair.liquido_BD.fillna(0.)
            changes.append(pair)
    pd.concat(changes).to_csv(OUT/'mudancas.csv',float_format='%.8f')
    print(efficiency.round(2).to_string(index=False))
    print(pd.concat(changes).query("modelo=='D' and cenario=='base' and motivo=='TRAIL'").groupby('motivo_BD').delta.agg(['size','sum']))
    export("A variante E foi a única positiva em todos os anos, com US$ 1.184,24 líquidos e 3,08% de drawdown anual máximo. Ela aumentou o risco em 20 das 97 operações. A BD original produziu US$ 967,77 e 2,59%. Sem o melhor ano, E ainda somou US$ 416,11.\nA variante A liderou entre os testes com risco máximo de 0,50%. Adiar o breakeven só nos sinais de B acrescentou US$ 119,73 na base e US$ 21,34 sob estresse. Duas entradas explicaram US$ 158,76 de vantagem na base. Sem essas diferenças, o restante da vantagem seria negativo.\nO trailing após 1R reduziu o lucro em US$ 235,70 na base. A variante F aumentou o risco em apenas três coincidências. Duas acabaram no breakeven e uma produziu todo o ganho adicional. As seis variantes foram simuladas separadamente no mesmo histórico já estudado.","## Referência e período\n\nA referência BD da Gen 1.8 vende EURUSD em H1 com confirmação H4, limite de oito horas e breakeven acionado quando o lucro de liquidação no fechamento de uma M1 alcança 0,50R. O stop só muda no minuto seguinte, com distância mínima de 22 pontos e provisão de deslizamento e swap já pago. Saltos e swap posterior ainda podem gerar perdas. R inclui risco até o stop inicial, deslizamento projetado de saída e eventual reserva de swap.\n\nOs testes usam 403 candidatos técnicos de 01/01/2022 até 18/12/2026 às 17h UTC. Dados M1 da Deriv Demo a partir de maio de 2021 servem para aquecimento e treino inicial. Os 20 trimestres avançam em ordem e o último é parcial. Compras e outros ativos ficaram de fora. Mantivemos os dados de preço e o método de dimensionamento da Gen 1.8. Há uma posição por vez, com entradas das 02h às 19h UTC. Desde a entrada aguardamos no mínimo 15 minutos, 30 após perda e 60 após a terceira perda seguida. Pausa diária ao perder 3% no saldo.\n\n## BD e os seis ajustes independentes\n\nDos 403 sinais técnicos, BD aceita 124. A origem B exige ADX14 H1 em alta frente a três horas antes e XGBoost com probabilidade mínima de 50% de atingir 0,50R líquido. D exige uma retomada de baixa M15 com ATR14 H1 entre 75% e 125% da mediana das 480 leituras anteriores. Usamos os mesmos sinais e previsões walk-forward trimestrais da Gen 1.8 para isolar o efeito das saídas e dos lotes. O alvo de treino continua sendo alcançar 0,50R mesmo nas saídas tardias. Nenhum modelo foi retreinado.\n\nHá 95 sinais exclusivos de B, 26 de D e 3 coincidências. A origem BD no arquivo de operações indica a coincidência, com apenas uma posição e sem soma de risco. Uma regra aplicada a B inclui as coincidências. O mesmo vale para D. Cada teste parte da referência, sem acumular os demais ajustes. As letras A a F identificam experimentos da Gen 1.9, e não as origens dos sinais.\n\nA. Adiar o breakeven para 0,75R nos sinais de B, mantendo 0,50R nas entradas exclusivas de D.\nB. Adiar para 0,75R nas duas origens.\nC. Adiar para 1R nos sinais de B, mantendo 0,50R nas entradas exclusivas de D.\nD. Preservar o breakeven em 0,50R e adicionar trailing adaptativo a partir do primeiro fechamento M1 com lucro de pelo menos 1R. Como a distância ficou em aberto, usamos três ATR14 de Wilder do M1, limitados entre 0,25R e 0,75R, abaixo do maior lucro líquido de fechamento. O stop só aperta quando a distância mínima permite e vale a partir do próximo minuto.\nE. Aumentar o risco para 0,75% nas entradas de D, mantendo 0,50% nas exclusivas de B.\nF. Aumentar o risco para 0,75% apenas quando B e D coincidirem.\n\n## Comparabilidade\n\nCada carteira anual começa com US$ 10.000. O saldo passa entre trimestres. A comparação principal soma os resultados anuais sem capitalização e mostra o pior DD anual. O consolidado também encadeia os retornos percentuais sem redimensionar operações, como aproximação de uma carteira contínua. O histórico já foi examinado em estudos anteriores. Os resultados são retrospectivos e a escolha entre filtros está sujeita a viés de seleção.\n\nO arquivo efeitos.csv descreve as diferenças em relação à BD. Uma mudança no horário de saída pode impedir uma nova posição. O efeito sobre entradas comuns também inclui ajustes no lote por variação do saldo. O arquivo sensibilidade.csv mantém as operações, os lotes e o bruto da base e aplica custos maiores sem arredondar spreads, para separar a despesa adicional da mudança de trajetória.\n\n## Custos, execução e risco\n\nO lote é arredondado para baixo em passos de 0,01. O risco planejado até o stop é de até 0,50% do saldo, exceto nos casos de 0,75% indicados em E e F. Reserva para o swap quando o prazo pode chegar à virada, com cobrança apenas se mantida a posição. Spread do M1 anterior com piso de 0,8 pip, deslizamento a mercado de 0,1 pip por execução, sem comissão separada. Custos altos usam 1,5 vez o spread e o swap, e 0,3 pip por execução a mercado. Alvo executado no preço contratado. Custos descontados uma vez. Cada cenário simula novamente preços de entrada, lotes e saídas. Isso pode produzir lucro maior no cenário caro se algumas trajetórias mudarem. Não há bid/ask tick a tick.\n\nUsamos o snapshot do MT5 da Deriv Demo com swap SELL estimado de US$ 2,64 por lote por virada, triplo às quartas, e virada às 17h de Nova York. A taxa histórica exata pode variar. Fechamento preventivo às sextas-feiras, 24/12 e 31/12 dez minutos antes da virada e liquidação nos cortes trimestrais. Se faltar a cotação de vencimento, usamos a próxima abertura. Em empate após a abertura, o stop tem prioridade. O DD considera o preço de liquidação no fechamento de cada M1 e a saída final. Extremos intraminuto podem ser maiores.\n\nA eficiência divide o lucro líquido pela soma do risco financeiro inicial das posições executadas e multiplica por 100. Trata-se do ganho por US$ 100 de risco acumulado em operações sucessivas. O valor não representa o retorno percentual da conta. O arquivo mudancas.csv detalha entrada por entrada as diferenças da variante frente à BD.\n\n## Dependência dos ganhos\n\nRetiramos os maiores ganhos líquidos positivos, em ordem decrescente, mantendo os lotes e as demais operações. O corte proporcional usa 5% do total de negócios, arredondado para cima e limitado às vitórias. A concentração mede o peso dos dez maiores ganhos sobre a soma dos resultados positivos. O campo apaga indica quantas vitórias bastam para zerar ou inverter o lucro. Zero indica saldo já não positivo. A exclusão do melhor ano é outra simulação independente. Esses testes medem concentração e não simulam um filtro capaz de antecipar os resultados.\n\n## Monte Carlo\n\nPara cada regra, cenário e ano, reamostramos blocos circulares de cinco negócios consecutivos com reposição, mantendo o tamanho da amostra. Para os cinco anos em conjunto, também avaliamos blocos de um e dez. Cada simulação começa com US$ 10.000. No horizonte combinado, os retornos percentuais são compostos em sequência, sem reinício anual. São 10 mil trajetórias por combinação, com sementes fixas. O resultado de cada negócio já inclui os custos simulados. O DD aproveita o mínimo, o máximo e o DD interno do negócio na ordem dos blocos.\n\nA frequência negativa mede quantas trajetórias terminam abaixo do capital inicial. O DD P95 é o nível de queda máxima que 95% das trajetórias não excederam. A simulação condiciona os resultados às operações já observadas. Não recria sinais, liquidez, lotes mínimos, pausas, crises inéditas ou a incerteza de selecionar a melhor regra. Intervalos com poucos negócios tornam os percentis instáveis.\n\nO teste pareado usa 10 mil reamostragens circulares de blocos de cinco sinais, comuns à BD e à variante, incluindo zeros para oportunidades sem entrada. A soma das diferenças em dólares preserva os lotes originais. A fração estritamente acima de zero mede quantas vezes a variante superou BD nessas reamostragens. Esse diagnóstico difere do Monte Carlo de risco, que encadeia retornos por operação executada.\n\n## Reprodução\n\nNo repositório local, execute eur19.py, eur19_mc.py e eur19_report.py na ordem, com a raiz, docs/backtests e deployed/pilot/engine no PYTHONPATH. Os scripts requerem os históricos locais, o cache data.pkl da Gen 1.4 e os CSV de controle anteriores, o snapshot de especificações, os módulos e as dependências do projeto. Os arquivos de fontes contêm os hashes do histórico. O pacote inclui código e resultados derivados, sem credenciais.")
