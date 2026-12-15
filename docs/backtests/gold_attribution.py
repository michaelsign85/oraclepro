"""Reconstruct the raw network vote at each December entry in gold_edge_study."""
from collections import Counter
import json

from gold_edge_study import DEC, ENGINE, OUT, WINDOWS, np, read_bars, read_bundle, utc
from market_history import inference_sequences
from config.config import load_settings
from modules.data_collector import DataPipeline
from tensorflow.keras.models import load_model


def audit():
    cfg = load_settings(ENGINE/'settings-demo.json')
    pipe = DataPipeline(cfg)
    bars = read_bars(read_bundle(DEC/'ouro-fechado.json.gz')['markets']['XAUUSD']['bars']['M5'])
    frame = pipe.add_indicators(pipe.clean(bars))
    dates, x = inference_sequences(frame, cfg.ai.lstm.features, cfg.ai.lstm.sequence_length)
    start, end = WINDOWS['dec'][1:]
    mask = (dates+300 >= utc(start)) & (dates+300 < utc(end))
    model = load_model(DEC/'candidate-153b208aff36.keras', compile=False)
    scores = model.predict(x[mask], batch_size=512, verbose=0).reshape(-1)
    probs = dict(zip(dates[mask]+300, scores))
    offset = cfg.ai.signal_thresholds.prob_offset
    result = {}
    for cost in ('base','stress'):
        def trades(name):
            rows = json.loads((OUT/f'dec-{name}-{cost}.json').read_text())['trades']
            return {(r['entry_at'],r['direction']): r for r in rows}
        active, neutral = trades('cnn'), trades('neutral')
        votes = Counter()
        for row in active.values():
            p = probs[row['entry_at']]
            vote = 'BUY' if p > .5+offset else 'SELL' if p < .5-offset else 'NEUTRAL'
            votes['/'.join((row['strategy'],vote,row['direction']))] += 1
        shared = active.keys() & neutral.keys()
        result[cost] = dict(votes=votes, common_entries=len(shared),
                            changed_exit_time=sum(active[k]['exit_at'] != neutral[k]['exit_at'] for k in shared),
                            over_five_minutes=sum(t['exit_at']-t['entry_at'] > 300 for t in active.values()))
    return result


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
