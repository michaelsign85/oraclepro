"""Rebuild the EV study without network and measure paired weekly sampling uncertainty."""
import argparse
from html import escape
import json
from pathlib import Path

import numpy as np

import gen4
from quantlab import expected as ev, independent as sim, meta, review


def interval(estimate, samples):
    samples=samples[np.isfinite(samples)]
    if not len(samples) or not np.isfinite(estimate):
        return None
    p05,p95=np.quantile(samples,[.05,.95])
    return dict(mean=float(estimate),p05=float(p05),p95=float(p95),paths=len(samples))


def paired(labels, first, days):
    complete=labels.dropna(subset=list(ev.SETS))
    if complete.empty:
        raise ValueError('No paired events')
    bucket=((complete.index-first).total_seconds()//86400).astype(int)
    if bucket.min()<0 or bucket.max()>=days:
        raise ValueError('Events outside evaluation period')
    y=complete.net.to_numpy(float)
    top=complete.RANK80.to_numpy(bool)
    def totals(values):
        return np.bincount(bucket,weights=values,minlength=days)
    # Same resampled calendar, including inactive days, for all nested comparisons.
    groups=[totals(top),totals(~top),totals(y*top),totals(y*~top)]
    mse={k:(complete[k].to_numpy(float)-y)**2 for k in ev.SETS}
    groups.extend([totals(mse['FLOW']-mse['SPOT']),totals(mse['FUNDING']-mse['FLOW'])])
    rng=np.random.default_rng(604)
    series=[]
    for _ in range(20):
        starts=rng.integers(0,days,(500,(days+6)//7))
        indices=((starts[:,:,None]+np.arange(7))%days).reshape(500,-1)[:,:days]
        series.append(np.column_stack([group[indices].sum(axis=1) for group in groups]))
    table=np.vstack([np.sum(groups,axis=1),*series])
    n_top,n_rest,gain_top,gain_rest,flow_diff,fund_diff=table.T
    with np.errstate(divide='ignore',invalid='ignore'):
        edge=gain_top/n_top-gain_rest/n_rest
        dflow=flow_diff/(n_top+n_rest)
        dfunding=fund_diff/(n_top+n_rest)
    return dict(n=len(y),top=int(top.sum()),top_mean=float(y[top].mean()) if top.any() else None,
                rest_mean=float(y[~top].mean()) if (~top).any() else None,
                rank_edge=interval(edge[0],edge[1:]),flow_mse=interval(dflow[0],dflow[1:]),
                funding_mse=interval(dfunding[0],dfunding[1:]))


def audit(args):
    def read(name):
        return json.loads((args.out/(name+'.json')).read_bytes())
    recorded=read('summary')
    remote=recorded['plan']['auditor']['source']==review.MODEL
    if remote and not (args.out/'audit-vote.json').exists():
        raise ValueError('No cached decision; this audit never makes a paid call')
    # Check presence first, so a missing file cannot be silently regenerated.
    for name in ['model','validation','gate','test','audit-vote','2025-scores','2026-scores']:
        read(name)
    for year in ('2025','2026'):
        for rule in sim.RULES:
            for arm in ev.ARMS:
                for cost in sim.COSTS:
                    read(f'{year}-{rule}-{arm}-{cost}')
    reviewer=review.Reviewer(':memory:', 'astra' if remote else 'local', 0)
    try:
        rebuilt=gen4.study(args.spot,args.funding,args.out,reviewer)
        if reviewer.calls or rebuilt['plan']!=recorded['plan']:
            raise ValueError('Unexpected new decision')
    finally:
        reviewer.close()
    output=dict(summary=recorded, windows={}, runs=0, trades=0, baseline_checks=0)
    model=read('model')
    for year,name,end in [('2025','validation','2026-01'),('2026','test','2026-12')]:
        data=read(name)
        bars,_,events,_=gen4.sample(args.spot,args.funding,year+'-01',end)
        scored=ev.score(events,model)
        labels=meta.labeled(bars,scored,with_net=True)
        stats=paired(labels,bars.index[0],len(bars)//24)
        stats['maxima']={k:float(scored[k].max()) for k in ev.SETS}
        stats['events']=len(scored)
        stats['rules']=data['results']
        output['windows'][year]=stats
        for rule in sim.RULES:
            group=scored[scored.rule==rule]
            for arm in ev.ARMS:
                entries={int(stamp.timestamp()) for stamp in group.index[ev.accept(group,arm)]}
                for cost,spec in sim.COSTS.items():
                    run=read(f'{year}-{rule}-{arm}-{cost}')
                    if args.gen3 and arm=='CONTROL':
                        old=json.loads((args.gen3/f'{year}-{rule}-control-{cost}.json').read_bytes())
                        if old!=run:
                            raise ValueError('Gen 3 control mismatch')
                        output['baseline_checks']+=1
                    balance,previous=sim.INITIAL,-1
                    for trade in run['trades']:
                        size=trade['units']
                        pnl=size*(trade['exit']*(1-spec.fee)-trade['entry']*(1+spec.fee))
                        if not (trade['opened'] in entries and previous<trade['opened']<=trade['closed_bar']
                                and abs(pnl-trade['net'])<1e-7 and trade['risk']<=.003*balance+1e-6
                                and 0<size*trade['entry']*(1+spec.fee)<=balance*.25+1e-6):
                            raise ValueError('Unexpected fill, cost or exposure')
                        balance+=pnl
                        previous=trade['closed_bar']
                    if abs(balance-sim.INITIAL-sum(run['days']))>1e-6:
                        raise ValueError('Ledger mismatch')
                    output['runs']+=1
                    output['trades']+=len(run['trades'])
    return output


def fmt(x):
    return '—' if x is None else f'{x:.2f}'.replace('.',',')


def band(item):
    return 'Sem amostra' if not item else f"{fmt(item['mean'])} [{fmt(item['p05'])}; {fmt(item['p95'])}]"


def table(names,rows):
    head=''.join('<th>'+escape(k)+'</th>' for k in names)
    body=''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)
    return '<div class="scroll"><table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></div>'


def render(result):
    s=result['summary']; plan=s['plan']; vote=plan['auditor']; windows=result['windows']
    parts=['''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>OraclePro · Expectativa líquida</title><style>
body{margin:auto;max-width:1180px;padding:clamp(16px,4vw,48px);font:15px/1.55 system-ui;background:#0a1421;color:#e4eef9;font-variant-numeric:tabular-nums}small{font-weight:bold;color:#7ce1c5;letter-spacing:.14em}h1{font-size:clamp(26px,5vw,46px);margin:12px 0;line-height:1.18}p,footer{color:#b2c3d4}h2{margin:32px 0 10px}aside,article,.scroll{background:#112438;border:1px solid #284258;border-radius:12px}article,aside{padding:16px}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:22px 0}article b{display:block;font-size:23px;color:#82ddc7}aside{border-left:4px solid #ffc37b}table{border-collapse:collapse;width:100%;white-space:nowrap;text-align:right;font-size:14px}th,td{padding:10px;border-bottom:1px solid #283f54}th{background:#1e354c}th:first-child,td:first-child{text-align:left}tr:hover{background:#1a3348}.scroll{overflow:auto}footer{border-top:1px solid #25425b;margin-top:24px;padding-top:20px}summary{cursor:pointer;color:#98cbff}details{margin:16px 0}</style></head><body>
<small>ORACLEPRO · GEN 4 / PESQUISA</small><h1>O fluxo melhora a expectativa líquida?</h1><p>BTC/USDT à vista · velas de 1 h · 10.000 USDT por cenário · treino em 2022–23, calibração em 2024, seleção em 2025, teste de janeiro a novembro de 2026. Nenhuma execução real.</p>''']
    cards=[('Escolha registrada',plan['rule']),('Sinais de 2026',windows['2026']['events']),('Maior previsão FLOW',fmt(windows['2026']['maxima']['FLOW'])+' USDT'),('Resultado da política · base',fmt(s['policy']['base'])+' USDT')]
    parts.append('<div class="cards">'+''.join(f'<article>{k}<b>{escape(str(v))}</b></article>' for k,v in cards)+'</div>')
    parts.append(f'<aside><strong>{escape(vote["source"])} · {escape(vote["choice"])}</strong> — {escape(vote["reason"])}<br>Seleção local: {escape(plan["local"])}. CASH significa não operar, e não comprova vantagem.</aside>')
    parts.append('<h2>O modelo ordenou bem os sinais?</h2><p>Resultado médio por oportunidade isolada sob estresse. Grupo superior: escore FLOW acima do percentil 80 de cada regra em 2024, sem exigir expectativa positiva. Não é uma carteira.</p>')
    parts.append(table(['Ano','Rótulos','Superiores','Média superior','Média restante','Diferença [P5; P95]'],[[year,w['n'],w['top'],fmt(w['top_mean']),fmt(w['rest_mean']),band(w['rank_edge'])] for year,w in windows.items()]))
    parts.append('<h2>Contribuição de cada fonte</h2><p>Variação no erro quadrático médio em USDT². Valores negativos favorecem a fonte adicional. Os intervalos reamostram os mesmos blocos de sete dias, não são garantias.</p>')
    parts.append(table(['Ano','Fluxo − preço/volume','Funding − fluxo','Maior EV sem fluxo','Maior EV com funding'],[[year,band(w['flow_mse']),band(w['funding_mse']),fmt(w['maxima']['SPOT']),fmt(w['maxima']['FUNDING'])] for year,w in windows.items()]))
    for year,w in reversed(list(windows.items())):
        parts.append(f'<h2>{year} · simulações por estratégia</h2>')
        rows=[]
        for rule, values in w['rules'].items():
            for arm in ev.ARMS:
                b,t=(values['costs'][c][arm] for c in sim.COSTS)
                rows.append([rule,arm,values['passes'][arm],b['n'],fmt(b['net']) if b['n'] else 'Sem trades',t['n'],fmt(t['net']) if t['n'] else 'Sem trades',fmt(t['dd']) if t['n'] else '—'])
        parts.append(table(['Regra','Variante','Passaram','Trades base','Base','Trades estresse','Estresse','Queda estresse'],rows))
    parts.append('<details open><summary>O que foi testado</summary><p>CONTROL: sinais sem filtro. SPOT: preço e volume. FLOW: acrescenta volume executado por compradores agressores. FUNDING: acrescenta taxa calculada no perpétuo, defasada em 24 h além da observação. RANK80: corte diagnóstico. Os dois últimos não podem ser escolhidos. EV mínimo: +1 USDT após custos de estresse.</p></details>')
    parts.append(f'<footer>{result["runs"]} configurações reproduzidas · {result["trades"]} encerramentos simulados · {result["baseline_checks"]} controles anteriores conferidos. Não somar cenários. Mercado distinto da Deriv e períodos já usados anteriormente. Não inclui o custo da API.</footer></body></html>')
    return '\n'.join(parts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('spot','funding','out','gen3'):
        parser.add_argument('--'+name,type=Path,required=name!='gen3')
    args=parser.parse_args()
    result=audit(args)
    html=render(result)
    (args.out/'evidence.json').write_text(json.dumps(result,indent=2,allow_nan=False,ensure_ascii=False),encoding='utf-8')
    (args.out/'report.html').write_text(html,encoding='utf-8')
    for year,row in result['windows'].items():print(year,{k:v for k,v in row.items() if k!='rules'})
    print('Verified:',result['runs'],result['trades'],result['baseline_checks'])


if __name__=='__main__':
    main()
