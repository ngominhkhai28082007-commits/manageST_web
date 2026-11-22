"""Đo độ trễ DNS có và không có DNS proxy của agent (đề mục 6, M4). Chạy: python tools/do_tre_dns.py [--vong 6] [--thuong-nguon 8.8.8.8]

Dùng đúng mã của agent (`DnsProxy`, `DomainFilter`, SafeSearch), không phải nguyên mẫu: proxy nghe một cổng cao trên 127.0.0.1 nên
không cần quyền quản trị và không đổi DNS của máy. Mỗi mẫu hỏi cùng một tên theo hai đường, đổi lượt ai đi trước để bộ đệm của
máy DNS thượng nguồn không thiên vị bên nào:

- thẳng: gói UDP tới máy DNS thượng nguồn (như máy không có agent);
- qua proxy: gói UDP tới proxy, proxy tra chính sách rồi chuyển lên cùng máy thượng nguồn (như máy có agent).

Đo thêm: tên bị chặn (proxy trả NXDOMAIN tại chỗ) và tên của công cụ tìm kiếm (proxy ép SafeSearch). Tên miền lấy từ bộ dữ liệu kiểm
thử nộp kèm. Kết quả và từng mẫu thô ghi vào docs/ky-thuat-mang/du-lieu-do/m4_dns_agent.json."""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import platform
import secrets
import statistics
import struct
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "agent"))

from ogk_agent import safesearch  # noqa: E402
from ogk_agent.dns_proxy import DnsProxy, parse_query  # noqa: E402
from ogk_agent.domain_filter import DomainFilter  # noqa: E402

DATA = ROOT / "docs" / "du-lieu-kiem-thu"
OUT = ROOT / "docs" / "ky-thuat-mang" / "du-lieu-do" / "m4_dns_agent.json"
#: Mặc định cho trẻ 6–11 tuổi, như máy chủ (`ogk_server.categories.DEFAULT_RULES`).
DEFAULT_RULES = {"giao_duc": "allow", "giai_tri": "allow", "mang_xa_hoi": "block", "tro_choi": "allow",
                 "khong_phu_hop_lua_tuoi": "block", "chua_phan_loai": "allow"}


def query_bytes(name: str, qtype: int = 1) -> bytes:
    labels = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0"
    return struct.pack("!HHHHHH", secrets.randbits(16), 0x0100, 1, 0, 0, 0) + labels + struct.pack("!HH", qtype, 1)


class _Client(asyncio.DatagramProtocol):
    def __init__(self, done: asyncio.Future) -> None:
        self.done = done

    def datagram_received(self, data: bytes, _addr: tuple) -> None:
        if not self.done.done():
            self.done.set_result(data)

    def error_received(self, exc: Exception) -> None:
        if not self.done.done():
            self.done.set_exception(exc)


async def ask(server: tuple[str, int], name: str, timeout: float = 3.0) -> tuple[float | None, int | None]:
    """(mili giây, RCODE) của một câu hỏi A qua UDP; (None, None) nếu quá hạn."""
    loop = asyncio.get_running_loop()
    done = loop.create_future()
    transport, _ = await loop.create_datagram_endpoint(lambda: _Client(done), remote_addr=server)
    start = time.perf_counter()
    transport.sendto(query_bytes(name))
    try:
        data = await asyncio.wait_for(done, timeout)
    except (TimeoutError, OSError):
        return None, None
    finally:
        transport.close()
    return (time.perf_counter() - start) * 1000, data[3] & 0x0F


def summary(values: list[float]) -> dict:
    ok = sorted(v for v in values if v is not None)
    if not ok:
        return {"n": 0}
    pick = lambda q: ok[min(len(ok) - 1, round(q * (len(ok) - 1)))]  # noqa: E731
    return {"n": len(ok), "min": ok[0], "p50": statistics.median(ok), "mean": statistics.fmean(ok), "p95": pick(0.95), "max": ok[-1], "unit": "ms"}


def load_sets() -> tuple[list[str], list[str], dict[str, str]]:
    with (DATA / "ten-mien-kiem-thu.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    allowed = [r["ten_mien"] for r in rows if r["ky_vong"] == "cho_phep"]
    blocked = [r["ten_mien"] for r in rows if r["ky_vong"] == "chan" and r["loai"] == "goi_y"]
    with (DATA / "phan-loai-ten-mien.csv").open(encoding="utf-8-sig", newline="") as f:
        table = {r["ten_mien"].strip().lower(): r["nhom"].strip() for r in csv.DictReader(f)}
    return allowed, blocked, table


async def run(rounds: int, upstream: str) -> dict:
    allowed, blocked, table = load_sets()
    policy = {"domainMode": "blocklist", "domains": blocked, "categoryRules": DEFAULT_RULES, "domainCategories": table, "allowDomains": []}
    proxy = DnsProxy(
        [(upstream, 53)], port=0, decide=DomainFilter(lambda: policy, enforcing=lambda: True),
        rewrite=lambda q: safesearch.safe_name(q.name) if q.qclass == 1 else None,
    )
    await proxy.start()
    here, there = ("127.0.0.1", proxy.port), (upstream, 53)
    direct, via, rcodes = [], [], {"direct": {}, "proxy": {}}
    try:
        for warm in allowed:  # làm nóng bộ đệm thượng nguồn một lượt, không tính
            await ask(there, warm)
        for i in range(rounds):
            for j, name in enumerate(allowed):
                order = (("direct", there), ("proxy", here)) if (i + j) % 2 == 0 else (("proxy", here), ("direct", there))
                for path, server in order:
                    ms, rcode = await ask(server, name)
                    (direct if path == "direct" else via).append(ms)
                    rcodes[path][str(rcode)] = rcodes[path].get(str(rcode), 0) + 1
        local = [(await ask(here, name))[0] for _ in range(max(1, rounds // 2)) for name in blocked]
        safe = [(await ask(here, name))[0] for _ in range(rounds) for name in ("www.google.com", "www.bing.com", "www.youtube.com", "duckduckgo.com")]
    finally:
        await proxy.stop()
    d, p = summary(direct), summary(via)
    return {
        "measured_at": datetime.now().isoformat(timespec="seconds"),
        "machine": f"{platform.system()} {platform.version()}, Python {platform.python_version()}",
        "upstream_resolver": upstream,
        "names": {"allowed": len(allowed), "blocked": len(blocked), "rounds": rounds},
        "direct_ms": d,
        "agent_proxy_forwarded_ms": p,
        "agent_proxy_blocked_ms": summary(local),
        "agent_proxy_safesearch_ms": summary(safe),
        "timeouts": {"direct": direct.count(None), "proxy": via.count(None)},
        "rcodes": rcodes,
        "added_p50_ms": p["p50"] - d["p50"] if d.get("n") and p.get("n") else None,
        "proxy_stats": proxy.stats,
        "raw": {"direct": direct, "proxy": via, "blocked": local, "safesearch": safe},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--vong", type=int, default=6, help="Số vòng qua bộ tên miền được phép (mỗi vòng 40 tên).")
    parser.add_argument("--thuong-nguon", default="8.8.8.8")
    parser.add_argument("--ra", type=Path, default=OUT)
    args = parser.parse_args()
    result = asyncio.run(run(args.vong, args.thuong_nguon))
    args.ra.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    for key in ("direct_ms", "agent_proxy_forwarded_ms", "agent_proxy_blocked_ms", "agent_proxy_safesearch_ms"):
        s = result[key]
        print(f"{key:28} n={s.get('n')} p50={s.get('p50', 0):.2f} p95={s.get('p95', 0):.2f} ms")
    print(f"thêm p50 do proxy: {result['added_p50_ms']:.2f} ms; quá hạn: {result['timeouts']}; ghi vào {args.ra}")


if __name__ == "__main__":
    main()
