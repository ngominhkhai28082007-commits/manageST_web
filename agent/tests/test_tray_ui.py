"""Các cửa sổ của Tray UI: dựng thật bằng tkinter với một agent giả, kiểm tra chữ trẻ đọc được và việc bấm nút gọi đúng lệnh.

Cần màn hình để tạo cửa sổ; máy không có thì các test này tự bỏ qua. Cả file dùng MỘT cửa sổ gốc tkinter: tạo rồi hủy rồi tạo lại
trong cùng một tiến trình pytest làm tkinter trên Windows báo thiếu init.tcl."""

from __future__ import annotations

import time
import tkinter as tk

import pytest

from ogk_agent.tray import text, ui
from ogk_agent.tray.app import TrayApp
from ogk_agent.tray.client import AgentError, AgentUnavailable


def active_status(**changes) -> dict:  # noqa: ANN003
    status = {
        "state": "active", "version": "0.1.0", "online": True, "lastSyncAt": "2026-10-22T13:29:00Z",
        "today": {"usedMinutes": 135, "quotaMinutes": 240, "bonusMinutes": 0, "remainingMinutes": 105,
                  "byGroup": {"Trò chơi": 50, "Học tập": 25, "Giải trí": 20, "Khác": 40}},
        "decision": {"state": "allow", "scope": None, "reason": ""},
        "currentApp": "chrome", "upcomingLock": {"name": "Giờ ngủ", "from": "21:00"}, "enforcing": False,
    }
    return status | changes


class FakeAgentClient:
    """Thay LocalClient: ghi lại mọi lệnh Tray gửi, và trả lời theo kịch bản của từng test."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.requests: list[dict] = []
        self.missions: list[dict] = []
        self.error: Exception | None = None

    def _do(self, *call):  # noqa: ANN002, ANN202
        self.calls.append(call)
        if self.error:
            raise self.error

    def status(self) -> dict:
        return active_status()

    def my_requests(self) -> list[dict]:
        return list(self.requests)

    def transparency(self) -> dict:
        self._do("transparency")
        return {
            "used": 135, "quota": 240, "remaining": 105, "lastSyncAt": "2026-10-22T13:29:00Z",
            "topApps": [{"name": "Chrome", "minutes": 90}], "topDomains": [{"domain": "wikipedia.org", "minutes": 20}],
            "last7": [{"label": "T6", "minutes": 210, "quota": 240}, {"label": "Hôm nay", "minutes": 135, "quota": 240}],
            "parentViews": [{"id": 1, "at": "2026-10-22T12:00:00Z", "action": "Xem báo cáo", "detail": "Bé An · 7 ngày"}],
            "clockChanges": [{"id": 2, "at": "2026-10-22T13:00:00Z", "detail": "Giờ máy bị chỉnh lùi 3 giờ lúc 20:00 22/10."}],
            "requests": [{"id": "r1", "kind": "time", "minutes": 30, "reason": "Làm bài tập", "status": "approved"}],
        }

    def request_time(self, minutes: int, reason: str) -> dict:
        self._do("time", minutes, reason)
        made = {"id": "r2", "kind": "time", "minutes": minutes, "reason": reason, "status": "pending"}
        self.requests.insert(0, made)
        return made

    def request_revoke(self) -> dict:
        self._do("revoke")
        return {"id": "r3", "kind": "revoke", "status": "pending"}

    def cancel_request(self, request_id: str) -> dict:
        self._do("cancel", request_id)
        self.requests = [r for r in self.requests if r["id"] != request_id]
        return {"id": request_id, "status": "cancelled"}

    def my_missions(self) -> list[dict]:
        return list(self.missions)

    def mission_done(self, mission_id: str) -> dict:
        self._do("done", mission_id)
        self.missions = [m | {"status": "done"} if m["id"] == mission_id else m for m in self.missions]
        return next(m for m in self.missions if m["id"] == mission_id)

    def uninstall(self) -> dict:
        self._do("uninstall")
        return {"informedServer": True}

    def uninstall_by_parent(self, password: str, totp_code: str | None) -> dict:
        self._do("uninstall-by-parent", password, totp_code)
        return {"ok": True}

    def send_sample(self, sample: dict) -> dict:
        self._do("sample", sample)
        return {"ok": True, **({"enforce": self.order} if getattr(self, "order", None) else {})}


@pytest.fixture(scope="module")
def _tray():
    try:
        tray = TrayApp(FakeAgentClient(), with_icon=False)
    except tk.TclError:  # pragma: no cover - máy không có màn hình
        pytest.skip("Không tạo được cửa sổ tkinter ở máy này.")
    tray.sent_notices = []
    tray._notify = tray.sent_notices.append  # type: ignore[method-assign]
    yield tray
    tray.root.destroy()


@pytest.fixture
def app(_tray: TrayApp) -> TrayApp:
    """Cùng một cửa sổ gốc cho mọi test, nhưng mỗi test bắt đầu từ trạng thái sạch."""
    for window in list(_tray.windows.values()):
        window.close()
    while not _tray._events.empty():
        _tray._events.get_nowait()
    _tray.client = FakeAgentClient()
    _tray.status, _tray.requests = None, []
    _tray.missions, _tray._mission_status = [], None
    _tray._request_status, _tray._last_decision, _tray._blocked_seen = {}, None, None
    _tray.sent_notices.clear()
    return _tray


def settle(app: TrayApp, seconds: float = 5.0) -> None:
    """Chạy hàng đợi giao diện cho tới khi mọi việc nền đã xong và kết quả của chúng đã được xử lý (hoặc hết giờ chờ)."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app._pump()
        app.root.update()
        if app._jobs == 0 and app._events.empty():
            return
        time.sleep(0.02)


def texts(widget: tk.Misc) -> list[str]:
    found = []
    for child in widget.winfo_children():
        if isinstance(child, tk.Label) and child.winfo_ismapped():
            found.append(child.cget("text"))
        found += texts(child)
    return found


# ---- đồng hồ -----------------------------------------------------------------------------------------


def test_the_clock_shows_time_left_groups_and_what_is_coming(app: TrayApp) -> None:
    app.on_status(active_status())
    app.open_clock()
    shown = " | ".join(texts(app.windows[ui.ClockWindow].top))
    assert "1 giờ 45 phút" in shown and "Đã dùng 2 giờ 15 phút · Quota 4 giờ" in shown
    assert "Trò chơi  50 phút" in shown and "Khác  40 phút" in shown
    assert "Sắp tới: Giờ ngủ từ 21:00." in shown
    assert "Cập nhật lúc" in shown


def test_the_clock_says_why_the_child_is_blocked_and_that_it_is_only_a_warning_for_now(app: TrayApp) -> None:
    app.on_status(active_status(decision={"state": "block", "scope": "device", "reason": "Bạn đã dùng hết giờ hôm nay."}))
    app.open_clock()
    app.root.update_idletasks()  # cửa sổ đã tự mở và vừa vẽ lại: chạy lượt vẽ của tkinter trước khi đọc chữ đang hiện
    shown = " | ".join(texts(app.windows[ui.ClockWindow].top))
    assert "Bạn đã dùng hết giờ hôm nay." in shown
    assert "chưa khóa máy thật" in shown  # lát 2 chưa chặn thật: không được để trẻ hiểu nhầm là đã bị khóa


def test_the_clock_is_honest_when_the_agent_is_not_running(app: TrayApp) -> None:
    app.on_status(None)
    app.open_clock()
    shown = " | ".join(texts(app.windows[ui.ClockWindow].top))
    assert text.AGENT_DOWN in shown


def test_the_clock_says_when_the_server_cannot_be_reached_but_counting_continues(app: TrayApp) -> None:
    app.on_status(active_status(online=False))
    app.open_clock()
    shown = " | ".join(texts(app.windows[ui.ClockWindow].top))
    assert "vẫn đang đếm giờ" in shown


def test_a_second_open_reuses_the_same_window(app: TrayApp) -> None:
    app.open_clock()
    first = app.windows[ui.ClockWindow]
    app.open_clock()
    assert app.windows[ui.ClockWindow] is first and len(app.windows) == 1


# ---- xin thêm giờ ---------------------------------------------------------------------------------------


def test_sending_a_time_request_calls_the_agent_and_then_shows_it_as_waiting(app: TrayApp) -> None:
    app.open_request()
    window = app.windows[ui.RequestWindow]
    assert window.mode == "form"
    window.minutes.set(15)
    window.reason.set("Chưa xong bài học")
    window._send()
    settle(app)
    assert ("time", 15, "Chưa xong bài học") in app.client.calls
    assert window.mode == "sent"
    assert "Xin thêm giờ · 15 phút · Chưa xong bài học" in " | ".join(texts(window.top))


def test_other_reason_needs_words_and_nothing_is_sent_without_them(app: TrayApp) -> None:
    app.open_request()
    window = app.windows[ui.RequestWindow]
    window.reason.set("Khác")
    window._toggle_other()
    window._send()
    settle(app)
    assert app.client.calls == []
    assert "Hãy viết lý do" in " | ".join(texts(window.top))


def test_the_server_refusal_is_shown_in_words_and_the_button_comes_back(app: TrayApp) -> None:
    app.client.error = AgentError(409, "Bạn đang có một yêu cầu xin giờ chờ bố mẹ trả lời.")
    app.open_request()
    window = app.windows[ui.RequestWindow]
    window._send()
    settle(app)
    assert "Bạn đang có một yêu cầu xin giờ chờ bố mẹ trả lời." in " | ".join(texts(window.top))
    assert str(window.send_button["state"]) == "normal"


def test_an_unreachable_agent_is_explained_not_hidden(app: TrayApp) -> None:
    app.client.error = AgentUnavailable("tắt rồi")
    app.open_request()
    window = app.windows[ui.RequestWindow]
    window._send()
    settle(app)
    assert text.AGENT_DOWN in " | ".join(texts(window.top))


def test_a_waiting_request_can_be_cancelled(app: TrayApp) -> None:
    app.client.requests = [{"id": "r2", "kind": "time", "minutes": 30, "reason": "Làm bài tập", "status": "pending"}]
    app.on_requests(app.client.my_requests())
    app.open_request()
    window = app.windows[ui.RequestWindow]
    assert window.mode == "sent"
    window._cancel()
    settle(app)
    assert ("cancel", "r2") in app.client.calls
    assert window.mode == "form"


# ---- màn hình minh bạch --------------------------------------------------------------------------------------


def test_the_transparency_window_lists_exactly_what_the_server_says_the_parent_sees(app: TrayApp) -> None:
    app.open_transparency()
    window = app.windows[ui.TransparencyWindow]
    settle(app)
    today = [window.today.item(i, "values") for i in window.today.get_children()]
    assert ("Đã dùng hôm nay", "2 giờ 15 phút") in [tuple(row) for row in today]
    assert any(row[0] == "Ứng dụng: Chrome" for row in today) and any(row[0] == "Trang web: wikipedia.org" for row in today)
    assert [window.week.item(i, "values")[0] for i in window.week.get_children()] == ["T6", "Hôm nay"]
    assert window.views.item(window.views.get_children()[0], "values")[1] == "Xem báo cáo"
    assert window.clock.item(window.clock.get_children()[0], "values")[1].startswith("Giờ máy bị chỉnh lùi 3 giờ")  # trẻ thấy như bố mẹ
    assert window.reqs.item(window.reqs.get_children()[0], "values")[1] == "Bố mẹ đã đồng ý"
    assert "Cập nhật lúc" in window.state.cget("text")


def test_the_transparency_window_explains_a_failure(app: TrayApp) -> None:
    app.client.error = AgentError(503, "Chưa kết nối được máy chủ. Thử lại sau ít phút.")
    app.open_transparency()
    settle(app)
    assert "Chưa kết nối được máy chủ" in app.windows[ui.TransparencyWindow].state.cget("text")


# ---- cài đặt và đồng thuận ------------------------------------------------------------------------------------


def test_settings_tell_the_child_what_is_and_is_not_collected(app: TrayApp) -> None:
    app.open_settings()
    shown = " | ".join(texts(app.windows[ui.SettingsWindow].top))
    assert "Phím bạn gõ" in shown and "Tên các trang web bạn vào và khoảng bao lâu (không có nội dung)" in shown
    assert "không có nút từ chối" in shown  # phụ huynh chỉ xác nhận thu hồi (Quy định 4)


def test_asking_to_revoke_needs_a_yes_and_then_goes_to_the_parent(app: TrayApp, monkeypatch: pytest.MonkeyPatch) -> None:
    app.open_settings()
    window = app.windows[ui.SettingsWindow]
    monkeypatch.setattr(ui.messagebox, "askyesno", lambda *a, **k: False)
    window._revoke()
    settle(app)
    assert app.client.calls == []  # trẻ bấm "không": chưa gửi gì
    monkeypatch.setattr(ui.messagebox, "askyesno", lambda *a, **k: True)
    window._revoke()
    settle(app)
    assert ("revoke",) in app.client.calls
    assert "Đã gửi cho bố mẹ" in " | ".join(texts(window.top))


def test_uninstalling_needs_a_yes_and_then_closes_the_tray(app: TrayApp, monkeypatch: pytest.MonkeyPatch) -> None:
    done = []
    monkeypatch.setattr(app, "finish_uninstall", lambda: done.append(True))
    app.open_settings()
    window = app.windows[ui.SettingsWindow]
    monkeypatch.setattr(ui.messagebox, "askyesno", lambda *a, **k: False)
    window._uninstall()
    settle(app)
    assert ("uninstall",) not in app.client.calls and not done
    monkeypatch.setattr(ui.messagebox, "askyesno", lambda *a, **k: True)
    window._uninstall()
    settle(app)
    assert ("uninstall",) in app.client.calls and done


def _parent_window(app: TrayApp, monkeypatch: pytest.MonkeyPatch) -> tuple[ui.ParentUninstallWindow, list]:
    done: list = []
    monkeypatch.setattr(app, "finish_uninstall", lambda: done.append(True))
    app.open_settings()
    app.windows[ui.SettingsWindow].parent_button.invoke()
    return app.windows[ui.ParentUninstallWindow], done


def test_the_parent_types_their_password_hidden_and_the_app_goes_away(app: TrayApp, monkeypatch: pytest.MonkeyPatch) -> None:
    window, done = _parent_window(app, monkeypatch)
    assert window.password["show"] == "•"
    assert not window.code_box.winfo_manager()  # chưa bật hai bước thì không hiện ô mã
    window.send_button.invoke()
    assert not app.client.calls and window.error["text"] == "Nhập mật khẩu của bố mẹ."
    window.password.insert(0, "matkhau123")
    window.send_button.invoke()
    settle(app)
    assert ("uninstall-by-parent", "matkhau123", None) in app.client.calls and done


def test_a_wrong_parent_password_says_so_clears_the_box_and_removes_nothing(app: TrayApp, monkeypatch: pytest.MonkeyPatch) -> None:
    window, done = _parent_window(app, monkeypatch)
    app.client.error = AgentError(400, "Mật khẩu chưa đúng.")
    window.password.insert(0, "sai")
    window.send_button.invoke()
    settle(app)
    assert window.error["text"] == "Mật khẩu chưa đúng." and window.password.get() == ""
    assert str(window.send_button["state"]) == "normal" and not done


def test_the_code_box_appears_only_when_the_server_asks_for_it(app: TrayApp, monkeypatch: pytest.MonkeyPatch) -> None:
    window, done = _parent_window(app, monkeypatch)
    app.client.error = AgentError(400, "Nhập mã 6 số trong ứng dụng xác thực trên điện thoại.", code="totp_required")
    window.password.insert(0, "matkhau123")
    window.send_button.invoke()
    settle(app)
    assert window.code_box.winfo_manager() and window.password.get() == "matkhau123"
    app.client.error = None
    window.code.insert(0, " 123456 ")
    window.send_button.invoke()
    settle(app)
    assert ("uninstall-by-parent", "matkhau123", "123456") in app.client.calls and done


def test_closing_the_password_window_while_waiting_does_not_break_the_tray(app: TrayApp, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    window, _ = _parent_window(app, monkeypatch)
    app.client.error = AgentError(400, "Mật khẩu chưa đúng.")
    window.password.insert(0, "sai")
    window.send_button.invoke()
    window.close()
    settle(app)  # kết quả về muộn: cửa sổ đã đóng thì bỏ qua
    assert "Lỗi ở giao diện" not in caplog.text


# ---- thông báo -------------------------------------------------------------------------------------------------


def test_the_child_is_told_the_moment_a_reminder_or_block_starts_but_not_again_and_again(app: TrayApp) -> None:
    app.on_status(active_status())
    assert app.sent_notices == []
    remind = active_status(decision={"state": "remind", "scope": None, "reason": "Còn 5 phút là hết giờ hôm nay."})
    app.on_status(remind)
    app.on_status(remind)
    assert app.sent_notices == ["Còn 5 phút là hết giờ hôm nay."]


def test_each_warning_milestone_pops_up_once_even_though_the_minutes_keep_changing(app: TrayApp) -> None:
    """Đề F1.4: báo ở mốc 10, 5, 1 phút và lúc bắt đầu 60 giây ân hạn; không báo lại mỗi phút."""
    app.on_status(active_status())

    def remind(reason: str, warning: int) -> dict:
        return active_status(decision={"state": "remind", "scope": None, "reason": reason, "warning": warning})

    for minutes, mark in ((10, 10), (9, 10), (6, 10), (5, 5), (2, 5), (1, 1)):
        app.on_status(remind(f"Còn {minutes} phút là hết giờ hôm nay.", mark))
    app.on_status(remind("Đã hết giờ hôm nay. Lưu bài nhé, máy khóa sau 60 giây.", 0))
    app.on_status(remind("Đã hết giờ hôm nay. Lưu bài nhé, máy khóa sau 57 giây.", 0))
    assert app.sent_notices == [
        "Còn 10 phút là hết giờ hôm nay.",
        "Còn 5 phút là hết giờ hôm nay.",
        "Còn 1 phút là hết giờ hôm nay.",
        "Đã hết giờ hôm nay. Lưu bài nhé, máy khóa sau 60 giây.",
    ]


def test_a_device_lock_opens_the_clock_with_the_reason_and_a_way_to_ask_for_time(app: TrayApp) -> None:
    """B2: máy bị khóa thật thì trẻ mở khóa xong phải thấy ngay vì sao, không bị khóa trong im lặng."""
    app.on_status(active_status())
    locked = active_status(decision={"state": "block", "scope": "device", "reason": "Bạn đã dùng hết giờ hôm nay."}, enforcing=True)
    app.on_status(locked)
    window = app.windows[ui.ClockWindow]
    assert window.notice_text.cget("text") == "Bạn đã dùng hết giờ hôm nay."
    assert "khóa lại" in window.notice_note.cget("text")
    window.close()
    app.on_status(locked)  # vẫn đợt khóa đó: không bật lại cửa sổ trẻ vừa đóng
    assert ui.ClockWindow not in app.windows


def test_the_reason_window_opens_once_for_each_new_block_but_not_for_an_old_one(app: TrayApp) -> None:
    """Đề F2.2: chặn ứng dụng thì có cửa sổ giải thích. Mở Tray sau một lần chặn cũ thì không bật lại chuyện cũ."""
    def blocked(seq: int) -> dict:
        return active_status(blockedApp={"seq": seq, "app": "game", "name": "Trò chơi A", "reason": "Bố mẹ đã chặn ứng dụng này."}, enforcing=True)

    app.on_status(blocked(3))
    assert ui.BlockedAppWindow not in app.windows
    app.on_status(blocked(4))
    window = app.windows[ui.BlockedAppWindow]
    assert window.heading.cget("text") == "Trò chơi A đang bị chặn" and "Bố mẹ đã chặn" in window.reason.cget("text")
    assert "đóng lại" in window.what.cget("text")
    window.close()
    app.on_status(blocked(4))  # vẫn lần chặn đó: không mở lại
    assert ui.BlockedAppWindow not in app.windows


def test_the_childs_answer_from_the_parent_pops_up(app: TrayApp) -> None:
    app.on_requests([{"id": "r2", "kind": "time", "minutes": 30, "status": "pending"}])
    app.on_requests([{"id": "r2", "kind": "time", "minutes": 30, "status": "approved", "grantedMinutes": 20}])
    app.on_requests([{"id": "r2", "kind": "time", "minutes": 30, "status": "approved", "grantedMinutes": 20}])
    assert app.sent_notices == ["Bố mẹ cho thêm 20 phút."]


def test_a_refusal_carries_the_parents_message(app: TrayApp) -> None:
    app.on_requests([{"id": "r2", "kind": "time", "minutes": 30, "status": "pending"}])
    app.on_requests([{"id": "r2", "kind": "time", "minutes": 30, "status": "rejected", "parentMessage": "Làm bài xong đã"}])
    assert "Bố mẹ không đồng ý" in app.sent_notices[0] and "Làm bài xong đã" in app.sent_notices[0]


def test_the_tray_sends_what_its_sensor_sees_and_stops_when_the_agent_samples_by_itself(app: TrayApp) -> None:
    from ogk_agent.sensors import Sample
    from ogk_agent.tray.client import AgentError

    class OneSensor:
        def sample(self) -> Sample:
            return Sample("chrome", 2.5, False, r"C:\Chrome\chrome.exe", 77)

    app.sensor = OneSensor()
    assert app.send_sample() is True
    assert app.client.calls[-1] == ("sample", {"app": "chrome", "idleSeconds": 2.5, "locked": False, "path": r"C:\Chrome\chrome.exe", "pid": 77})
    app.client.error = AgentError(409, "Agent đang tự lấy mẫu.")
    assert app.send_sample() is False
    app.sensor = None


def test_the_tray_carries_out_the_agents_orders_and_lets_go_when_the_agent_is_gone(app: TrayApp) -> None:
    """Lát 4: Tray đóng ứng dụng, khóa máy trong phiên của trẻ theo lệnh agent; agent không chạy nữa thì thôi mọi chặn."""
    from ogk_agent.sensors import Sample
    from ogk_agent.tray.client import AgentUnavailable

    class Recorder:
        def __init__(self) -> None:
            self.applied: list[tuple] = []
            self.released = 0

        def apply(self, decision, app, *, disguised=False) -> None:  # noqa: ANN001
            self.applied.append((decision.state, decision.scope, decision.cause, app, disguised))

        def release(self) -> None:
            self.released += 1

    class OneSensor:
        def sample(self) -> Sample:
            return Sample("notepad", 0)

    recorder = Recorder()
    app.sensor, app.enforcer = OneSensor(), recorder
    app.client.order = {"state": "block", "scope": "app", "reason": "x", "cause": "app", "app": "notepad", "disguised": True}
    app.send_sample()
    assert recorder.applied == [("block", "app", "app", "notepad", True)]
    app.client.order = {"state": "allow", "release": True}
    app.send_sample()
    assert recorder.released == 1
    app.client.error = AgentUnavailable("agent đã tắt")
    app.send_sample()
    assert recorder.released == 2
    app.sensor = app.enforcer = None


def test_the_tray_reminds_the_child_to_rest_their_eyes_once_per_20_minutes(app: TrayApp) -> None:
    """Đề F3.7: quy tắc 20-20-20. Chỉ nhắc, không khóa; mỗi lần agent đếm đủ 20 phút là một lời nhắc."""
    app.on_status(active_status(eyeBreaks=0))
    app.on_status(active_status(eyeBreaks=0))
    app.on_status(active_status(eyeBreaks=1))
    app.on_status(active_status(eyeBreaks=1))
    assert app.sent_notices == ["Đến giờ nghỉ mắt: nhìn một vật ở xa khoảng 6 mét trong 20 giây nhé. (Quy tắc 20-20-20)"]


def test_the_child_is_told_when_the_parents_pause_starts_and_ends(app: TrayApp) -> None:
    """Đề F4 (điểm cộng): tạm nghỉ của phụ huynh. Trẻ biết lúc bắt đầu, tới mấy giờ, và lúc hết."""
    until = "2026-10-22T15:30:00Z"
    paused = active_status(pausedUntil=until, decision={"state": "allow", "scope": None, "reason": "Bố mẹ cho tạm nghỉ tới 22:30."})
    app.on_status(active_status())
    app.on_status(paused)
    app.on_status(paused)
    app.on_status(active_status(pausedUntil=None))
    assert app.sent_notices == [
        f"Bố mẹ cho tạm nghỉ tới {text.clock_text(until)}: trong lúc này không tính giới hạn thời gian.",
        "Hết tạm nghỉ của bố mẹ: máy tính giờ như cũ.",
    ]
    assert text.tooltip(paused) == "Giờ Xanh: Bố mẹ cho tạm nghỉ tới 22:30."


# ---- nhiệm vụ (đề F1, điểm cộng) ------------------------------------------------------------------------------


def mission(mid: str, status: str = "open", title: str = "Dọn góc học tập") -> dict:
    return {"id": mid, "title": title, "minutes": 15, "status": status, "createdAt": "2026-10-22T13:00:00Z"}


def test_the_child_hears_about_a_new_mission_and_about_the_parents_answer(app: TrayApp) -> None:
    app.on_missions([])
    app.on_missions([mission("m1")])
    app.on_missions([mission("m1", "done")])
    app.on_missions([mission("m1", "approved")])
    assert app.sent_notices == [
        "Bố mẹ giao nhiệm vụ: Dọn góc học tập. Làm xong được thêm 15 phút.",
        'Bố mẹ đã duyệt nhiệm vụ "Dọn góc học tập": bạn được thêm 15 phút.',
    ]


def test_old_missions_are_not_announced_again_when_the_tray_starts(app: TrayApp) -> None:
    app.on_missions([mission("m1"), mission("m2", "approved")])
    assert app.sent_notices == []


def test_pressing_done_reports_the_mission_and_the_window_shows_it_waiting(app: TrayApp) -> None:
    app.client.missions = [mission("m1"), mission("m2", title="Đọc 10 trang sách")]
    app.open_missions()
    settle(app)
    window = app.windows[ui.MissionsWindow]
    assert "Đọc 10 trang sách" in " | ".join(texts(window.top))
    window._done("m1")
    settle(app)
    assert ("done", "m1") in app.client.calls
    assert "Đã báo xong, chờ bố mẹ duyệt" in " | ".join(texts(window.top))
