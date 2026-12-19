from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs/backtests"))
import boom_crash_gen12 as lab


def test_filters_independent_and_time_grid_reuses_reference():
    filters = [r for r in lab.RULES if not r.code.startswith("F")]
    timers = [r for r in lab.RULES if r.code.startswith("F")]
    assert [r.signal for r in filters] == list("ABCDE")
    assert all(r.seconds == 420 and r.reverse for r in filters)
    assert [r.seconds for r in timers] == list(range(120, 601, 60))
    assert all(r.signal == "drift" and r.reverse for r in timers)


def test_mirrored_crash_uses_resistance_and_upper_band():
    t = np.arange(5400)*1000
    price = 6000-np.arange(len(t))*.01
    price[4000:] -= 10
    long, _ = lab.signal_sets(t, price, -1, 0)
    short, _ = lab.signal_sets(t, 9000-price, 1, 0)
    for key in long:
        np.testing.assert_array_equal(long[key], short[key])
        assert set(long[key]).issubset(long["drift"])
    assert 4021 in long["C"] and 4021 not in long["A"]
    assert 4021 in long["B"] and 4021 in long["D"]


def test_signal_does_not_use_ticks_in_new_minute():
    t = np.arange(7200)*1000
    mid = 3000 - np.arange(len(t))*.005
    before, _ = lab.signal_sets(t, mid, -1, 0)
    mid[3600:] += 42
    after, _ = lab.signal_sets(t, mid, -1, 0)
    for key in before:
        np.testing.assert_array_equal(before[key][before[key] <= 3601],
                                      after[key][after[key] <= 3601])
    assert 3601 in after["drift"] and 3661 not in after["drift"]


def test_divergence_compares_momentum_at_prior_low():
    close = np.r_[np.arange(100, 80, -1), np.arange(80., 79., -.1)]
    bars = pd.DataFrame({"min": close, "max": close, "last": close})
    mask = lab.filters(bars)
    assert not mask.E.iloc[16]
    assert mask.E.iloc[22]
    assert not mask.D.any()


def test_time_limit_does_not_delay_stop_or_first_spike():
    t = np.arange(800)*1000
    price = np.full(len(t), 5000.)
    price[20:] += 4
    delta = -np.diff(price, prepend=price[0])
    for rule in lab.RULES:
        row, = lab.prior.replay(t, price, delta, [10], rule, lab.base.SPECS[2], "demo")
        assert row["reason"] == "spike" and row["exit"] == 21000
        assert abs(row["net"] - 3.457) < 1e-8
