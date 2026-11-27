"""Tiêu đề bảo mật HTTP cho mọi trả lời của máy chủ (ASVS V14.4).

Máy chủ chỉ trả JSON nên chính sách nội dung chặt hết mức: không tải gì, không cho nhúng vào khung. Các tiêu đề không ghi đè lên tiêu đề
mà tầng khác (CORS...) đã đặt. Riêng trang tài liệu `/docs` và `/redoc` tải mã từ CDN nên không đặt CSP và `no-store` cho chúng; trang web
của phụ huynh có CSP riêng (xem `web/vite.config.ts`).
"""

from __future__ import annotations

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

DOCS_PATHS = {"/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"}

COMMON = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}
API_ONLY = {
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    # Dữ liệu của trẻ không được nằm lại trong bộ nhớ đệm của trình duyệt hay của máy trung gian.
    "Cache-Control": "no-store",
}
#: Một năm. Trình duyệt bỏ qua tiêu đề này khi trang tải qua HTTP thường, nên chỉ đặt khi biết kết nối đã mã hóa.
HSTS = "max-age=31536000"


def _is_https(scope: Scope) -> bool:
    if scope.get("scheme") == "https":
        return True
    # Sau reverse proxy lo TLS thì máy chủ thấy HTTP; proxy báo giao thức gốc qua tiêu đề này.
    return any(name == b"x-forwarded-proto" and value.lower() == b"https" for name, value in scope.get("headers", []))


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        wanted = dict(COMMON)
        if scope["path"] not in DOCS_PATHS:
            wanted.update(API_ONLY)
        if _is_https(scope):
            wanted["Strict-Transport-Security"] = HSTS

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in wanted.items():
                    if name not in headers:
                        headers[name] = value
            await send(message)

        await self.app(scope, receive, send_with_headers)
