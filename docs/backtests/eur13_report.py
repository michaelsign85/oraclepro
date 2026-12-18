"""Build standalone Portuguese research report. Run after eur13_check.py."""
from pathlib import Path
import hashlib,html,json,zipfile
import pandas as pd
from eur11_data import OUT as OLD,P

OUT=OLD.parent/'eurusd-13'
a=pd.read_csv(OUT/'comparacao.csv')
q=pd.read_csv(OUT/'trimestral.csv')
t=pd.read_csv(OUT/'operacoes.csv')
def money(v):
    return f'{v:,.2f}'.replace(',','_').replace('.',',').replace('_','.')
def score(key,side,year,cost='base'):
    return a[(a.modelo==key)&(a.lado==side)&(a.ano==year)&(a.cenario==cost)].iloc[0]

def pair(key,side,cost):
    return [score(key,side,y,cost) for y in (2025,2026)]

order=['A1','A2','A4','A8','B1','B2','B4','T','X','EV','3R','U','O','C','D','DL','DN','E','FT','FX','FE']
assert set(order)==set(a.modelo)
def short(key):
    return key if len(key)==1 else key[0]

def table(side,cost):
    rows=['| Código | Regra | Ref. | N 25 | Custos | Líquido | DD % | N 26 | Custos | Líquido | DD % | Trim. +/ativos |',
          '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key in order:
        x,y=pair(key,side,cost)
        def block(r):
            return f'{r.n} | {money(r.custos)} | {money(r.liquido)} | {money(r.dd_pct)}'
        rows.append(f'| {key} | {x.regra} | {x.controle} | {block(x)} | {block(y)} | {x.positivos+y.positivos}/{x.ativos+y.ativos} |')
    return '\n'.join(rows)
def chart():
    g=q[(q.modelo=='A8')&(q.lado=='SELL')].sort_values(['ano','trimestre'])
    body='<h2>A8 · SELL por trimestre</h2><p>Lucro líquido em US$ · <span style="color:#69ddc4">Base</span> e <span style="color:#ffbe73">custos altos</span>. A linha horizontal indica zero.</p>'
    base=g[g.cenario=='base'].liquido.tolist()
    alto=g[g.cenario=='alto'].liquido.tolist()
    body+='<section><svg viewBox="0 0 1000 310" role="img" aria-label="Resultado do SELL H1 e H4 até oito horas em cada trimestre" style="min-width:790px;width:100%"><path stroke="#53718a" d="M15 192H985"/>'
    for j,(x,y) in enumerate(zip(base,alto)):
        center=65+j*124
        for amount,color,dx in [(x,'#69ddc4',-25),(y,'#ffbe73',25)]:
            h=abs(amount)*.69
            pos=192-h if amount>=0 else 192
            label=pos-8 if amount>=0 else pos+h+18
            body+=f'<rect x="{center+dx-18}" y="{pos}" width="36" height="{h}" fill="{color}" rx="2"/><text x="{center+dx}" y="{label}" text-anchor="middle" font-size="13" fill="{color}">{money(amount)}</text>'
        body+=f'<text x="{center}" y="284" font-size="14" fill="#e3edf4" text-anchor="middle">{2025+j//4} · T{1+j%4}</text>'
    return body+'</svg></section>'

def build_html(intro,method):
    title='EURUSD · Gen 1.3'
    head="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>EURUSD · Gen 1.3</title><style>
    *{box-sizing:border-box}body{margin:0 auto;padding:clamp(12px,3vw,42px);max-width:1440px;background:#0c1320;color:#e5edf8;font:15px/1.55 system-ui}
    h1{font-size:34px;letter-spacing:-1px;margin:10px 0}h2{font-size:21px}p{max-width:1000px;color:#c7d4e8}small{color:#82cfed;font-weight:650;letter-spacing:1px}
    section{overflow:auto;border:1px solid #32445e;border-radius:10px;max-height:72vh}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap;font-size:14px}
    td,th{border-bottom:1px solid #27374c;text-align:right;padding:8px 12px}td:nth-child(-n+2),th:nth-child(-n+2){text-align:left}
    th{background:#203551;position:sticky;top:0}tbody tr:hover{background:#1a324e}tr.ref{background:#17263c}.pos{color:#75e4bd}.neg{color:#ffa397}
    details{margin:22px 0}summary{cursor:pointer;color:#92d1ff}select{background:#16263b;color:white;border:1px solid #567090;padding:8px;border-radius:6px;margin:4px 12px 6px 0}
    label{display:inline-block}a{color:#89d7fc}#note{font-size:14px}</style>
    <small>ORACLE PRO &nbsp; / &nbsp; PESQUISA LOCAL</small><h1>EURUSD · Gen 1.3</h1>
    <p>2025 e 2026 até 18 de dezembro às 17h UTC · US$ 10.000 por carteira anual · Risco por entrada de até 0,50% · 8 trimestres</p>"""
    head+=''.join('<p>'+html.escape(p)+'</p>' for p in intro.split('\n') if p)
    head+="""
    <h2>Comparar regras</h2>
    <label>Direção <select id="side"><option>BUY</option><option>SELL</option></select></label>
    <label>Custos <select id="cost"><option value="base">Base</option><option value="alto">Altos</option></select></label>
    <label>Experimento <select id="exp"><option value="">Todos</option><option value="A">A · H1/H4</option><option value="B">B · M15/H1</option><option value="C">C · Alvo 3R</option><option value="D">D · Sessões</option><option value="E">E · Sobreposição</option><option value="F">F · Tendência diária</option></select></label>
    <p id="note">Valores em US$. DD é a maior queda percentual desde um pico. T indica técnica, X indica XGBoost e EV exige expectativa maior que 0,05R. Custos incluem swap. A última coluna conta trimestres positivos sobre trimestres com operações.</p>
    <section><table><thead><tr><th>Código</th><th>Regra</th><th>Ref.</th><th>N 25</th><th>Custo 25</th><th>Líquido 25</th><th>DD 25</th><th>N 26</th><th>Custo 26</th><th>Líquido 26</th><th>DD 26</th><th>Trim. +</th></tr></thead><tbody id="results"></tbody></table></section>
    """+chart()+"""
    <p><a href="https://deriv.com/terms-and-conditions/trading-terms">Deriv · condições de negociação, seção 5.3</a></p>
    <details><summary>Método, limites e reprodução</summary>"""
    for p in method.splitlines():
        if p:head+=('<h2>'+html.escape(p[3:])+'</h2>' if p.startswith('## ') else '<p>'+html.escape(p)+'</p>')
    head+='</details><script>const data='+a.to_json(orient='records')+', order='+json.dumps(order)+';'
    head+="""
    const el=id=>document.getElementById(id),fmt=n=>n.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2});
    function render(){
      const rows=data.filter(r=>r.lado===el('side').value && r.cenario===el('cost').value), exp=el('exp').value;
      const output=el('results'); output.replaceChildren();
      for(const k of order){
        const ref=['A1','B1','T','X','EV','3R','U','O'].includes(k);
        const groups={A:['A1','A2','A4','A8'],B:['B1','B2','B4'],C:['X','EV','3R','C'],D:['X','EV','U','D','DL','DN'],E:['X','EV','O','E'],F:['T','X','EV','FT','FX','FE']};
        if(exp && !groups[exp].includes(k))continue;
        const [x,y]=rows.filter(r=>r.modelo===k).sort((a,b)=>a.ano-b.ano);
        const tr=output.insertRow(); if(ref)tr.className='ref';
        function put(value,css=''){let c=tr.insertCell(); c.textContent=value; c.className=css}
        put(k);put(x.regra);put(x.controle);
        for(const r of [x,y]){put(r.n);put(fmt(r.custos));put(r.n?fmt(r.liquido):'—',r.liquido>0?'pos':r.liquido<0?'neg':'');put(r.n?fmt(r.dd_pct)+'%':'—')}
        put((x.positivos+y.positivos)+'/'+(x.ativos+y.ativos));
      }
    }
    for(const s of document.querySelectorAll('select'))s.onchange=render;render();</script></html>"""
    (OUT/'EURUSD-Gen-1.3.html').write_text(head,encoding='utf-8')

intro="A8 SELL foi a única regra a lucrar nos dois anos também com custos altos. Em 2025 o líquido caiu de US$ 83,57 para US$ 33,09 no estresse. Em 2026 caiu de US$ 436,14 para US$ 140,90. As 109 entradas no cenário base tiveram seis trimestres positivos em oito. Com custos altos, apenas quatro ficaram positivos.\nA margem de 2025 é pequena. Sem a melhor operação daquele ano, restariam US$ 1,53 na base e −US$ 48,16 no estresse. Sem as três melhores, os resultados da base foram −US$ 161,34 em 2025 e +US$ 182,47 em 2026. O próximo teste deve priorizar dados de outro período e a sensibilidade ao prazo, antes de qualquer implantação.\nNo SELL H1/H4 de 2026, o prazo de uma hora encerrou 104 de 109 posições por tempo. Com oito horas, foram 29 de 77. Os custos totais caíram de US$ 282,50 para US$ 213,22. Tanto o caminho dos preços quanto as entradas seguintes mudam quando a posição fica aberta.\nNo BUY com filtro EV, passar para o alvo de 3R elevou o líquido de 2026 de US$ 311,80 para US$ 436,94. Em 2025, o prejuízo recuou de US$ 867,80 para US$ 733,84. A direção diária não explica sozinha a diferença. Das 84 compras EV em 2025, as 62 alinhadas à alta diária somaram −US$ 840,25. Já em 2026, as 20 compras contra a baixa diária contribuíram US$ 385,58. Essa divisão descreve operações passadas e não valida operar contra a tendência."
method="## Período e controles\n\nHistórico M1 da Deriv Demo de 2024 a 18/12/2026 às 17h UTC, agregado em velas fechadas. O ano de 2024 fornece o histórico de treino inicial. Os testes cobrem oito trimestres desde janeiro de 2025. O último é parcial. As carteiras começam cada ano com US$ 10.000 e mantêm o saldo dentro do ano. Não somar as direções, as estratégias ou os cenários como se fossem uma carteira.\n\nCada um dos 16 treinos do XGBoost usa uma direção e somente resultados de operações anteriores ao trimestre, excluindo também a última hora de entradas. O modelo prevê o resultado líquido em R da oportunidade técnica original. As 4.440 previsões coincidem com a Gen 1.2. As regras técnicas permanecem fixas nos oito blocos. Os 11.030 negócios dos oito controles foram conferidos linha por linha contra a 1.2. Os períodos já participaram de outras pesquisas. A escolha posterior das variantes aumenta o risco de selecionar ganhos casuais.\n\n## Desenho dos seis testes\n\n- A compara o sinal técnico H1 com H4 alinhado, com saída em até 1h, 2h, 4h ou 8h. B testa M15 com H1 alinhado por até 1h, 2h e 4h. A1 e B1 são os controles. Usamos os mesmos candidatos e a mesma lógica de stop e alvo da Gen 1.2. A duração de cada posição afeta a próxima entrada e o tamanho do lote quando há reserva de swap. A8 é uma estratégia técnica sem XGBoost.\n- T é a técnica M5 da Gen 1.1, com filtro de direção superior M15/H1. X filtra os candidatos T por expectativa líquida positiva do XGBoost. EV exige mais de 0,05R. Os controles 3R, U e O aplicam a X, respectivamente, alvo de 3R, união e interseção das sessões. Não há troca de treino entre variantes.\n- C aplica alvo de 3R ao filtro EV. R inclui o deslizamento planejado do stop. D adiciona a EV a união das sessões de Londres e Nova York. DL e DN mostram cada cidade isolada. E exige sobreposição. As janelas locais são das 08h às 17h, excluída a hora final, respeitado o horário de verão. A janela global continua valendo. C e D foram propostas para BUY e E para SELL. Avaliamos também o sentido inverso em carteiras separadas.\n- F exige direção diária favorável à entrada usando a última vela D1 encerrada em UTC, sem sábado ou domingo. EMA20 acima da EMA50 por mais de 0,015% do preço e inclinação positiva da EMA20 em duas barras para BUY, condição oposta para SELL. FT aplica o filtro à técnica T, FX a X e FE a EV. Os experimentos C a F mantêm o limite de uma hora. Não há combinação entre as seis famílias.\n\n## Execução, custos e risco\n\nEntradas das 02h às 19h UTC inclusive, na abertura M1 após o sinal. Uma posição por carteira. Stop de 1,8 ATR com distância mínima da corretora e margem, alvo original de 3 ATR ajustado pela força, relação mínima de 1,2 antes da troca de alvo. Intervalo desde a entrada de pelo menos 15 minutos, 30 após perda e 60 após três ou mais perdas seguidas. A queda diária de 3% do saldo bloqueia novas entradas. Sem proteção móvel ou gestão multimoeda da demo.\n\nO orçamento é 0,50% do saldo por entrada. Lotes arredondados para baixo em passos de 0,01. Para prazos que podem chegar ao rollover, reservamos o swap no cálculo do lote, debitado apenas se houver exposição na nova sessão. Saltos de preço podem ultrapassar esse orçamento. O DD considera liquidação a cada fechamento M1 e na saída. A queda intraminuto pode ser maior. Em caso de dois extremos atingidos na mesma vela, vale a abertura primeiro e depois a prioridade do stop.\n\nO cenário base usa spread do minuto anterior com piso de 0,8 pip e 0,1 pip adverso por execução a mercado. O cenário alto multiplica spread e swap por 1,5 e eleva o deslizamento a 0,3 pip. Sem deslizamento adicional no alvo ou comissão separada. O custo total inclui spread, deslizamento e swap uma vez. Os preços são uma aproximação por minuto e não reproduzem cada tick. As operações podem mudar entre cenários.\n\nA virada da sessão segue 17h de Nova York, equivalente à passagem após 20h59 ou 21h59 UTC. A fonte do horário é a seção 5.3 das condições da Deriv. O snapshot local do MT5 em forex-20261215 fornece o custo estimado por lote de US$ 11,44 para BUY e US$ 2,64 para SELL, triplo na quarta-feira. Não há série diária das taxas históricas. Encerramos dez minutos antes da virada nas sextas, em 24/12 e em 31/12, e também no limite de cada trimestre ou da amostra. Se faltar a cotação do minuto de vencimento, usamos a primeira abertura disponível.\n\n## Arquivos\n\nO CSV de comparação identifica a referência de cada regra, a variação do lucro e do DD em pontos percentuais, o swap, os negócios encerrados por prazo e o resultado retirando os três melhores negócios sem recalcular os lotes. O CSV de regimes detalha as operações por tendência diária e por volatilidade M5 em relação à mediana móvel de 5.760 barras, com cortes de 0,75 e 1,25. A separação de operações já executadas é descritiva. A simulação do filtro diário refaz a sequência e o dimensionamento.\n\nPara reprodução, execute eur13_prep.py, eur13.py, eur13_check.py e eur13_report.py em docs/backtests, com a raiz do projeto, docs/backtests e deployed/pilot/engine no PYTHONPATH. São necessários os módulos e pacotes locais, o cache M1 da Gen 1.1, os dados de especificação e os controles da Gen 1.2. O pacote traz os scripts e os resultados derivados."
a8=a[(a.modelo=='A8')&(a.lado=='SELL')]
assert a8.liquido.min()>0 and abs(a8.liquido.sum()-693.6984)<.0001
assert set(a.groupby(['modelo','lado']).liquido.min().loc[lambda x:x>0].index)=={('A8','SELL')}
pct=-100*t.liquido/(t.saldo-t.liquido)
intro+=f'\nForam simuladas {len(t)} operações, com repetições entre cenários e regras. Em {(pct>.5000001).sum()} casos a perda superou o orçamento de 0,50% do saldo. A pior foi {money(pct.max())}%. Houve {int(t.ambiguo.sum())} empate intraminuto e {(t.motivo=="lacuna").sum()} saídas na primeira abertura disponível após o prazo.'
build_html(intro,method)
parts=['# EURUSD · Gen 1.3',intro, 'Valores em US$. N conta operações, DD mede a maior queda percentual desde um pico. A última coluna mostra quantos dos trimestres com entradas terminaram em lucro. Controles e variantes compartilham sinais. Os resultados não são somáveis.']
for cost,title in [('base','Base'),('alto','Custos elevados')]:
    for side in ['BUY','SELL']:
        parts.extend(['## '+side+' · '+title,table(side,cost)])
parts.extend([method,'[Deriv · condições de negociação, seção 5.3](https://deriv.com/terms-and-conditions/trading-terms)'])
(OUT/'EURUSD-Gen-1.3.md').write_text('\n\n'.join(parts)+'\n',encoding='utf-8')
(OUT/'fontes.csv').write_bytes((OLD/'fontes.csv').read_bytes())
paths=[*sorted(OUT.glob('*.csv')),OUT/'EURUSD-Gen-1.3.md',OUT/'EURUSD-Gen-1.3.html']
scripts=Path(__file__).parent
paths.extend(scripts/k for k in ['eur13_prep.py','eur13.py','eur13_check.py','eur13_report.py','eur12.py','eur11.py','eur11_cnn.py','eur11_data.py'])
archive=OUT/'EURUSD-Gen-1.3.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in paths:z.write(p,p.name)
    z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in [*paths,P/'cache.pkl']))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    print(archive,len(z.namelist()),archive.stat().st_size)
