"""Chữ hiển thị cho trẻ: định dạng giờ, màu chấm trên biểu tượng, dòng chữ khi rê chuột."""

from __future__ import annotations

import pytest

from ogk_agent.tray import text


@pytest.mark.parametrize(
    ("minutes", "expected"),
    [(0, "0 phút"), (45, "45 phút"), (60, "1 giờ"), (135, "2 giờ 15 phút"), (1.6, "2 phút"), (-5, "0 phút"), (None, "—")],
)
def test_minutes_are_written_like_the_web_does(minutes: float | None, expected: str) -> None:
    assert text.format_minutes(minutes) == expected


def active(state: str = "allow", remaining: int | None = 105, reason: str = "") -> dict:
    return {"state": "active", "today": {"remainingMinutes": remaining}, "decision": {"state": state, "reason": reason}}


def test_the_icon_dot_follows_the_decision() -> None:
    assert text.icon_state(active("allow")) == "ok"
    assert text.icon_state(active("remind")) == "remind"
    assert text.icon_state(active("block")) == "block"


def test_no_agent_or_a_stopped_device_shows_the_grey_dot() -> None:
    assert text.icon_state(None) == "offline"
    assert text.icon_state({"state": "revoked"}) == "offline"


def test_tooltip_tells_the_child_the_time_left_or_why_blocked() -> None:
    assert text.tooltip(active()) == "Giờ Xanh: còn 1 giờ 45 phút hôm nay"
    assert text.tooltip(active("block", 0, "Bạn đã dùng hết giờ hôm nay.")) == "Giờ Xanh: Bạn đã dùng hết giờ hôm nay."
    assert "chờ chính sách" in text.tooltip(active(remaining=None))
    assert "chưa kết nối" in text.tooltip(None)
    assert "ngừng được quản lý" in text.tooltip({"state": "revoked"})


def test_a_long_reason_never_overflows_the_windows_tooltip_limit() -> None:
    assert len(text.tooltip(active("block", 0, "x" * 500))) <= 127


def test_only_a_pending_time_request_counts_as_waiting() -> None:
    requests = [
        {"id": "a", "kind": "time", "status": "approved"},
        {"id": "b", "kind": "revoke", "status": "pending"},
        {"id": "c", "kind": "time", "status": "pending", "minutes": 30},
    ]
    assert text.pending_time_request(requests)["id"] == "c"
    assert text.pending_time_request(requests[:2]) is None


def test_a_request_is_described_in_one_line() -> None:
    assert text.describe_request({"kind": "time", "minutes": 30, "reason": "Làm bài tập"}) == "Xin thêm giờ · 30 phút · Làm bài tập"
    assert text.describe_request({"kind": "revoke"}) == "Thu hồi đồng thuận"


def test_clock_text_survives_garbage() -> None:
    assert text.clock_text(None) == "" and text.clock_text("không phải giờ") == ""
    assert len(text.clock_text("2026-10-22T13:30:00Z")) == 5


def test_what_the_child_reads_matches_the_consent_screen() -> None:
    assert "Tên các trang web bạn vào và khoảng bao lâu (không có nội dung)" in text.COLLECTED_FOR_CHILD
    assert "Phím bạn gõ" in text.NOT_COLLECTED_FOR_CHILD and "Ảnh chụp màn hình" in text.NOT_COLLECTED_FOR_CHILD


def test_the_tray_lists_exactly_what_the_consent_screen_lists() -> None:
    """Quy định 4: Tray, màn đồng thuận lúc ghép nối và web phải nói giống hệt nhau về những gì bố mẹ thấy."""
    content = pytest.importorskip("ogk_server.content")
    assert tuple(text.COLLECTED_FOR_CHILD) == tuple(content.COLLECTED_FOR_CHILD)
    assert tuple(text.NOT_COLLECTED_FOR_CHILD) == tuple(content.NOT_COLLECTED_FOR_CHILD)
