"""Audit meta-labeling evidence and render a standalone, read-only operator report."""
import argparse
import json
from html import escape
from pathlib import Path
import sqlite3

import numpy as np

import gen3
from quantlab import independent as sim, meta, prospective as paper, public_data


def paired_brier(labels, first, days):
    # Preserve same-day dependence between rules; estimate the marginal contribution of volume.
    buckets = ((labels.index-first).total_seconds()//86400).astype(int)
    y=labels.win.to_numpy(float)
    delta=(labels.volume.to_numpy()-y)**2 - (labels.price.to_numpy()-y)**2
    totals=np.bincount(buckets,weights=delta,minlength=days)
    counts=np.bincount(buckets,minlength=days)
    rng=np.random.default_rng(603)
    chunks=[]
    for _ in range(20):
        start=rng.integers(0,days,(500,(days+6)//7))
        ix=((start[:,:,None]+np.arange(7))%days).reshape(500,-1)[:,:days]
        n=counts[ix].sum(axis=1)
        valid=n>0
        chunks.extend((totals[ix].sum(axis=1)[valid]/n[valid]).tolist())
    if not chunks:
        raise ValueError('No labeled events for comparison')
    return dict(delta=float(delta.mean()),p05=float(np.quantile(chunks,.05)),p95=float(np.quantile(chunks,.95)),
                labels=len(labels),paths=len(chunks),days=days)


def audit(cache,folder):
    def read(name):
        return json.loads((folder/(name+'.json')).read_bytes())
    summary,model,gate=read('summary'),read('model'),read('gate')
    if (summary['gate']!=gate or gate['model_sha256']!=meta.digest(model)
            or gate != gen3.decide(read('validation')) or meta.digest(read('test'))!=summary['test_sha256']):
        raise ValueError('Decision chain mismatch')
    fitted,_=gen3.fit(cache)
    if fitted!=model:
        raise ValueError('Training does not reproduce stored parameters')
    evidence={}
    checked=0
    for year,name,end in [('2025','validation','2026-01'),('2026','test','2026-12')]:
        data=read(name)
        bars,frame,events,files=gen3.sample(cache,year+'-01',end)
        if data['inputs']!=public_data.fingerprint(files) or data['model_sha256']!=meta.digest(model):
            raise ValueError('Model or data changed')
        scored=meta.scored(events,model)
        pred=read(year+'-predictions')
        if len(scored)!=len(pred) or data['signals']!=meta.digest(pred):
            raise ValueError('Prediction ledger mismatch')
        for (stamp,row),p in zip(scored.iterrows(),pred):
            if int(stamp.timestamp())!=p['entry'] or any(row[k]!=p[k] for k in ('rule','price','volume','threshold')):
                raise ValueError('Prediction does not reproduce')
        labels=meta.labeled(bars,scored)
        results=data['results']
        for rule in sim.RULES:
            r=results[rule]
            if meta.quality(labels[labels.rule==rule])!=r['quality']:
                raise ValueError('Probability score mismatch')
            for cost,spec in sim.COSTS.items():
                for arm in ('control', *meta.INPUTS):
                    saved=read(f'{year}-{rule}-{arm}-{cost}')
                    replay=meta.replay(bars,frame,scored,rule,arm,spec)
                    if replay!=saved:
                        raise ValueError('Trades do not reproduce')
                    s=r['costs'][cost][arm]
                    if s['n']!=len(replay['trades']) or abs(sum(replay['days'])-s['net'])>.00501:
                        raise ValueError('PnL mismatch')
                    checked+=1
        if year=='2026':
            for cost in sim.COSTS:
                actual=0 if gate['choice']=='CASH' else results[gate['choice']]['costs'][cost]['volume']['net']
                if actual!=summary['policy_net'][cost]:
                    raise ValueError('Policy result mismatch')
        evidence[year]=dict(results=results, paired=paired_brier(labels,bars.index[0],len(bars)//24),
                            scores=meta.quality(labels), opportunities=len(scored),
                            passes=int((scored.volume>=scored.threshold).sum()),
                            max_margin=float((scored.volume-scored.threshold).max()))
    return dict(experiment=summary, windows=evidence, checked=checked)


def snapshot(ledger):
    with sqlite3.connect(ledger.resolve().as_uri()+'?mode=ro',uri=True) as db:
        signature=paper.verify(db)
        row=db.execute('SELECT body FROM forecasts ORDER BY entry DESC LIMIT 1').fetchone()
        if row is None:
            return None
        latest=json.loads(row[0])
        return dict(count=db.execute('SELECT count(*) FROM forecasts').fetchone()[0],
                    settled=db.execute('SELECT count(*) FROM outcomes').fetchone()[0],
                    observed=paper.utc(latest['recorded']), target=paper.utc(latest['entry']),
                    state=latest['state'],signature=signature,model=latest['model'],policy=latest['policy'])


def number(value, places=2):
    return f'{value:.{places}f}'.replace('.',',')


def table(header,rows):
    head=''.join(f'<th>{escape(c)}</th>' for c in header)
    body=''.join('<tr>'+''.join(f'<td>{escape(str(c))}</td>' for c in row)+'</tr>' for row in rows)
    return f'<div class="grid"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def render(data):
    summary=data['experiment']
    test=data['windows']['2026']
    d=test['paired']
    parts=['''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>OraclePro · Modelo de seleção</title><style>
body{background:#081522;color:#eff6ff;max-width:1120px;margin:0 auto;padding:clamp(14px,4vw,40px);font:15px/1.55 system-ui;font-variant-numeric:tabular-nums}small{color:#78dfca;font-weight:700;letter-spacing:.13em}h1{font-size:clamp(28px,5vw,48px);line-height:1.1;margin:18px 0}h2{margin:30px 0 10px;font-size:22px}p,footer{color:#b6c5d5}strong{color:#fff}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:22px 0}article,aside,.grid{background:#102136;border:1px solid #25405a;border-radius:12px}article,aside{padding:16px}article b{display:block;font-size:25px;color:#88e4d4}aside{border-left:4px solid #f4bd68}table{border-collapse:collapse;white-space:nowrap;width:100%;font-size:14px;text-align:right}.grid{overflow-x:auto}th,td{padding:10px 13px;border-bottom:1px solid #26394f}th{background:#1a324d}th:first-child,td:first-child{text-align:left}tr:hover{background:#12304a}footer{margin-top:24px;border-top:1px solid #274259;padding:12px 0;font-size:13px}code{overflow-wrap:anywhere}</style></head><body>
<small>ORACLEPRO / GEN 3 · PESQUISA LOCAL</small><h1>O volume ajuda a filtrar entradas?</h1><p>BTC/USDT à vista · Binance · sinal horário com entrada uma hora depois. Treino 2022–23, calibração 2024, seleção 2025 e avaliação de janeiro a novembro de 2026. Não há ordens ou acesso a uma conta.</p>''']
    choice=summary['gate']['choice']
    for_card=[('Política de 2026',choice),('Sinais potenciais',test['opportunities']),('Passaram com volume',test['passes']),('Rótulos avaliáveis',d['labels'])]
    parts.append('<div class="cards">'+''.join(f'<article>{label}<b>{escape(str(n))}</b></article>' for label,n in for_card)+'</div>')
    if choice=='CASH':
        parts.append('<aside><strong>Sem estratégia aprovada.</strong> Caixa sem rendimento. A ausência de perdas ou de entradas não demonstra uma vantagem de negociação.</aside>')
    parts.append('<h2>Precisão das probabilidades</h2><p>Erro de Brier: menor é melhor. A referência usa a frequência de acerto de 2024 por estratégia. O intervalo é a diferença de erro com volume menos sem volume, reamostrando os mesmos blocos de sete dias.</p>')
    rows=[]
    for year,window in data['windows'].items():
        q=window['scores'];pair=window['paired']
        rows.append([year,pair['labels'],*[number(q[k]['brier'],6) for k in ('prior','price','volume')],number(pair['delta'],6),f"{number(pair['p05'],6)} a {number(pair['p95'],6)}"])
    parts.append(table(['Ano','Rótulos','Referência','Preço','Preço + volume','Diferença','P5 a P95'],rows))
    if d['p05']<=0<=d['p95']:
        parts.append('<p>Na avaliação, o intervalo abrange zero. Os dados não separam claramente o ganho do volume da variação da amostra.</p>')
    for year,window in reversed(list(data['windows'].items())):
        parts.append(f'<h2>{year} · resultados simulados</h2>')
        rows=[]
        for rule,result in window['results'].items():
            for arm,label in [('control','Sem filtro'),('price','Preço'),('volume','Preço + volume')]:
                b,s=(result['costs'][c][arm] for c in ('base','stress'))
                rows.append([rule,label,result['opportunities'],b['n'],number(b['net']) if b['n'] else 'Sem trades',s['n'],number(s['net']) if s['n'] else 'Sem trades'])
        parts.append(table(['Regra','Modelo','Sinais','Trades base','Base USDT','Trades estresse','Estresse USDT'],rows))
    parts.append('<p>Cada cenário inicia com 10.000 USDT. Cada sinal de pesquisa é pontuado separadamente; no replay não se abre uma segunda posição enquanto outra está ativa. A previsão é de ganho líquido sob os custos de estresse. Avaliar probabilidades não equivale a provar rentabilidade.</p>')
    obs=data.get('observation')
    if obs:
        parts.append(f'<h2>Registro prospectivo · {obs["count"]} horário(s)</h2><aside><strong>{escape(obs["state"])}</strong> · Registro: {escape(obs["observed"])} · Abertura-alvo simulada: {escape(obs["target"])}.<br>Foto do diário no momento da geração, sem atualização automática.</aside>')
    parts.append(f'<footer>{data["checked"]} simulações reproduzidas · {summary["training"]} rótulos de treino · {summary["calibration"]} de calibração. Histórico já examinado em pesquisas anteriores. Sem uso de LLM neste cálculo.<br>Modelo SHA-256: <code>{escape(summary["gate"]["model_sha256"])}</code></footer></body></html>')
    return '\n'.join(parts)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache',type=Path,required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--ledger',type=Path)
    args=cli.parse_args()
    result=audit(args.cache,args.out)
    if args.ledger:
        obs=snapshot(args.ledger)
        gate=result['experiment']['gate']
        if obs and (obs['model']!=gate['model_sha256'] or obs['policy']!=meta.digest(gate)):
            raise ValueError('Observation is for another model')
        result['observation']=obs
    page=render(result)
    (args.out/'audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    (args.out/'report.html').write_text(page,encoding='utf-8')
    for y,w in result['windows'].items():
        print(y,w['opportunities'],w['passes'],w['paired'],{k:v['brier'] for k,v in w['scores'].items()})
    print('Verified:',result['checked'])


if __name__=='__main__':
    main()
