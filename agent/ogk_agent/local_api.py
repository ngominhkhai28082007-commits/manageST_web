"""Cổng nội bộ giữa agent và Tray UI: HTTP trên 127.0.0.1, có mã bí mật cục bộ (Architecture.md, mục 2.3).

Vì sao Tray không tự gọi máy chủ: token máy chủ là "chìa khóa" của cả máy, chỉ agent giữ. Tray chỉ hỏi agent, nên về sau
agent chạy quyền SYSTEM thì tiến trình quyền thường của trẻ không đọc được token. Cổng chỉ nghe 127.0.0.1 (không ai từ mạng vào được),
nhưng vẫn đòi mã: không có mã thì trang web trẻ đang mở, hay một chương trình lạ trên máy, gọi được "gỡ app" hoặc "xin thêm giờ" hộ trẻ.

Tự viết bộ đọc HTTP tối thiểu trên asyncio thay vì thêm thư viện: chỉ có vài đường dẫn, cùng một vòng lặp với agent
(sổ tay SQLite chỉ dùng được trong luồng tạo ra nó), và mỗi yêu cầu bị giới hạn kích thước và thời gian chờ."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import re
import secrets
from pathlib import Path

from . import acl
from .actions import TrayActions
from .agent import Agent
from .api import ApiError, Revoked, Unauthorized, Unreachable
from .sensors import Sample
from .sensors.pushed import PushedSensor

log = logging.getLogger("ogk_agent")

HOST = "127.0.0.1"
#: Tray UI đọc cổng và mã bí mật từ file này (cùng thư mục dữ liệu với agent).
INFO_FILE = "local_api.json"

MAX_LINE = 8 * 1024
MAX_HEADERS = 40
MAX_BODY = 16 * 1024
READ_TIMEOUT = 10.0
#: Tray UI chỉ được nhờ hai loại yêu cầu. Xin mở ứng dụng và trang web thuộc lát chặn thật.
CHILD_REQUESTS = ("time", "revoke")

REASONS = {
    200: "OK", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 409: "Conflict", 410: "Gone",
    413: "Payload Too Large", 422: "Unprocessable Entity", 429: "Too Many Requests", 431: "Request Header Fields Too Large", 503: "Service Unavailable",
}
CANCEL_PATH = re.compile(r"^/requests/([A-Za-z0-9_-]{1,64})/cancel$")
DONE_PATH = re.compile(r"^/missions/([A-Za-z0-9_-]{1,64})/done$")


class HttpError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail


def info_path(data_dir: Path) -> Path:
    return data_dir / INFO_FILE


class LocalApi:
    def __init__(self, agent: Agent, data_dir: Path, *, port: int = 0, share_with_users: bool = False) -> None:
        self.agent = agent
        self.data_dir = data_dir
        #: Thư mục cài cho cả máy chỉ SYSTEM và Administrators đọc được: mở riêng tệp cổng nội bộ cho Tray (tài khoản của trẻ) đọc.
        self.share_with_users = share_with_users
        self.port = port
        self.token = secrets.token_urlsafe(32)
        self._server: asyncio.AbstractServer | None = None

    # ---- bật và tắt ---------------------------------------------------------------------------

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._serve, HOST, self.port, limit=MAX_LINE * 2)
        self.port = self._server.sockets[0].getsockname()[1]
        self.data_dir.mkdir(parents=True, exist_ok=True)
        tmp = info_path(self.data_dir).with_suffix(".tmp")
        tmp.write_text(json.dumps({"host": HOST, "port": self.port, "token": self.token}), encoding="utf-8")
        os.replace(tmp, info_path(self.data_dir))  # ghi xong mới đổi tên: Tray không bao giờ đọc phải file nửa chừng
        if self.share_with_users:
            acl.let_users_read(info_path(self.data_dir))

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None
        info_path(self.data_dir).unlink(missing_ok=True)

    # ---- một yêu cầu ------------------------------------------------------------------------

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            try:
                method, path, headers, body = await asyncio.wait_for(self._read_request(reader), READ_TIMEOUT)
                self._authorize(headers)
                self.agent.note_tray()  # chỉ Tray có mã bí mật: có yêu cầu hợp lệ là biểu tượng đang chạy (F5.9)
                status, payload = await self._route(method, path, body)
            except HttpError as error:
                status, payload = error.status, {"detail": error.detail}
            except (Revoked, Unauthorized):
                status, payload = 410, {"detail": "Máy này đã ngừng được quản lý.", "state": self.agent.store.state}
            except Unreachable:
                status, payload = 503, {"detail": "Chưa kết nối được máy chủ. Thử lại sau ít phút."}
            except ApiError as error:
                status, payload = error.status, {"detail": str(error)} | ({"code": error.code} if error.code else {})
            await self._send(writer, status, payload)
        except (asyncio.TimeoutError, ConnectionError, asyncio.IncompleteReadError):
            pass  # bên kia bỏ đi giữa chừng: không có gì để trả lời
        except Exception:  # noqa: BLE001 - lỗi của một yêu cầu không được làm chết cổng
            log.exception("Cổng nội bộ lỗi.")
            await self._send(writer, 500, {"detail": "Agent gặp lỗi. Thử lại sau."})
        finally:
            writer.close()

    async def _read_request(self, reader: asyncio.StreamReader) -> tuple[str, str, dict[str, str], bytes]:
        try:
            line = await reader.readline()
            if not line:
                raise ConnectionError
            parts = line.decode("latin-1").split()
            if len(parts) != 3:
                raise HttpError(400, "Yêu cầu không hợp lệ.")
            method, target, _version = parts
            headers: dict[str, str] = {}
            for _ in range(MAX_HEADERS + 1):
                raw = await reader.readline()
                if raw in (b"\r\n", b"\n", b""):
                    break
                name, sep, value = raw.decode("latin-1").partition(":")
                if not sep:
                    raise HttpError(400, "Yêu cầu không hợp lệ.")
                headers[name.strip().lower()] = value.strip()
            else:
                raise HttpError(431, "Quá nhiều dòng đầu yêu cầu.")
            try:
                length = int(headers.get("content-length") or 0)
            except ValueError:
                raise HttpError(400, "Độ dài nội dung không hợp lệ.") from None
            if length < 0 or length > MAX_BODY:
                raise HttpError(413, "Nội dung gửi lên quá lớn.")
            body = await reader.readexactly(length) if length else b""
        except ValueError:  # một dòng dài quá giới hạn của bộ đọc
            raise HttpError(431, "Dòng đầu yêu cầu quá dài.") from None
        return method, target.split("?", 1)[0], headers, body

    def _authorize(self, headers: dict[str, str]) -> None:
        # Host phải đúng là địa chỉ cục bộ: chặn kiểu tấn công "DNS rebinding" (trang web lạ trỏ tên miền của nó về 127.0.0.1).
        if headers.get("host") not in (f"{HOST}:{self.port}", f"localhost:{self.port}"):
            raise HttpError(403, "Chỉ nhận yêu cầu gọi trực tiếp từ máy này.")
        # Trình duyệt luôn gắn Origin khi một trang web gọi sang địa chỉ khác. Tray UI không phải trình duyệt nên không có.
        if "origin" in headers:
            raise HttpError(403, "Không nhận yêu cầu từ trang web.")
        scheme, _, given = headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not hmac.compare_digest(given.encode(), self.token.encode()):
            raise HttpError(401, "Thiếu mã bí mật cục bộ.")

    async def _route(self, method: str, path: str, body: bytes) -> tuple[int, dict | list]:
        agent = self.agent
        if method == "GET" and path == "/status":
            return 200, agent.view()
        if method == "POST" and path == "/sample":
            # Lát 4: Tray lấy mẫu trong phiên của trẻ rồi gửi về đây, vì dịch vụ ở session 0 không nhìn thấy cửa sổ.
            if not isinstance(agent.sensor, PushedSensor):
                raise HttpError(409, "Agent đang tự lấy mẫu, không cần Tray gửi.")
            sample = _sample(body)
            if not agent.sensor.push(sample):
                raise HttpError(422, "Mẫu không khớp tiến trình nào đang chạy.")
            agent.take_sample(sample)  # xử lý ngay để lệnh chặn (nếu có) về Tray trong chính phản hồi này
            reply: dict = {"ok": True}
            if isinstance(agent.actions, TrayActions):
                reply["enforce"] = agent.actions.order
            return 200, reply
        known = path in ("/transparency", "/requests/mine", "/requests", "/uninstall", "/uninstall/parent", "/missions/mine") or CANCEL_PATH.match(path) or DONE_PATH.match(path)
        if not known:
            raise HttpError(404, "Không có đường dẫn này.")
        if agent.store.state != "active":
            raise HttpError(410, "Máy này đã ngừng được quản lý.")
        if method == "GET" and path == "/transparency":
            return 200, await agent.transparency()
        if method == "GET" and path == "/requests/mine":
            return 200, await agent.my_requests()
        if method == "POST" and path == "/requests":
            return 201, await agent.create_request(_child_request(body))
        cancel = CANCEL_PATH.match(path)
        if method == "POST" and cancel:
            return 200, await agent.cancel_request(cancel.group(1))
        if method == "GET" and path == "/missions/mine":
            return 200, await agent.my_missions()
        done = DONE_PATH.match(path)
        if method == "POST" and done:
            return 200, await agent.mission_done(done.group(1))
        if method == "POST" and path == "/uninstall":
            return 200, {"informedServer": await agent.uninstall()}
        if method == "POST" and path == "/uninstall/parent":
            await agent.uninstall_by_parent(*_parent_password(body))
            return 200, {"ok": True}
        raise HttpError(404, "Không có đường dẫn này.")

    @staticmethod
    async def _send(writer: asyncio.StreamWriter, status: int, payload: dict | list) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        head = (
            f"HTTP/1.1 {status} {REASONS.get(status, 'Error')}\r\n"
            "Content-Type: application/json; charset=utf-8\r\n"
            f"Content-Length: {len(data)}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n"
        )
        try:
            writer.write(head.encode("latin-1") + data)
            await writer.drain()
        except ConnectionError:
            pass


def _sample(body: bytes) -> Sample:
    """Mẫu cảm biến Tray gửi: chỉ đúng các trường agent cần, kiểm kiểu từng trường (dữ liệu tối thiểu, không nhận gì thêm)."""
    try:
        data = json.loads(body or b"{}")
    except ValueError:
        raise HttpError(400, "Nội dung gửi lên không phải JSON.") from None
    allowed = {"app", "idleSeconds", "locked", "path", "pid"}
    if not isinstance(data, dict) or set(data) - allowed:
        raise HttpError(422, "Mẫu cảm biến có trường lạ.")
    app, idle, locked, path, pid = (data.get(k) for k in ("app", "idleSeconds", "locked", "path", "pid"))
    valid = (
        (app is None or (isinstance(app, str) and 0 < len(app) <= 64))
        and isinstance(idle, (int, float)) and not isinstance(idle, bool) and idle >= 0
        and isinstance(locked, bool)
        and (path is None or (isinstance(path, str) and 0 < len(path) <= 1024))
        and (pid is None or (isinstance(pid, int) and not isinstance(pid, bool) and pid > 0))
    )
    if not valid:
        raise HttpError(422, "Mẫu cảm biến không hợp lệ.")
    return Sample(app, float(idle), locked, path, pid)


def _parent_password(body: bytes) -> tuple[str, str | None]:
    """Mật khẩu (và mã hai bước nếu có) phụ huynh gõ ở Tray. Lỗi ở đây không bao giờ nhắc lại nội dung đã gõ."""
    try:
        data = json.loads(body or b"{}")
    except ValueError:
        raise HttpError(400, "Nội dung gửi lên không phải JSON.") from None
    if not isinstance(data, dict) or set(data) - {"password", "totpCode"}:
        raise HttpError(422, "Dữ liệu gửi lên không hợp lệ.")
    password, code = data.get("password"), data.get("totpCode")
    if not isinstance(password, str) or not 0 < len(password) <= 1000 or not (code is None or (isinstance(code, str) and len(code) <= 40)):
        raise HttpError(422, "Cần nhập mật khẩu của bố mẹ.")
    return password, code


def _child_request(body: bytes) -> dict:
    """Kiểm tra yêu cầu trẻ gửi qua Tray trước khi chuyển lên máy chủ (máy chủ kiểm tra lần nữa)."""
    try:
        data = json.loads(body or b"{}")
    except ValueError:
        raise HttpError(400, "Nội dung gửi lên không phải JSON.") from None
    if not isinstance(data, dict) or data.get("kind") not in CHILD_REQUESTS:
        raise HttpError(422, "Loại yêu cầu không hợp lệ.")
    if data["kind"] == "revoke":
        return {"kind": "revoke"}
    minutes, reason = data.get("minutes"), data.get("reason")
    if not isinstance(minutes, int) or isinstance(minutes, bool) or not 1 <= minutes <= 1440 or not isinstance(reason, str) or not reason.strip():
        raise HttpError(422, "Xin thêm giờ cần có số phút và lý do.")
    return {"kind": "time", "minutes": minutes, "reason": reason.strip()[:200]}
