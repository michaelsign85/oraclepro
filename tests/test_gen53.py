import numpy as np
import pandas as pd
import pytest

from gen5 import Market
from gen53 import simulate, gap_check


def sample():
    # Long then short. Each closes above +1R in its direction, reverses
    # through both protected stops and otherwise times out flat.
    quotes = np.array([
        [49998, 50230, 49990, 50220, 2],
        [50215, 50230, 49950, 50000, 2],
        [50000, 50008, 49768, 49778, 2],
        [49783, 50048, 49768, 49998, 2],
    ], dtype=float)
    spec = dict(point=.001, swap_long=0, swap_short=0, swap_rollover3days=1,
                volume_max=5., volume_min=.01, trade_stops_level=20000, trade_freeze_level=0)
    times = np.arange(4)*900 + 3600
    return Market(times, quotes, 900, spec, 0., 0.), 7200


@pytest.mark.parametrize('name, buy_reason, sell_reason', [
    ('ORIGINAL', 'END', 'END'),
    ('TRAIL', 'TRAIL', 'TRAIL'),
    ('SELL_TRAIL', 'END', 'TRAIL'),
    ('BE_SELL_TRAIL', 'BE', 'TRAIL'),
])
def test_rules_by_direction(name, buy_reason, sell_reason):
    tape, end = sample()
    for i, side, expected in [(0, 1, buy_reason), (2, -1, sell_reason)]:
        events = pd.DataFrame(dict(at_s=[tape.times[i]], side=[side], atr=[100]))
        stats, trades = simulate(events, tape, int(tape.times[i])+1800, name)
        assert stats['n'] == 1
        assert trades[0]['legs'][0]['reason'] == expected
        assert stats['net'] == pytest.approx(6 if expected == 'TRAIL' else 0)


def test_one_book_and_released_entry():
    tape, end = sample()
    rows = pd.DataFrame(dict(at_s=tape.times[[0, 2]], side=[1, -1], atr=[100, 100]))
    combined, trades = simulate(rows, tape, end, 'BE_SELL_TRAIL')
    assert [t['legs'][0]['reason'] for t in trades] == ['BE', 'TRAIL']
    assert combined['net'] == 6
    original, _ = simulate(rows, tape, end, 'SELL_TRAIL')
    assert original['n'] == original['occupied'] == 1


def test_gap_diagnostic_rechecks_newly_released_position():
    tape, end = sample()
    tape.quotes[2] = np.nan
    rows = pd.DataFrame(dict(at_s=tape.times[:2], side=[1, 1], atr=[200, 200]))
    _, trades = simulate(rows, tape, end, 'ORIGINAL')
    assert len(trades) == 1 and trades[0]['gap']
    result = gap_check(rows, {'base': tape}, end, {'ORIGINAL/base': trades})
    assert result == set(tape.times[:2])
