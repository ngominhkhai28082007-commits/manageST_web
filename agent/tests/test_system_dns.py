"""Lát 5, D3: trỏ DNS của card mạng về DNS proxy và trả lại đúng như cũ. Đổi DNS cần quyền quản trị, nên các lệnh đổi chạy qua
PowerShell giả (ghi lại lệnh); phần đọc card mạng chạy thật."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

from ogk_agent import cli, system_dns
from ogk_agent.config import AgentConfig

WIFI = {"index": 19, "name": "Wi-Fi", "v4": ["8.8.8.8", "8.8.4.4"], "v6": [], "static4": True, "static6": False}
LAN = {"index": 7, "name": "Ethernet", "v4": ["192.168.1.1"], "v6": ["fe80::1"], "static4": False, "static6": False}


class FakePowerShell:
    def __init__(self, adapters: list[dict]) -> None:
        self.adapters = adapters
        self.commands: list[str] = []

    def __call__(self, script: str) -> str:
        if "Get-NetIPConfiguration" in script:
            return json.dumps(self.adapters)
        self.commands.append(script)
        return ""


def test_static_and_dhcp_adapters_are_pointed_at_the_proxy_and_given_back_exactly(tmp_path: Path) -> None:
    ps = FakePowerShell([WIFI, LAN])
    upstreams = system_dns.point_to_proxy(tmp_path, ipv6=True, run=ps)
    assert upstreams == ["8.8.8.8", "8.8.4.4", "192.168.1.1", "fe80::1"]  # thượng nguồn là chính DNS cũ, không phải số cố định
    assert ps.commands == [
        "Set-DnsClientServerAddress -InterfaceIndex 19 -ServerAddresses @('127.0.0.1','::1')",
        "Set-DnsClientServerAddress -InterfaceIndex 7 -ServerAddresses @('127.0.0.1','::1')",
        "Clear-DnsClientCache",
    ]
    ps.commands.clear()
    assert system_dns.restore(tmp_path, run=ps) is True
    assert ps.commands == [
        "Set-DnsClientServerAddress -InterfaceIndex 19 -ResetServerAddresses",
        "Set-DnsClientServerAddress -InterfaceIndex 19 -ServerAddresses @('8.8.8.8','8.8.4.4')",  # Wi-Fi đặt tay: trả đúng địa chỉ cũ
        "Set-DnsClientServerAddress -InterfaceIndex 7 -ResetServerAddresses",  # Ethernet do DHCP cấp: trả về tự động
        "Clear-DnsClientCache",
    ]
    assert not (tmp_path / system_dns.BACKUP_FILE).exists()
    assert system_dns.restore(tmp_path, run=ps) is False  # không còn gì để trả


def test_a_restart_after_a_crash_never_backs_up_the_proxy_address(tmp_path: Path) -> None:
    system_dns.point_to_proxy(tmp_path, ipv6=False, run=FakePowerShell([WIFI]))
    crashed = FakePowerShell([{**WIFI, "v4": ["127.0.0.1"], "static4": True}])  # dịch vụ bị tắt ngang: card vẫn trỏ về proxy
    assert system_dns.current_upstreams(tmp_path, run=crashed) == ["8.8.8.8", "8.8.4.4"]
    assert system_dns.point_to_proxy(tmp_path, ipv6=False, run=crashed) == ["8.8.8.8", "8.8.4.4"]
    assert crashed.commands[0] == "Set-DnsClientServerAddress -InterfaceIndex 19 -ServerAddresses @('127.0.0.1')"
    restored = FakePowerShell([])
    system_dns.restore(tmp_path, run=restored)
    assert "@('8.8.8.8','8.8.4.4')" in restored.commands[1]  # vẫn trả đúng DNS gốc, không trả 127.0.0.1


def test_a_network_change_that_resets_the_dns_is_pointed_back_at_the_proxy(tmp_path: Path) -> None:
    """Đã gặp (23/11, kết nối lại Wi-Fi): DNS của card quay về DNS do mạng cấp, tên bị chặn lọt qua vì dịch vụ DNS Client của
    Windows không bị luật tường lửa chặn. Chỉ trỏ một lần lúc khởi động thì bộ lọc im lặng ngừng hoạt động."""
    system_dns.point_to_proxy(tmp_path, ipv6=False, run=FakePowerShell([WIFI]))
    changed = FakePowerShell([{**WIFI, "v4": ["10.126.0.1"], "static4": False}])
    assert system_dns.repoint_if_changed(tmp_path, ipv6=False, run=changed) == ["10.126.0.1"]  # DNS của mạng mới, để làm thượng nguồn
    assert changed.commands == ["Set-DnsClientServerAddress -InterfaceIndex 19 -ServerAddresses @('127.0.0.1')", "Clear-DnsClientCache"]
    restored = FakePowerShell([])
    system_dns.restore(tmp_path, run=restored)
    assert "@('8.8.8.8','8.8.4.4')" in restored.commands[1]  # vẫn trả đúng cấu hình gốc, không phải DNS của mạng vừa gặp


def test_nothing_is_touched_while_the_dns_still_points_at_the_proxy_or_after_it_was_given_back(tmp_path: Path) -> None:
    system_dns.point_to_proxy(tmp_path, ipv6=False, run=FakePowerShell([WIFI]))
    fine = FakePowerShell([{**WIFI, "v4": ["127.0.0.1"]}])
    assert system_dns.repoint_if_changed(tmp_path, ipv6=False, run=fine) is None
    assert fine.commands == []
    system_dns.restore(tmp_path, run=FakePowerShell([]))
    gone = FakePowerShell([WIFI])  # đã trả DNS (dịch vụ dừng, proxy hỏng, gỡ): tuyệt đối không trỏ lại
    assert system_dns.repoint_if_changed(tmp_path, ipv6=False, run=gone) is None
    assert gone.commands == []


def test_a_card_that_shows_up_later_is_pointed_at_the_proxy_and_remembered_for_the_restore(tmp_path: Path) -> None:
    system_dns.point_to_proxy(tmp_path, ipv6=False, run=FakePowerShell([WIFI]))
    plugged = FakePowerShell([{**WIFI, "v4": ["127.0.0.1"]}, LAN])  # cắm dây mạng sau khi dịch vụ đã chạy
    assert system_dns.repoint_if_changed(tmp_path, ipv6=False, run=plugged) == ["192.168.1.1", "fe80::1"]
    assert plugged.commands == ["Set-DnsClientServerAddress -InterfaceIndex 7 -ServerAddresses @('127.0.0.1')", "Clear-DnsClientCache"]
    restored = FakePowerShell([])
    system_dns.restore(tmp_path, run=restored)
    assert "Set-DnsClientServerAddress -InterfaceIndex 7 -ResetServerAddresses" in restored.commands  # Ethernet do DHCP: trả về tự động


class KeeperProxy:
    def __init__(self, healthy: bool = True) -> None:
        self.is_healthy, self.upstreams = healthy, [("8.8.8.8", 53)]

    async def healthy(self) -> bool:
        return self.is_healthy


async def test_the_keeper_repoints_dns_and_prefers_the_new_networks_dns_as_upstream(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(system_dns, "repoint_if_changed", lambda data_dir, *, ipv6: calls.append("repoint") or ["10.126.0.1"])
    proxy = KeeperProxy()
    keeper = system_dns.DnsKeeper(tmp_path, [proxy], ipv6=False, interval=0.05)
    keeper.start()
    try:
        await asyncio.sleep(0.3)
    finally:
        await keeper.stop()
    assert calls and proxy.upstreams == [("10.126.0.1", 53), ("8.8.8.8", 53)]  # mạng mới ưu tiên, DNS cũ giữ làm dự phòng


async def test_the_keeper_leaves_dns_alone_while_the_proxy_is_not_answering(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Proxy đang hỏng thì trỏ DNS vào nó là làm cả máy mất mạng: để người gác của proxy xử lý."""
    calls: list[str] = []
    monkeypatch.setattr(system_dns, "repoint_if_changed", lambda data_dir, *, ipv6: calls.append("repoint") or None)
    keeper = system_dns.DnsKeeper(tmp_path, [KeeperProxy(healthy=False)], ipv6=False, interval=0.05)
    keeper.start()
    try:
        await asyncio.sleep(0.3)
    finally:
        await keeper.stop()
    assert calls == []


async def test_a_failing_check_does_not_kill_the_keeper(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []

    def flaky(data_dir, *, ipv6):  # noqa: ANN001, ANN202
        calls.append(1)
        raise OSError("PowerShell lỗi")

    monkeypatch.setattr(system_dns, "repoint_if_changed", flaky)
    keeper = system_dns.DnsKeeper(tmp_path, [KeeperProxy()], ipv6=False, interval=0.05)
    keeper.start()
    try:
        await asyncio.sleep(0.4)
    finally:
        await keeper.stop()
    assert len(calls) >= 2  # lỗi một lần không làm dừng việc kiểm các lần sau


def test_upstreams_skip_the_proxy_itself_and_fall_back_when_nothing_is_left() -> None:
    adapters = [system_dns.Adapter(1, "x", ["127.0.0.1"], ["::1", "fec0:0:0:ffff::1"])]
    assert system_dns.upstreams_from(adapters) == list(system_dns.FALLBACK_UPSTREAMS)


@pytest.mark.skipif(sys.platform != "win32", reason="Chỉ chạy trên Windows")
def test_the_real_adapters_can_be_read_without_admin_rights() -> None:
    adapters = system_dns.read_adapters()
    assert all(isinstance(a.index, int) and a.name for a in adapters)
    assert all(not a.name.startswith("vEthernet (WSL") for a in adapters)  # card ảo không có gateway: không đụng tới


async def test_the_service_starts_the_proxy_before_pointing_dns_and_gives_dns_back_before_stopping(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import ogk_agent.dns_proxy as dns_proxy

    events: list[str] = []

    class FakeProxy:
        def __init__(self, upstreams, *, host, decide, rewrite) -> None:  # noqa: ANN001
            self.host, self.upstreams = host, upstreams

        async def start(self) -> None:
            events.append(f"start {self.host} {self.upstreams[0][0]}")

        async def stop(self) -> None:
            events.append(f"stop {self.host}")

        def start_watchdog(self, *, on_unhealthy) -> None:  # noqa: ANN001
            events.append(f"watch {self.host}")
            self.on_unhealthy = on_unhealthy

    class FakeAgent:
        def dns_filter(self):  # noqa: ANN202
            return None

        def dns_rewrite(self):  # noqa: ANN202
            return None

    monkeypatch.setattr(dns_proxy, "DnsProxy", FakeProxy)
    monkeypatch.setattr(system_dns, "current_upstreams", lambda data_dir: ["8.8.8.8"])
    monkeypatch.setattr(system_dns, "point_to_proxy", lambda data_dir, ipv6: events.append(f"point ipv6={ipv6}"))
    monkeypatch.setattr(system_dns, "restore", lambda data_dir: events.append("restore"))
    proxies = await cli._start_dns(AgentConfig(data_dir=tmp_path), FakeAgent(), enforce=True, own_dns=True)
    proxies[0].on_unhealthy()  # người gác báo proxy hỏng: DNS phải được trả về như cũ, máy không mất mạng
    cli._restore_dns(tmp_path)
    for proxy in proxies:
        await proxy.stop()
    assert events == [
        "start 127.0.0.1 8.8.8.8", "start ::1 8.8.8.8", "point ipv6=True", "watch 127.0.0.1", "watch ::1",
        "restore", "restore", "stop 127.0.0.1", "stop ::1",
    ]
