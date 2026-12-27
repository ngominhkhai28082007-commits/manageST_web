"""Vòng chạy của Tray UI: biểu tượng ở khay (pystray) và các cửa sổ (tkinter) cùng chạy trong một tiến trình.

Luồng: tkinter giữ luồng chính. pystray chạy vòng lặp của nó ở luồng riêng (`run_detached`). Một luồng nền hỏi agent mỗi vài giây.
Mọi thứ chạm vào giao diện đều đi qua hàng đợi `post()` để về luồng chính, vì tkinter không an toàn khi gọi từ luồng khác."""

from __future__ import annotations

import ctypes
import logging
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from typing import Any, Callable

from PIL import ImageTk

from . import text
from .client import AgentError, AgentUnavailable, LocalClient
from .icon import render_icon
from ..actions import Actions
from ..policy import Decision
from ..sensors import Sensor
from .ui import BaseWindow, BlockedAppWindow, ClockWindow, Fonts, MissionsWindow, ParentUninstallWindow, RequestWindow, SettingsWindow, TransparencyWindow

log = logging.getLogger("ogk_agent")

POLL_SECONDS = 5.0
#: Quy tắc 20-20-20: mỗi 20 phút nhìn màn hình, nhìn một vật cách 20 feet (khoảng 6 mét) trong 20 giây.
EYE_BREAK_TEXT = "Đến giờ nghỉ mắt: nhìn một vật ở xa khoảng 6 mét trong 20 giây nhé. (Quy tắc 20-20-20)"
PAUSE_STARTED_TEXT = "Bố mẹ cho tạm nghỉ tới {end}: trong lúc này không tính giới hạn thời gian."
PAUSE_ENDED_TEXT = "Hết tạm nghỉ của bố mẹ: máy tính giờ như cũ."
#: Cứ chừng này giây gửi agent một mẫu cảm biến (khớp chu kỳ lấy mẫu của agent, A1).
SAMPLE_SECONDS = 5.0
#: Danh sách yêu cầu đi qua máy chủ nên lấy thưa hơn trạng thái: cứ mỗi chừng này nhịp một lần.
REQUESTS_EVERY = 4
MUTEX_NAME = "Local\\GioXanhTray"


class TrayApp:
    def __init__(
        self, client: LocalClient, *, poll_seconds: float = POLL_SECONDS, with_icon: bool = True, sensor: Sensor | None = None,
        sample_seconds: float = SAMPLE_SECONDS, enforcer: Actions | None = None,
    ) -> None:
        self.client = client
        self.poll_seconds = poll_seconds
        #: Lát 4: Tray lấy mẫu trong phiên của trẻ và gửi cho agent (dịch vụ ở session 0 không nhìn thấy cửa sổ).
        self.sensor = sensor
        self.sample_seconds = sample_seconds
        #: Lát 4: agent (dịch vụ ở session 0) không khóa được màn hình của trẻ; Tray làm theo lệnh agent gửi kèm phản hồi mẫu.
        self.enforcer = enforcer
        self.status: dict | None = None
        self.requests: list[dict] = []
        self.missions: list[dict] = []
        #: Trạng thái nhiệm vụ lần trước. None: chưa lấy lần nào (lần đầu chỉ ghi nhớ, không báo chuyện cũ).
        self._mission_status: dict[str, str] | None = None
        self.windows: dict[type, BaseWindow] = {}

        self.root = tk.Tk()
        self.root.withdraw()  # cửa sổ gốc chỉ để giữ vòng lặp; trẻ không thấy nó
        self.fonts = Fonts()
        self.window_icon = ImageTk.PhotoImage(render_icon("ok", 32))
        self._images = {state: render_icon(state) for state in ("ok", "remind", "block", "offline")}
        self._events: queue.Queue[Callable[[], None]] = queue.Queue()
        self._jobs = 0  # việc nền đang chạy; test chờ về 0 để biết mọi kết quả đã về hàng đợi
        self._jobs_lock = threading.Lock()
        self._stop = threading.Event()
        self._ending = False
        self._request_status: dict[str, str] = {}
        self._last_decision: tuple | None = None
        #: Số thứ tự lần chặn ứng dụng đã hiện cửa sổ. None: chưa nghe agent lần nào (lần đầu chỉ ghi nhớ, không hiện chuyện cũ).
        self._blocked_seen: int | None = None
        self._eye_breaks_seen: int | None = None
        self._paused_seen: bool | None = None
        self.icon = self._make_icon() if with_icon else None

    # ---- biểu tượng khay ----------------------------------------------------------------------

    def _make_icon(self):  # noqa: ANN202
        import pystray

        def item(caption: str, action: Callable[[], None], **kwargs: Any) -> pystray.MenuItem:
            return pystray.MenuItem(caption, lambda _icon, _item: self.post(action), **kwargs)

        # Không có mục "Thoát" và không có chế độ ẩn: trẻ phải luôn thấy Giờ Xanh đang chạy (Quy định 4).
        menu = pystray.Menu(
            item("Xem giờ còn lại", self.open_clock, default=True),
            item("Xin thêm giờ…", self.open_request),
            item("Màn hình minh bạch", self.open_transparency),
            item("Cài đặt và đồng thuận", self.open_settings),
        )
        return pystray.Icon("gio-xanh", self._images["offline"], text.tooltip(None), menu)

    def _show_state(self) -> None:
        if self.icon is not None:
            self.icon.icon = self._images[text.icon_state(self.status)]
            self.icon.title = text.tooltip(self.status)

    def _notify(self, message: str) -> None:
        if self.icon is not None:
            try:
                self.icon.notify(message, "Giờ Xanh")
            except Exception:  # noqa: BLE001 - không hiện được thông báo cũng không sao, cửa sổ vẫn có chữ
                log.debug("Không hiện được thông báo.", exc_info=True)

    # ---- luồng và hàng đợi --------------------------------------------------------------------

    def post(self, function: Callable[..., None], *args: Any) -> None:
        """Gọi từ bất kỳ luồng nào; `function` sẽ chạy ở luồng giao diện."""
        self._events.put(lambda: function(*args))

    def background(self, work: Callable[[], Any], on_ok: Callable[[Any], None] | None = None, on_error: Callable[[Exception], None] | None = None) -> None:
        """Chạy `work` (gọi agent, có thể chờ vài giây) ở luồng nền để cửa sổ không bị đơ; kết quả về luồng giao diện."""

        def run() -> None:
            try:
                result = work()
            except Exception as error:  # noqa: BLE001 - mọi lỗi đều quay về cho cửa sổ nói với trẻ
                if on_error is not None:
                    self.post(on_error, error)
                else:
                    log.debug("Việc nền lỗi: %r", error)
            else:
                if on_ok is not None:
                    self.post(on_ok, result)
            finally:
                with self._jobs_lock:
                    self._jobs -= 1  # trừ SAU khi đã đưa kết quả vào hàng đợi

        with self._jobs_lock:
            self._jobs += 1
        threading.Thread(target=run, daemon=True).start()

    def _pump(self) -> None:
        while True:
            try:
                self._events.get_nowait()()
            except queue.Empty:
                break
            except Exception:  # noqa: BLE001 - một việc giao diện lỗi không được làm đứng cả vòng lặp
                log.exception("Lỗi ở giao diện.")
        if not self._stop.is_set():
            self.root.after(100, self._pump)

    def _poll_loop(self) -> None:
        tick = 0
        while not self._stop.is_set():
            try:
                status: dict | None = self.client.status()
            except (AgentUnavailable, AgentError):
                status = None
            self.post(self.on_status, status)
            if status and status.get("state") == "active" and tick % REQUESTS_EVERY == 0:
                try:
                    self.post(self.on_requests, self.client.my_requests())
                    self.post(self.on_missions, self.client.my_missions())
                except (AgentUnavailable, AgentError):
                    pass
            tick += 1
            self._stop.wait(self.poll_seconds)

    def send_sample(self) -> bool:
        """Lấy một mẫu và gửi cho agent. False nếu agent nói nó tự lấy mẫu (không cần Tray gửi nữa)."""
        sample = self.sensor.sample()
        body = {"app": sample.app, "idleSeconds": sample.idle_seconds, "locked": sample.locked, "path": sample.path, "pid": sample.pid}
        try:
            reply = self.client.send_sample(body)
        except AgentError as error:
            return error.status != 409
        except AgentUnavailable:
            # Agent không chạy (bị tắt, đang khởi động lại): không còn ai ra quyết định, nên thôi mọi chặn đang có.
            if self.enforcer is not None:
                self.enforcer.release()
            return True
        order = (reply or {}).get("enforce")
        if order is not None and self.enforcer is not None:
            self.apply_order(order)
        return True

    def apply_order(self, order: dict) -> None:
        """Làm theo lệnh của agent trong phiên của trẻ: đóng ứng dụng bị chặn, khóa máy, hoặc thôi chặn."""
        if order.get("release"):
            self.enforcer.release()
            return
        decision = Decision(order.get("state", "allow"), order.get("scope"), order.get("reason", ""), cause=order.get("cause"))
        self.enforcer.apply(decision, order.get("app"), disguised=bool(order.get("disguised")))

    def _sample_loop(self) -> None:
        while not self._stop.is_set():
            try:
                if not self.send_sample():
                    return
            except Exception:  # noqa: BLE001 - một lần lấy mẫu lỗi không được làm chết Tray
                log.exception("Lấy mẫu lỗi, bỏ qua lần này.")
            self._stop.wait(self.sample_seconds)

    # ---- khi có dữ liệu mới -------------------------------------------------------------------

    def on_status(self, status: dict | None) -> None:
        self.status = status
        self._show_state()
        decision = (status or {}).get("decision") or {}
        # Đang nhắc thì chỉ báo khi sang mốc mới (10, 5, 1 phút, rồi ân hạn), không báo lại mỗi khi số phút trong câu đổi.
        state = decision.get("state")
        key = (state, decision.get("warning")) if state == "remind" else (state, decision.get("reason"))
        if key != self._last_decision:
            if self._last_decision is not None and decision.get("state") in ("remind", "block"):
                self._notify(decision["reason"])  # đổi sang nhắc hoặc chặn: báo cho trẻ biết ngay, không chờ trẻ mở cửa sổ
            if state == "block" and decision.get("scope") == "device":
                # Khóa cả máy: mở sẵn cửa sổ Đồng hồ (luôn trên cùng) để trẻ mở khóa xong là thấy ngay vì sao và xin thêm giờ được.
                self._open(ClockWindow)
            self._last_decision = key
        self._refresh_windows()
        self._show_blocked_app(status)
        self._remind_eye_break(status)
        self._show_pause(status)
        if status is not None and status.get("state") != "active":
            self._stopped_managing()

    def on_requests(self, requests: list[dict]) -> None:
        for request in requests:
            before = self._request_status.get(request["id"])
            if before == "pending" and request["status"] != "pending":
                self._notify(self._answer_text(request))
        self._request_status = {r["id"]: r["status"] for r in requests}
        self.requests = requests
        self._refresh_windows()

    def on_missions(self, missions: list[dict]) -> None:
        """Báo cho trẻ khi bố mẹ giao nhiệm vụ mới, và khi nhiệm vụ được duyệt (được cộng giờ) hay bị trả lại."""
        before = self._mission_status
        if before is not None:
            for mission in missions:
                was = before.get(mission["id"])
                if was is None and mission["status"] == "open":
                    self._notify(text.MISSION_NEW.format(title=mission["title"], minutes=mission["minutes"]))
                elif was == "done" and mission["status"] == "approved":
                    self._notify(text.MISSION_APPROVED.format(title=mission["title"], minutes=mission["minutes"]))
                elif was == "done" and mission["status"] == "open":
                    self._notify(text.MISSION_RETURNED.format(title=mission["title"]))
        self._mission_status = {m["id"]: m["status"] for m in missions}
        self.missions = missions
        self._refresh_windows()

    def refresh_missions(self) -> None:
        self.background(self.client.my_missions, self.on_missions)

    def open_missions(self) -> None:
        self._open(MissionsWindow)

    def _remind_eye_break(self, status: dict | None) -> None:
        """Quy tắc 20-20-20 (đề F3.7): mỗi 20 phút dùng liên tục, nhắc nhìn xa 6 mét trong 20 giây. Chỉ nhắc, không khóa gì."""
        count = (status or {}).get("eyeBreaks", 0)
        if self._eye_breaks_seen is not None and count > self._eye_breaks_seen:
            self._notify(EYE_BREAK_TEXT)
        if status is not None:
            self._eye_breaks_seen = count

    def _show_pause(self, status: dict | None) -> None:
        """Tạm nghỉ của phụ huynh bắt đầu hay kết thúc: báo cho trẻ một lần mỗi khi đổi."""
        if status is None:
            return
        until = status.get("pausedUntil")
        if self._paused_seen is not None and bool(until) != self._paused_seen:
            if until:
                self._notify(PAUSE_STARTED_TEXT.format(end=text.clock_text(until)))
            elif (status.get("decision") or {}).get("state") == "allow":  # hết tạm nghỉ mà bị nhắc hay chặn thì câu lý do đã đủ
                self._notify(PAUSE_ENDED_TEXT)
        self._paused_seen = bool(until)

    def _show_blocked_app(self, status: dict | None) -> None:
        """Mỗi lần agent chặn một ứng dụng mới, mở cửa sổ lý do đúng một lần (đề F2.2)."""
        seq = ((status or {}).get("blockedApp") or {}).get("seq", 0)
        if self._blocked_seen is not None and seq > self._blocked_seen:
            self._open(BlockedAppWindow)
        if status is not None:
            self._blocked_seen = seq

    @staticmethod
    def _answer_text(request: dict) -> str:
        if request["status"] == "approved" and request["kind"] == "time":
            return f"Bố mẹ cho thêm {request.get('grantedMinutes') or request.get('minutes')} phút."
        words = text.REQUEST_STATUS.get(request["status"], request["status"])
        extra = f" Bố mẹ nhắn: {request['parentMessage']}" if request.get("parentMessage") else ""
        return f"{text.describe_request(request)}: {words}.{extra}"

    def refresh_requests(self) -> None:
        self.background(self.client.my_requests, self.on_requests)

    def _refresh_windows(self) -> None:
        for window in list(self.windows.values()):
            window.refresh()

    def _stopped_managing(self) -> None:
        if self._ending:
            return
        self._ending = True
        messagebox.showinfo("Giờ Xanh", "Máy này đã ngừng được quản lý. Giờ Xanh không ghi gì nữa và đã xóa dữ liệu của nó trên máy này.")
        self.quit()

    def finish_uninstall(self) -> None:
        self._ending = True
        messagebox.showinfo("Giờ Xanh", "Đã gỡ Giờ Xanh. Toàn bộ dữ liệu của nó trên máy này đã được xóa.")
        self.quit()

    # ---- mở cửa sổ ----------------------------------------------------------------------------

    def _open(self, kind: type[BaseWindow]) -> None:
        window = self.windows.get(kind)
        if window is None:
            window = self.windows[kind] = kind(self)
        window.show()

    def open_clock(self) -> None:
        self._open(ClockWindow)

    def open_request(self) -> None:
        self._open(RequestWindow)

    def open_transparency(self) -> None:
        self._open(TransparencyWindow)

    def open_settings(self) -> None:
        self._open(SettingsWindow)

    def open_parent_uninstall(self) -> None:
        self._open(ParentUninstallWindow)

    # ---- chạy và dừng -------------------------------------------------------------------------

    def run(self) -> None:
        if self.icon is not None:
            self.icon.run_detached()
        threading.Thread(target=self._poll_loop, daemon=True).start()
        if self.sensor is not None:
            threading.Thread(target=self._sample_loop, daemon=True).start()
        self.root.after(100, self._pump)
        try:
            self.root.mainloop()
        finally:
            self._stop.set()
            if self.icon is not None:
                self.icon.stop()

    def quit(self) -> None:
        self._stop.set()
        self.root.quit()


def _already_running() -> bool:
    """Chỉ một biểu tượng cho mỗi phiên đăng nhập: bấm chạy lần hai không đẻ thêm biểu tượng thứ hai."""
    if sys.platform != "win32":
        return False
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW(None, False, MUTEX_NAME)
    return kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def run_tray(data_dir: Path, *, poll_seconds: float = POLL_SECONDS) -> int:
    if _already_running():
        print("Biểu tượng Giờ Xanh đã chạy rồi (xem ở khay hệ thống, góc dưới bên phải).")
        return 0
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # chữ và nút sắc nét trên màn hình độ phân giải cao
        except (AttributeError, OSError):
            pass
    sensor = enforcer = None
    if sys.platform == "win32":
        from ..enforce_windows import WindowsActions
        from ..sensors.windows import WindowsSensor

        sensor, enforcer = WindowsSensor(), WindowsActions()  # chỉ chặn khi agent gửi lệnh (agent chạy với --enforce)
    TrayApp(LocalClient(data_dir), poll_seconds=poll_seconds, sensor=sensor, enforcer=enforcer).run()
    return 0
