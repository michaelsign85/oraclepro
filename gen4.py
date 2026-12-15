"""Offline expected-value experiment, with optional one-call aggregate-only research audit."""
import argparse
from pathlib import Path

import numpy as np

from gen2 import save_or_verify
from quantlab import expected as ev, forward, funding, independent as sim, meta, public_data, robustness
from quantlab.review import MODEL, Reviewer, ask_astra

TASK = ('Independent research audit, never place an order. All models predict stress net USDT at '
        '10,000 initial capital. Fees and slip per side: base 12 bps, stress 23 bps. Only 2025 validation '
        'aggregates are available. CONTROL takes unfiltered signals. SPOT uses prices and volume. '
        'FLOW adds actual taker imbalance. Control and candidates have the same one hour delay. '
        'Choose one RULE:MODEL to examine in the subsequent window, or CASH for insufficient evidence. '
        'Avoid zero-trade, small-sample and cost-sensitive results. No position is preferable to weak evidence. '
        'Explain in Portuguese in one line under 300 characters. This vote cannot bypass the local gate.')


def sample(spot_dir, funding_dir, start, end):
    warmup = str(int(start[:4])-1)+'-12'
    prices, candles = public_data.load(spot_dir,warmup,end,with_flow=True)
    rates, payments = funding.load(funding_dir,warmup,end)
    frame=ev.design(prices,rates)
    use=(prices.index>=start+'-01') & (prices.index<end+'-01')
    data, observed = prices.loc[use],frame.loc[use]
    return data,observed,meta.events(observed),dict(spot=candles,funding=payments)


def continuous(previous,current):
    for key in ('spot','funding'):
        if previous[key][-1]!=current[key][0]:
            raise ValueError('Warm-up month changed')


def fit(spot,derivatives):
    bars,_,rows,first=sample(spot,derivatives,'2022-01','2024-01')
    train=meta.labeled(bars,rows,with_net=True)
    bars,_,rows,second=sample(spot,derivatives,'2024-01','2025-01')
    continuous(first,second)
    cal=meta.labeled(bars,rows,with_net=True)
    model=ev.fit(train,cal)
    model['inputs']=meta.digest([first,second])
    return model,second


def predictions(scores):
    def clean(x):
        return float(x) if np.isfinite(x) else None
    return [dict(entry=int(t.timestamp()),rule=r.rule,SPOT=clean(r.SPOT),FLOW=clean(r.FLOW),
                 FUNDING=clean(r.FUNDING),RANK80=bool(r.RANK80)) for t,r in scores.iterrows()]


def evaluate(spot,derivatives,out,model,previous,year,end):
    bars,frame,events,files=sample(spot,derivatives,year+'-01',end)
    continuous(previous,files)
    scores=ev.score(events,model)
    pred=predictions(scores)
    save_or_verify(out/f'{year}-scores.json',pred)
    labels=meta.labeled(bars,scores,with_net=True)
    result={}
    draws=robustness.blocks(len(bars)//24)
    for rule in sim.RULES:
        group=scores[scores.rule==rule]
        quality=ev.diagnose(labels[labels.rule==rule],model['reference'][rule])
        costs={}
        for cost,spec in sim.COSTS.items():
            arms={}
            for arm in ev.ARMS:
                run=ev.replay(bars,frame,scores,rule,arm,spec)
                save_or_verify(out/f'{year}-{rule}-{arm}-{cost}.json',run)
                summary=sim.summary(run)
                daily=np.asarray(run['days'])
                if arm=='CONTROL':
                    reference=daily
                else:
                    summary['risk']=robustness.bootstrap(daily,reference,draws,summary['n'])
                arms[arm]=summary
            costs[cost]=arms
            print(year,rule,cost,[(k,s['n'],s['net']) for k,s in arms.items()],flush=True)
        result[rule]=dict(quality=quality,costs=costs,n=len(group),
                          missing_funding=int(group.FUNDING.isna().sum()),
                          passes={a:int(ev.accept(group,a).sum()) for a in ev.ARMS})
    return dict(year=year,end=end,results=result,model=meta.digest(model),inputs=meta.digest(files),
                predictions=meta.digest(pred)),files


def review_payload(validation):
    payload={}
    for rule in sim.RULES:
        r=validation['results'][rule]
        payload[rule]={cost:{arm:{k:s[k] for k in ('n','net','dd','avg')} for arm,s in group.items()
                             if arm in ('CONTROL',*ev.SELECTABLE)} for cost,group in r['costs'].items()}
    return payload


def choose(validation,out,reviewer):
    options=tuple(f'{r}:{a}' for r in sim.RULES for a in ev.SELECTABLE)+(sim.CASH,)
    rejected={}
    ranked=[]
    for r in sim.RULES:
        result=validation['results'][r]
        for a in ev.SELECTABLE:
            key=f'{r}:{a}'
            reasons=ev.eligible(result,a)
            if reasons:
                rejected[key]=reasons
            else:
                ranked.append((result['costs']['stress'][a]['net'],key))
    local=max(ranked)[1] if ranked else sim.CASH
    payload=review_payload(validation)
    use=reviewer.mode=='astra'
    def decide():
        if use:
            if not reviewer.key or reviewer.limit!=1:
                raise ValueError('Explicit authorization required')
            reviewer.calls+=1
            choice,reason,tin,tout=ask_astra(payload,reviewer.key,TASK,options)
            if choice not in options:
                raise ValueError('Unexpected audit vote')
            return dict(choice=choice,source=MODEL,reason=reason,tokens_in=tin,tokens_out=tout)
        return dict(choice=local,source='local',reason='Critérios determinísticos, sem auditor externo.')
    path=out/'audit-vote.json'
    if use and not reviewer.limit and not path.exists():
        raise ValueError('No cached Astra vote')
    identity=[ev.VERSION,TASK,options,MODEL if use else 'local',meta.digest(validation)]
    vote=forward.frozen(path,identity,decide)
    if vote['choice'] not in options or vote['source']!=(MODEL if use else 'local'):
        raise ValueError('Invalid cached auditor')
    # A disagreement or lack of evidence always means abstention. No post-hoc substitution.
    choice=local if vote['choice']==local else sim.CASH
    return dict(rule=choice, local=local, auditor=vote, rejected=rejected, validation=meta.digest(validation))


def study(spot,derivatives,out,reviewer):
    model,files=fit(spot,derivatives)
    save_or_verify(out/'model.json',model)
    validation,files=evaluate(spot,derivatives,out,model,files,'2025','2026-01')
    save_or_verify(out/'validation.json',validation)
    plan=choose(validation,out,reviewer)
    save_or_verify(out/'gate.json',plan)
    print('Locked:',plan['rule'],'| Auditor:',plan['auditor']['choice'],flush=True)
    test,_=evaluate(spot,derivatives,out,model,files,'2026','2026-12')
    save_or_verify(out/'test.json',test)
    policy={c:0. for c in sim.COSTS}
    if plan['rule']!=sim.CASH:
        rule,arm=plan['rule'].split(':')
        policy={c:test['results'][rule]['costs'][c][arm]['net'] for c in sim.COSTS}
    summary=dict(version=ev.VERSION,plan=plan,model=meta.digest(model),test=meta.digest(test),
                 policy=policy,new_calls=reviewer.calls)
    save_or_verify(out/'summary.json',summary,summary=True)
    return summary


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--spot',type=Path,required=True)
    cli.add_argument('--funding',type=Path,required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--download',action='store_true',help='Collect public archives not in the cache')
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--astra',action='store_true',help='One aggregate-only paid research audit')
    mode.add_argument('--cached-astra',action='store_true',help='Reproduce from previous vote, no paid request')
    args=cli.parse_args()
    if len({p.resolve() for p in (args.spot,args.funding,args.out)})!=3:
        cli.error('Use separate paths for each data source and the experiment')
    if args.download:
        public_data.load(args.spot,'2021-12','2026-12',download=True,with_flow=True)
        funding.load(args.funding,'2021-12','2026-12',download=True)
    args.out.mkdir(exist_ok=True,parents=True)
    reviewer=Reviewer(':memory:', 'astra' if args.astra or args.cached_astra else 'local',int(args.astra))
    try:
        result=study(args.spot,args.funding,args.out,reviewer)
        print('Policy',result['policy'],'| new calls:',reviewer.calls)
    finally:
        reviewer.close()


if __name__=='__main__':
    main()
