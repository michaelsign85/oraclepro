"""Fixed, causal regime policies. No broker calls or threshold fitting in the test window."""
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import zipfile

from .review import guard

VERSION = 'regime-m5-v1'
GRID = {'REG_075': .75, 'REG_100': 1., 'REG_150': 1.5}


def classify(p, k):
    # Scale a directional 12-bar move by the RMS of the 12 component returns.
    if p.volatility <= 0:
        return 'FLAT'
    if abs(p.momentum_12) < k * (12 ** .5) * p.volatility:
        return 'RANGE'
    return 'ALIGNED' if p.momentum_12 > 0 else 'OPPOSED'


def evaluate(p, rule):
    regime = classify(p, GRID[rule])
    blocked = guard(p)
    if blocked:
        return dict(vote='VETO', source='guard', regime=regime, reason=blocked)
    if regime == 'ALIGNED':
        ok = abs(p.momentum_3) <= 2 * p.volatility
        why = 'Tendência alinhada' if ok else 'Impulso curto esticado'
    elif regime == 'RANGE':
        ok = p.momentum_12 < 0 < p.momentum_3 and p.spread_r <= .10
        why = 'Reversão de baixo custo' if ok else 'Lateral sem reversão econômica'
    else:
        ok = False
        why = 'Tendência oposta' if regime == 'OPPOSED' else 'Sem variação observada'
    return dict(vote='FOLLOW' if ok else 'VETO', source=rule, reason=why, regime=regime)


def weights(symbol, packaged, engine, start):
    if symbol == 'XAUUSD':
        packaged = (Path(engine) / 'models/lstm_metals.keras').read_bytes()
    with zipfile.ZipFile(io.BytesIO(packaged)) as archive:
        saved = date.fromisoformat(json.loads(archive.read('metadata.json'))['date_saved'].split('@')[0])
    if saved >= start:
        raise ValueError('Pesos não anteriores à janela do estudo de regimes')
    return packaged, saved.isoformat()


def load_plan(path, symbol, start):
    raw = path.read_bytes()
    ref = json.loads(raw)
    if (ref.get('regime_study') != VERSION or ref['symbol'] != symbol or ref['command'] != 'replay'
            or ref.get('plan') is not None or ref.get('calls') != 0 or ref.get('mode') != 'local'
            or not date.fromisoformat(ref['start']) < date.fromisoformat(ref['end_exclusive']) <= start):
        raise ValueError('Referência de regimes inválida ou sobreposta')
    from .robustness import rank
    ranking = rank(ref)
    choice = ranking[0]['rule'] if ranking else 'guard'
    return dict(rule=choice, source='local', training_start=ref['start'],
                training_end_exclusive=ref['end_exclusive'], training_sha256=hashlib.sha256(raw).hexdigest(),
                model_sha256=ref['hashes'].get('model'), ranking=ranking,
                reason='Comparação experimental; sem promoção. ' + ('Maior piso de resultado após penalização de queda e amostra.'
                       if ranking else 'Nenhuma regra com cobertura mínima. Apenas controles.'))
