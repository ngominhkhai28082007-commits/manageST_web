"""Lệnh từ phụ huynh xuống máy trẻ và việc agent làm cho từng loại. Trả về True nếu chính sách trên máy chủ có thể đã đổi."""

from __future__ import annotations

from datetime import timedelta

from .clock import Clock
from .store import LocalStore


class UnknownCommand(Exception):
    pass


def apply_command(command: dict, store: LocalStore, clock: Clock) -> bool:
    kind, payload = command["kind"], command.get("payload") or {}
    if kind == "grant-time":
        # Máy chủ không tăng số bản chính sách khi cộng giờ, nên agent phải tự cộng, không thể chờ tải lại chính sách.
        store.add_bonus(clock.today().isoformat(), int(payload["minutes"]))
    elif kind == "open-app":
        store.allow_app(str(payload["appId"]), clock.now() + timedelta(minutes=int(payload["minutes"])))
    elif kind == "delete-data":
        store.wipe_collected()
    elif kind in {"lock-now", "unlock"}:
        store.set_parent_lock(kind == "lock-now")
    elif kind == "pause":
        # Tính từ lúc máy áp dụng, giống máy chủ: lệnh tới trễ vì máy tắt thì trẻ vẫn được đủ 2 giờ.
        store.set_paused_until(clock.now() + timedelta(minutes=int(payload["minutes"])))
    elif kind == "resume":
        store.set_paused_until(None)
    elif kind in {"policy", "open-site"}:
        return True  # nội dung nằm ở chính sách trên máy chủ: tải lại là xong
    elif kind != "revoke":  # "revoke" đã áp dụng sẵn ở máy chủ; agent biết qua lỗi 403 ở lần gọi kế tiếp
        raise UnknownCommand(kind)
    return False
