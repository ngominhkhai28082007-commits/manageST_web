"""Lát 5, D4 (đề F2.5): ép SafeSearch bằng bản ghi DNS, kiểm bằng gói thật và bằng nslookup."""

from __future__ import annotations

import asyncio
import shutil
import struct
import subprocess
import sys

import pytest

from ogk_agent import safesearch
from ogk_agent.dns_proxy import DnsProxy, parse_query
from ogk_agent.safesearch import address_records, safe_name

from .test_dns_proxy import ANSWER_IP, FakeUpstream, ask_udp, build_query


@pytest.mark.parametrize(
    ("name", "safe"),
    [
        ("www.google.com", "forcesafesearch.google.com"),
        ("google.com.vn", "forcesafesearch.google.com"),
        ("www.google.co.uk", "forcesafesearch.google.com"),
        ("www.bing.com", "strict.bing.com"),
        ("www.youtube.com", "restrict.youtube.com"),
        ("m.youtube.com", "restrict.youtube.com"),
        ("youtubei.googleapis.com", "restrict.youtube.com"),
        ("duckduckgo.com", "safe.duckduckgo.com"),
        ("mail.google.com", None),  # không phải trang tìm kiếm: để nguyên
        ("google.com.evil.example", None),
        ("hoctructuyen.example", None),
    ],
)
def test_search_engines_map_to_their_published_safe_names(name: str, safe: str | None) -> None:
    assert safe_name(name) == safe


def test_address_records_are_read_past_compressed_names() -> None:
    data = build_query(1, "forcesafesearch.google.com")
    query = parse_query(data)
    a = struct.pack("!HHHIH", 0xC00C, 1, 1, 120, 4) + bytes([216, 239, 38, 120])
    cname = struct.pack("!HHHIH", 0xC00C, 5, 1, 60, 2) + b"\xc0\x0c"
    message = safesearch.reply(data, query, 0, cname + a, 2)
    assert address_records(message, 1) == [(120, bytes([216, 239, 38, 120]))]


class NamingUpstream(FakeUpstream):
    """Máy thượng nguồn giả ghi lại tên được hỏi."""

    async def start(self) -> tuple[str, int]:
        address = await super().start()
        self.names: list[str] = []
        original = self.udp.get_protocol().datagram_received

        def record(data: bytes, addr) -> None:  # noqa: ANN001
            self.names.append(parse_query(data).name)
            original(data, addr)

        self.udp.get_protocol().datagram_received = record
        return address


async def test_a_search_engine_answer_is_a_cname_to_the_safe_name_with_its_addresses() -> None:
    upstream = NamingUpstream()
    address = await upstream.start()
    proxy = DnsProxy([address], port=0, rewrite=lambda q: safe_name(q.name))
    await proxy.start()
    try:
        answer = await ask_udp(proxy.port, build_query(77, "www.google.com"))
        _id, flags, qd, an, _ns, _ar = struct.unpack_from("!HHHHHH", answer)
        assert (_id, flags & 0x0F, an) == (77, 0, 2)  # CNAME + một địa chỉ
        assert safesearch.encode_name("forcesafesearch.google.com") in answer and answer.endswith(ANSWER_IP)
        assert upstream.names == ["forcesafesearch.google.com"]  # chỉ hỏi tên an toàn, không bao giờ hỏi www.google.com

        https = await ask_udp(proxy.port, build_query(78, "www.google.com", qtype=65))  # bản ghi HTTPS: không có dữ liệu
        assert struct.unpack_from("!HHHHHH", https)[3] == 0 and https[3] & 0x0F == 0
        assert (await ask_udp(proxy.port, build_query(79, "hoctructuyen.example"))).endswith(ANSWER_IP)  # tên khác: chuyển tiếp như thường
    finally:
        await proxy.stop()
        await upstream.stop()


@pytest.mark.skipif(sys.platform != "win32" or shutil.which("nslookup") is None, reason="Cần nslookup của Windows")
async def test_nslookup_through_the_proxy_shows_googles_safesearch_alias() -> None:
    """Đề F2.5 "kiểm chứng bằng nslookup": qua proxy lên Google DNS thật, www.google.com hiện là bí danh của forcesafesearch.google.com."""
    proxy = DnsProxy([("8.8.8.8", 53), ("1.1.1.1", 53)], port=53, rewrite=lambda q: safe_name(q.name))
    try:
        await proxy.start()
    except OSError:
        pytest.skip("Cổng 127.0.0.1:53 đang bận.")
    try:
        # Dấu chấm cuối: không để nslookup nối hậu tố DNS của mạng (vd. hcmus.edu.vn) vào tên.
        result = await asyncio.to_thread(
            subprocess.run, ["nslookup", "-timeout=5", "www.google.com.", "127.0.0.1"], capture_output=True, text=True, check=False
        )
        out = result.stdout + result.stderr
        if "timed out" in out or "No response" in out:
            pytest.skip("Không ra được Internet.")
        assert "forcesafesearch.google.com" in out and "Aliases" in out and "www.google.com" in out, out
    finally:
        await proxy.stop()
