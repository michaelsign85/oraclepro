"""BTC/USDT spot meta-labeling experiment. Research only; no account or execution adapter."""
import argparse
import json
from pathlib import Path

import numpy as np

from gen2 import save_or_verify
from quantlab import independent as sim, meta, public_data, robustness


def sample(cache, start, end):
    first = str(int(start[:4])-1)+'-12'
    data, files = public_data.load(cache,first,end)
    frame = meta.design(data)
    mask = (data.index>=start+'-01') & (data.index<end+'-01')
    bars, frame = data.loc[mask], frame.loc[mask]
    return bars, frame, meta.events(frame), files


def fit(cache):
    bars, _, rows, raw = sample(cache,'2022-01','2024-01')
    train = meta.labeled(bars,rows)
    bars, _, rows, files = sample(cache,'2024-01','2025-01')
    if raw[-1] != files[0]:
        raise ValueError('Warmup changed')
    calibration = meta.labeled(bars,rows)
    fitted = meta.train_models(train,calibration)
    fitted['input_sha256'] = public_data.fingerprint(raw + files[1:])
    return fitted, files[-1]


def evaluate(cache, out, model, warmup, year, end):
    bars, frame, proposed, files = sample(cache,year+'-01',end)
    if warmup != files[0]:
        raise ValueError('Warmup changed')
    scores = meta.scored(proposed, model)
    # Filtering uses all observable signals. Only diagnostic scores need future outcomes.
    labels = meta.labeled(bars,scores)
    predictions = [dict(entry=int(t.timestamp()), rule=r.rule, threshold=r.threshold, price=r.price, volume=r.volume)
                   for t,r in scores.iterrows()]
    save_or_verify(out/(year+'-predictions.json'),predictions)
    results = {}
    indices = robustness.blocks(len(bars)//24)
    for rule in sim.RULES:
        metrics = meta.quality(labels[labels.rule==rule])
        arms = {}
        for cost,spec in sim.COSTS.items():
            summary = {}
            for arm in ('control',*meta.INPUTS):
                run = meta.replay(bars,frame,scores,rule,arm,spec)
                save_or_verify(out/f'{year}-{rule}-{arm}-{cost}.json',run)
                s = sim.summary(run)
                daily = np.asarray(run['days'])
                if arm=='control':
                    reference = daily
                else:
                    s['risk'] = robustness.bootstrap(daily,reference,indices,s['n'])
                summary[arm]=s
            arms[cost]=summary
        picked = scores[scores.rule==rule]
        results[rule]=dict(opportunities=len(picked), quality=metrics, costs=arms,
                           passes={key:int((picked[key]>=picked.threshold).sum()) for key in meta.INPUTS})
        print(year,rule,'eligible vs volume',len(picked),results[rule]['passes']['volume'],
              '| net',[(c,arms[c]['control']['net'],arms[c]['volume']['net']) for c in sim.COSTS],flush=True)
    return dict(start=year+'-01',end=end, periods=len(bars), missing=int(bars.close.isna().sum()),
                model_sha256=meta.digest(model), inputs=public_data.fingerprint(files),
                signals=meta.digest(predictions), results=results), files[-1]


def decide(validation):
    eligible, excluded = [], {}
    for rule in sim.RULES:
        result = validation['results'][rule]
        scores = result['quality']
        why = []
        if scores['volume']['brier'] >= min(scores[x]['brier'] for x in ('prior','price')):
            why.append('previsão não supera os dois controles')
        for cost in sim.COSTS:
            values = result['costs'][cost]
            meta_arm = values['volume']
            if meta_arm['n'] < 30 or meta_arm['gap_trades']:
                why.append(cost+': cobertura insuficiente')
            if meta_arm['net'] <= max(0., values['control']['net'], values['price']['net']):
                why.append(cost+': sem vantagem líquida')
            if (meta_arm['dd'] > 500 or not meta_arm['risk'] or meta_arm['risk']['p05'] <= 0
                    or meta_arm['risk']['delta05'] <= 0):
                why.append(cost+': risco ou diferença incerta')
        if why:
            excluded[rule]=why
        else:
            eligible.append((result['costs']['stress']['volume']['net'],rule))
    return dict(choice=max(eligible)[1] if eligible else sim.CASH, excluded=excluded,
                validation_sha256=meta.digest(validation), model_sha256=validation['model_sha256'])


def study(cache,out):
    model, warmup = fit(cache)
    save_or_verify(out/'model.json',model)
    validation, warmup = evaluate(cache,out,model,warmup,'2025','2026-01')
    save_or_verify(out/'validation.json',validation)
    decision = decide(validation)
    save_or_verify(out/'gate.json',decision)
    print('Fixed before 2026:', decision['choice'], flush=True)
    test, _ = evaluate(cache,out,model,warmup,'2026','2026-12')
    save_or_verify(out/'test.json',test)
    policy = {cost:0. if decision['choice']==sim.CASH else test['results'][decision['choice']]['costs'][cost]['volume']['net']
              for cost in sim.COSTS}
    summary=dict(version=meta.VERSION, gate=decision, test_sha256=meta.digest(test), policy_net=policy,
                 training=model['train_n'], calibration=model['calibration_n'])
    save_or_verify(out/'summary.json',summary,summary=True)
    return summary


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--cache',type=Path,help='Run the offline experiment with verified monthly archives')
    mode.add_argument('--observe',type=Path,metavar='LEDGER',help='Record one future paper forecast using public candles')
    cli.add_argument('--out',type=Path,required=True,help='Experiment folder, also used to load the frozen model')
    args=cli.parse_args()
    if args.observe:
        from quantlab.prospective import observe
        if decide(json.loads((args.out/'validation.json').read_bytes())) != json.loads((args.out/'gate.json').read_bytes()):
            cli.error('A regra local não corresponde à decisão de validação.')
        print(json.dumps(observe(args.out,args.observe),indent=2))
        return
    if args.out.resolve()==args.cache.resolve():
        cli.error('Separe o relatório do cache')
    args.out.mkdir(parents=True,exist_ok=True)
    result=study(args.cache,args.out)
    print('Policy:', result['policy_net'])


if __name__=='__main__':
    main()
