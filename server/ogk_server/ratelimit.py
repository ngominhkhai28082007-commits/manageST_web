"""Giới hạn tần suất (rate limit) bằng cửa sổ trượt trong bộ nhớ.

Hai nơi dùng: (1) middleware giới hạn số yêu cầu mỗi phút cho mỗi địa chỉ IP, (2) chặn đoán mật khẩu / đoán mã ghép nối.
Chạy một tiến trình duy nhất (đúng với máy chủ gia đình dùng SQLite). Nếu sau này chạy nhiều tiến trình thì phải
chuyển bộ đếm này sang nơi dùng chung.
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class SlidingWindow:
    def __init__(self, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit = limit
        self.window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}

    def _trim(self, key: str) -> deque[float]:
        # Khóa hết lượt thì bỏ khỏi bộ nhớ: không thì mỗi tên đăng nhập lạ hay địa chỉ IP từng gọi nằm lại mãi.
        hits = self._hits.get(key, deque())
        cutoff = self._clock() - self.window
        while hits and hits[0] <= cutoff:
            hits.popleft()
        if not hits:
            self._hits.pop(key, None)
        return hits

    def hit(self, key: str) -> bool:
        """Ghi một lần gọi. Trả False nếu đã vượt giới hạn (lần này không được tính)."""
        hits = self._trim(key)
        if len(hits) >= self.limit:
            return False
        hits.append(self._clock())
        self._hits[key] = hits
        return True

    def blocked(self, key: str) -> bool:
        """Đã chạm giới hạn chưa (không ghi thêm lần gọi nào)."""
        return len(self._trim(key)) >= self.limit

    def reset(self, key: str) -> None:
        self._hits.pop(key, None)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, per_minute: int) -> None:  # noqa: ANN001
        super().__init__(app)
        self._window = SlidingWindow(per_minute, 60) if per_minute > 0 else None

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if self._window is not None:
            client = request.client.host if request.client else "unknown"
            if not self._window.hit(client):
                return JSONResponse(
                    {"detail": "Bạn gửi quá nhiều yêu cầu. Hãy thử lại sau một phút."},
                    status_code=429,
                    headers={"Retry-After": "60"},
                )
        return await call_next(request)
