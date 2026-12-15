"""BTCUSD 5.3. Frozen signals, shared capital and direction-specific exits."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END, weights
from gen52 import BASELINE, candidates, replay, daily_net

PRIOR = BASELINE.with_name('quantlab-gen52-hibrida.json')
EXITS = {
    'ORIGINAL': ('ORIGINAL', 'ORIGINAL'),
    'TRAIL': ('TRAIL', 'TRAIL'),
    'SELL_TRAIL': ('ORIGINAL', 'TRAIL'),
    'BE_SELL_TRAIL': ('BE', 'TRAIL'),
}
COSTS = ('base', 'stress')


def simulate(rows, tape, end, name):
    buy, sell = EXITS[name]
    return replay(rows, tape, end, buy, sell_arm=sell)


def gap_check(rows, tapes, end, ledger, run=simulate):
    """Remove the union of affected entry times and rerun the portfolio.

    This diagnostic uses hindsight. Never use this exclusion as a trading signal.
    Newly freed positions can expose additional gaps, so repeat until stable.
    """
    excluded = set()
    current = ledger
    while True:
        bad = {t['at'] for book in current.values() for t in book if t['gap']}
        if not bad:
            break
        if bad & excluded:
            raise ValueError('Excluded entry appeared again')
        excluded.update(bad)
        keep = rows[~rows.at_s.isin(excluded)]
        current = {}
        for key in ledger:
            name, cost = key.split('/')
            _, current[key] = run(keep, tapes[cost], end, name)
    return excluded


def pair_stats(delta):
    return [round(float(v), 2) for v in np.quantile(delta, [.05, .95])]


def compare(rows, quotes, specs, start, end, step, previous, out, period,
            *, exits=EXITS, run=simulate):
    events = rows[(rows.at_s >= start) & (rows.at_s < end)]
    draws = weights((end - start) // 86400)
    tapes = {c: sim.Market.make(quotes, specs, step, c == 'stress') for c in COSTS}
    metrics, ledger = {}, {}
    for cost, tape in tapes.items():
        boot = {}
        for name in exits:
            key = name + '/' + cost
            stats, trades = run(events, tape, end, name)
            if key in previous[period]:
                prior = previous[period][key]
                for field, value in stats.items():
                    if value != prior[field]:
                        raise ValueError((period, key, field, value, prior[field]))
            boot[name] = draws @ daily_net(trades, start, end)
            stats.update(p05=round(float(np.quantile(boot[name], .05)), 2),
                         vs_original=pair_stats(boot[name] - boot['ORIGINAL']),
                         buy_adjusted=sum(t['side'] == 1 and bool(t['updates']) for t in trades),
                         sell_adjusted=sum(t['side'] == -1 and bool(t['updates']) for t in trades))
            if 'SELL_TRAIL' in boot and name != 'SELL_TRAIL':
                stats['vs_sell_trail'] = pair_stats(boot[name] - boot['SELL_TRAIL'])
            metrics[key], ledger[key] = stats, trades
    excluded = gap_check(events, tapes, end, ledger, run)
    keep = events[~events.at_s.isin(excluded)]
    for key, stats in metrics.items():
        name, cost = key.split('/')
        clean, _ = run(keep, tapes[cost], end, name) if excluded else (stats, None)
        if clean['gaps']:
            raise ValueError('Gaps remain')
        stats['clean'] = {f: clean[f] for f in ('n', 'net', 'dd', 'cost')}
        print(period, key, *(stats[f] for f in ('n','cost','net','dd','gaps')),
              clean['net'], clean['dd'], flush=True)
    sim.save(out / (period + '-trades.json'), ledger)
    return metrics, sorted(excluded)


def main(archive, model_file, m15_2025, out, *, version='5.3', prior=PRIOR, exits=EXITS,
         make_run=None, **metadata):
    import xgboost
    prev = json.loads(prior.read_text(encoding='utf8'))
    m15_sha = prev['m15_2025_sha'] if 'm15_2025_sha' in prev else prev['m15_2025']['sha256']
    params = json.loads(BASELINE.read_text(encoding='utf8'))['models']['24-BUY-XGB']
    for path, expected in ((archive, prev['archive_sha']), (model_file, prev['model_sha']),
                           (m15_2025, m15_sha)):
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Gen {prev["version"]} input mismatch: {path.name}')
    if params['sha256'] != prev['model_sha']:
        raise ValueError('Wrong calibration')
    data = json.loads(gzip.decompress(archive.read_bytes()))
    h = sim.read_frame(data['H1'], 3600)
    q25 = sim.read_frame(json.loads(gzip.decompress(m15_2025.read_bytes())), 900)
    q26 = sim.read_frame(data['M15'], 900)
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    out.mkdir(parents=True, exist_ok=False)
    config = dict(version=version, exits=exits, xgboost=xgboost.__version__,
                  archive_sha=prev['archive_sha'], model_sha=prev['model_sha'],
                  m15_2025_sha=m15_sha, prior_sha=sha256(prior.read_bytes()).hexdigest(), **metadata)
    report = dict(**config, gate_sha=sim.save(out/'gate.json', config), excluded={})
    for year, start, end, m15, primary, secondary in (
            (2025, VALID, TEST, q25, 'extra', 'validation'),
            (2026, TEST, END, q26, 'test', 'hourly')):
        hourly = h[h.index.as_unit('s').asi8 < end]
        rows = candidates(hourly, model, params)
        run = make_run(hourly) if make_run is not None else simulate
        for period, frame, step in ((primary, m15, 900), (secondary, hourly, 3600)):
            report[period], report['excluded'][period] = compare(
                rows, frame, data['specs'], start, end, step, prev, out, period, exits=exits, run=run)
    sim.save(out/'report.json', report)


if __name__ == '__main__':
    main(*(Path(p) for p in sys.argv[1:]))
