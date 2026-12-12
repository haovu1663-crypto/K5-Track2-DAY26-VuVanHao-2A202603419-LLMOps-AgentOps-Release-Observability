"""Test canary sticky (B1). Phải fail nếu `assign` bốc thăm lại ở mỗi lượt."""

from lab.canary import StickyRouter


def _session_with_bucket(router: StickyRouter, low: int, high: int) -> str:
    """Tìm một session_id có low <= bucket < high."""
    return next(f"ticket-{i}" for i in range(10_000) if low <= router.bucket(f"ticket-{i}") < high)


def test_open_session_keeps_bundle_when_percent_increases():
    router = StickyRouter()
    sid = _session_with_bucket(router, 5, 25)   # ngoài canary ở 5%, trong canary ở 25%
    router.set_percent(5)
    assert router.assign(sid) == "stable"
    router.set_percent(25)
    assert router.assign(sid) == "stable"       # lượt sau của cùng ticket không đổi bundle
    router.end_session(sid)
    assert router.assign(sid) == "canary"       # session mới (sau khi đóng) mới theo tỉ lệ hiện tại


def test_abort_sends_new_sessions_to_stable_and_lists_canary_sessions_to_drain():
    router = StickyRouter()
    router.set_percent(100)
    for sid in ("b-ticket", "a-ticket"):
        assert router.assign(sid) == "canary"

    assert router.abort() == ["a-ticket", "b-ticket"]
    assert router.canary_percent == 0
    assert router.assign("new-ticket") == "stable"
    assert router.assign("a-ticket") == "canary"  # đang mở: giữ nguyên, drain có kiểm soát


def test_abort_stays_in_effect_even_if_percent_is_raised_again():
    router = StickyRouter()
    router.abort()
    router.set_percent(100)
    assert router.assign("after-abort") == "stable"
