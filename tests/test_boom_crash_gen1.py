from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs/backtests"))
from boom_crash_gen1 import run, setup


def replay(side, moves, signals=(1,), spread=0.1, limited=False):
    times = np.arange(len(moves)) * 1000
    mid = 5000 + side * moves
    return run(times, mid, np.full(len(mid), spread), side, signals,
               np.diff(moves, prepend=moves[0]), 1, .001, 1., 0., False, limited)


@pytest.mark.parametrize("side", [1, -1])
def test_stop_executes_on_first_quote_even_beyond_stop(side):
    moves = np.zeros(600)
    moves[5:] = -40
    row, = replay(side, moves)
    assert row[4] == "stop" and row[1] == 5000
    assert row[2] == pytest.approx(-40.104)
    assert row[5] and row[6] == 2


def test_exit_after_target_accounts_for_next_tick():
    moves = np.zeros(600)
    moves[5] = 1.2
    moves[6:] = -12
    row, = replay(1, moves)
    assert row[4] == "target" and row[1] == 6000
    assert row[2] == pytest.approx(-12.104)
    assert row[3] == pytest.approx(.104)


def test_block_if_cost_exhausts_cutoff():
    assert not replay(1, np.zeros(600), spread=2)


def test_spacing_and_daily_limits():
    signals = np.arange(1, 60000, 60)
    moves = np.arange(60000) * .01
    rows = replay(1, moves, signals, limited=True)
    assert len(rows) == 10
    assert all(b[0]-a[1] >= 3600000 for a, b in zip(rows, rows[1:]))
    assert len(replay(1, -moves, signals, limited=True)) == 2


def test_closed_signal_and_warmup_after_gap():
    t = np.arange(7200) * 1000
    mid = 5000 + np.arange(len(t)) * .01
    signals, _ = setup(t, mid, 1, 0)
    mid[2400:] -= 20
    revised, _ = setup(t, mid, 1, 0)
    for mode, ids in signals.items():
        np.testing.assert_array_equal(ids[ids <= 2401], revised[mode][revised[mode] <= 2401])
    assert 2401 in revised["aligned"]
    t[2700:] += 20000
    after, _ = setup(t, mid, 1, 0)
    assert not any(2700 <= i < 4500 for i in after["drift"])
