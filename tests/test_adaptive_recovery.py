from shadow.market_worker import history_pages, IMAGE
from shadow.adaptive_runtime import IMAGE as BTC_IMAGE


def test_workers_use_same_pinned_image():
    assert IMAGE == BTC_IMAGE and IMAGE.startswith("sha256:") and len(IMAGE) == 71


def test_normal_cadence_and_initial_load():
    assert [history_pages(g, None, 100000) for g in (True, False)] == [5, 9]
    assert [history_pages(g, 100, 3700) for g in (True, False)] == [1, 2]


def test_recovery_after_outage_includes_indicator_history():
    for gold, period, warmup in [(True, 60, 60), (False, 300, 500)]:
        for hours in (1, 12, 24, 43, 72, 96):
            pages = history_pages(gold, 10, 11 + hours * 3600)
            assert pages * 790 + 10 >= hours * 3600 // period + 1 + warmup
        assert history_pages(gold, 1, 365*86400) == 10
