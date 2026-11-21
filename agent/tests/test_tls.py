"""Kênh truyền (E1, đề F5.3): agent ghim chứng chỉ, từ chối máy chủ không khớp trước khi gửi token. Máy chủ TLS thật chạy trên máy."""

from __future__ import annotations

import asyncio
import hashlib
import json
import ssl
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from websockets.asyncio.server import serve

from ogk_agent import cli
from ogk_agent.api import ServerClient, Unreachable
from ogk_agent.chime import listen
from ogk_agent.store import LocalStore
from ogk_agent.tls import InsecureServer, fetch_certificate, fingerprint, pinned_context, require_https

CERTS = Path(__file__).parent / "tls"
SERVER, IMPOSTOR, FAMILY_CA, SIGNED_BY_CA = "may-chu", "ke-gia-mao", "ca-gia-dinh", "ky-boi-ca"


def pem(name: str) -> str:
    return (CERTS / f"{name}.pem").read_text(encoding="ascii")


def server_context(name: str) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(CERTS / f"{name}.pem", CERTS / f"{name}.key")
    return context


class HttpsServer:
    """Máy chủ HTTPS tối giản: trả {} cho mọi yêu cầu và ghi lại mọi yêu cầu nhận được (kèm token, nếu có)."""

    def __init__(self, cert: str) -> None:
        received = self.received = []

        class Handler(BaseHTTPRequestHandler):
            def _answer(self) -> None:
                self.rfile.read(int(self.headers.get("Content-Length") or 0))  # đọc hết thân, để kết nối dùng lại được
                received.append((self.command, self.path, self.headers.get("Authorization")))
                tokens = {"accessToken": "ogka_acc", "expiresIn": 900}  # E2: token làm mới đổi lấy token truy cập
                body = json.dumps(tokens if self.path == "/enroll/refresh" else {}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST = _answer

            def log_message(self, *_args: object) -> None:
                pass

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._httpd.socket = server_context(cert).wrap_socket(self._httpd.socket, server_side=True, do_handshake_on_connect=False)
        self.url = f"https://127.0.0.1:{self._httpd.server_address[1]}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()


@pytest.fixture
def https() -> Iterator[callable]:
    servers: list[HttpsServer] = []

    def start(cert: str) -> HttpsServer:
        servers.append(HttpsServer(cert))
        return servers[-1]

    yield start
    for server in servers:
        server.close()


async def test_the_pinned_server_is_trusted(https) -> None:  # noqa: ANN001
    server = https(SERVER)
    client = ServerClient(server.url, "ogk_tok", server_cert=pem(SERVER))
    assert await client.transparency() == {}
    await client.aclose()
    assert server.received == [("POST", "/enroll/refresh", None), ("GET", "/transparency", "Bearer ogka_acc")]


async def test_an_impostor_with_the_same_name_is_refused_before_it_sees_the_token(https) -> None:  # noqa: ANN001
    impostor = https(IMPOSTOR)  # cùng tên localhost/127.0.0.1, chỉ khác khóa
    client = ServerClient(impostor.url, "ogk_tok", server_cert=pem(SERVER))
    with pytest.raises(Unreachable, match="CERTIFICATE_VERIFY_FAILED"):
        await client.heartbeat(1, "0.1")
    await client.aclose()
    assert impostor.received == []  # bắt tay TLS hỏng trước khi gửi byte HTTP nào: kẻ giả không có token


async def test_without_a_pin_a_self_signed_server_is_still_refused(https) -> None:  # noqa: ANN001
    server = https(SERVER)
    client = ServerClient(server.url, "ogk_tok")  # máy ghép nối trước E1: dùng kho CA của Windows, không "tin tất cả"
    with pytest.raises(Unreachable):
        await client.transparency()
    await client.aclose()
    assert server.received == []


async def test_pinning_the_family_ca_survives_a_new_server_certificate(https) -> None:  # noqa: ANN001
    renewed = https(SIGNED_BY_CA)
    client = ServerClient(renewed.url, "ogk_tok", server_cert=pem(FAMILY_CA))
    assert await client.transparency() == {}
    await client.aclose()
    other = https(SERVER)  # không do CA gia đình ký
    client = ServerClient(other.url, "ogk_tok", server_cert=pem(FAMILY_CA))
    with pytest.raises(Unreachable):
        await client.transparency()
    await client.aclose()
    assert other.received == []


async def test_the_chime_channel_uses_the_same_pin(tmp_path: Path) -> None:
    """Kênh chuông WebSocket: đúng chứng chỉ thì nghe được chuông; kẻ giả mạo không bao giờ thấy yêu cầu nâng cấp (có token)."""
    seen: list[str] = []

    async def ring(socket) -> None:  # noqa: ANN001
        seen.append(socket.request.headers.get("Authorization"))
        await socket.send("ring")
        await socket.wait_closed()

    async with serve(ring, "127.0.0.1", 0, ssl=server_context(SERVER)) as real, serve(ring, "127.0.0.1", 0, ssl=server_context(IMPOSTOR)) as fake:
        for server, expect_ring in ((real, True), (fake, False)):
            port = next(iter(server.sockets)).getsockname()[1]
            wake, stop = asyncio.Event(), asyncio.Event()
            task = asyncio.create_task(
                listen(f"https://127.0.0.1:{port}", "ogk_tok", wake, stop, ssl_context=pinned_context(pem(SERVER)), retry_first=0.05)
            )
            try:
                await asyncio.wait_for(wake.wait(), 1.0 if expect_ring else 0.5)
                rang = True
            except TimeoutError:
                rang = False
            stop.set()
            await asyncio.wait_for(task, 5)
            assert rang is expect_ring
    assert seen == ["Bearer ogk_tok"]  # chỉ máy chủ thật nhận được token


def test_the_server_must_use_https_unless_it_runs_on_this_machine() -> None:
    for url in ("https://gioxanh.example", "http://127.0.0.1:8000", "http://localhost:8000", "http://[::1]:8000"):
        require_https(url)
    for url in ("http://192.168.1.5:8000", "http://gioxanh.example", "ftp://127.0.0.1"):
        with pytest.raises(InsecureServer):
            require_https(url)


async def test_the_fingerprint_is_the_one_openssl_prints_and_comes_from_the_live_server(https) -> None:  # noqa: ANN001
    server = https(SERVER)
    seen = await asyncio.to_thread(fetch_certificate, server.url)
    assert seen.strip() == pem(SERVER).strip()
    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem(SERVER))).hexdigest().upper()
    assert fingerprint(seen).replace(":", "") == digest and len(fingerprint(seen)) == 95  # 32 cặp hex, 31 dấu ":"
    assert server.received == []  # chỉ đọc chứng chỉ, không gửi yêu cầu nào


# ---- lệnh pair: chọn chứng chỉ để ghim ----------------------------------------------------------------------------


def _args(url: str, **extra: object) -> object:
    return type("Args", (), {"server": url, "ca": None, "fingerprint": None, **extra})()


async def test_pair_pins_after_the_parent_confirms_the_fingerprint(https, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: ANN001
    server = https(SERVER)
    monkeypatch.setattr("builtins.input", lambda _prompt: "giống")
    assert (await asyncio.to_thread(cli._certificate_to_pin, _args(server.url))).strip() == pem(SERVER).strip()
    monkeypatch.setattr("builtins.input", lambda _prompt: "")
    with pytest.raises(cli.NotConfirmed):
        await asyncio.to_thread(cli._certificate_to_pin, _args(server.url))


async def test_pair_with_a_fingerprint_from_the_parent_needs_no_typing_and_catches_an_impostor(https) -> None:  # noqa: ANN001
    expected = "sha256 Fingerprint=" + fingerprint(pem(SERVER))  # dán nguyên dòng openssl in ra cũng được
    assert await asyncio.to_thread(cli._certificate_to_pin, _args(https(SERVER).url, fingerprint=expected))
    with pytest.raises(cli.NotConfirmed, match="KHÔNG khớp"):
        await asyncio.to_thread(cli._certificate_to_pin, _args(https(IMPOSTOR).url, fingerprint=expected))


def test_pair_with_the_family_ca_reads_the_file_and_http_on_this_machine_pins_nothing() -> None:
    assert cli._certificate_to_pin(_args("https://gioxanh.example", ca=CERTS / f"{FAMILY_CA}.pem")) == pem(FAMILY_CA)
    assert cli._certificate_to_pin(_args("http://127.0.0.1:8000")) is None


async def test_pair_refuses_plain_http_to_another_machine(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    config = cli.AgentConfig(data_dir=tmp_path)
    assert await cli._pair(config, _args("http://192.168.1.5:8000", code="123456")) == 1
    assert "HTTPS" in capsys.readouterr().out
    assert not config.db_path.exists()  # chưa ghi gì


def test_the_pin_is_kept_with_the_credentials(store: LocalStore) -> None:
    store.save_credentials("https://gioxanh.example", "dev1", "ogk_tok", pem(SERVER))
    assert store.credentials().server_cert == pem(SERVER)
    store.save_credentials("http://127.0.0.1:8000", "dev1", "ogk_tok")
    assert store.credentials().server_cert is None
