import pytest
from docs.backtests.audit_demo_veto import replay


def bars():
    return {t: [1., 1., 1., 1., 10] for t in range(0, 1020, 60)}


@pytest.mark.parametrize("side", [-1, 1])
def test_spread_and_slippage_once(side):
    assert replay(bars(), 60, side, 1-.001*side, 1+.002*side, .0001, 15) == -1.2


def test_stop_has_priority_and_short_exits_at_ask():
    rows = bars()
    rows[120] = [1., 1.00091, .996, 1., 10]
    assert replay(rows, 60, -1, 1.001, .998, .0001, 15) == -10.2


def test_unusable_setup_is_not_a_loss():
    rows = bars()
    assert replay(rows, 60, 1, .999, 1.00005, .0001, 15) is None
    del rows[120]
    assert replay(rows, 60, 1, .999, 1.002, .0001, 15) is None


def test_exit_at_deadline_ignores_next_bar_extrema():
    rows = bars()
    rows[960] = [1., 1.005, .995, 1., 10]
    assert replay(rows, 60, 1, .999, 1.002, .0001, 15) == -1.2
