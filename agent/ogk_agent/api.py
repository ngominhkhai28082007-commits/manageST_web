"""Cầu nối tới OGK-Server (HTTPS, chỉ tin chứng chỉ đã ghim: `tls.py`). Chỉ có ba loại lỗi agent cần phân biệt:

- Revoked (403): máy đã thu hồi đồng thuận hoặc đã gỡ. Agent phải ngừng ghi NGAY (Quy định 4).
- Unauthorized (401): token không còn hợp lệ, coi như máy không còn được ghép nối.
- Unreachable: mất mạng hoặc máy chủ lỗi tạm thời. Giữ dữ liệu, thử lại sau.

Cặp token (đề F5.4): sổ tay chỉ giữ token làm mới. Token truy cập 15 phút chỉ nằm trong bộ nhớ; sắp hết hạn hay bị máy chủ báo
401 thì tự xin token mới rồi gửi lại đúng một lần. Chỉ khi chính token làm mới bị từ chối mới là Unauthorized (máy không còn ghép nối).
"""

from __future__ import annotations

import asyncio
import base64
import time

import httpx

from .tls import context_for


class ApiError(Exception):
    def __init__(self, status: int, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        #: Mã cho máy đọc, khi máy chủ gửi kèm (ví dụ "totp_required": cần thêm mã hai bước).
        self.code = code


class Revoked(ApiError):
    pass


class Unauthorized(ApiError):
    pass


class Unreachable(Exception):
    pass


def ws_url(base_url: str) -> str:
    base = base_url.rstrip("/")
    scheme = "wss" if base.startswith("https://") else "ws"
    return f"{scheme}://{base.split('://', 1)[1]}/ws/agent"


def _error(response: httpx.Response) -> tuple[str, str | None]:
    """Câu báo lỗi, và mã cho máy đọc nếu máy chủ gửi kèm (`{"code", "message"}`)."""
    try:
        detail = response.json()["detail"]
    except (ValueError, KeyError, TypeError):
        return f"Máy chủ trả về lỗi {response.status_code}.", None
    if isinstance(detail, dict) and isinstance(detail.get("message"), str):
        return detail["message"], detail.get("code")
    return (detail if isinstance(detail, str) else "Dữ liệu gửi lên không hợp lệ."), None


#: Xin token truy cập mới khi cái đang có còn dưới ngần này giây: không bao giờ gửi một token sắp hết hạn giữa đường.
REFRESH_MARGIN_SECONDS = 60.0


class ServerClient:
    def __init__(
        self, base_url: str, token: str | None = None, *, server_cert: str | None = None, fingerprint: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None, timeout: float = 15.0,
    ) -> None:
        """`token`: token làm mới của máy (None lúc chưa ghép nối). `fingerprint`: dấu vân tay của máy (`fingerprint.py`), gửi lúc
        nhập mã và mỗi lần làm mới token."""
        self.base_url = base_url.rstrip("/")
        self.server_cert = server_cert
        self.fingerprint = fingerprint
        self._refresh_token = token
        self._access: str | None = None
        self._access_until = 0.0  # theo đồng hồ đơn điệu: đổi giờ máy không làm token "trẻ lại" hay hết hạn sớm
        self._refreshing = asyncio.Lock()
        #: Đồng hồ đơn điệu, test thay bằng đồng hồ giả.
        self.steady = time.monotonic
        # Không giữ kết nối rảnh quá 1 giây: máy chủ thường đóng kết nối rảnh sau 2 đến 5 giây, và dùng lại đúng lúc nó đóng thì
        # gặp ReadError. Một đợt gọi dồn dập (heartbeat, lệnh, gửi sự kiện) vẫn dùng chung một kết nối; giữa hai heartbeat đóng đi cũng không tốn gì.
        self._http = httpx.AsyncClient(
            base_url=self.base_url, transport=transport, timeout=timeout, limits=httpx.Limits(keepalive_expiry=1.0),
            verify=context_for(self.base_url, server_cert) or True,
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    def use_access(self, token: str, expires_in: float) -> None:
        """Token truy cập vừa nhận (lúc đồng ý ghép nối, hay từ /enroll/refresh)."""
        self._access, self._access_until = token, self.steady() + expires_in

    async def access_token(self) -> str:
        """Token truy cập còn dùng được, xin mới nếu sắp hết hạn. Kênh chuông cũng lấy token ở đây trước mỗi lần nối."""
        async with self._refreshing:  # nhiều lệnh gọi cùng lúc chỉ xin một lần
            if self._access is None or self.steady() > self._access_until - REFRESH_MARGIN_SECONDS:
                body = {"refreshToken": self._refresh_token} | ({"deviceFingerprint": self.fingerprint} if self.fingerprint else {})
                reply = (await self._send("POST", "/enroll/refresh", json=body)).json()
                self.use_access(reply["accessToken"], reply["expiresIn"])
            return self._access

    async def _request(self, method: str, path: str, *, json: dict | None = None, headers: dict | None = None) -> httpx.Response:
        if not self._refresh_token:  # chưa ghép nối: claim, consent
            return await self._send(method, path, json=json, headers=headers)
        token = await self.access_token()
        try:
            return await self._send(method, path, json=json, headers={**(headers or {}), "Authorization": f"Bearer {token}"})
        except Unauthorized:
            # Token truy cập bị từ chối (hết hạn sớm hơn mình tính, máy chủ đổi khóa): xin mới rồi thử lại đúng một lần.
            self._access = None
            token = await self.access_token()
            return await self._send(method, path, json=json, headers={**(headers or {}), "Authorization": f"Bearer {token}"})

    async def _send(self, method: str, path: str, *, json: dict | None = None, headers: dict | None = None) -> httpx.Response:
        try:
            response = await self._http.request(method, path, json=json, headers=headers or {})
        except httpx.TransportError as error:
            # str(error) có khi rỗng (ví dụ ReadError), nên luôn kèm tên loại lỗi để người đọc nhật ký biết chuyện gì xảy ra.
            raise Unreachable(f"{type(error).__name__}: {error}".rstrip(": ")) from error
        status = response.status_code
        if status >= 500:
            raise Unreachable(f"Máy chủ đang lỗi ({status}).")
        if status == 401:
            raise Unauthorized(status, *_error(response))
        if status == 403:
            raise Revoked(status, *_error(response))
        if status >= 400:
            raise ApiError(status, *_error(response))
        return response

    # ---- ghép nối (chưa có token) -------------------------------------------------------------

    async def claim(self, code: str) -> dict:
        body = {"code": code} | ({"deviceFingerprint": self.fingerprint} if self.fingerprint else {})
        return (await self._request("POST", "/enroll/claim", json=body)).json()

    async def consent(self, claim_token: str, agree: bool) -> dict:
        return (await self._request("POST", "/enroll/consent", json={"claimToken": claim_token, "agree": agree})).json()

    # ---- hằng ngày --------------------------------------------------------------------------

    async def heartbeat(
        self, policy_version: int, app_version: str, clock_changes: list[dict] | None = None, app_hashes: list[dict] | None = None
    ) -> dict:
        body: dict = {"policyVersion": policy_version, "appVersion": app_version}
        if clock_changes:
            body["clockChanges"] = clock_changes
        if app_hashes:
            body["appHashes"] = app_hashes
        return (await self._request("POST", "/events/heartbeat", json=body)).json()

    async def fetch_policy(self, have_version: int) -> dict | None:
        """None nghĩa là chính sách chưa đổi (304): khỏi tải lại."""
        headers = {"If-None-Match": f'"{have_version}"'} if have_version else {}
        response = await self._request("GET", "/policy/agent", headers=headers)
        return None if response.status_code == 304 else response.json()

    async def fetch_policy_key(self) -> bytes:
        """Khóa riêng của máy này để kiểm chữ ký chính sách (đề F4.3)."""
        return base64.b64decode((await self._request("GET", "/policy/agent/key")).json()["policyKey"])

    async def send_events(self, events: list[dict]) -> dict:
        return (await self._request("POST", "/events", json={"events": events})).json()

    async def ack(self, command_id: str, state: str) -> dict:
        return (await self._request("POST", f"/commands/{command_id}/ack", json={"state": state})).json()

    async def uninstall_self(self) -> None:
        await self._request("POST", "/devices/self/uninstall")

    async def uninstall_by_parent(self, password: str, totp_code: str | None) -> None:
        """Phụ huynh gõ mật khẩu trên máy trẻ (đề F4.5). Máy chủ kiểm; agent không giữ và không ghi lại mật khẩu."""
        await self._request("POST", "/devices/self/uninstall-by-parent", json={"password": password, "totpCode": totp_code})

    # ---- màn hình của trẻ (Tray UI hỏi agent, agent hỏi máy chủ: Tray không giữ token) --------------

    async def transparency(self) -> dict:
        """Đúng những gì bố mẹ thấy về trẻ này, cùng nguồn với dashboard."""
        return (await self._request("GET", "/transparency")).json()

    async def my_requests(self) -> list[dict]:
        return (await self._request("GET", "/requests/mine")).json()

    async def create_request(self, body: dict) -> dict:
        return (await self._request("POST", "/requests", json=body)).json()

    async def cancel_request(self, request_id: str) -> dict:
        return (await self._request("POST", f"/requests/{request_id}/cancel")).json()

    async def my_missions(self) -> list[dict]:
        """Nhiệm vụ bố mẹ giao (đề F1, điểm cộng): đang làm, chờ duyệt, đã được thưởng."""
        return (await self._request("GET", "/missions/mine")).json()

    async def mission_done(self, mission_id: str) -> dict:
        return (await self._request("POST", f"/missions/{mission_id}/done")).json()
