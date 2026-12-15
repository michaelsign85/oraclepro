"""Independent BTC/USDT spot experiment. Does not connect to a trading account."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'deployed/pilot/engine'))
from quantlab import forward, independent as sim, public_data
from quantlab.review import Reviewer, encode


def save_or_verify(path, data, *, summary=False):
    """Keep the initial execution record and do not mix changed data with prior results."""
    try:
        with path.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) if summary else encode(data))
    except FileExistsError:
        old = json.loads(path.read_bytes())
        if summary:
            old.pop('new_calls', None)
            data = {k:v for k,v in data.items() if k != 'new_calls'}
        if old != data:
            raise ValueError(f'Existing result differs: {path.name}. Use a separate experiment folder.')


def evaluate(data, start, end, folder):
    indicators = sim.features(data)
    mask = (data.index >= start) & (data.index < end)
    bars, signals = data.loc[mask], indicators.loc[mask]
    year = start[:4]
    metrics = {}
    for cost, spec in sim.COSTS.items():
        scores = {'hold25': forward.buy_hold(bars, spec), 'cash': 0.}
        for rule in sim.RULES:
            run = sim.run(bars, signals, rule, spec)
            scores[rule] = sim.summary(run)
            target = folder / f'{year}-{cost}-{rule}.json'
            save_or_verify(target, run)
        print(year,cost,'|',[(r, scores[r]['n'],scores[r]['net']) for r in sim.RULES],flush=True)
        metrics[cost] = scores
    return metrics


def study(cache, folder, reviewer):
    results = {}
    frame, training = public_data.load(cache, '2021-12', '2025-01')
    for y in forward.YEARS:
        results[y] = evaluate(frame, y+'-01-01', str(int(y)+1)+'-01-01', folder)
    plan = forward.choose(results, public_data.fingerprint(training), folder, reviewer)
    print('Seleção:', plan['choice'], '|', plan['source'],flush=True)
    # Open the next files only after recording the choice, then the final lock.
    frame, confirm = public_data.load(cache, '2024-12', '2026-01')
    if confirm[0] != training[-1]:
        raise ValueError('Overlapping warmup month changed')
    results['2025'] = evaluate(frame, '2025-01-01', '2026-01-01', folder)
    gate = forward.calibrate(plan, results['2025'], public_data.fingerprint(confirm), folder)
    print('Regra congelada:', gate['rule'],flush=True)
    frame, held = public_data.load(cache, '2025-12', '2026-12')
    if held[0] != confirm[-1]:
        raise ValueError('Overlapping warmup month changed')
    results['2026'] = evaluate(frame, '2026-01-01', '2026-12-01', folder)
    manifest = training + confirm[1:] + held[1:]
    policy = {cost: 0. if gate['rule']==sim.CASH else results['2026'][cost][gate['rule']]['net']
              for cost in sim.COSTS}
    return dict(protocol=forward.PROTOCOL, symbol='BTCUSDT', venue='Binance spot',
                start='2022-01-01', end_exclusive='2026-12-01', manifest=manifest,
                sha256=public_data.fingerprint(manifest), plan=plan, gate=gate, final_net=policy,
                new_calls=reviewer.calls, years=results)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache', type=Path, required=True)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--download', action='store_true', help='Collect missing monthly public archives; no trading credentials')
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument('--astra', action='store_true', help='Allow one paid aggregate-only selection if not already cached')
    modes.add_argument('--cached-astra', action='store_true', help='Use previously frozen Astra decision without network')
    args = cli.parse_args()
    if args.download:
        public_data.load(args.cache, '2021-12', '2026-12', download=True)
    args.out.mkdir(parents=True,exist_ok=True)
    if args.out.resolve() == args.cache.resolve():
        cli.error('Separe cache de preços e relatório')
    reviewer = Reviewer(':memory:', 'astra' if args.astra or args.cached_astra else 'local', int(args.astra))
    try:
        report = study(args.cache, args.out, reviewer)
        save_or_verify(args.out/'study.json', report, summary=True)
        print('Resultado congelado:',report['final_net'],'| chamadas novas:',reviewer.calls)
    finally:
        reviewer.close()


if __name__ == '__main__':
    main()
