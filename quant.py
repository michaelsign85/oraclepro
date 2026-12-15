"""OraclePro QuantLab: paired historical replay or passive review of confirmed entries."""
import argparse
import base64
from collections import Counter
from datetime import date, datetime, timezone
import gzip
import hashlib
import json
import logging
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / 'deployed/pilot/engine'
sys.path[:0] = [str(ENGINE), str(ROOT / 'docs/backtests')]
from quantlab.review import POLICY, Proposal, Reviewer
from quantlab.report import render


def digest(path):
    with path.open('rb') as data:
        return hashlib.file_digest(data, 'sha256').hexdigest()


def bundle(path):
    with gzip.open(path, 'rt', encoding='utf-8') as source:
        return json.load(source)


def summarize(metrics, trades):
    gains = sum(max(t['net'], 0) for t in trades)
    losses = -sum(min(t['net'], 0) for t in trades)
    return dict(trades=len(trades), net=metrics['net'], drawdown=metrics.get('drawdown', metrics.get('max_drawdown')),
                profit_factor=round(gains / losses, 3) if losses else None,
                expectancy=round((gains - losses) / len(trades), 3) if trades else None,
                wins=metrics['wins'], commission=metrics['commission'], swap=metrics['swap'])


def play(args, reviewer, folder):
    import replay_synthetics as synth
    import replay_pair as pair
    if args.symbol not in (*synth.SYMBOLS, *pair.PERIODS):
        raise ValueError('Ativo não suportado')
    if args.symbol == 'BTCUSD' and not args.btc_bars:
        raise ValueError('BTCUSD requer --btc-bars')
    if args.start >= args.end:
        raise ValueError('Data final exclusiva deve ser posterior à inicial')
    period = args.start.isoformat(), args.end.isoformat()
    from quantlab import regimes, research
    regime_study = bool(args.regimes or args.regime_from)
    saved = None
    plan = regimes.load_plan(args.regime_from, args.symbol, args.start) if args.regime_from else None
    if args.plan_from:
        if args.max_calls > 1:
            raise ValueError('O planejador aceita no máximo uma chamada')
        plan = research.prepare(args.plan_from, args.symbol, args.start, reviewer)
        print('Hipótese registrada:', plan['rule'], flush=True)
    dataset = bundle(args.bundle)
    market = dataset['markets'][args.symbol]
    hashes = {'bundle': digest(args.bundle)}
    if args.symbol == 'BTCUSD':
        market['bars'] = bundle(args.btc_bars)
        hashes['btc_bars'] = digest(args.btc_bars)
    settings_data = dataset['settings']
    if args.symbol in synth.SYMBOLS:
        settings_data['automatic_synthetics']['active_symbols'] = [args.symbol]
    else:
        weights = base64.b64decode(dataset['models'][args.symbol], validate=True)
        if regime_study:
            weights, saved = regimes.weights(args.symbol, weights, ENGINE, args.start)
        hashes['model'] = hashlib.sha256(weights).hexdigest()
        if args.regime_from and hashes['model'] != plan['model_sha256']:
            raise ValueError('Pesos diferentes da pesquisa de regimes')
        (folder / 'model.keras').write_bytes(weights)
    cfg = folder / 'settings.json'
    cfg.write_text(json.dumps(settings_data), encoding='utf-8')
    from config.config import load_settings
    runs = []
    control = Reviewer(args.out / 'votes.sqlite3', 'guard')
    try:
        for costs in (('base', 'stress') if args.costs == 'both' else (args.costs,)):
            arms = [('motor', None), ('guard', control)]
            if regime_study:
                rules = [plan['rule']] if plan else regimes.GRID
                arms.extend((rule, reviewer) for rule in rules if rule != 'guard')
            elif args.exit_study:
                import exit_study
                arms = [(rule, reviewer) for rule in exit_study.ARMS]
            elif args.survey:
                arms.extend((rule, reviewer) for rule in research.SURVEY)
            else:
                arms.append((plan['rule'] if plan else reviewer.mode, reviewer))
            for name, judge in arms:
                active_plan = {'rule': name} if args.survey else plan
                if args.exit_study:
                    active_plan = {'rule': 'PULLBACK'}
                decisions = []

                def review(*fields):
                    proposal = Proposal.build(*fields)
                    if judge is reviewer and (regime_study or active_plan):
                        answer = (regimes.evaluate(proposal, name) if regime_study
                                  else research.apply(active_plan, proposal))
                        key = answer['source'] + ':' + answer['vote']
                        reviewer.counts[key] = reviewer.counts.get(key, 0) + 1
                    else:
                        answer = judge.review(proposal)
                    decisions.append(dict(at=proposal.at, strategy=proposal.strategy, side=proposal.direction, **answer))
                    return answer['vote'] == 'FOLLOW'

                print(f'{args.symbol} | {costs} | {name}', flush=True)
                gate = review if judge else None
                settings = load_settings(cfg)
                if args.symbol in synth.SYMBOLS:
                    metrics, trades = synth.simulate(market, settings, args.symbol, cooldown=True,
                                                     stress=costs == 'stress', period=period, review=gate,
                                                     cache_volatility=regime_study)
                else:
                    metrics, trades = pair.replay(settings, market, args.symbol, folder / 'model.keras',
                                                  *map(pair.utc, period), costs=costs, variant=False,
                                                  review=gate, local_engine=True,
                                                  exit_rule=name if args.exit_study else None)
                    if args.exit_study:
                        metrics['excursions'] = exit_study.summarize(trades)
                unavailable = sum(v['source'] in ('unavailable', 'reserved', 'error') for v in decisions)
                runs.append(dict(costs=costs, arm=name, summary=summarize(metrics, trades),
                                 counts=dict(Counter(v['vote'] for v in decisions)), incomplete=unavailable,
                                 metrics=metrics, decisions=decisions, trades=trades))
                print(runs[-1]['summary'], flush=True)
    finally:
        control.close()
    return dict(symbol=args.symbol, start=period[0], end_exclusive=period[1], hashes=hashes,
                runs=runs, plan=plan, survey=args.survey, exit_study=args.exit_study,
                regime_study=regimes.VERSION if regime_study else None, weights_saved=saved)


def shadow(path, reviewer):
    events = []
    invalid = 0
    seen = set()
    with path.open(encoding='utf-8') as stream:
        for line in stream:
            try:
                proposal = Proposal(**json.loads(line))
                if proposal.at > int(datetime.now(timezone.utc).timestamp()):
                    raise ValueError('Future event')
            except (ValueError, TypeError, OverflowError):
                invalid += 1
                continue
            if proposal in seen:
                continue
            seen.add(proposal)
            events.append(dict(at=proposal.at, symbol=proposal.symbol, side=proposal.direction,
                               strategy=proposal.strategy, **reviewer.review(proposal)))
    return dict(events=events, invalid=invalid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    replay = commands.add_parser('replay')
    replay.add_argument('--bundle', required=True, type=Path)
    replay.add_argument('--btc-bars', type=Path)
    choice = replay.add_mutually_exclusive_group()
    choice.add_argument('--regimes', action='store_true', help='Compare the fixed offline M5 regime grid')
    choice.add_argument('--regime-from', type=Path, help='Freeze a regime rule from an earlier grid')
    choice.add_argument('--survey', action='store_true', help='Compare fixed filters offline under both cost regimes')
    choice.add_argument('--exit-study', action='store_true', help='BTC only: compare three exit overlays on PULLBACK')
    choice.add_argument('--plan-from', type=Path, help='Prior results.json; choose ONE fixed rule for a later window')
    replay.add_argument('--symbol', required=True)
    replay.add_argument('--start', required=True, type=date.fromisoformat)
    replay.add_argument('--end', required=True, type=date.fromisoformat)
    replay.add_argument('--costs', choices=['base', 'stress', 'both'], default='both')
    replay.add_argument('--mode', choices=['local', 'astra', 'deepseek'], default='local')
    watch = commands.add_parser('shadow')
    watch.add_argument('--input', type=Path, required=True)
    watch.add_argument('--mode', choices=['local', 'astra'], default='local')
    for sub in (watch, replay):
        sub.add_argument('--out', type=Path, required=True)
        sub.add_argument('--max-calls', type=int, default=0, help='New API calls per invocation, default zero')
    args = parser.parse_args()
    if args.mode == 'deepseek' and not args.plan_from:
        parser.error('DeepSeek exige --plan-from')
    if args.command == 'replay' and (args.regimes or args.regime_from):
        if args.mode != 'local' or args.max_calls or args.costs != 'both':
            parser.error('Estudo de regimes exige modo local, sem consultas e com ambos os custos')
        if args.regime_from and args.regime_from.resolve() == (args.out / 'results.json').resolve():
            parser.error('O resultado não pode substituir a referência')
    if args.command == 'replay' and args.exit_study and (
            args.symbol != 'BTCUSD' or args.mode != 'local' or args.max_calls or args.costs != 'both'):
        parser.error('--exit-study exige BTCUSD, modo local, zero chamadas e custos base e estresse')
    if args.command == 'replay' and args.survey and (args.mode != 'local' or args.max_calls or args.costs != 'both'):
        parser.error('--survey exige modo local, zero chamadas e custos base e estresse')
    if args.command == 'replay' and args.plan_from and args.plan_from.resolve() == (args.out / 'results.json').resolve():
        parser.error('Use outro diretório para preservar a referência')
    logging.basicConfig(level=logging.ERROR)
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        reviewer = Reviewer(args.out / 'votes.sqlite3', args.mode, args.max_calls)
    except ValueError as error:
        parser.error(str(error))
    try:
        if args.command == 'shadow':
            results = shadow(args.input, reviewer)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                results = play(args, reviewer, Path(tmp))
        results.update(command=args.command, mode=args.mode, policy=POLICY,
                       model=reviewer.model, calls=reviewer.calls,
                       tokens_in=reviewer.tokens_in, tokens_out=reviewer.tokens_out, votes=reviewer.counts)
        content = json.dumps(results, ensure_ascii=False, allow_nan=False, indent=2)
        html = render(results)
        for name, text in [('results.json', content), ('report.html', html)]:
            target = args.out / name
            tmp_file = args.out / (name + '.part')
            tmp_file.write_text(text, encoding='utf-8')
            tmp_file.replace(target)
        print(args.out / 'report.html', reviewer.counts)
        if any(k.split(':')[0] in ('error', 'reserved', 'unavailable') for k in reviewer.counts):
            print('INCOMPLETO: faltam votos. Não comparar como resultado do modelo.', file=sys.stderr)
            return 2
        return 0
    finally:
        reviewer.close()


if __name__ == '__main__':
    sys.exit(main())
