"""Các cửa sổ cho trẻ (tkinter): Đồng hồ, Xin thêm giờ, Màn hình minh bạch, Cài đặt và đồng thuận, Ứng dụng bị chặn.

Mỗi cửa sổ chỉ vẽ và gửi lệnh; dữ liệu và việc gọi agent do `TrayApp` (app.py) lo. Cửa sổ nào cũng là cửa sổ bình thường, hiện rõ,
có thể đóng bằng nút X: đóng cửa sổ không làm biểu tượng ở khay biến mất (Quy định 4)."""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, ttk
from typing import TYPE_CHECKING, Callable

from . import text
from .client import AgentError, AgentUnavailable

if TYPE_CHECKING:
    from .app import TrayApp

# Bảng màu của web (web/src/index.css) để máy trẻ và dashboard nhìn cùng một họ.
WHITE, CANVAS, LINE = "#FFFFFF", "#F1F6FC", "#E1EAF4"
INK, MUTED = "#0E2433", "#5B7080"
PRIMARY, PRIMARY_HOVER, PRIMARY_SOFT = "#256ABF", "#1C5CAB", "#E6F0FC"
AMBER, AMBER_SOFT, AMBER_INK = "#EDA100", "#FFF2CC", "#7A4A00"
DANGER, DANGER_SOFT, DANGER_INK = "#D03B3B", "#FDE4E4", "#A52222"
GRAY_SOFT = "#EBF0F5"
GROUP_COLOUR = {"Trò chơi": "#EB6834", "Học tập": "#2A78D6", "Giải trí": "#1BAF7A", "Khác": "#EDA100"}
FONT = "Segoe UI"


class Fonts:
    """Phải tạo sau khi có cửa sổ gốc của tkinter."""

    def __init__(self) -> None:
        self.body = tkfont.Font(family=FONT, size=10)
        self.small = tkfont.Font(family=FONT, size=9)
        self.bold = tkfont.Font(family=FONT, size=10, weight="bold")
        self.title = tkfont.Font(family=FONT, size=13, weight="bold")
        self.big = tkfont.Font(family=FONT, size=28, weight="bold")


def label(parent: tk.Misc, caption: str, *, font: tkfont.Font, colour: str = INK, wrap: int = 0, bg: str = WHITE, **pack) -> tk.Label:  # noqa: ANN003
    widget = tk.Label(parent, text=caption, font=font, fg=colour, bg=bg, justify="left", anchor="w", wraplength=wrap)
    if pack is not None:
        widget.pack(**({"anchor": "w"} | pack))
    return widget


def button(parent: tk.Misc, caption: str, command: Callable[[], None], fonts: Fonts, *, primary: bool = False, danger: bool = False) -> tk.Button:
    normal, hover, fg = (PRIMARY, PRIMARY_HOVER, WHITE) if primary else (DANGER, "#B93030", WHITE) if danger else (GRAY_SOFT, LINE, INK)
    widget = tk.Button(
        parent, text=caption, command=command, font=fonts.bold if primary or danger else fonts.body, fg=fg, bg=normal, activebackground=hover,
        activeforeground=fg, relief="flat", borderwidth=0, padx=14, pady=7, cursor="hand2",
    )
    widget.bind("<Enter>", lambda _e: widget.config(bg=hover) if str(widget["state"]) == "normal" else None)
    widget.bind("<Leave>", lambda _e: widget.config(bg=normal) if str(widget["state"]) == "normal" else None)
    return widget


def explain(error: Exception) -> str:
    """Lỗi thành câu trẻ đọc được."""
    if isinstance(error, AgentUnavailable):
        return text.AGENT_DOWN
    if isinstance(error, AgentError):
        return error.detail
    return "Có lỗi xảy ra. Thử lại sau."


class BaseWindow:
    title = ""
    width = 360

    def __init__(self, app: TrayApp) -> None:
        self.app = app
        self.fonts = app.fonts
        self.top = tk.Toplevel(app.root)
        self.top.title(f"Giờ Xanh – {self.title}")
        self.top.configure(bg=WHITE)
        self.top.resizable(False, False)
        self.top.protocol("WM_DELETE_WINDOW", self.close)
        self.top.bind("<Escape>", lambda _e: self.close())
        if app.window_icon is not None:
            self.top.iconphoto(False, app.window_icon)
        self.body = tk.Frame(self.top, bg=WHITE, padx=20, pady=18, width=self.width)
        self.body.pack(fill="both", expand=True)
        self.build()
        self.refresh()
        self.place()

    def build(self) -> None:
        raise NotImplementedError

    def refresh(self) -> None:
        """Gọi lại khi trạng thái hoặc danh sách yêu cầu đổi."""

    def place(self) -> None:
        """Góc dưới bên phải màn hình, ngay trên thanh tác vụ, nơi cửa sổ của biểu tượng khay thường hiện."""
        self.top.update_idletasks()
        w, h = self.top.winfo_reqwidth(), self.top.winfo_reqheight()
        x = self.top.winfo_screenwidth() - w - 16
        y = max(16, self.top.winfo_screenheight() - h - 64)
        self.top.geometry(f"+{x}+{y}")

    def show(self) -> None:
        """Hiện lên trên cùng và giữ ở đó tới khi trẻ đóng (nút X hoặc phím Esc).
        Không thả "luôn trên cùng" sớm: cửa sổ phụ của tkinter không có nút riêng trên thanh tác vụ, nên nếu bị che mất thì trẻ không tìm lại được."""
        self.top.deiconify()
        self.top.lift()
        self.top.attributes("-topmost", True)
        self.top.focus_force()

    def close(self) -> None:
        self.app.windows.pop(type(self), None)
        self.top.destroy()


# ---- Đồng hồ ----------------------------------------------------------------------------------------------


class ClockWindow(BaseWindow):
    title = "Đồng hồ"

    def build(self) -> None:
        f, b = self.fonts, self.body
        label(b, "Còn lại hôm nay", font=f.body, colour=MUTED)
        self.remaining = label(b, "—", font=f.big)
        self.bar = tk.Canvas(b, width=320, height=10, bg=WHITE, highlightthickness=0)
        self.bar.pack(anchor="w", pady=(2, 4))
        self.used = label(b, "", font=f.body, colour=MUTED)

        grid = tk.Frame(b, bg=WHITE)
        grid.pack(anchor="w", fill="x", pady=(10, 0))
        self.group_text: dict[str, tk.Label] = {}
        for i, name in enumerate(GROUP_COLOUR):
            cell = tk.Frame(grid, bg=WHITE)
            cell.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 18), pady=2)
            swatch = tk.Canvas(cell, width=10, height=10, bg=WHITE, highlightthickness=0)
            swatch.create_rectangle(0, 0, 10, 10, fill=GROUP_COLOUR[name], width=0)
            swatch.pack(side="left", padx=(0, 6))
            self.group_text[name] = label(cell, name, font=f.body, side="left")

        self.notice = tk.Frame(b, bg=AMBER_SOFT, padx=12, pady=10)
        self.notice_text = label(self.notice, "", font=f.bold, bg=AMBER_SOFT, colour=AMBER_INK, wrap=294)
        self.notice_note = label(self.notice, "", font=f.small, bg=AMBER_SOFT, colour=AMBER_INK, wrap=294)
        self.notice_note.pack_forget()
        self.info = tk.Frame(b, bg=WHITE)  # các dòng phụ hiện hay ẩn tùy lúc; khung này giữ chúng luôn nằm trên hàng nút
        self.info.pack(anchor="w", fill="x")
        self.upcoming = label(self.info, "", font=f.body, colour=MUTED, wrap=320)
        self.waiting = label(self.info, "", font=f.body, colour=PRIMARY, wrap=320)
        self.footer = label(self.info, "", font=f.small, colour=MUTED, wrap=320)

        row = tk.Frame(b, bg=WHITE)
        row.pack(anchor="w", pady=(14, 0))
        button(row, "Xin thêm giờ", self.app.open_request, f, primary=True).pack(side="left")
        button(row, "Màn hình minh bạch", self.app.open_transparency, f).pack(side="left", padx=(8, 0))
        self.missions_link = tk.Label(b, text="Nhiệm vụ của bạn", font=f.bold, fg=PRIMARY, bg=WHITE, cursor="hand2")
        self.missions_link.pack(anchor="w", pady=(10, 0))
        self.missions_link.bind("<Button-1>", lambda _e: self.app.open_missions())
        link = tk.Label(b, text="Cài đặt và đồng thuận", font=f.body, fg=PRIMARY, bg=WHITE, cursor="hand2")
        link.pack(anchor="w", pady=(6, 0))
        link.bind("<Button-1>", lambda _e: self.app.open_settings())

    def refresh(self) -> None:
        status = self.app.status
        view = status if status and status.get("state") == "active" else None
        today = (view or {}).get("today") or {}
        decision = (view or {}).get("decision") or {}
        state = text.icon_state(status)

        remaining, quota, used = today.get("remainingMinutes"), today.get("quotaMinutes"), today.get("usedMinutes", 0)
        self.remaining.config(text=text.format_minutes(remaining))
        self.used.config(text=f"Đã dùng {text.format_minutes(used)} · Quota {text.format_minutes(quota)}" if quota is not None else "")
        for name, widget in self.group_text.items():
            widget.config(text=f"{name}  {text.format_minutes((today.get('byGroup') or {}).get(name, 0))}")

        colour = {"ok": PRIMARY, "remind": AMBER, "block": DANGER, "offline": GRAY_SOFT}[state]
        self.bar.delete("all")
        self.bar.create_rectangle(0, 0, 320, 10, fill=GRAY_SOFT, width=0)
        if quota:
            self.bar.create_rectangle(0, 0, 320 * min(1, used / quota), 10, fill=colour, width=0)

        message, note, tone = "", "", "remind"
        if status is None:
            message, tone = text.AGENT_DOWN, "offline"
        elif view is None:
            message, tone = "Máy này đã ngừng được quản lý. Giờ Xanh không ghi gì nữa.", "offline"
        elif remaining is None:
            message, tone = "Đang chờ bố mẹ đặt chính sách. Chưa có giờ nào bị giới hạn.", "offline"
        elif view.get("pausedUntil") and decision.get("state") == "allow":
            message, tone = decision["reason"], "offline"  # tạm nghỉ của bố mẹ: báo bình thường, không phải cảnh báo
            note = "Thời gian vẫn được ghi như mọi khi. Ứng dụng và trang web bị chặn vẫn bị chặn."
        elif decision.get("state") in ("remind", "block"):
            message, tone = decision["reason"], decision["state"]
            if decision["state"] == "block" and not view.get("enforcing"):
                note = "Bản này chưa khóa máy thật: nó chỉ báo cho bạn biết."
            elif decision["state"] == "block" and decision.get("scope") == "device":
                note = "Máy sẽ tự khóa lại sau ít giây. Bạn vẫn xin thêm giờ được ở nút bên dưới."
        self._set_notice(message, note, tone)

        todo = [m for m in text.open_missions(self.app.missions) if m["status"] == "open"]
        self.missions_link.config(text=f"Nhiệm vụ của bạn ({len(todo)} việc đang chờ)" if todo else "Nhiệm vụ của bạn")
        lock = (view or {}).get("upcomingLock")
        self.upcoming.config(text=f"Sắp tới: {lock['name']} từ {lock['from']}." if lock else "")
        pending = text.pending_time_request(self.app.requests)
        self.waiting.config(text=f"Bạn đã xin thêm {pending['minutes']} phút, đang chờ bố mẹ trả lời." if pending else "")
        stamp = text.clock_text((view or {}).get("lastSyncAt"))
        if view is None:
            self.footer.config(text="")
        elif view.get("online"):
            self.footer.config(text=f"Cập nhật lúc {stamp}.")
        else:
            self.footer.config(text="Chưa kết nối được máy chủ. Giờ Xanh vẫn đang đếm giờ và sẽ gửi bù sau." + (f" Lần cuối: {stamp}." if stamp else ""))
        for widget in (self.upcoming, self.waiting, self.footer):
            widget.pack_forget()
            if widget.cget("text"):
                widget.pack(anchor="w", pady=(8, 0))

    def _set_notice(self, message: str, note: str, tone: str) -> None:
        bg, fg = {"remind": (AMBER_SOFT, AMBER_INK), "block": (DANGER_SOFT, DANGER_INK), "offline": (GRAY_SOFT, MUTED)}[tone]
        self.notice.pack_forget()
        if not message:
            return
        self.notice.config(bg=bg)
        self.notice_text.config(text=message, bg=bg, fg=fg)
        self.notice_note.config(text=note, bg=bg, fg=fg)
        self.notice_note.pack_forget()
        if note:
            self.notice_note.pack(anchor="w", pady=(4, 0))
        self.notice_text.pack(anchor="w")
        self.notice.pack(anchor="w", fill="x", pady=(12, 0), before=self.info)


# ---- Nhiệm vụ (đề F1, điểm cộng) ---------------------------------------------------------------------------


class MissionsWindow(BaseWindow):
    """Danh sách nhiệm vụ bố mẹ giao. Làm xong thì bấm "Xong rồi"; bố mẹ duyệt là được cộng giờ."""

    title = "Nhiệm vụ"

    def build(self) -> None:
        f = self.fonts
        label(self.body, "Làm xong nhiệm vụ bố mẹ giao để được thêm giờ.", font=f.body, colour=MUTED, wrap=320)
        self.list = tk.Frame(self.body, bg=WHITE)
        self.list.pack(anchor="w", fill="x", pady=(8, 0))
        self.error = label(self.body, "", font=f.body, colour=DANGER, wrap=320)
        self.error.pack_forget()
        self._shown: list[tuple] = []
        self.app.refresh_missions()

    def refresh(self) -> None:
        missions = text.open_missions(self.app.missions)
        shown = [(m["id"], m["status"]) for m in missions]
        if shown == self._shown:
            return  # không vẽ lại khi không đổi: nút đang bấm dở không bị mất
        self._shown = shown
        for child in self.list.winfo_children():
            child.destroy()
        if not missions:
            label(self.list, "Chưa có nhiệm vụ nào.", font=self.fonts.body, colour=MUTED)
        for mission in missions:
            row = tk.Frame(self.list, bg=GRAY_SOFT, padx=12, pady=10)
            row.pack(anchor="w", fill="x", pady=(0, 6))
            label(row, mission["title"], font=self.fonts.bold, wrap=300, bg=GRAY_SOFT)
            label(row, f"+{mission['minutes']} phút · {text.MISSION_STATUS.get(mission['status'], '')}", font=self.fonts.small, colour=MUTED, bg=GRAY_SOFT)
            if mission["status"] == "open":
                done = button(row, "Xong rồi", lambda m=mission["id"]: self._done(m), self.fonts, primary=True)
                done.pack(anchor="w", pady=(6, 0))
        self.place()

    def _done(self, mission_id: str) -> None:
        self.error.pack_forget()
        self.app.background(lambda: self.app.client.mission_done(mission_id), lambda _r: self.app.refresh_missions(), self._failed)

    def _failed(self, error: Exception) -> None:
        self.error.config(text=explain(error))
        self.error.pack(anchor="w", pady=(6, 0))
        self.app.refresh_missions()


# ---- Xin thêm giờ -------------------------------------------------------------------------------------------


class RequestWindow(BaseWindow):
    title = "Xin thêm giờ"
    MINUTES = (15, 30, 60)
    REASONS = ("Làm bài tập", "Chưa xong bài học", "Chơi cùng bạn", "Khác")

    def build(self) -> None:
        f = self.fonts
        self.mode = ""
        self.form = tk.Frame(self.body, bg=WHITE)
        self.sent = tk.Frame(self.body, bg=WHITE)

        label(self.form, "Bạn muốn xin thêm bao lâu?", font=f.bold)
        self.minutes = tk.IntVar(value=30)
        row = tk.Frame(self.form, bg=WHITE)
        row.pack(anchor="w", pady=(6, 12))
        for value in self.MINUTES:
            caption = text.format_minutes(value)
            tk.Radiobutton(row, text=caption, value=value, variable=self.minutes, font=f.body, bg=WHITE, activebackground=WHITE, anchor="w").pack(side="left", padx=(0, 10))

        label(self.form, "Lý do", font=f.bold)
        self.reason = tk.StringVar(value=self.REASONS[0])
        for caption in self.REASONS:
            tk.Radiobutton(
                self.form, text=caption, value=caption, variable=self.reason, font=f.body, bg=WHITE, activebackground=WHITE, anchor="w", command=self._toggle_other
            ).pack(anchor="w")
        self.other = tk.Entry(self.form, font=f.body, relief="solid", borderwidth=1, state="disabled", width=38)
        self.other.pack(anchor="w", pady=(4, 0))
        label(self.form, "Bố mẹ sẽ nhận được yêu cầu ngay khi bạn bấm gửi.", font=f.small, colour=MUTED, pady=(10, 0))
        self.error = label(self.form, "", font=f.body, colour=DANGER, wrap=320)
        self.error.pack_forget()
        buttons = tk.Frame(self.form, bg=WHITE)
        buttons.pack(anchor="w", pady=(12, 0))
        self.send_button = button(buttons, "Gửi yêu cầu", self._send, f, primary=True)
        self.send_button.pack(side="left")
        button(buttons, "Hủy", self.close, f).pack(side="left", padx=(8, 0))

        label(self.sent, "Đã gửi cho bố mẹ", font=f.title)
        self.sent_what = label(self.sent, "", font=f.body, wrap=320, pady=(8, 0))
        self.sent_when = label(self.sent, "Đang chờ bố mẹ trả lời. Khi còn yêu cầu đang chờ, bạn chưa gửi thêm được.", font=f.body, colour=MUTED, wrap=320, pady=(4, 0))
        self.sent_error = label(self.sent, "", font=f.body, colour=DANGER, wrap=320)
        self.sent_error.pack_forget()
        self._pending_id = ""
        buttons2 = tk.Frame(self.sent, bg=WHITE)
        buttons2.pack(anchor="w", pady=(12, 0))
        self.cancel_button = button(buttons2, "Hủy yêu cầu", self._cancel, f)
        self.cancel_button.pack(side="left")
        button(buttons2, "Đóng", self.close, f).pack(side="left", padx=(8, 0))

    def refresh(self) -> None:
        pending = text.pending_time_request(self.app.requests)
        mode = "sent" if pending else "form"
        if mode != self.mode:
            self.form.pack_forget()
            self.sent.pack_forget()
            (self.sent if pending else self.form).pack(anchor="w")
            self.mode = mode
            self.place()
        if pending:
            self.sent_what.config(text=text.describe_request(pending))
            self._pending_id = pending["id"]

    def _toggle_other(self) -> None:
        self.other.config(state="normal" if self.reason.get() == "Khác" else "disabled")
        if self.reason.get() == "Khác":
            self.other.focus_set()

    def _send(self) -> None:
        reason = self.other.get().strip() if self.reason.get() == "Khác" else self.reason.get()
        if not reason:
            self.error.config(text="Hãy viết lý do để bố mẹ biết.")
            self.error.pack(anchor="w", pady=(6, 0))
            return
        self.error.pack_forget()
        self.send_button.config(state="disabled", text="Đang gửi…")
        minutes = self.minutes.get()
        self.app.background(lambda: self.app.client.request_time(minutes, reason), self._sent, self._send_failed)

    def _sent(self, _reply: dict) -> None:
        self.app.refresh_requests()

    def _send_failed(self, error: Exception) -> None:
        self.send_button.config(state="normal", text="Gửi yêu cầu", bg=PRIMARY)
        self.error.config(text=explain(error))
        self.error.pack(anchor="w", pady=(6, 0))
        if isinstance(error, AgentError) and error.status == 409:
            self.app.refresh_requests()  # đã có yêu cầu chờ rồi: chuyển sang màn "đã gửi"

    def _cancel(self) -> None:
        self.cancel_button.config(state="disabled")
        self.app.background(lambda: self.app.client.cancel_request(self._pending_id), lambda _r: self._after_cancel(), self._cancel_failed)

    def _after_cancel(self) -> None:
        self.cancel_button.config(state="normal")
        self.app.refresh_requests()

    def _cancel_failed(self, error: Exception) -> None:
        self.cancel_button.config(state="normal")
        self.sent_error.config(text=explain(error))
        self.sent_error.pack(anchor="w", pady=(6, 0))
        self.app.refresh_requests()


# ---- Màn hình minh bạch ---------------------------------------------------------------------------------------


class TransparencyWindow(BaseWindow):
    title = "Màn hình minh bạch"
    width = 520

    def build(self) -> None:
        f = self.fonts
        self.data: dict | None = None
        label(self.body, "Những gì bố mẹ đang xem về bạn", font=f.title)
        label(self.body, "Đây là đúng dữ liệu bố mẹ thấy trên dashboard: cùng một nguồn, không có gì khác.", font=f.body, colour=MUTED, wrap=480, pady=(2, 8))
        head = tk.Frame(self.body, bg=WHITE)
        head.pack(anchor="w", fill="x")
        self.state = label(head, "Đang tải…", font=f.small, colour=MUTED, side="left")
        button(head, "Làm mới", self.load, f).pack(side="right")

        style = ttk.Style(self.top)
        style.configure("Treeview", font=(FONT, 10), rowheight=24)
        style.configure("Treeview.Heading", font=(FONT, 9, "bold"))
        self.tabs = ttk.Notebook(self.body)
        self.tabs.pack(fill="both", pady=(8, 0))
        self.today = self._tab("Hôm nay", (("what", "Mục", 300), ("value", "Thời gian", 140)))
        self.week = self._tab("7 ngày", (("day", "Ngày", 120), ("used", "Đã dùng", 160), ("quota", "Quota", 160)))
        self.views = self._tab("Bố mẹ đã xem", (("at", "Lúc", 100), ("action", "Việc", 160), ("detail", "Chi tiết", 200)))
        self.clock = self._tab("Giờ máy", (("at", "Lúc", 100), ("detail", "Chi tiết", 360)))
        self.reqs = self._tab("Yêu cầu của bạn", (("kind", "Yêu cầu", 260), ("status", "Trạng thái", 180)))
        self.load()

    def _tab(self, caption: str, columns: tuple[tuple[str, str, int], ...]) -> ttk.Treeview:
        frame = tk.Frame(self.tabs, bg=WHITE)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", height=9)
        for key, heading, width in columns:
            tree.heading(key, text=heading)
            tree.column(key, width=width, anchor="w")
        tree.pack(fill="both", expand=True)
        self.tabs.add(frame, text=caption)
        return tree

    def load(self) -> None:
        self.state.config(text="Đang tải…", fg=MUTED)
        self.app.background(self.app.client.transparency, self._loaded, self._failed)

    def _failed(self, error: Exception) -> None:
        self.state.config(text=explain(error), fg=DANGER)

    def _loaded(self, data: dict) -> None:
        self.data = data
        self.state.config(text=f"Cập nhật lúc {text.clock_text(data.get('lastSyncAt')) or 'vừa xong'}. Dữ liệu được giữ {text.RETENTION_DAYS} ngày rồi tự xóa.", fg=MUTED)
        self._fill(self.today, self._today_rows(data))
        self._fill(self.week, [(d["label"], text.format_minutes(d["minutes"]), text.format_minutes(d["quota"])) for d in data.get("last7", [])])
        self._fill(self.views, [(text.day_time(v["at"]), v["action"], v["detail"]) for v in data.get("parentViews", [])] or [("", "Chưa có lần xem nào", "")])
        # Bố mẹ thấy các lần giờ máy bị đổi trong nhật ký, nên bạn cũng thấy y như vậy (Quy định 4).
        self._fill(self.clock, [(text.day_time(c["at"]), c["detail"]) for c in data.get("clockChanges", [])] or [("", "Giờ máy chưa bị đổi lần nào")])
        self._fill(self.reqs, [(text.describe_request(r), text.REQUEST_STATUS.get(r["status"], r["status"])) for r in data.get("requests", [])] or [("Bạn chưa gửi yêu cầu nào", "")])

    @staticmethod
    def _today_rows(data: dict) -> list[tuple[str, str]]:
        rows = [("Đã dùng hôm nay", text.format_minutes(data.get("used"))), ("Quota hôm nay", text.format_minutes(data.get("quota"))), ("Còn lại", text.format_minutes(data.get("remaining"))), ("", "")]
        rows += [("Ứng dụng: " + a["name"], text.format_minutes(a["minutes"])) for a in data.get("topApps", [])] or [("Ứng dụng", "Chưa có")]
        rows += [("Trang web: " + d["domain"], text.format_minutes(d["minutes"])) for d in data.get("topDomains", [])]
        return rows

    @staticmethod
    def _fill(tree: ttk.Treeview, rows: list[tuple]) -> None:
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=row)


# ---- Cài đặt và đồng thuận ---------------------------------------------------------------------------------------


class SettingsWindow(BaseWindow):
    title = "Cài đặt và đồng thuận"
    width = 420

    def build(self) -> None:
        f, b = self.fonts, self.body
        label(b, "Bạn và bố mẹ cùng đồng ý", font=f.title)
        label(b, "Bố mẹ sẽ THẤY:", font=f.bold, pady=(10, 2))
        for item in text.COLLECTED_FOR_CHILD:
            label(b, "•  " + item, font=f.body, wrap=380)
        label(b, "Bố mẹ sẽ KHÔNG thấy:", font=f.bold, pady=(10, 2))
        for item in text.NOT_COLLECTED_FOR_CHILD:
            label(b, "•  " + item, font=f.body, wrap=380)
        label(b, f"Dữ liệu được giữ {text.RETENTION_DAYS} ngày rồi tự xóa. Biểu tượng đồng hồ luôn hiện ở khay hệ thống để bạn biết Giờ Xanh đang chạy.", font=f.body, colour=MUTED, wrap=380, pady=(10, 0))

        label(b, "Bạn có thể dừng bất cứ lúc nào", font=f.bold, pady=(14, 4))
        label(b, "Gửi yêu cầu thu hồi đồng thuận: bố mẹ chỉ có nút xác nhận, không có nút từ chối. Sau khi bố mẹ xác nhận, Giờ Xanh ngừng ghi trên máy này.", font=f.body, wrap=380)
        self.revoke_button = button(b, "Gửi yêu cầu thu hồi đồng thuận", self._revoke, f)
        self.revoke_button.pack(anchor="w", pady=(6, 10))
        label(b, "Gỡ Giờ Xanh: ngừng ghi và xóa toàn bộ dữ liệu của Giờ Xanh trên máy này ngay, bạn không cần chờ ai hay nhập mật khẩu.", font=f.body, wrap=380)
        row = tk.Frame(b, bg=WHITE)  # hai nút cùng hàng: xếp dọc thì cửa sổ cao quá màn hình 768
        row.pack(anchor="w", pady=(6, 0))
        self.uninstall_button = button(row, "Gỡ Giờ Xanh khỏi máy này", self._uninstall, f, danger=True)
        self.uninstall_button.pack(side="left")
        self.parent_button = button(row, "Bố mẹ gỡ bằng mật khẩu", self.app.open_parent_uninstall, f)
        self.parent_button.pack(side="left", padx=(8, 0))
        self.message = label(b, "", font=f.body, colour=PRIMARY, wrap=380)
        self.message.pack_forget()

    def _say(self, words: str, *, error: bool = False) -> None:
        self.message.config(text=words, fg=DANGER if error else PRIMARY)
        self.message.pack(anchor="w", pady=(10, 0))

    def _revoke(self) -> None:
        if not messagebox.askyesno("Thu hồi đồng thuận", "Bố mẹ sẽ nhận được yêu cầu và chỉ cần xác nhận. Sau đó Giờ Xanh ngừng ghi trên máy này.\n\nGửi yêu cầu?", parent=self.top):
            return
        self.revoke_button.config(state="disabled")
        self.app.background(self.app.client.request_revoke, self._revoke_sent, self._revoke_failed)

    def _revoke_sent(self, _reply: dict) -> None:
        self.revoke_button.config(state="disabled")
        self._say("Đã gửi cho bố mẹ. Khi bố mẹ xác nhận, Giờ Xanh sẽ ngừng ghi trên máy này.")
        self.app.refresh_requests()

    def _revoke_failed(self, error: Exception) -> None:
        self.revoke_button.config(state="normal")
        self._say(explain(error), error=True)

    def _uninstall(self) -> None:
        if not messagebox.askyesno("Gỡ Giờ Xanh", "Giờ Xanh sẽ ngừng ghi và xóa toàn bộ dữ liệu của nó trên máy này ngay bây giờ. Bố mẹ sẽ thấy máy ngừng được quản lý.\n\nGỡ?", icon="warning", parent=self.top):
            return
        self.uninstall_button.config(state="disabled")
        self.app.background(self.app.client.uninstall, lambda _r: self.app.finish_uninstall(), self._uninstall_failed)

    def _uninstall_failed(self, error: Exception) -> None:
        self.uninstall_button.config(state="normal")
        self._say(explain(error), error=True)


class ParentUninstallWindow(BaseWindow):
    """Phụ huynh gỡ ngay trên máy trẻ bằng mật khẩu của mình (đề F4.5). Đường này thêm vào, không thay nút tự gỡ của trẻ."""

    title = "Bố mẹ gỡ Giờ Xanh"
    width = 360

    def build(self) -> None:
        f, b = self.fonts, self.body
        label(b, "Bố mẹ gỡ Giờ Xanh", font=f.title)
        label(
            b, "Giờ Xanh ngừng ghi và xóa toàn bộ dữ liệu của nó trên máy này. Việc gỡ được ghi vào nhật ký mà cả bố mẹ và con đều xem được.",
            font=f.body, colour=MUTED, wrap=340, pady=(4, 10),
        )
        label(b, "Mật khẩu của bố mẹ", font=f.bold)
        self.password = tk.Entry(b, font=f.body, relief="solid", borderwidth=1, show="•", width=38)
        self.password.pack(anchor="w", pady=(4, 0), ipady=4)
        self.code_box = tk.Frame(b, bg=WHITE)  # chỉ hiện khi máy chủ nói tài khoản bật xác thực hai bước
        label(self.code_box, "Mã xác thực 6 số, hoặc một mã dự phòng", font=f.bold)
        self.code = tk.Entry(self.code_box, font=f.body, relief="solid", borderwidth=1, width=20)
        self.code.pack(anchor="w", pady=(4, 0), ipady=4)
        self.error = label(b, "", font=f.body, colour=DANGER, wrap=340)
        self.error.pack_forget()
        self.buttons = tk.Frame(b, bg=WHITE)
        self.buttons.pack(anchor="w", pady=(14, 0))
        self.send_button = button(self.buttons, "Gỡ Giờ Xanh", self._send, f, danger=True)
        self.send_button.pack(side="left")
        button(self.buttons, "Hủy", self.close, f).pack(side="left", padx=(8, 0))
        self.top.bind("<Return>", lambda _e: self.send_button.invoke())  # nút đang khóa thì invoke không làm gì

    def show(self) -> None:
        super().show()
        self.password.focus_set()

    def _say(self, words: str, colour: str = DANGER) -> None:
        self.error.config(text=words, fg=colour)
        self.error.pack(anchor="w", pady=(8, 0), before=self.buttons)
        self.place()

    def _send(self) -> None:
        password, code = self.password.get(), self.code.get().strip()
        if not password:
            self._say("Nhập mật khẩu của bố mẹ.")
            return
        self.error.pack_forget()
        self.send_button.config(state="disabled", text="Đang kiểm tra…")
        self.app.background(lambda: self.app.client.uninstall_by_parent(password, code or None), lambda _r: self.app.finish_uninstall(), self._failed)

    def _failed(self, error: Exception) -> None:
        if not self.top.winfo_exists():
            return  # đã đóng cửa sổ trong lúc chờ
        self.send_button.config(state="normal", text="Gỡ Giờ Xanh", bg=DANGER)
        needs_code = isinstance(error, AgentError) and error.code in ("totp_required", "totp_wrong")
        if needs_code:
            self.code_box.pack(anchor="w", pady=(10, 0), after=self.password)
            self.code.delete(0, "end")
            self.code.focus_set()
        else:
            self.password.focus_set()
            if isinstance(error, AgentError) and error.status == 400:
                self.password.delete(0, "end")
        first_ask = needs_code and error.code == "totp_required"  # mới được hỏi mã thì chưa có gì sai để tô đỏ
        self._say(explain(error), MUTED if first_ask else DANGER)


# ---- Ứng dụng bị chặn (đề F2.2: chặn thì nói rõ lý do, không đóng ứng dụng trong im lặng) --------------------------


class BlockedAppWindow(BaseWindow):
    title = "Ứng dụng bị chặn"
    width = 380

    def build(self) -> None:
        f, b = self.fonts, self.body
        self.heading = label(b, "", font=f.title, wrap=360)
        label(b, "Bố mẹ đã đặt quy tắc cho ứng dụng này.", font=f.body, colour=MUTED, wrap=360, pady=(4, 8))
        box = tk.Frame(b, bg=GRAY_SOFT, padx=12, pady=10)
        box.pack(fill="x")
        self.reason = label(box, "", font=f.body, wrap=330, bg=GRAY_SOFT)
        self.what = label(b, "", font=f.small, colour=MUTED, wrap=360, pady=(8, 10))
        row = tk.Frame(b, bg=WHITE)
        row.pack(fill="x")
        button(row, "Màn hình minh bạch", self.app.open_transparency, f).pack(side="left")
        button(row, "Đã hiểu", self.close, f, primary=True).pack(side="right")

    def refresh(self) -> None:
        blocked = (self.app.status or {}).get("blockedApp") or {}
        self.heading.config(text=f"{blocked.get('name') or blocked.get('app') or 'Ứng dụng'} đang bị chặn")
        self.reason.config(text=blocked.get("reason", ""))
        enforcing = (self.app.status or {}).get("enforcing")
        self.what.config(
            text="Giờ Xanh đã yêu cầu ứng dụng đóng lại. Nếu bạn đang làm dở, ứng dụng có thể hỏi bạn lưu bài trước."
            if enforcing
            else "Bản thử nghiệm: Giờ Xanh chưa đóng ứng dụng thật, chỉ ghi lại."
        )
