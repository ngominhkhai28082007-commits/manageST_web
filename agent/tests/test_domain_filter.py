"""Lát 5, D2 (đề F2.3): chặn tên miền cùng mọi tên miền con. Tiêu chí: chặn ≥ 95% bộ 50 tên miền cần chặn, 0 chặn nhầm.
Chạy đúng bộ dữ liệu trong docs/du-lieu-kiem-thu (dùng chung với web, xem docs/ra-soat/03-bo-du-lieu-kiem-thu.md)."""

from __future__ import annotations

import asyncio
import csv
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from ogk_agent.dns_proxy import NXDOMAIN, DnsProxy, parse_query
from ogk_agent.domain_filter import NEGATIVE_TTL, DomainFilter, is_blocked, nxdomain

from .test_dns_proxy import ANSWER_IP, FakeUpstream, ask_udp, build_query

DATA = Path(__file__).resolve().parents[2] / "docs" / "du-lieu-kiem-thu"
needs_data = pytest.mark.skipif(not (DATA / "ten-mien-kiem-thu.csv").exists(), reason="Không có bộ dữ liệu kiểm thử")


def rows(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


@needs_data
def test_the_assignments_domain_set_is_blocked_fully_with_no_false_positive() -> None:
    queries = rows("ten-mien-kiem-thu.csv")
    blocklist = [r["ten_mien"] for r in queries if r["loai"] == "goi_y" and r["ky_vong"] == "chan"]
    must_block = [r["ten_mien"] for r in queries if r["ky_vong"] == "chan"]
    must_pass = [r["ten_mien"] for r in queries if r["ky_vong"] == "cho_phep"]
    assert (len(must_block), len(must_pass)) == (50, 40)
    blocked = [d for d in must_block if is_blocked(d, "blocklist", blocklist)]
    wrongly = [d for d in must_pass if is_blocked(d, "blocklist", blocklist)]
    assert len(blocked) / len(must_block) >= 0.95 and len(blocked) == 50  # đề: ≥ 95%; thực tế 50/50
    assert wrongly == []  # đề: 0 dương tính giả (gồm 10 bẫy giống tên như box.com khi chặn x.com)


@needs_data
def test_the_matching_edge_cases_behave_like_the_web() -> None:
    for row in rows("ca-bien-so-khop.csv"):
        expected = row["ky_vong_khi_chan_facebook.com"] == "chan"
        assert is_blocked(row["ten_mien_truy_van"], "blocklist", ["facebook.com"]) is expected, row


def test_allowlist_mode_blocks_the_rest_but_never_the_agents_own_server_or_reverse_lookups() -> None:
    allow = ["hoc.example"]
    assert not is_blocked("lop5.hoc.example", "allowlist", allow)
    assert is_blocked("game.example", "allowlist", allow)
    assert not is_blocked("api.gioxanh.example", "allowlist", allow, always_allow=["api.gioxanh.example"])
    assert not is_blocked("1.0.0.127.in-addr.arpa", "allowlist", allow)


def test_a_blocked_name_gets_nxdomain_with_a_short_negative_ttl() -> None:
    data = build_query(42, "www.facebook.com")
    answer = nxdomain(data, parse_query(data))
    qid, flags, qd, an, ns, ar = struct.unpack_from("!HHHHHH", answer)
    assert (qid, flags & 0x0F, qd, an, ns, ar) == (42, NXDOMAIN, 1, 0, 1, 0)
    assert struct.unpack("!I", answer[-4:])[0] == NEGATIVE_TTL  # SOA minimum: Windows chỉ nhớ "không tồn tại" 30 giây


def test_the_filter_only_blocks_when_enforcing_but_always_reports() -> None:
    seen: list[str] = []
    enforcing = [False]
    rule = DomainFilter(lambda: {"domainMode": "blocklist", "domains": ["game.example"]}, enforcing=lambda: enforcing[0], on_block=seen.append)
    data = build_query(1, "www.game.example")
    assert rule(parse_query(data), data) is None  # chưa --enforce: vẫn cho qua
    enforcing[0] = True
    assert rule(parse_query(data), data) is not None
    assert seen == ["www.game.example", "www.game.example"]
    assert DomainFilter(lambda: None)(parse_query(data), data) is None  # chưa có chính sách: không chặn gì


async def test_through_the_real_proxy_a_blocked_name_never_reaches_the_upstream() -> None:
    upstream = FakeUpstream()
    address = await upstream.start()
    proxy = DnsProxy([address], port=0, decide=DomainFilter(lambda: {"domainMode": "blocklist", "domains": ["facebook.com"]}))
    await proxy.start()
    try:
        blocked = await ask_udp(proxy.port, build_query(5, "m.facebook.com"))
        assert blocked[3] & 0x0F == NXDOMAIN and upstream.seen == []
        assert (await ask_udp(proxy.port, build_query(6, "facebook.com.vn"))).endswith(ANSWER_IP)  # miền khác: cho qua
    finally:
        await proxy.stop()
        await upstream.stop()


@pytest.mark.skipif(sys.platform != "win32" or shutil.which("nslookup") is None, reason="Cần nslookup của Windows")
async def test_windows_nslookup_reports_a_blocked_domain_as_non_existent() -> None:
    upstream = FakeUpstream()
    address = await upstream.start()
    proxy = DnsProxy([address], port=53, decide=DomainFilter(lambda: {"domainMode": "blocklist", "domains": ["game-online.example"]}))
    try:
        await proxy.start()
    except OSError:
        await upstream.stop()
        pytest.skip("Cổng 127.0.0.1:53 đang bận.")
    try:
        result = await asyncio.to_thread(
            subprocess.run, ["nslookup", "-timeout=3", "www.game-online.example", "127.0.0.1"], capture_output=True, text=True, check=False
        )
        assert "Non-existent domain" in result.stdout + result.stderr, result.stdout + result.stderr
    finally:
        await proxy.stop()
        await upstream.stop()
