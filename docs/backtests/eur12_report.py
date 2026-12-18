"""Build standalone Portuguese research report. Run after eur12_check.py."""
from pathlib import Path
import hashlib,html,json,zipfile
import pandas as pd
from eur11_data import OUT as OLD,P

OUT=OLD.parent/'eurusd-12'
a=pd.read_csv(OUT/'comparacao.csv')
q=pd.read_csv(OUT/'trimestral.csv')
t=pd.read_csv(OUT/'operacoes.csv')
def money(v):
    return f'{v:,.2f}'.replace(',','_').replace('.',',').replace('_','.')
def score(key,side,year,cost='base'):
    return a[(a.modelo==key)&(a.lado==side)&(a.ano==year)&(a.cenario==cost)].iloc[0]

def pair(key,side,cost):
    return [score(key,side,y,cost) for y in (2025,2026)]

order=['T','X','R','A','B','CTL','CTN','CTO','CTU','CXL','CXN','CXO','CXU','DT20','DT30','DT40','DX20','DX30','DX40','E05','E10','E15','E20','FT20','FT25','FT30','FX20','FX25','FX30']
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
def build_html(intro,method):
    title='EURUSD · Gen 1.2'
    head="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>EURUSD · Gen 1.2</title><style>
    *{box-sizing:border-box}body{margin:0 auto;padding:clamp(12px,3vw,42px);max-width:1440px;background:#0c1320;color:#e5edf8;font:15px/1.55 system-ui}
    h1{font-size:34px;letter-spacing:-1px;margin:10px 0}h2{font-size:21px}p{max-width:1000px;color:#c7d4e8}small{color:#82cfed;font-weight:650;letter-spacing:1px}
    section{overflow:auto;border:1px solid #32445e;border-radius:10px;max-height:72vh}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;white-space:nowrap;font-size:14px}
    td,th{border-bottom:1px solid #27374c;text-align:right;padding:8px 12px}td:nth-child(-n+2),th:nth-child(-n+2){text-align:left}
    th{background:#203551;position:sticky;top:0}tbody tr:hover{background:#1a324e}tr.ref{background:#17263c}.pos{color:#75e4bd}.neg{color:#ffa397}
    details{margin:22px 0}summary{cursor:pointer;color:#92d1ff}select{background:#16263b;color:white;border:1px solid #567090;padding:8px;border-radius:6px;margin:4px 12px 6px 0}
    label{display:inline-block}a{color:#89d7fc}#note{font-size:14px}</style>
    <small>ORACLE PRO &nbsp; / &nbsp; PESQUISA LOCAL</small><h1>EURUSD · Gen 1.2</h1>
    <p>2025 e 2026 até 18 de dezembro às 17h UTC · US$ 10.000 por carteira anual · Risco por entrada de até 0,50% · 8 trimestres</p>"""
    head+=''.join('<p>'+html.escape(p)+'</p>' for p in intro.split('\n') if p)
    head+="""
    <h2>Comparar regras</h2>
    <label>Direção <select id="side"><option>BUY</option><option>SELL</option></select></label>
    <label>Custos <select id="cost"><option value="base">Base</option><option value="alto">Altos</option></select></label>
    <label>Experimento <select id="exp"><option value="">Todos</option><option value="AB">A e B · Períodos</option><option value="C">C · Sessões</option><option value="D">D · Custo/ATR</option><option value="E">E · Expectativa</option><option value="F">F · Alvos</option></select></label>
    <p id="note">Valores em US$. DD é a maior queda percentual desde um pico. T indica técnica, X indica XGBoost e R exige alinhamento M5/H1. A última coluna conta trimestres positivos sobre trimestres com operações.</p>
    <section><table><thead><tr><th>Código</th><th>Regra</th><th>Ref.</th><th>N 25</th><th>Custo 25</th><th>Líquido 25</th><th>DD 25</th><th>N 26</th><th>Custo 26</th><th>Líquido 26</th><th>DD 26</th><th>Trim. +</th></tr></thead><tbody id="results"></tbody></table></section>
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
        const ref=['T','X','R'].includes(k);
        if(exp && !ref && !exp.includes(k[0]))continue;
        const [x,y]=rows.filter(r=>r.modelo===k).sort((a,b)=>a.ano-b.ano);
        const tr=output.insertRow(); if(ref)tr.className='ref';
        function put(value,css=''){let c=tr.insertCell(); c.textContent=value; c.className=css}
        put(k);put(x.regra);put(x.controle);
        for(const r of [x,y]){put(r.n);put(fmt(r.custos));put(r.n?fmt(r.liquido):'—',r.liquido>0?'pos':r.liquido<0?'neg':'');put(r.n?fmt(r.dd_pct)+'%':'—')}
        put((x.positivos+y.positivos)+'/'+(x.ativos+y.ativos));
      }
    }
    for(const s of document.querySelectorAll('select'))s.onchange=render;render();</script></html>"""
    (OUT/'EURUSD-Gen-1.2.html').write_text(head,encoding='utf-8')

intro="Nenhuma regra manteve lucro na mesma direção em 2025 e 2026, mesmo com custos base. O teste abrange 26 variantes e três controles. Os 5.825 negócios de referência da Gen 1.1 foram reproduzidos linha a linha. A avaliação permanece local, sem promover modelos.\nEm 2026, XGBoost BUY com alvo de 3R gerou US$ 452,85 em 74 entradas e DD de 3,36%. Sob custos elevados, o resultado ficou em US$ 148,16. Sem os três melhores negócios, o saldo líquido base seria −US$ 3,00. Em 2025, a mesma regra perdeu US$ 1.084,84.\nO filtro independente de expectativa acima de 0,05R no BUY teve três trimestres positivos em 2026. Rendeu US$ 311,80 na base, US$ 181,54 no estresse e US$ 65,17 retirando os três maiores ganhos da base. Em 2025 perdeu US$ 867,80. No SELL, a sobreposição Londres e Nova York com XGBoost passou de −US$ 589,90 em 2025 para US$ 148,54 em 2026 e −US$ 17,25 com custos altos em 2026.\nNas quatro carteiras H1/H4 em custo base, 265 de 281 saídas ocorreram por tempo. No SELL de 2026 houve US$ 181,48 brutos e US$ 282,50 de custos. Antes de combinar filtros, a prioridade de pesquisa é comparar prazos de 1h, 2h e 4h mantendo as mesmas entradas elegíveis e tratando o rollover.\nCom repetições entre regras e cenários, foram simuladas 49.425 execuções. Em 19 delas, concentradas em três horários de entrada, o preço ultrapassou o stop e a perda superou 0,50% do saldo. A maior foi de 0,5081%. Um empate intraminuto foi resolvido pelo simulador."
method="## Regras e limites\n\nDe 01/01/2025 até 18/12/2026 às 17h UTC, em oito blocos trimestrais. O último é parcial. O ano de 2024 fornece histórico anterior. As regras fixas são reaplicadas sem otimização trimestral. Há 16 treinos de XGBoost com janela expansiva, um por lado e trimestre. Cada treino exclui entradas da última hora anterior ao corte e qualquer resultado desconhecido na data de corte. Os modelos estimam o retorno líquido em R de cada oportunidade técnica isolada. A previsão é a mesma nos dois cenários. Os períodos já foram usados para pesquisa na Gen 1.1 e a comparação de várias regras aumenta a possibilidade de resultados casuais.\n\nCada direção, ano, variante e cenário começa com US$ 10.000 em carteira independente. O saldo passa de um trimestre ao próximo dentro do ano. Há uma posição por vez, risco planejado até 0,50% do saldo e lotes de 0,01 a 50, arredondados para baixo. O dia bloqueia novas entradas ao atingir 3% de perda no saldo. O intervalo mínimo desde a entrada é de 15 minutos, 30 após perda e 60 a partir da terceira perda consecutiva. A entrada ocorre na abertura M1 após o sinal, das 02h às 19h UTC inclusive. Prazo de 60 minutos em todos os testes. Operações encerradas ao fim do prazo podem limitar especialmente as estratégias lentas. Apenas velas fechadas para os indicadores. Sem gestão dinâmica de stop, orquestração de carteira ou ordens externas.\n\nO spread observado no minuto anterior tem piso de 0,8 pip. O cenário base inclui 0,1 pip de deslizamento por execução a mercado. O cenário alto multiplica o spread por 1,5 e usa 0,3 pip por execução a mercado. Alvo sem deslizamento adicional. Não há comissão separada nem passagem pelo rollover. Custos já descontados do líquido. A coluna bruto mede a variação atribuída aos preços médios nas mesmas operações. Não equivale a repetir o teste com custo zero. O DD considera a liquidação a cada fechamento M1 e na saída. Extremos dentro do minuto podem ser maiores. Stop tem precedência em empate intraminuto após considerar a abertura.\n\n## Controles e experimentos\n\n- T reproduz a Gen 1.1 B, técnica de M5 com votos, MACD, bandas, regime direcional e filtro superior de M15 e H1. X reproduz a Gen 1.1 C, com o XGBoost exigindo expectativa líquida acima de zero. Cada código de C, D ou F tem uma segunda letra que identifica sua referência. As mudanças são aplicadas individualmente. Um filtro pode liberar uma entrada posterior ao remover uma posição anterior.\n- A e B usam os mesmos votos e distâncias em ATR recalculados no período de entrada. A comparação comum R exige M5 e H1 alinhados. A usa M15 e H1. B usa H1 e H4. A confirmação superior exige diferença relativa entre EMA20 e EMA50 acima de 0,015% na direção da entrada e inclinação da EMA20 concordante. O teste B muda as duas escalas juntas.\n- C aplica janelas de 08h a 17h locais, com início incluso e fim exclusivo e horário de verão de cada cidade. L é Londres, N é Nova York, O é a interseção e U a união. O intervalo global limita o final da sessão americana.\n- D limita o custo previsto de ida e volta (spread conhecido mais dois deslizamentos) a 20%, 30% ou 40% do ATR14 M5. A seleção é recalculada no estresse.\n- E eleva a expectativa mínima do XGBoost de zero para 0,05R, 0,10R, 0,15R e 0,20R. Mantém o mesmo modelo e as mesmas previsões.\n- F troca apenas o alvo por 2R, 2,5R e 3R. R é a distância do stop somada ao deslizamento previsto na saída. O preço alvo é arredondado ao ponto. Conservamos a elegibilidade inicial inclusive o mínimo de retorno/risco. Para X o modelo continua estimando a saída original, isolando a troca de alvo.\n\n## Auditoria\n\nAs operações dos controles T e X foram verificadas linha por linha contra os CSV da Gen 1.1. O arquivo de comparação traz o resultado sem os três melhores negócios, sem redimensionar os demais, a contagem de saídas por prazo, o DD em dólares e o número de trimestres ativos. Zero entradas não representa validação. Os cenários repetem sinais e não devem ser somados.\n\nOs scripts em docs/backtests rodam na ordem eur12.py, eur12_check.py e eur12_report.py com a raiz do projeto, docs/backtests e deployed/pilot/engine no PYTHONPATH. Requerem os módulos do Oracle Pro, o cache histórico local da 1.1 e as referências de operações. A importação do código de indicadores não dispara treino da CNN. O pacote preserva scripts e dados derivados, sem dados de acesso."
build_html(intro,method)
parts=['# EURUSD · Gen 1.2',intro, 'Valores em US$. N conta operações, DD mede a maior queda percentual desde um pico. A última coluna mostra quantos dos trimestres com entradas terminaram em lucro. Controles e variantes compartilham sinais. Os resultados não são somáveis.']
for cost,title in [('base','Base'),('alto','Custos elevados')]:
    for side in ['BUY','SELL']:
        parts.extend(['## '+side+' · '+title,table(side,cost)])
parts.append(method)
(OUT/'EURUSD-Gen-1.2.md').write_text('\n\n'.join(parts)+'\n',encoding='utf-8')
(OUT/'fontes.csv').write_bytes((OLD/'fontes.csv').read_bytes())
paths=[*sorted(OUT.glob('*.csv')),OUT/'EURUSD-Gen-1.2.md',OUT/'EURUSD-Gen-1.2.html']
scripts=Path(__file__).parent
paths.extend(scripts/k for k in ['eur12.py','eur12_check.py','eur12_report.py','eur11.py','eur11_cnn.py','eur11_data.py'])
archive=OUT/'EURUSD-Gen-1.2.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in paths:z.write(p,p.name)
    z.writestr('sha256.txt','\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name for p in [*paths,P/'cache.pkl']))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    print(archive,len(z.namelist()),archive.stat().st_size)
