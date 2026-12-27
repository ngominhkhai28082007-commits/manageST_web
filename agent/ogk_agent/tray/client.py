"""Tray UI hỏi agent qua cổng nội bộ. Đồng bộ (không asyncio) vì Tray chạy các lệnh gọi này trong luồng nền của nó.

Mỗi lần gọi đọc lại `local_api.json`: agent khởi động lại thì cổng và mã bí mật đổi, Tray không cần khởi động lại theo."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx

from ..local_api import info_path


class AgentUnavailable(Exception):
    """Không nói chuyện được với agent: chưa chạy, vừa tắt, hay không trả lời kịp."""


class AgentError(Exception):
    """Agent trả lỗi. `detail` là câu trẻ đọc được; `stopped` nghĩa là máy đã ngừng được quản lý."""

    def __init__(self, status: int, detail: str, *, stopped: bool = False, code: str | None = None) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.stopped = stopped
        #: "totp_required", "totp_wrong": tài khoản phụ huynh bật xác thực hai bước, cần (hoặc sai) mã.
        self.code = code


class LocalClient:
    def __init__(self, data_dir: Path, *, transport: httpx.BaseTransport | None = None, timeout: float = 20.0) -> None:
        self.data_dir = data_dir
        self._transport = transport
        #: Lệnh gọi đi qua máy chủ (xin giờ, màn minh bạch) có thể chờ tới 15 giây; trạng thái thì trả lời ngay.
        self._timeout = timeout

    def _endpoint(self) -> tuple[str, str]:
        try:
            info = json.loads(info_path(self.data_dir).read_text(encoding="utf-8"))
            return f"http://{info['host']}:{info['port']}", info["token"]
        except (OSError, ValueError, KeyError) as error:
            raise AgentUnavailable(str(error)) from error

    def _call(self, method: str, path: str, body: dict | None = None) -> Any:
        base, token = self._endpoint()
        try:
            # trust_env=False: không để biến môi trường HTTP_PROXY đẩy một lệnh gọi nội bộ ra ngoài.
            with httpx.Client(base_url=base, timeout=self._timeout, transport=self._transport, trust_env=False) as http:
                reply = http.request(method, path, json=body, headers={"Authorization": f"Bearer {token}"})
        except httpx.TransportError as error:
            raise AgentUnavailable(f"{type(error).__name__}: {error}") from error
        if reply.status_code >= 400:
            code = None
            try:
                answer = reply.json()
                detail, code = answer["detail"], answer.get("code")
            except (ValueError, KeyError, TypeError):
                detail = f"Agent trả về lỗi {reply.status_code}."
            raise AgentError(reply.status_code, detail if isinstance(detail, str) else "Dữ liệu không hợp lệ.", stopped=reply.status_code == 410, code=code)
        return reply.json()

    def status(self) -> dict:
        return self._call("GET", "/status")

    def transparency(self) -> dict:
        return self._call("GET", "/transparency")

    def my_requests(self) -> list[dict]:
        return self._call("GET", "/requests/mine")

    def request_time(self, minutes: int, reason: str) -> dict:
        return self._call("POST", "/requests", {"kind": "time", "minutes": minutes, "reason": reason})

    def request_revoke(self) -> dict:
        return self._call("POST", "/requests", {"kind": "revoke"})

    def cancel_request(self, request_id: str) -> dict:
        return self._call("POST", f"/requests/{request_id}/cancel")

    def my_missions(self) -> list[dict]:
        return self._call("GET", "/missions/mine")

    def mission_done(self, mission_id: str) -> dict:
        return self._call("POST", f"/missions/{mission_id}/done")

    def uninstall(self) -> dict:
        return self._call("POST", "/uninstall")

    def uninstall_by_parent(self, password: str, totp_code: str | None) -> dict:
        return self._call("POST", "/uninstall/parent", {"password": password, "totpCode": totp_code})

    def send_sample(self, sample: dict) -> dict:
        """Lát 4: gửi mẫu cảm biến (ứng dụng trước nhất, rảnh tay, máy khóa) cho agent đang chạy ở session 0."""
        return self._call("POST", "/sample", sample)
