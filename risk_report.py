"""Build the operator's read-only multi-market risk snapshot from completed replays."""
import argparse
import json
from pathlib import Path
import sys

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from quant import ROOT
from quantlab.robustness import BLOCK, PATHS, SEED, assess

BACKEND = ROOT / 'deployed/dashboard/backend'
sys.path.append(str(BACKEND))
from lab_view import project


def render_report(data):
    env = Environment(loader=FileSystemLoader(BACKEND/'templates'), autoescape=True, undefined=StrictUndefined)
    return env.get_template('quantlab_risk.html').render(studies=project(data))


def build(pairs, astra=None):
    result = []
    used_astra = False
    for train, test in pairs:
        symbol = json.loads(test.read_bytes())['symbol']
        use = astra if symbol == 'BTCUSD' else None
        used_astra |= use is not None
        result.append(assess(train, test, use))
    if astra and not used_astra:
        raise ValueError('Falta o par de resultados BTC para comparar o Astra')
    return dict(schema='quantlab-risk-v1', paths=PATHS, seed=SEED, block=BLOCK, studies=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pair', type=Path, nargs=2, action='append', required=True, metavar=('TRAIN', 'TEST'))
    parser.add_argument('--btc-astra', type=Path, help='Use an already completed BTC Astra plan for comparison only')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    data = build(args.pair, args.btc_astra)
    html = render_report(data)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, text in [('risk.json', json.dumps(data, indent=2, allow_nan=False)), ('risk.html', html)]:
        destination = args.out / name
        temporary = args.out / (name + '.part')
        temporary.write_text(text, encoding='utf-8')
        temporary.replace(destination)
    for s in data['studies']:
        print(s['symbol'], s['choice'], ', '.join(s['flags']) or 'Revisão necessária')
        for r in s['rows']:
            print(r['cost'], r['arm'], r['trades'], r['net'], r['drawdown'], r['risk'])


if __name__ == '__main__':
    main()
