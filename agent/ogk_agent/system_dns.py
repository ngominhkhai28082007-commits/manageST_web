"""Trỏ DNS của card mạng về DNS proxy (lát 5, D3) và trả lại đúng như cũ (khi dịch vụ dừng, khi gỡ, khi bị thu hồi).

Chỉ đổi card đang chạy và có default gateway (card thật sự ra Internet); card ảo của WSL hay Hyper-V để nguyên.
Cấu hình gốc ghi vào `dns_backup.json` trong thư mục dữ liệu (có ACL), không ghi vào agent.db: trẻ gỡ thì sổ tay bị xóa trước lúc
cần trả lại DNS. Đã có bản sao lưu (dịch vụ từng bị tắt ngang) thì không ghi đè, để không bao giờ "sao lưu" nhầm 127.0.0.1.

Dùng các lệnh PowerShell có sẵn (NetAdapter, DnsClient). Đọc thì không cần quyền quản trị; đổi thì cần (dịch vụ chạy dưới SYSTEM)."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import subprocess
import threading
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

log = logging.getLogger("ogk_agent")

BACKUP_FILE = "dns_backup.json"
LOOPBACK = ("127.0.0.1", "::1")
FALLBACK_UPSTREAMS = ("8.8.8.8", "1.1.1.1")
#: Chu kỳ kiểm DNS của card mạng (mỗi lần chạy một PowerShell, nên không kiểm dày hơn).
DNS_CHECK_INTERVAL = 15.0
#: Trỏ lại (do mạng đổi) và trả lại (dừng, gỡ) không được chạy chồng lên nhau: trả lại xong mà còn bị trỏ lại là mất DNS.
_LOCK = threading.RLock()

#: Card đang chạy có default gateway, kèm DNS hiện tại và việc DNS đó do người đặt tay (tĩnh) hay do DHCP/RA cấp.
_READ = r"""
$out = @()
foreach ($c in Get-NetIPConfiguration | Where-Object { $_.NetAdapter.Status -eq 'Up' -and ($_.IPv4DefaultGateway -or $_.IPv6DefaultGateway) }) {
  $guid = $c.NetAdapter.InterfaceGuid
  $s4 = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\$guid" -Name NameServer -ErrorAction SilentlyContinue).NameServer
  $s6 = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip6\Parameters\Interfaces\$guid" -Name NameServer -ErrorAction SilentlyContinue).NameServer
  $out += [pscustomobject]@{
    index = $c.InterfaceIndex; name = $c.InterfaceAlias
    v4 = @((Get-DnsClientServerAddress -InterfaceIndex $c.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue).ServerAddresses)
    v6 = @((Get-DnsClientServerAddress -InterfaceIndex $c.InterfaceIndex -AddressFamily IPv6 -ErrorAction SilentlyContinue).ServerAddresses)
    static4 = [bool]$s4; static6 = [bool]$s6
  }
}
ConvertTo-Json -InputObject @($out) -Depth 3 -Compress
"""

PowerShell = Callable[[str], str]


def _powershell(script: str) -> str:
    result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise OSError(f"PowerShell lỗi: {(result.stderr or result.stdout).strip()}")
    return result.stdout


@dataclass
class Adapter:
    index: int
    name: str
    v4: list[str] = field(default_factory=list)
    v6: list[str] = field(default_factory=list)
    static4: bool = False
    static6: bool = False


def read_adapters(run: PowerShell = _powershell) -> list[Adapter]:
    raw = json.loads(run(_READ) or "[]")
    items = raw if isinstance(raw, list) else [raw]
    return [Adapter(int(a["index"]), str(a["name"]), list(a.get("v4") or []), list(a.get("v6") or []),
                    bool(a.get("static4")), bool(a.get("static6"))) for a in items]


def upstreams_from(adapters: list[Adapter]) -> list[str]:
    """Máy DNS thượng nguồn cho proxy: chính các máy DNS card mạng đang dùng (bỏ 127.0.0.1, ::1). Không có thì dùng dự phòng."""
    found = [a for adapter in adapters for a in (*adapter.v4, *adapter.v6) if a not in LOOPBACK and not a.lower().startswith("fec0:")]
    return list(dict.fromkeys(found)) or list(FALLBACK_UPSTREAMS)


def _addresses(values: list[str]) -> str:
    return ",".join(f"'{v}'" for v in values)


def current_upstreams(data_dir: Path, run: PowerShell = _powershell) -> list[str]:
    """Máy DNS thượng nguồn trước khi đổi gì: lấy từ bản sao lưu nếu có (lần trước bị tắt ngang, card vẫn đang trỏ về proxy), không thì đọc card."""
    backup = data_dir / BACKUP_FILE
    if backup.exists():
        return upstreams_from([Adapter(**item) for item in json.loads(backup.read_text(encoding="utf-8"))])
    return upstreams_from(read_adapters(run))


def point_to_proxy(data_dir: Path, *, ipv6: bool, run: PowerShell = _powershell) -> list[str]:
    """Sao lưu (nếu chưa có), trỏ mọi card ra Internet về proxy, xóa bộ đệm DNS. Trả về máy DNS thượng nguồn cho proxy."""
    backup = data_dir / BACKUP_FILE
    with _LOCK:
        if backup.exists():
            adapters = [Adapter(**item) for item in json.loads(backup.read_text(encoding="utf-8"))]
        else:
            adapters = read_adapters(run)
            backup.write_text(json.dumps([asdict(a) for a in adapters]), encoding="utf-8")
        _point(adapters, ipv6, run)
        log.info("Đã trỏ DNS của %d card mạng về DNS proxy.", len(adapters))
        return upstreams_from(adapters)


def _point(adapters: list[Adapter], ipv6: bool, run: PowerShell) -> None:
    targets = list(LOOPBACK if ipv6 else LOOPBACK[:1])
    for adapter in adapters:
        run(f"Set-DnsClientServerAddress -InterfaceIndex {adapter.index} -ServerAddresses @({_addresses(targets)})")
    run("Clear-DnsClientCache")


def repoint_if_changed(data_dir: Path, *, ipv6: bool, run: PowerShell = _powershell) -> list[str] | None:
    """Mạng đổi (kết nối lại Wi-Fi, cắm dây mạng) có thể trả DNS của card về DNS do mạng cấp; khi đó tên bị chặn lọt qua. Trỏ lại những
    card không còn trỏ về proxy. Card mới xuất hiện được ghi vào bản sao lưu để lúc trả lại còn biết trả về đâu; cấu hình gốc của card cũ
    giữ nguyên. Trả về DNS mà mạng vừa cấp (để proxy dùng làm thượng nguồn), hoặc None nếu không phải làm gì. Không có bản sao lưu
    (đã trả DNS, hoặc chưa trỏ lần nào) thì không làm gì cả."""
    backup = data_dir / BACKUP_FILE
    with _LOCK:
        if not backup.exists():
            return None
        stale = [a for a in read_adapters(run) if a.v4 != [LOOPBACK[0]]]
        if not stale:
            return None
        saved = [Adapter(**item) for item in json.loads(backup.read_text(encoding="utf-8"))]
        known = {a.index for a in saved}
        saved += [a for a in stale if a.index not in known]
        backup.write_text(json.dumps([asdict(a) for a in saved]), encoding="utf-8")
        _point(stale, ipv6, run)
        log.warning("DNS của %s không còn trỏ về proxy (mạng đổi?): đã trỏ lại.", ", ".join(a.name for a in stale))
        return upstreams_from(stale)


class DnsKeeper:
    """Định kỳ kiểm DNS của card mạng và trỏ lại khi mạng đổi (`repoint_if_changed`). Chỉ làm khi mọi proxy đang trả lời: proxy hỏng
    thì trỏ DNS vào nó là làm cả máy mất mạng, việc đó thuộc về người gác của proxy. DNS mà mạng mới cấp được đưa lên đầu danh sách
    thượng nguồn (mạng chặn DNS ngoài thì DNS cũ không dùng được), DNS cũ giữ làm dự phòng."""

    def __init__(self, data_dir: Path, proxies: list, *, ipv6: bool, interval: float = DNS_CHECK_INTERVAL) -> None:
        self.data_dir, self.proxies, self.ipv6, self.interval = data_dir, proxies, ipv6, interval
        self._task: asyncio.Future | None = None

    def start(self) -> None:
        self._task = asyncio.ensure_future(self._run())

    async def stop(self) -> None:
        if self._task is not None and not self._task.done():
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task

    async def _run(self) -> None:
        while True:
            await asyncio.sleep(self.interval)
            try:
                if not all([await proxy.healthy() for proxy in self.proxies]):
                    continue
                fresh = await asyncio.to_thread(repoint_if_changed, self.data_dir, ipv6=self.ipv6)
            except Exception:  # noqa: BLE001 - một lần kiểm hỏng (PowerShell lỗi...) không được làm người giữ dừng hẳn
                log.exception("Không kiểm được DNS của card mạng.")
                continue
            if fresh:
                for proxy in self.proxies:
                    proxy.upstreams = [(host, 53) for host in fresh] + [u for u in proxy.upstreams if u[0] not in fresh]


def restore(data_dir: Path, *, run: PowerShell = _powershell) -> bool:
    """Trả lại DNS đúng như trước: DNS tĩnh thì đặt lại đúng địa chỉ cũ, DNS tự động (DHCP) thì trả về tự động. Không có bản sao lưu thì không làm gì."""
    backup = data_dir / BACKUP_FILE
    with _LOCK:
        if not backup.exists():
            return False
        for item in json.loads(backup.read_text(encoding="utf-8")):
            adapter = Adapter(**item)
            run(f"Set-DnsClientServerAddress -InterfaceIndex {adapter.index} -ResetServerAddresses")
            static = [*(adapter.v4 if adapter.static4 else []), *(adapter.v6 if adapter.static6 else [])]
            if static:
                run(f"Set-DnsClientServerAddress -InterfaceIndex {adapter.index} -ServerAddresses @({_addresses(static)})")
        run("Clear-DnsClientCache")
        backup.unlink()
        log.info("Đã trả lại DNS như trước cho các card mạng.")
        return True
