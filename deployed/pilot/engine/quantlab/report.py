"""Self-contained local report. No script, third-party resources or raw provider HTML."""
from datetime import datetime, timezone
from html import escape


def cell(value):
    return escape(str(value)) if value is not None else '—'


def number(value):
    return f'{value:,.2f}'.translate(str.maketrans('.,', ',.')) if value is not None else '—'


def table(head, rows):
    columns = ''.join(f'<th>{cell(c)}</th>' for c in head)
    body = ''.join('<tr>' + ''.join(f'<td>{cell(c)}</td>' for c in row) + '</tr>' for row in rows)
    return f'<div><table><thead><tr>{columns}</tr></thead><tbody>{body}</tbody></table></div>'


def render(data):
    title = data.get('symbol', 'Entradas observadas')
    source = data['model'] or 'Heurística local · sem GPT'
    sections = [f'<header>ORACLEPRO &nbsp; / &nbsp; QUANTLAB · {cell(data["policy"])}</header>',
                f'<h1>{cell(title)}</h1><strong>{cell(source)}</strong> · somente pesquisa · sem ordens',
                f'<p>Novas consultas: {data["calls"]} · Tokens de entrada / saída nesta execução: '
                f'{data["tokens_in"]} / {data["tokens_out"]}</p>']
    if data.get('exit_study'):
        sections.append('<aside>Estudo de saídas · BTCUSD com entrada PULLBACK fixa. Cada regra altera somente a gestão posterior à entrada. Teste local, sem ordens.</aside>')
    if data.get('regime_study'):
        sections.append('<aside>Regimes M5 · ' + ('Validação cronológica' if data.get('plan') else 'Seleção exploratória')
                        + ' · O limiar é aplicado depois das proteções. Não há autorização de negociação.</aside>')
        if data.get('weights_saved'):
            sections.append(f'<p>Pesos salvos em {cell(data["weights_saved"])}. A data não comprova toda a origem do treino.</p>')
    if data.get('survey'):
        sections.append('<aside>Pesquisa exploratória · seis filtros e dois controles. A seleção deve ser validada em outro período. Não use o maior lucro desta tabela como expectativa futura.</aside>')
    if data.get('plan'):
        plan = data['plan']
        sections.append(f'<h2>Hipótese registrada · {cell(plan["rule"])}</h2><p>{cell(plan["reason"])}</p>'
                        f'<p>Referência: {cell(plan["training_start"])} → {cell(plan["training_end_exclusive"])} (fim exclusivo). '
                        'O planejador escolheu uma regra antes da avaliação; não julgou as entradas individualmente.</p>')
    elif data['model'] and not any(key.startswith(data['model'] + ':') for key in data['votes']):
        sections.append('<aside>Nenhum parecer do modelo disponível.</aside>')
    if any(k.split(':')[0] in ('unavailable', 'reserved', 'error') for k in data['votes']):
        sections.append('<aside>INCOMPLETO · Existem consultas sem resposta. Não atribua o resultado ao modelo.</aside>')
    events = []
    if 'runs' in data:
        sections.append(f'<h2>{cell(data["start"])} → {cell(data["end_exclusive"])} (fim exclusivo, UTC)</h2>')
        rows = []
        for run in data['runs']:
            s = run['summary']
            name = run['costs'] + ' / ' + run['arm']
            rows.append((name, s['trades'], number(s['net']), number(s['drawdown']), number(s['profit_factor']),
                         number(s['expectancy']), run['counts'].get('VETO', 0), run['counts'].get('WAIT', 0)))
            events.extend((name, event) for event in run['decisions'])
        sections.append(table(['Cenário', 'Trades', 'Líquido US$', 'Queda máx. US$', 'Fator de lucro',
                               'Média US$', 'Vetos', 'Espera'], rows))
        if any(not run['summary']['trades'] for run in data['runs']):
            sections.append('<aside>Há cenários sem operações. Resultado zero não comprova vantagem.</aside>')
        if data.get('exit_study'):
            rows = []
            for run in data['runs']:
                x = run['metrics']['excursions']
                rows.append((run['costs'] + ' / ' + run['arm'], number(x['median_mfe']), number(x['median_mae']),
                             f"{x['positive_then_lost']} / {x['losses']}", x['censored'], x['gap_trades']))
            sections.append('<h2>Oscilação antes da saída</h2>')
            sections.append(table(['Cenário', 'MFE mediana US$', 'MAE mediana US$', 'Positivas antes da perda / perdas',
                                   'Velas finais censuradas', 'Trades com lacunas'], rows))
            sections.append('<p>MFE = maior ganho observado. MAE = magnitude da maior perda. Estimativas líquidas com preços de liquidação. '
                            'Na vela que toca stop ou alvo só entra o resultado da saída: não se conhece a ordem dos extremos. '
                            'Lacunas e censura podem subestimar excursões. Um pico observado não é lucro realizável garantido.</p>')
        else:
            sections.append('<p>Motor = referência. Guard = apenas limites locais. Demais cenários = limites + avaliação.</p>')
        sections.append('<p>Cada simulação reinicia com US$ 10.000. Valores incluem custos simulados de negociação, '
                        'não custo da API ou atraso da decisão. Sem promoção automática. Uma janela não prova rentabilidade.</p>')
    else:
        sections.append(f'<p>Observações únicas: {len(data["events"])} · Inválidas: {data["invalid"]}. '
                        'Análise posterior à entrada; não é uma simulação de retorno.</p>')
        events = [(e['symbol'], e) for e in data['events']]
    sections.append('<h2>Diário de avaliações</h2>')
    sections.append(table(['Hora UTC', 'Origem', 'Lado', 'Estratégia', 'Avaliador', 'Voto', 'Motivo'],
                          [(datetime.fromtimestamp(e['at'], timezone.utc).strftime('%Y-%m-%d %H:%M'),
                            name, e['side'], e['strategy'], e['source'], e['vote'], e['reason']) for name, e in events]))
    return '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>OraclePro · QuantLab</title><style>
body{margin:4vw auto;max-width:1180px;padding:0 4vw;background:#0a1320;color:#e1edf8;font:16px/1.5 system-ui}
header,strong{color:#62e8bf}header{letter-spacing:.16em;font-weight:700;font-size:.8rem}h1{font-size:clamp(2rem,5vw,3rem);margin:.4em 0}
h2{margin:2em 0 .65em;font-size:1.2rem}p{color:#a6b9cb}aside{color:#ffd383;background:#352a1d;padding:12px}
div{overflow:auto;border-radius:12px;border:1px solid #26394d}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:13px 12px;white-space:nowrap;border-bottom:1px solid #203147}th{background:#192c42;color:#bcd5ed}
td:last-child{white-space:normal;min-width:70px}tr:hover{background:#11253a}</style><body>''' + ''.join(sections) + '</body></html>'
