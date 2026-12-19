from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs/backtests"))
import boom_crash_gen11 as lab


def simulated(moves, rule, k=2, entries=(10,)):
    spec = lab.base.SPECS[k]
    t = np.arange(len(moves)) * 1000
    delta = np.diff(moves, prepend=moves[0])
    return lab.replay(t, 5000+spec[1]*moves, delta, entries, rule, spec, "demo")


@pytest.mark.parametrize("k", [2, 3])
def test_scale_and_cost(k):
    moves = np.arange(900)*.02
    full, = simulated(moves, lab.Rule("control"), k)
    small, = simulated(moves, lab.Rule("D", lots=.2), k)
    assert full["costs"] == pytest.approx(lab.base.SPECS[k][2] + .004)
    assert small["net"] == pytest.approx(.2*full["net"])
    assert full["exit"] == small["exit"]


def test_reverse_pays_spread_and_catches_spike_only_after_entry():
    moves = np.zeros(600)
    moves[12:] = -12
    sell, = simulated(moves, lab.Rule("control"))
    buy, = simulated(moves, lab.Rule("F", reverse=True))
    assert sell["reason"] == "stop" and sell["net"] == pytest.approx(-12.543)
    assert buy["reason"] == "spike" and buy["net"] == pytest.approx(11.457)
    assert buy["exit"] == 13000


def test_spike_confirmation_needs_two_favorable_ticks():
    t = np.arange(2500)*1000
    changes = np.zeros(len(t))
    changes[1900:1903] = [-6, .005, .004]
    changes[2000:2003] = [-7, .005, -.01]
    np.testing.assert_array_equal(lab.after_spike(t, changes, 0), [1903])


def test_future_spike_changes_label_only():
    t = np.arange(3000)*1000
    ids = np.array([1801])
    delta = np.full(len(t), .005)
    x = lab.features(t, delta, ids)
    assert lab.labels(t, delta, ids)[1][0] == 0
    delta[1800] = -1
    delta[1810] = -5
    assert lab.labels(t, delta, ids)[1][0] == 1
    assert x.equals(lab.features(t, delta, ids))
    assert not lab.labels(t, delta, np.array([2901]))[0][0]


def test_control_equivalence_and_daily_limit():
    spec = lab.base.SPECS[3]
    t = np.arange(50000)*1000
    moves = np.arange(len(t)) * .01
    mid = 3000 + moves
    delta = np.diff(moves, prepend=moves[0])
    ids = np.arange(1, 49000, 60)
    old = lab.base.run(t, mid, np.full(len(t), spec[2]), 1, ids, delta,
                       2, spec[4], spec[3], spec[5], False, limited=True)
    new = lab.replay(t, mid, delta, ids, lab.Rule("control"), spec, "demo")
    assert len(new) == len(old) == 10
    for a, b in zip(old, new):
        assert a[:2] == (b["entry"], b["exit"])
        assert a[2] == pytest.approx(b["net"])
    assert len(simulated(-moves, lab.Rule("control"), entries=ids)) == 2


def test_short_exit_fills_on_following_tick():
    row, = simulated(np.zeros(600), lab.Rule("A15", seconds=15))
    assert row["seconds"] == 16
    assert row["net"] == pytest.approx(-.543)
    assert row["reason"] == "time"


def test_scan_cannot_credit_a_move_after_the_deadline_or_across_gap():
    t = np.arange(300)*1000
    mid = np.full(len(t), 3000.)
    mid[41:] += 4
    t[110:] += 300000
    rows = lab.opportunity_scan(t, mid, np.array([10, 100]), lab.base.SPECS[3])
    assert all(r["signals"] == 1 for r in rows)
    assert [r["reach_target"] for r in rows] == [0, 0, 1]
