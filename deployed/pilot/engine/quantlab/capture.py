"""Optional post-fill observer. Never calls the model or submits orders."""
from dataclasses import asdict
import logging
import os
from pathlib import Path
from queue import Full, Queue
from threading import Lock, Thread

from .review import Proposal, encode

log = logging.getLogger('oracle_pro.shadow')
_queue = Queue(maxsize=16)
_lock = Lock()
_worker = None


def snapshot(broker, symbol, name, side, strategy, timestamp, entry, sl, tp, spread, volume):
    # Select by actual close time even if the background reader runs after rollover.
    bars = broker.copy_rates_from_pos(name, broker.TIMEFRAME_M5, 0, 20)
    closed = [row for row in bars if row['time'] + 300 <= timestamp][-13:]
    if (len(closed) != 13 or timestamp - closed[-1]['time'] >= 600
            or any(right['time'] - left['time'] != 300 for left, right in zip(closed, closed[1:]))):
        raise ValueError('Stale or discontinuous history')
    kind = broker.ORDER_TYPE_BUY if side == 'BUY' else broker.ORDER_TYPE_SELL
    pnl = broker.order_calc_profit(kind, name, volume, entry, sl)
    if pnl is None or pnl >= 0:
        raise ValueError('Missing stop estimate')
    return Proposal.build(timestamp, symbol, strategy, side, entry, sl, tp, spread, -pnl,
                          broker.account_info().equity, [row['close'] for row in closed])


def _consume():
    while True:
        path, args = _queue.get()
        try:
            proposal = snapshot(*args)
            with Path(path).open('a', encoding='utf-8') as out:
                out.write(encode(asdict(proposal)) + '\n')
        except Exception:
            log.warning('Observação descartada: verifique histórico, patrimônio e diretório de captura.')
        finally:
            _queue.task_done()


def observe(*args):
    global _worker
    path = os.getenv('ORACLE_SHADOW_FILE')
    if not path:
        return
    with _lock:
        if _worker is None or not _worker.is_alive():
            _worker = Thread(target=_consume, name='oracle-shadow', daemon=True)
            _worker.start()
    try:
        _queue.put_nowait((path, args))
    except Full:
        log.warning('Observação descartada: fila de sombra cheia.')
