"""Offline Gen 5.5 BTCUSD. Change SELL trailing only. Compare on identical quotes."""
import contextlib
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

import numpy as np

import gen5 as sim
from gen51 import VALID, TEST, END
from gen52 import BASELINE, candidates, replay
from gen53 import compare, COSTS

PRIOR = BASELINE.with_name('quantlab-gen54-filtros.json')
FIRST_DAY = sim.utc('2026-10-03')
REFERENCE = 'SELL_TRAIL'
PARAMS = {'ORIGINAL': None, REFERENCE: (1., .5)}
for start in (.5, .75, 1., 1.25):
    for distance in (.25, .5, .75, 1.):
        if (start, distance) != PARAMS[REFERENCE]:
            PARAMS[f'A{int(100*start)}D{int(100*distance)}'] = (start, distance)
EXITS = {k: ('ORIGINAL', 'TRAIL' if v else 'ORIGINAL') for k, v in PARAMS.items()}


def runner(cadence):
    def run(events, tape, end, name):
        params = PARAMS[name]
        control = None if params is None else (*params, cadence)
        return replay(events, tape, end, 'ORIGINAL', sell_arm=EXITS[name][1], sell_trail=control)
    return run


def pick(validation):
    """Predefined descriptive pick on 2025 only, against unconditional Gen 5.3 A."""
    def at(name, cost):
        return validation[name+'/'+cost]
    eligible = [k for k in PARAMS if k != 'ORIGINAL' and all(
        at(k, c)['net'] >= at(REFERENCE, c)['net'] and
        at(k, c)['dd'] <= at(REFERENCE, c)['dd'] for c in COSTS)]
    return max(eligible, key=lambda k: at(k,'stress')['net'])


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def stitch(left, right):
    overlap = left.dropna().index.intersection(right.dropna().index)
    if len(overlap) < 4000 or not np.array_equal(left.loc[overlap].values, right.loc[overlap].values):
        raise ValueError('Incompatible M1 archives')
    return left.combine_first(right).asfreq('60s'), len(overlap)


def alignment(a, b, minimum):
    common = a.open.dropna().index.intersection(b.open.dropna().index)
    if len(common) < minimum or not np.array_equal(a.open.loc[common].values, b.open.loc[common].values):
        raise ValueError('Mismatched opening quotes')
    return len(common)


def period_info(frame, first, end, step, cadence):
    dates = frame.index.as_unit('s').asi8
    window = frame[(dates >= first) & (dates < end)]
    if len(window) != (end-first)//step or dates[0] >= first or cadence % step:
        raise ValueError('Incomplete quote range or invalid cadence')
    return dict(start=first, end=end, step=step, cadence=cadence, bars=int(window.open.count()),
                missing=int(window.open.isna().sum()))


def main(archive, model_file, old15, old1, extra, out):
    import xgboost
    previous = json.loads(PRIOR.read_text(encoding='utf8'))
    params = json.loads(BASELINE.read_text(encoding='utf8'))['models']['24-BUY-XGB']
    hashes = {p.name: sha256(p.read_bytes()).hexdigest() for p in
              (archive, model_file, old15, old1, extra, PRIOR)}
    for p, field in ((archive,'archive_sha'), (model_file,'model_sha'), (old15,'m15_2025_sha')):
        if hashes[p.name] != previous[field]:
            raise ValueError('Unexpected input ' + p.name)
    if params['sha256'] != hashes[model_file.name]:
        raise ValueError('Wrong model')
    data, more = load(archive), load(extra)
    h = sim.read_frame(data['H1'], 3600)
    q25 = sim.read_frame(load(old15), 900)
    q26 = sim.read_frame(data['M15'], 900)
    m5 = sim.read_frame(more['M5'], 300)
    m1, overlap = stitch(sim.read_frame(load(old1), 60), sim.read_frame(more['M1'], 60))
    model = xgboost.XGBRegressor(n_jobs=1)
    model.load_model(str(model_file))
    config = dict(version='5.5', exits=EXITS, params=PARAMS, sha256=hashes, xgboost=xgboost.__version__,
                  overlap=overlap, aligned_1_5=alignment(m1,m5,20000), aligned_5_15=alignment(m5,q26,33000),
                  criterion='2025 M15: maximum stress net, both net >= reference and DD <= reference')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(**config, gate_sha=sim.save(out/'gate.json', config), excluded={}, windows={})
    for first, end, work in (
        (VALID, TEST, [('extra', q25, 900, 900)]),
        (TEST, END, [('test', q26, 900, 900), ('m5_15', m5, 300, 900), ('m5_5', m5, 300, 300)]),
        (FIRST_DAY, END, [('m1_15', m1, 60, 900), ('m1_5', m1, 60, 300), ('m1_1', m1, 60, 60)])):
        if first != FIRST_DAY:
            events = candidates(h[h.index.as_unit('s').asi8 < end], model, params)
        for period, quotes, step, cadence in work:
            report['windows'][period] = period_info(quotes, first, end, step, cadence)
            controls = previous if period in ('extra','test') else {period: {}}
            with contextlib.redirect_stdout(io.StringIO()):
                metrics, bad = compare(events, quotes, data['specs'], first, end, step,
                                       controls, out, period, exits=EXITS, run=runner(cadence))
            report[period], report['excluded'][period] = metrics, bad
            if period == 'extra':
                report['choice'] = pick(metrics)
                report['selection_sha'] = sim.save(out/'selection.json', dict(choice=report['choice'], extra=metrics))
            sim.save(out/'progress.json', report)
            print(period, report['windows'][period], len(bad), 'pick', report['choice'], flush=True)
            for c in COSTS:
                best = max(list(PARAMS)[1:], key=lambda k: metrics[k+'/'+c]['net'])
                for k in dict.fromkeys(['ORIGINAL', REFERENCE, report['choice'], best]):
                    r = metrics[k+'/'+c]
                    print(c, k, r['n'], r['cost'], r['net'], r['dd'], r['clean']['net'], flush=True)
    sim.save(out/'report.json', report)


if __name__ == '__main__':
    main(*(Path(p) for p in sys.argv[1:]))
