"""Offline checks for the EURUSD fixed-risk experiment."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs/backtests"))
from eur_fixed_risk import (curve_stats, fraction, make_trade, mark, passes,
                            select, size)

SPEC = dict(volume_min=.01, volume_step=.01, volume_max=50,
            point=.00001, trade_contract_size=100000)
MS = np.array([0, 1000, 2000])


def sample(side, marks, tp=False):
    executable = 1. + side * np.array(marks)
    tape = SimpleNamespace(bid=executable if side == 1 else executable-.0001,
                           ask=executable if side == -1 else executable+.0001)
    row = dict(side=side, entry=1., sl=1.-side*.001, risk=10., i=0, j=2,
               at=0, commission=0., swaps=[], reason='TP' if tp else 'SL',
               exit=executable[-1], net=25. if tp else -10., adx=26., prior=25.)
    return row, tape


def test_rising_independent_of_threshold():
    assert passes('adx25', 25, 25)
    assert not passes('rising', 25, 25)
    assert passes('rising', 24, 23)
    assert not passes('both', 24, 23)
    assert passes('both', 25, 24)
    assert not passes('both', 26, 27)


def test_stop_budget_and_lot_rounding():
    row = dict(risk=33.4, commission=0.)
    assert size(row, SPEC, 'fixed') == pytest.approx((.02, 6.68))
    assert size(row, SPEC, 'exact')[1] == pytest.approx(10.)
    row.update(risk=5., commission=.6)
    assert size(row, SPEC, 'fixed') == pytest.approx((.17, 9.86))
    assert fraction(.17, SPEC, 'fixed') == pytest.approx(8/17)
    with pytest.raises(ValueError):
        fraction(.01, SPEC, 'fixed')
    with pytest.raises(ValueError):
        size(dict(risk=101., commission=0.), SPEC, 'fixed')


@pytest.mark.parametrize('side', [1, -1])
def test_one_r_then_original_stop(side):
    row, tape = sample(side, [-.0001, .001, -.001])
    t = make_trade(row, MS, tape, SPEC, 'fixed', True)
    assert t['net'] == pytest.approx(0.)
    assert mark(t, tape) == pytest.approx([-1., 10., 0.])
    assert curve_stats([t], tape)['dd'] == pytest.approx(10.)
    # Only the opposite side of the quote reaches 1R.
    row, tape = sample(side, [-.0001, .00095, -.001])
    assert make_trade(row, MS, tape, SPEC, 'fixed', True)['net'] == pytest.approx(-10.)


@pytest.mark.parametrize('side', [1, -1])
def test_jump_through_both_limits(side):
    row, tape = sample(side, [-.0001, 0., .0025], True)
    t = make_trade(row, MS, tape, SPEC, 'fixed', True)
    assert t['net'] == pytest.approx(17.5)
    assert t['delta'] == pytest.approx(-7.5)


def test_fees_and_swap_on_remaining_volume():
    row, tape = sample(1, [-.0001, .001, -.001])
    row.update(commission=.6, swaps=[(2, -.2)], net=-10.8)
    t = make_trade(row, MS, tape, SPEC, 'lot', True)
    assert sum(l['commission'] for l in t['legs']) == pytest.approx(.6)
    assert sum(l['swap'] for l in t['legs']) == pytest.approx(-.1)
    assert mark(t, tape)[-1] == pytest.approx(-.7)


def test_flat_after_partial_does_not_start_loss_cooldown():
    row, tape = sample(1, [-.0001, .001, -.001])
    t = make_trade(row, MS, tape, SPEC, 'fixed', True)
    later = dict(t, i=3, j=5, at=901)
    assert len(select([t, later], MS, tape)) == 2
    assert len(select([dict(t, net=-1.), later], MS, tape)) == 1
