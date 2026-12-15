"""Verify frozen BTC spot experiment and separately diagnose zero transaction costs."""
import argparse
from html import escape
import json
import math
from pathlib import Path

import gen2
from quantlab import independent as sim, public_data, forward


def reconcile(out, report):
    if report['protocol'] != forward.PROTOCOL or report['gate']['rule'] not in (sim.CASH, report['plan']['choice']):
        raise ValueError('Inconsistent protocol')
    if json.loads((out/'choice.json').read_bytes())['value']['choice'] != report['plan']['choice']:
        raise ValueError('Unexpected selection')
    if json.loads((out/'gate.json').read_bytes())['value'] != report['gate']:
        raise ValueError('Unexpected gate')
    if report['plan']['ranking'] != forward.discovery(report['years'])[1]:
        raise ValueError('Unexpected training rank')
    if set(report['years']) != {*forward.YEARS, '2025', '2026'}:
        raise ValueError('Incomplete study')
    for cost in sim.COSTS:
        rule = report['gate']['rule']
        expected = 0. if rule == sim.CASH else report['years']['2026'][cost][rule]['net']
        if expected != report['final_net'][cost]:
            raise ValueError('Final result does not follow the locked policy')
    checks = 0
    for year, results in report['years'].items():
        for cost, spec in sim.COSTS.items():
            for rule in sim.RULES:
                run = json.loads((out/f'{year}-{cost}-{rule}.json').read_bytes())
                if sim.summary(run) != results[cost][rule] or rule != run['rule']:
                    raise ValueError('Unexpected summary')
                balance, prior = sim.INITIAL, -1
                for t in run['trades']:
                    qty = t['units']
                    pnl = qty * (t['exit'] * (1-spec.fee) - t['entry'] * (1+spec.fee))
                    if not (prior < t['opened'] <= t['closed_bar'] and t['risk'] <= balance * .003 + 1e-6
                            and 0 < qty*t['entry']*(1+spec.fee) <= balance*.25+1e-6
                            and math.isclose(pnl, t['net'], abs_tol=1e-7)):
                        raise ValueError('Trade arithmetic, sizing or order mismatch')
                    prior = t['closed_bar']
                    balance += pnl
                if abs(balance-sim.INITIAL-sum(run['days'])) > 1e-6:
                    raise ValueError('Daily totals differ')
                checks += len(run['trades'])
    return checks


def diagnostic(cache, report):
    frame, manifest = public_data.load(cache,'2021-12','2026-12')
    if public_data.fingerprint(manifest) != report['sha256'] or manifest != report['manifest']:
        raise ValueError('Market data changed since the study')
    result = {}
    for year in report['years']:
        month = int(year)
        source = frame.loc[f'{month-1}-12-01':f'{month}-12-31']
        signal = sim.features(source)
        take = source.index.year == month
        result[year] = {}
        for rule in sim.RULES:
            run = sim.run(source.loc[take], signal.loc[take], rule, sim.Costs(0.,0.))
            result[year][rule] = dict(net=round(sum(run['days']),2), n=len(run['trades']))
    return result


def number(x):
    return '—' if x is None else f'{x:,.2f}'.translate(str.maketrans('.,', ',.'))


def val(n):
    return f'<span class="{"pos" if n>0 else "neg" if n<0 else "zero"}">{number(n)}</span>'


def line(data, color):
    points = []
    total = 0
    for i, value in enumerate([0]+data):
        total += value
        points.append(f'{i*720/len(data):.1f},{50-total/10:.1f}')
    return f'<polyline fill="none" stroke="{color}" stroke-width="2.8" points="{" ".join(points)}"/>'


def render(data, zero, count, out):
    y = data['years']['2026']
    pick = escape(data['plan']['choice'])
    frozen = escape(data['gate']['rule'])
    html = ['''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>OraclePro · Pesquisa independente</title><style>
body{color:#e9eef5;background:#09131f;font:15px/1.55 system-ui;margin:0 auto;max-width:1140px;padding:clamp(16px,4vw,46px)}
small{color:#71e2bf;font-weight:700;letter-spacing:.13em}h1{font-size:clamp(28px,4vw,46px);line-height:1.1;margin:.5em 0}h2{margin:1.65em 0 .6em;font-size:21px}p{color:#aec0d3;margin:.6em 0}strong{color:#edf5ff}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(195px,1fr));gap:12px;margin-top:1.5em}article,aside,.scroll{background:#101f30;border:1px solid #253a50;border-radius:12px}article,aside{padding:18px}article b{display:block;font-size:24px}aside{margin-top:16px;border-left:3px solid #67e3c4}.scroll{overflow-x:auto}table{border-collapse:collapse;font-size:14px;white-space:nowrap;text-align:right;width:100%;font-variant-numeric:tabular-nums}td,th{padding:11px;border-bottom:1px solid #253a50}th{background:#162a40;color:#aec0d3}td:first-child,th:first-child{text-align:left}tr:hover{background:#183146}.pos{color:#72e2bb}.neg{color:#ff9e9e}.zero{color:#c4d6e9}svg{width:100%;min-width:520px}footer{border-top:1px solid #31516a;padding-top:16px;color:#94a9c0;margin-top:32px}code{overflow-wrap:anywhere}details{margin:1.3em 0}summary{cursor:pointer;color:#99caf7}article{color:#bdd3e8}b{color:#fff}</style></head><body>
<small>ORACLEPRO &nbsp; / &nbsp; QUANTLAB &nbsp; · &nbsp; GEN 2</small><h1>BTC/USDT · pesquisa independente</h1>
<p>Mercado à vista da Binance · velas de 1 hora · somente compras, sem alavancagem. Não representa o BTCUSD da Deriv. Resultados históricos, não uma previsão.</p>''']
    html.append(f'<div class="cards"><article>Seleção em 2022–24<b>{pick}</b></article><article>Após 2025<b>{frozen}</b></article><article>Teste final · base<b>{val(data["final_net"]["base"])} USDT</b></article><article>Teste final · estresse<b>{val(data["final_net"]["stress"])} USDT</b></article></div>')
    html.append(f'<aside><strong>{escape(data["plan"]["source"])}</strong> · {escape(data["plan"]["reason"])}<p>CASH significa não operar. Caixa sem rendimento. Todos os candidatos abaixo são simulações paralelas, inclusive os recusados.</p></aside>')
    html.append('<h2>Teste final · janeiro a novembro de 2026</h2><div class="scroll"><table><thead><tr><th>Alternativa</th><th>Trades base</th><th>Líquido base</th><th>Queda H1</th><th>Taxas base</th><th>Estresse</th><th>Sem fricção¹</th></tr></thead><tbody>')
    for rule in sim.RULES:
        s = y['base'][rule]
        html.append(f'<tr><td>{rule}</td><td>{s["n"]}</td><td>{val(s["net"])}</td><td>{number(s["dd"])}</td><td>{number(s["fees"])}</td><td>{val(y["stress"][rule]["net"])}</td><td>{val(zero["2026"][rule]["net"])}</td></tr>')
    html.append(f'<tr><td>Comprar e manter 25%</td><td>1</td><td>{val(y["base"]["hold25"])}</td><td>—</td><td>—</td><td>{val(y["stress"]["hold25"])}</td><td>—</td></tr></tbody></table></div>')
    html.append('<p>¹ Cenário adicional sem comissão nem derrapagem. Recalcula o lote, entradas e saídas. Não fez parte da seleção. Todos os valores estão em USDT.</p>')
    colors = ['#74e7c3','#ffa365','#c39bff']
    html.append('<h2>Resultado diário acumulado · base</h2><p>' + ' &nbsp; '.join(f'<span style="color:{c}">● {r}</span>' for c,r in zip(colors,sim.RULES)) + ' · linha tracejada: caixa</p>')
    paths = [json.loads((out/f'2026-base-{rule}.json').read_bytes())['days'] for rule in sim.RULES]
    series = [line(path,color) for path,color in zip(paths,colors)]
    peaks = [sum(p[:i]) for p in paths for i in range(len(p)+1)]
    ceiling, floor = max(250,math.ceil(max(peaks)/250)*250), min(-250,math.floor(min(peaks)/250)*250)
    html.append(f'<div class="scroll"><svg role="img" aria-label="Trajetória acumulada em USDT no cenário base" viewBox="-56 {34-ceiling/10} 790 {(ceiling-floor)/10+46}">')
    for tick in range(floor,ceiling+1,250):
        top=50-tick/10
        html.append(f'<text x="-9" y="{top+4}" text-anchor="end" fill="#acc2db" font-size="11">{tick}</text><path d="M0 {top}H720" stroke="{"#90adc3" if tick==0 else "#253a50"}" stroke-dasharray="5 3"/>')
    html.extend(series)
    html.append(f'<text x="0" y="{70-floor/10}" fill="#acc2db" font-size="11">01 jan</text><text x="720" y="{70-floor/10}" text-anchor="end" fill="#acc2db" font-size="11">30 nov</text></svg></div>')
    html.append('<h2>Resultados por ano e regra</h2><div class="scroll"><table><tr><th>Janela</th><th>Regra</th><th>Trades</th><th>Base</th><th>Estresse</th><th>Sem fricção¹</th><th>P5 base</th><th>Acertos · IC 95%²</th></tr>')
    for year, group in data['years'].items():
        for rule in sim.RULES:
            s = group['base'][rule]; band = s['win_interval']
            html.append(f'<tr><td>{escape(year)}</td><td>{rule}</td><td>{s["n"]}</td><td>{val(s["net"])}</td><td>{val(group["stress"][rule]["net"])}</td><td>{val(zero[year][rule]["net"])}</td><td>{number(s["risk"]["p05"] if s["risk"] else None)}</td><td>{number(band[0])}–{number(band[1])}%</td></tr>')
    html.append('</table></div><p>² Intervalo de Wilson descritivo, sem correção de dependência. P5: percentil 5 de 10.000 reamostragens em blocos de dois dias, não garantia. As janelas reiniciam em 10.000 USDT e não devem ser somadas como carteira.</p>')
    html.append(f'<footer>{count} operações simuladas conciliadas nos cenários base e de estresse · 60 arquivos mensais de fonte pública. Hipóteses por lado: base 0,10% de comissão + 0,02% de derrapagem; estresse 0,15% + 0,08%. Sem cotação da conta, custo de API, juros ou tributação. <br>SHA-256 do manifesto: <code>{escape(data["sha256"])}</code></footer></body></html>')
    return '\n'.join(html)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--cache',type=Path,required=True)
    args=cli.parse_args()
    data=json.loads((args.out/'study.json').read_bytes())
    count=reconcile(args.out,data)
    zero=diagnostic(args.cache,data)
    html=render(data,zero,count,args.out)
    (args.out/'diagnostic.json').write_text(json.dumps(zero,indent=2),encoding='utf-8')
    (args.out/'report.html').write_text(html,encoding='utf-8')
    print(count, 'trades reconciled; zero costs:',zero)


if __name__ == '__main__':
    main()
