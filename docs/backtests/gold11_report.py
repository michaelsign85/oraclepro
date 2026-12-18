from gold11 import OUT
import pandas as pd
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
def num(x,d=2):
    return f'{x:,.{d}f}'.replace(',','@').replace('.',',').replace('@','.')
def span(x):
    return '<span class="'+('pos' if x>0 else 'neg' if x<0 else '')+'">'+num(x)+'</span>'
def table(header,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in header.split('|'))+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'




page="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>XAU · Oracle Pro Ouro 1.1</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;margin:0;background:#eef2f7;color:#142942}
main{max-width:1350px;margin:auto;padding:clamp(12px,3vw,36px)}section,header,details{background:white;border:1px solid #dae2ea;border-radius:14px;padding:clamp(14px,3vw,26px);margin:14px 0}
header{background:#10263c;color:white}header small{color:#73e7c3;letter-spacing:1.5px}h1{font-size:clamp(24px,4vw,39px);line-height:1.15}h2{font-size:21px;margin-top:0}p,li{max-width:94ch}summary{cursor:pointer;font-weight:650}table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}th,td{padding:9px;text-align:right;border-bottom:1px solid #e4eaf2}th:first-child,td:first-child{text-align:left}th{background:#e9f0f8;color:#335579}tr:hover{background:#fff1cd}.scroll{overflow:auto;margin:15px 0}li{margin:7px 0}small{color:#4f6279}.neg{color:#ac302f}.pos{color:#006946}.pos,.neg{font-weight:650}a{color:#9bf1dd;padding-right:20px}
</style><main><header><small>ORACLE PRO &nbsp; / &nbsp; QUANTLAB Ouro 1.1 &nbsp; / &nbsp; XAUUSD</small>



<h1>Ouro · técnica e dois filtros XGBoost</h1>
<p>Deriv Demo · XAUUSD · 2025 e 2026 até 18/12 às 04h UTC · 0,50% por operação · em US$</p>
<a href="#anual">Resultados anuais</a><a href="#entrada">Entrada isolada</a><a href="#mes">Meses</a><a href="#metodo">Método</a></header>"""
s=pd.read_csv(OUT/'resumo.csv')
m=pd.read_csv(OUT/'mensal.csv')
d=pd.read_csv(OUT/'operacoes.csv')
assert len(s)==72 and len(d)==s.n.sum() and s.max_risk.max()<=.500001
keys=['year','scenario','mode','strategy','portfolio']
for key,group in d.groupby(keys):
    r=s.set_index(keys).loc[key]
    assert abs(group.net.sum()-r.net)<.011 and abs(group.cost.sum()-r.cost)<.011
    assert ((10000+group.net.cumsum()-group.equity).abs()<.011).all()
    assert (group.risk<=(group.equity-group.net)*.005+.001).all()
    assert group.entry.is_monotonic_increasing
    assert (group.side==key[4]).all() or key[4]=='Ambos'
    if key[3]!='Técnica':assert (group['old' if key[3]=='Antigo' else 'new']>=0).all()
s['label']=s.strategy.map({'Antigo':'XGB antigo','Novo':'XGB novo','Técnica':'Técnica pura'})
base=s[(s.scenario=='Base')&(s['mode']=='Própria')]
def view(year,mode):
    q=s[(s.year==year)&(s['mode']==mode)]
    z=q[q.scenario=='Alto'].set_index(['strategy','portfolio'])
    rows=[]
    for r in q[q.scenario=='Base'].sort_values(['portfolio'],kind='stable').itertuples():
        high=z.loc[r.strategy,r.portfolio]
        rows.append([r.label,r.portfolio,r.n,num(r.win_pct,1)+'%',num(r.cost),span(r.net),num(r.dd_usd),num(r.dd_pct)+'%',num(r.pf),r.early,span(high.net),num(high.dd_pct)+'%'])
    return table('Estratégia|Carteira|Ordens|Acerto|Custo|Líquido|DD US$|DD %|Fator lucro|Saídas IA|Líq. elevado|DD elevado',rows)
page+='<section id="anual"><h2>01 · Comparação com as saídas de cada modelo</h2><p>BUY, SELL e Ambos são carteiras independentes. Cada ano recomeça com US$ 10.000. A carteira combinada divide o capital e o limite de uma posição entre os lados.</p>'
for y in [2025,2026]:
    page+=f'<h3>{y}</h3>'+view(y,'Própria')
page+='''<p>O drawdown (DD) mede a maior queda desde o pico, com marcação no fechamento de cada minuto e ao sair. As máximas percentual e monetária podem ocorrer em datas diferentes. O fator de lucro divide os ganhos líquidos acumulados pelas perdas em módulo.</p></section>
<section id="entrada"><h2>02 · Isolando apenas a seleção de entradas</h2><p>Retirei a decisão de saída antecipada dos dois XGBoost. O stop, alvo e prazo são comuns às três alternativas. A técnica pura é a mesma referência da seção anterior.</p>'''
for y in [2025,2026]:
    page+=f'<h3>{y}</h3>'+view(y,'Comum')
page+='</section><section id="mes"><h2>03 · Resultado líquido por mês</h2><p>Cenário base com saída própria. Agosto a dezembro de 2026 podem incluir exemplos usados pelos modelos. Dezembro de 2026 está incompleto.</p>'
for side in ['Ambos','BUY','SELL']:
    a=m[(m.scenario=='Base')&(m['mode']=='Própria')&(m.portfolio==side)].pivot(index='month',columns='strategy',values='net').reindex(columns=['Técnica','Antigo','Novo']).fillna(0)
    print(side,(a>0).groupby(a.index.str[:4]).sum(),a.groupby(a.index<'2026-08').sum())
    page+=f'<details {"open" if side=="Ambos" else ""}><summary>{side}</summary>'+table('Mês|Técnica pura|XGB antigo|XGB novo',[[t]+[span(x) for x in row] for t,row in a.iterrows()])+'</details>'
page+='''</section><section id="metodo"><h2>04 · Como interpretar o teste</h2>
<p><b>Estudo retrospectivo.</b> Modelos congelados em dezembro de 2026, com hashes conferidos. O antigo (42d7322e / 36a55a39) foi treinado com agosto e setembro de 2026. A rotina adaptativa do novo (5d039be7 / faa61b7e) incorpora dados até dezembro. Não foi possível confirmar a última data exata do treino privado. Nenhum ano equivale a uma validação futura. Mesmo 2025 é anterior à criação dos modelos.</p>
<ul><li>Usei 693.451 velas M1 do histórico Deriv Demo após retirar duplicatas e pontos isolados. A conferência com o MT5 cobriu 99.932 velas M1, 99.986 M5 e 45.995 M15. O cálculo espera 100 H1 para aquecimento, usa indicadores M5 fechados e o último H1 encerrado. A primeira proposta é de 08/01/2025.</li>
<li>A reconstrução técnica usa o perfil de metais do projeto, votação técnica com rede neutra e o seletor do Automatic Gold. Cada XGBoost aceita apenas escore positivo. Na saída própria, revisa uma vez a primeira perda entre o terceiro e o nono minuto e fecha se o escore for positivo.</li>
<li>O stop inicial é de 2 ATR e o alvo de 3 ATR, com os ajustes de regime e estratégia do ouro. Prazo de 60 minutos. Sem movimentar o stop. O stop prevalece em toques ambíguos. Excluí janelas incompletas, o bloqueio próximo de meia-noite e entradas entre 20h e 23h UTC para evitar a virada da sessão. Sem swap ou comissão adicional.</li>
<li>Entrada na abertura do minuto seguinte ao sinal. Spread registrado no minuto fechado anterior, usando o último positivo na ausência de valor. Deslizamento de 0,02 por onça na entrada e nas saídas a mercado ou stop. O cenário elevado multiplica o spread por 1,5 e usa deslizamento de 0,05. Limite de 45 pontos. O custo usa a média dos spreads de entrada e saída mais o deslizamento e já está no líquido.</li>
<li>Uma posição, intervalo mínimo de 15 minutos entre entradas, bloqueio diário a partir de 3% de perda realizada. Lote em passos de 0,01 até 1 lote. Risco calculado sobre saldo, com deslizamento de stop incluído. Saltos de preço podem exceder o previsto.</li>
<li>Para separar os modelos, ficaram fora do teste os filtros gerais do Head Trader, Bull vs Bear, exposição entre ativos, gestor SPM e trailing. O histórico M1 não informa a sequência dos ticks. As simulações não reproduzem todas as decisões da VPS.</li></ul></section></main></html>'''
(OUT/'Ouro-1.1.html').write_text(page,encoding='utf8')
with ZipFile(OUT/'Ouro-1.1.zip','w',ZIP_DEFLATED) as pack:
    for name in ('Ouro-1.1.html','resumo.csv','operacoes.csv','mensal.csv'):pack.write(OUT/name,name)
with ZipFile(OUT/'Ouro-1.1.zip') as pack:assert pack.testzip() is None
assert page.count('<table>')==page.count('</table>')==7
print(len(d),len(page),s.max_risk.max())
