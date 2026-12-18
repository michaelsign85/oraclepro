"""Pinned CNN-GRU decision heads for the authorized M5 demo only."""
from hashlib import sha256
import json
import logging
from pathlib import Path

import numpy as np

LOG = logging.getLogger("oracle_pro.forex_trial")
BASE = '1150c507256b876475834b0c73a0eea7666996e9f509c11124634be6ce32d88a'
HEADS = {
    'EURUSD': '137cf76392531f1fb9542edab61fc7603c195b318bb629815281e3d56b9c8eec',
    'GBPUSD': '4954085ee49545b6a0eac8e0226cc0f9431114b6eeb36d62171418c5f67f8530',
    'USDJPY': 'aa34d6cae78ccf61816b09cc96f7b595746aef17ee46f5b6a9b4cba757e415c5',
}
FEATURES = 'close high low volume atr rsi macd macd_hist bb_position stoch_k momentum'.split()


def read_head(root, symbol):
    # Match the exact canonical snapshot stored by the isolated trainer.
    data = (root / (symbol + '.json')).read_bytes()
    if sha256(data).hexdigest() != HEADS[symbol]:
        raise ValueError('Hash do candidato divergente')
    item = json.loads(data)
    beta = np.asarray(item['weights']['direction'], dtype=np.float64)
    if item['symbol'] != symbol or beta.shape != (33,) or not np.isfinite(beta).all():
        raise ValueError('Camada de decisão incompatível')
    return beta


def sequence(frame):
    """Same float32 min/max and constant-column handling as market_models.forex_rows."""
    if len(frame) < 481 or not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError('Histórico M5 incompleto ou fora de ordem')
    window = frame[FEATURES].tail(481).to_numpy(dtype=np.float32)
    if not np.isfinite(window).all():
        raise ValueError('Histórico M5 inválido')
    low = window.min(axis=0)
    span = window.max(axis=0) - low
    x = window[-60:] - low
    return np.divide(x, span, out=np.zeros_like(x), where=span != 0)[None, :, :]


def score(hidden, beta):
    if hidden.shape != (32,) or not np.isfinite(hidden).all():
        raise ValueError('Saída CNN-GRU inválida')
    logit = np.dot(hidden, beta[:-1]) + beta[-1]
    if not np.isfinite(logit):
        raise ValueError('Escore Forex inválido')
    return float(1 / (1 + np.exp(-np.clip(logit, -50, 50))))


class ForexTrial:
    """No global model fallback for a selected but unavailable head."""
    def __init__(self, root, symbols, broker):
        self.broker = broker
        self.symbols = frozenset(symbols)
        self.encoder = None
        self.weights = {}
        for symbol in self.symbols:
            try:
                self.weights[symbol] = read_head(root, symbol)
            except (OSError, ValueError, KeyError, TypeError):
                LOG.exception('[%s] Candidato inválido. Sinais do par bloqueados.', symbol)

    def attach(self, settings, base_path, model):
        if (settings.trading.timeframe != 'M5' or settings.trading.magic_number != 202603
                or settings.ai.signal_thresholds.prob_offset != .03
                or sha256(Path(base_path).read_bytes()).hexdigest() != BASE):
            raise ValueError('Referência ou configuração do teste Forex inválida')
        from tensorflow.keras import Model
        self.encoder = Model(model.inputs[0], model.layers[-1].input)
        for symbol in sorted(self.weights):
            LOG.info('[%s] Candidato Forex %s carregado | CNN-GRU | M5 fechada',
                     symbol, HEADS[symbol][:12])

    def predict(self, symbol, x):
        a = self.broker.account_info()
        if not (a and a.trade_mode == 0 and a.server == 'Deriv-Demo'
                and a.currency == 'USD' and a.login == 41356269):
            raise RuntimeError('Teste Forex restrito à Deriv Demo autorizada')
        if self.encoder is None or symbol not in self.weights or x.shape != (1, 60, 11):
            raise RuntimeError('Candidato Forex indisponível para ' + symbol)
        hidden = np.asarray(self.encoder(x, training=False))[0]
        prob = score(hidden, self.weights[symbol])
        return prob, abs(prob - .5) * 2


def entry_conflict(direction, vote):
    """For new trial entries only. Neutral predictions leave the technical rule intact."""
    return (direction, vote) in (('BUY', 'SELL'), ('SELL', 'BUY'))


def install(engine, settings, broker, root, selection):
    marker = root / 'demo-trial'
    if not marker.is_file():
        return
    active = set(settings.trading.symbols).intersection(HEADS)
    if not active:
        return
    # Register the guard before any loading failure so gold can continue independently.
    trial = ForexTrial(root, active, broker)
    engine.brain.forex_trial = trial
    try:
        if marker.read_text(encoding='ascii').strip() != 'fx-20261216' or not selection:
            raise ValueError('Teste Forex sem seleção válida')
        _, path, _ = selection
        trial.attach(settings, path, engine.brain.lstm._load_cached(str(path)))
        engine.risk.forex_trial_symbols = frozenset(trial.weights)
        LOG.info('Forex demo | veto por voto oposto | saídas de 3 e 5 min em observação | %s',
                 ', '.join(sorted(trial.weights)))
    except Exception:
        LOG.exception('Teste Forex indisponível. Sinais dos pares em teste bloqueados.')
