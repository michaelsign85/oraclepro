"""Checks and self-contained report for EURUSD 1.1."""
from eur11_data import *
from zipfile import ZipFile,ZIP_DEFLATED
NAMES=dict(A='CNN-GRU + técnica',B='Técnica pura',C='Técnica + XGBoost',D='Tendência M15 + H1',E='Reteste M15 + M1',F='Reversão lateral')
KEY=['ano','cenario','modelo','lado']

def validate():
    a,q,t=[pd.read_csv(OUT/(k+'.csv')) for k in ['anual','trimestral','operacoes']]
    assert len(a)==48 and len(q)==192 and not a.duplicated(KEY).any()
    assert not q.duplicated(KEY+['trimestre']).any()
    assert (q.groupby(KEY).size()==4).all()
    cols=['n','ganhos','bruto','custos','liquido']
    assert np.allclose(q.groupby(KEY)[cols].sum(),a.set_index(KEY).sort_index()[cols],atol=1e-5)
    assert np.allclose(t.bruto-t.custo,t.liquido,atol=1e-6)
    assert t.custo.min()>0 and t.lote.min()>=.01 and t.lote.max()<=50
    assert (t.risco<=(t.saldo-t.liquido)*.005+1e-5).all()
    for key,g in t.groupby(KEY):
        assert np.allclose(g.saldo,10000+g.liquido.cumsum())
        assert (pd.to_datetime(g.entrada).values[1:]>=pd.to_datetime(g.saida).values[:-1]).all()
        row=a.set_index(KEY).loc[key]
        assert len(g)==row.n and abs(g.liquido.sum()-row.liquido)<1e-4 and abs(g.custo.sum()-row.custos)<1e-4
    for k,n in [('a',9),('c',16)]:
        u=pd.read_csv(OUT/f'treino_{k}.csv')
        assert len(u)==n and (u.fim_rotulo<u.teste).all()
    print('ordens',len(t),'ambiguas',t.ambiguo.sum(),'gaps acima do orcamento',(t.liquido< -t.risco-1e-6).sum())
    win=q.assign(win=q.liquido>0).groupby(KEY).win.sum()
    a=a.join(win,on=KEY)
    return a,q,t

def number(x):
    return f'{x:,.2f}'.replace(',','_').replace('.',',').replace('_','.')

def table(a):
    lines=['| Estratégia | Lado | N | Ganhos | Bruto | Custos | Líquido | DD US$ | DD % | Trim. positivos |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in a.sort_values(['modelo','lado']).itertuples():
        data=' | '.join(number(x) for x in [r.bruto,r.custos,r.liquido,r.dd_usd,r.dd_pct])
        lines.append(f'| {r.modelo} · {NAMES[r.modelo]} | {r.lado} | {r.n} | {r.ganhos} | {data} | {r.win}/4 |')
    return '\n'.join(lines)

def report():
    a,q,t=validate()
    rows=[]
    for key,g in t.groupby(KEY):
        rows.append(dict(zip(KEY,key),custo_medio_R=(g.custo/g.risco).mean(),liquido_medio_R=(g.liquido/g.risco).mean(),
                         sem_melhor=g.liquido.sum()-g.liquido.max(),sem_3=g.liquido.sum()-g.liquido.nlargest(3).sum(),
                         saldo_minimo=g.saldo.min(),excessos=(g.liquido< -g.risco-1e-6).sum()))
    diag=pd.DataFrame(rows)
    diag.to_csv(OUT/'sensibilidade.csv',index=False,float_format='%.6f')
    print(a.query("cenario=='base'").sort_values(['modelo','lado','ano'])[['modelo','lado','ano','n','custos','liquido','dd_pct','win']].round(2).to_string(index=False))
    print(diag.merge(a).query("liquido>0")[KEY+['liquido','sem_melhor','sem_3','custo_medio_R']].round(3).to_string(index=False))
    print(a.query("cenario=='alto' and modelo=='A'").round(2))
    print('total positivo',int((a.liquido>0).sum()))
    lines=['# EURUSD · Gen 1.1 · Oracle Pro','',
    'Pesquisa local de 01/01/2025 até 18/12/2026 às 17h UTC. O último trimestre está incompleto. Usamos o histórico M1 Deriv Demo e agregamos os demais períodos. As carteiras de US$ 10 mil são independentes por ano, direção, estratégia e cenário. Os saldos seguem de um trimestre ao seguinte. Somar BUY e SELL ou os dois anos não representa uma carteira única.','','## Resultados principais','']
    for year in (2025,2026):
        g=a[(a.ano==year)&(a.cenario=='base')]
        top=g.loc[g.liquido.idxmax()]
        stress=a[(a.ano==year)&(a.cenario=='alto')&(a.modelo==top.modelo)&(a.lado==top.lado)].iloc[0]
        lines.append(f'- {year} teve {len(g[g.liquido>0])} de 12 resultados positivos. O maior líquido foi {top.modelo} {top.lado} com US$ {number(top.liquido)} em {top.n} operações. No cenário alto ficou em US$ {number(stress.liquido)}.')
    lines+=['','## Como ler as tabelas','',
    'Valores em dólares, exceto contagens e percentuais. Ganhos conta negócios positivos. Bruto é a variação atribuída a preços médios nos mesmos negócios. Custos incluem spread e deslizamento, já descontados uma vez no líquido. DD mede a pior queda do patrimônio a partir de um pico, marcando a liquidação no fechamento de cada M1 e na saída. A queda percentual e a monetária podem ocorrer em datas diferentes. Oscilações dentro do minuto podem ser maiores.']
    for cost,caption in [('base','Base'),('alto','Custos altos')]:
        for year in (2025,2026):
            lines+=['',f'## {caption} · {year}','',table(a[(a.ano==year)&(a.cenario==cost)])]
    lines+=['','## Estabilidade por trimestre','',
    'Resultado líquido em US$ no cenário base. A coluna final subtrai os três maiores resultados sem recalcular os lotes. É uma medida de concentração.','',
    '| Modelo | Lado | Ano | T1 | T2 | T3 | T4 | Sem os três melhores |','|---|---|---|---:|---:|---:|---:|---:|']
    for r in diag.query("cenario=='base'").sort_values(['modelo','lado','ano']).itertuples():
        g=q[(q.ano==r.ano)&(q.cenario=='base')&(q.modelo==r.modelo)&(q.lado==r.lado)]
        nums=' | '.join(number(x) for x in [*g.sort_values('trimestre').liquido,r.sem_3])
        lines.append(f'| {r.modelo} | {r.lado} | {r.ano} | {nums} |')
    lines+=['',"""## O que foi testado

- A reconstrói a CNN-GRU com duas convoluções e duas GRU, usando 60 M5 e 11 variáveis, normalizadas em 481 barras. O extrator foi treinado em 16 mil exemplos de EURUSD no fim de 2024 por quatro épocas, com semente 1101. A camada logística é recalibrada a cada trimestre nos 18 mil exemplos anteriores. Votos opostos são vetados. A direção da próxima M5 é o alvo da rede. Os pesos de dezembro de 2026 da demo introduziriam informação futura. A é uma aproximação histórica do sinal, sem o extrator multimoedas da VPS.
- B usa os votos de médias, RSI, MACD, bandas, estocástico e momento, com a rede neutra. A e B exigem força de 0,35, regime direcional M5, MACD alinhado, filtros de bandas e direção superior M15/H1. Stop de 1,8 ATR M5, alvo de 3 ATR ajustado pela força e mínimo de 1,2 vezes a distância do stop.
- C filtra as oportunidades da B pelo retorno esperado líquido maior que zero em unidades de risco. São dois XGBoost separados por direção, recalibrados com janela expansiva desde 2024. O alvo simula cada oportunidade elegível isolada com custos base. Há uma hora de separação para os rótulos de treino. As previsões de C são mantidas no estresse.
- D usa o padrão Tendência 8 do Alpha Hunter no M15 e confirmação da EMA 20/50 e inclinação em H1. Stop de 1,5 ATR M15 e alvo de 2R.
- E exige rompimento da máxima ou mínima das 20 M15 anteriores, reteste em até quatro M15 e confirmação por fechamento além do extremo da M1 anterior em até cinco minutos. Stop no extremo da estrutura com um ponto adicional e alvo de 2R.
- F exige regime lateral no M5, retorno para dentro da banda de Bollinger, candle de reação e RSI7 até 40 para compra ou a partir de 60 para venda. Stop além do extremo das dez M5 e alvo de 2R.

## Execução e limites da comparação

Os oito blocos de teste avançam um trimestre por vez. Os sinais só usam velas fechadas e a execução é na próxima abertura M1. As regras B, D, E e F permanecem fixas. Os testes usam preços já estudados em gerações anteriores e não representam oito amostras independentes de pesquisa. Não há execução pelo Head Trader, Bull vs Bear, Risk Wall, gestão intermercados, trailing ou saídas discricionárias da demo.

Só há uma posição por carteira. Entradas das 02h às 19h UTC, sem atravessar o rollover. Saída por stop, alvo ou após 60 minutos. Em empate intraminuto o stop tem prioridade, respeitada a abertura. Intervalo mínimo contado desde a entrada de 15 minutos, 30 após perda e 60 após pelo menos três perdas consecutivas. Novas entradas são suspensas no dia se o saldo cair 3% desde a abertura.

Orçamento de 0,50% do saldo até o stop com deslizamento planejado. Volume entre 0,01 e 50 lotes, arredondado para baixo ao centésimo. Cada ponto vale US$ 1 por lote. A distância mínima do stop considera 20 pontos, dois de margem, spread e deslizamento. Saltos de preço podem ultrapassar o risco previsto.

Spread da M1 anterior com piso de oito pontos (0,8 pip), conforme nove entradas observadas na demo. No cenário alto multiplicamos por 1,5. Deslizamento de um ponto por execução a mercado na base e três no cenário alto. Alvo limitado ao preço contratado. Sem comissão separada ou swap. Os candles não revelam o spread exato de cada execução. Recalculamos stops, lotes, preenchimentos e trajetória para cada cenário.
""",f'Em {len(t)} operações simuladas somando os dois cenários, houve {t.ambiguo.sum()} empates e {(t.liquido< -t.risco-1e-6).sum()} perdas acima do orçamento planejado por execução do stop além do preço solicitado.',
    '', '## Reprodução local','',
    'No repositório oraclepro, inclua a raiz, deployed/pilot/engine e docs/backtests no PYTHONPATH. Execute em ordem eur11_data.py, eur11_cnn.py, eur11.py e eur11_report.py. Os arquivos HCC do terminal, a captura local e os pacotes locais são necessários. fontes.csv contém as impressões SHA-256 dos históricos. Os CSV de treino mostram a última data de rótulo antes de cada teste. Na auditoria de C, 1 é BUY e −1 é SELL. O horário de saída é o fim da barra M1 que contém a execução.']
    report_path=OUT/'EURUSD-Gen-1.1.md'
    report_path.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    with ZipFile(OUT/'EURUSD-Gen-1.1.zip','w',compression=ZIP_DEFLATED) as archive:
        for path in [report_path,*sorted(OUT.glob('*.csv')),*sorted(Path(__file__).parent.glob('eur11*.py'))]:
            archive.write(path,path.name)

if __name__=='__main__': report()
