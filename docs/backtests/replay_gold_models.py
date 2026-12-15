"""Compare two local gold models, the technical engine and one M5 veto offline."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
from itertools import product
import json
import logging
from pathlib import Path
import sys
import tempfile

from replay_pair import read_bundle, replay, utc


ENGINE = Path(__file__).resolve().parents[2] / 'deployed' / 'pilot' / 'engine'
ARMS = ('current', 'original', 'technical', 'current-m5-recovery')


def run(args, arm, costs):
    sys.path.insert(0, str(ENGINE))
    from config.config import load_settings

    bundle = read_bundle(args.bundle)
    raw = json.loads(args.settings.read_text(encoding='utf-8'))
    raw.update(bundle.get('vps_sections', {}))
    model_path = {'current': args.current, 'original': args.original,
                  'technical': None, 'current-m5-recovery': args.current}[arm]
    with tempfile.TemporaryDirectory() as temporary:
        config = Path(temporary, 'settings.json')
        config.write_text(json.dumps(raw), encoding='utf-8')
        logging.basicConfig(level=logging.CRITICAL)
        settings = load_settings(config)
        metrics, trades = replay(settings, bundle['markets']['XAUUSD'], 'XAUUSD', model_path,
                                 utc(args.start), utc(args.end), costs=costs, variant=False,
                                 local_engine=True, gold_m5_recovery=arm == 'current-m5-recovery')

    sides = {side: sum(trade['direction'] == side for trade in trades) for side in ('BUY', 'SELL')}
    return dict(arm=arm, costs=costs, start_utc=args.start, end_utc_exclusive=args.end,
                input_sha256=hashlib.sha256(args.bundle.read_bytes()).hexdigest(),
                model_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest() if model_path else None,
                metrics=dict(metrics, sides=sides), trades=trades)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--settings', type=Path, default=ENGINE / 'settings-demo.json')
    parser.add_argument('--current', type=Path, required=True)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--start', required=True)
    parser.add_argument('--end', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if utc(args.start) >= utc(args.end):
        parser.error('--end must be later than --start')
    args.out.mkdir(parents=True, exist_ok=True)
    cases = list(product(ARMS, ('base', 'stress')))
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(run, args, arm, costs): (arm, costs) for arm, costs in cases}
        for future in as_completed(pending):
            arm, costs = pending[future]
            result = future.result()
            (args.out / f'{arm}-{costs}.json').write_text(
                json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
            print(arm, costs, json.dumps(result['metrics']), flush=True)


if __name__ == '__main__':
    main()
