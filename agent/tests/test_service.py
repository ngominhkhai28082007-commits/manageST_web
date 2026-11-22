"""Lát 4 (mục 4.1): agent thành Windows Service dưới SYSTEM, có Service Recovery. Phần cài thật cần quyền quản trị;
ở đây kiểm các lệnh sẽ chạy, cách dịch vụ trả lời Service Control Manager, và luồng cài trong CLI."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

from ogk_agent import acl, cli, config, service

windows = pytest.mark.skipif(sys.platform != "win32", reason="Chỉ chạy trên Windows")


def test_the_service_is_named_plainly_runs_as_system_restarts_and_brings_the_tray_up() -> None:
    commands = service.install_commands(r"C:\Python\python.exe", r"D:\agent\.venv\Scripts\pythonw.exe", r"D:\agent\.venv\Lib\site-packages;D:\agent",
                                        Path(r"C:\ProgramData\OGK-Agent"), enforce=True)
    create = commands[0]
    assert create[:3] == ["sc.exe", "create", "GioXanhAgent"]
    assert create[create.index("obj=") + 1] == "LocalSystem" and create[create.index("start=") + 1] == "auto"
    assert create[create.index("binPath=") + 1] == r'"C:\Python\python.exe" -X utf8 -m ogk_agent --data-dir "C:\ProgramData\OGK-Agent" service --enforce'
    assert "Giờ Xanh" in create[create.index("DisplayName=") + 1]  # không ngụy trang tên (Quy định 4)
    assert ["sc.exe", "failure", "GioXanhAgent", "reset=", "86400", "actions=", "restart/5000/restart/5000/restart/60000"] in commands
    environment = next(c for c in commands if "Environment" in c)
    assert environment[environment.index("/d") + 1] == r"PYTHONPATH=D:\agent\.venv\Lib\site-packages;D:\agent"
    tray = next(c for c in commands if service.TRAY_VALUE in c)
    assert service.RUN_KEY in tray and tray[tray.index("/d") + 1] == r'"D:\agent\.venv\Scripts\pythonw.exe" -m ogk_agent tray'
    assert commands[-1] == ["sc.exe", "start", "GioXanhAgent"]  # cài xong là chạy, theo đúng thứ tự


def test_uninstall_keeps_going_when_part_of_it_is_already_gone() -> None:
    ran = []

    def runner(args) -> None:  # noqa: ANN001
        ran.append(args[1])
        if args[1] == "stop":
            raise OSError("dịch vụ chưa chạy")

    assert len(service.uninstall(runner)) == 1
    # cả chính sách tắt DoH (F2.6) và luật tường lửa (F2.7)
    assert ran == ["stop", "delete", "delete"] + ["delete"] * len(service.DOH_POLICIES) + ["-NoProfile"] * len(service.FIREWALL_RULES)


class FakeAdvapi:
    def __init__(self) -> None:
        self.states: list[tuple[int, int]] = []

    def RegisterServiceCtrlHandlerExW(self, name, handler, context):  # noqa: ANN001, ANN201, N802
        return 7

    def SetServiceStatus(self, handle, status) -> bool:  # noqa: ANN001, N802
        self.states.append((status._obj.dwCurrentState, status._obj.dwWin32ExitCode))
        return True


@windows
def test_the_service_reports_running_stops_when_asked_and_fails_only_on_errors() -> None:
    seen: list[threading.Event] = []
    host = service.ServiceHost(lambda stop: (seen.append(stop), 0)[1])
    host._advapi = FakeAdvapi()
    host._service_main(0, None)
    assert host._advapi.states == [(service.SERVICE_RUNNING, 0), (service.SERVICE_STOPPED, 0)]  # dừng bình thường: không chạy lại
    assert host._handler(service.SERVICE_CONTROL_STOP, 0, None, None) == service.NO_ERROR and seen[0].is_set()
    assert host._handler(99, 0, None, None) == service.ERROR_CALL_NOT_IMPLEMENTED

    def crash(_stop: threading.Event) -> int:
        raise RuntimeError("hỏng")

    broken = service.ServiceHost(crash)
    broken._advapi = FakeAdvapi()
    broken._service_main(0, None)
    assert broken._advapi.states[-1] == (service.SERVICE_STOPPED, 1066)  # lỗi: Service Recovery sẽ khởi động lại


@windows
def test_the_service_entry_refuses_to_run_outside_the_service_manager() -> None:
    with pytest.raises(OSError):
        service.ServiceHost(lambda stop: 0).run()


def test_install_needs_admin_moves_the_pairing_out_of_the_childs_folder_and_installs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    system_dir, user_dir = tmp_path / "ProgramData" / "OGK-Agent", tmp_path / "LocalAppData" / "OGK-Agent"
    monkeypatch.setattr(cli, "SYSTEM_DATA_DIR", system_dir)
    monkeypatch.setattr(cli, "user_data_dir", lambda: user_dir)
    monkeypatch.setattr(acl, "lock_down", lambda folder: None)
    monkeypatch.setattr(acl, "administrators", lambda: ["Administrator"])
    installed: list[tuple] = []
    monkeypatch.setattr(service, "install", lambda *args, **kwargs: installed.append((args, kwargs)))

    monkeypatch.setattr(acl, "is_admin", lambda: False)
    assert cli._install_service(enforce=True) == 1 and not installed

    monkeypatch.setattr(acl, "is_admin", lambda: True)
    assert cli._install_service(enforce=True) == 1  # chưa ghép nối ở đâu cả: không cài
    user_dir.mkdir(parents=True)
    (user_dir / "agent.db").write_text("so tay")
    assert cli._install_service(enforce=True) == 0
    assert (system_dir / "agent.db").read_text() == "so tay" and not (user_dir / "agent.db").exists()  # token không nằm lại chỗ trẻ đọc được
    assert installed[0][0][3] == system_dir and installed[0][1] == {"enforce": True}


def test_the_paths_point_at_the_real_interpreter_not_the_venv_launcher() -> None:
    python, pythonw, pythonpath = service.interpreter_paths()
    assert Path(python) == Path(sys._base_executable)  # noqa: SLF001
    assert pythonw.endswith("pythonw.exe") and str(Path(cli.__file__).resolve().parents[1]) in pythonpath.split(";")
    assert config.SYSTEM_DATA_DIR.name == "OGK-Agent"


# ---- trẻ tự gỡ dịch vụ, không cần quyền quản trị (C4, Quy định 4) ----------------------------------------------------


def test_the_service_removes_itself_without_trying_to_stop_itself() -> None:
    ran = []
    assert service.remove_self(lambda args: ran.append(args)) == []
    assert ran == [["sc.exe", "delete", "GioXanhAgent"], ["reg", "delete", service.RUN_KEY, "/v", service.TRAY_VALUE, "/f"], *service.doh_policy_removals(),
                   *service.firewall_remove_commands()]


def test_after_the_child_uninstalls_the_service_wipes_its_folder_and_registration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data = tmp_path / "OGK-Agent"
    data.mkdir()
    (data / "local_api.json").write_text("{}")
    log_stream = open(data / "service.log", "a", encoding="utf-8")  # noqa: SIM115 - dịch vụ giữ tệp này mở suốt đời
    removed, reset = [], []
    monkeypatch.setattr(service, "remove_self", lambda: removed.append(True) or [])
    monkeypatch.setattr(acl, "reset", reset.append)
    stdout, stderr = sys.stdout, sys.stderr
    try:
        cli._remove_installation(data, log_stream)
    finally:
        sys.stdout, sys.stderr = stdout, stderr
    assert removed == [True] and reset == [data]
    assert log_stream.closed and not data.exists()


def test_a_child_uninstall_is_the_only_thing_that_makes_the_service_remove_itself() -> None:
    assert cli.UNINSTALLED not in (0, 1)  # 0: dừng bình thường hay bị thu hồi; 1: chưa ghép nối (vừa cài xong mà chưa có gì thì không tự gỡ)


def test_blocking_for_real_turns_off_dns_over_https_in_the_browsers_and_uninstall_takes_it_back() -> None:
    """Đề F2.6: Chrome, Edge, Brave DnsOverHttpsMode=off; Firefox khóa DNSOverHTTPS. Chỉ khi --enforce; gỡ thì xóa đúng các giá trị đó."""
    plain = service.install_commands("py", "pyw", "p", Path("d"), enforce=False)
    real = service.install_commands("py", "pyw", "p", Path("d"), enforce=True)
    added = [c for c in real if c not in plain and c[:2] == ["reg", "add"]]
    assert ["reg", "add", r"HKLM\SOFTWARE\Policies\Google\Chrome", "/v", "DnsOverHttpsMode", "/t", "REG_SZ", "/d", "off", "/f"] in added
    assert ["reg", "add", r"HKLM\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS", "/v", "Enabled", "/t", "REG_DWORD", "/d", "0", "/f"] in added
    assert len(added) == len(service.DOH_POLICIES) and real[-1][:2] == ["sc.exe", "start"]  # đặt chính sách trước khi chạy dịch vụ
    removed = {(c[2], c[4]) for c in service.uninstall_commands() if c[:2] == ["reg", "delete"] and c[2] != service.RUN_KEY}
    assert removed == {(key, name) for key, name, _k, _v in service.DOH_POLICIES}


def test_blocking_for_real_stops_dns_that_skips_the_proxy_for_the_signed_in_user_only() -> None:
    """Đề F2.7: chặn UDP/TCP 53 và DoT 853 đi ra cho tiến trình của người dùng đăng nhập; agent (SYSTEM) vẫn hỏi được thượng nguồn."""
    plain = service.install_commands("py", "pyw", "p", Path("d"), enforce=False)
    real = service.install_commands("py", "pyw", "p", Path("d"), enforce=True)
    rules = [c[-1] for c in real if "New-NetFirewallRule" in c[-1]]
    assert not any("NetFirewallRule" in c[-1] for c in plain)  # chưa --enforce: không đụng tường lửa
    assert len(rules) == 3 and all("-Direction Outbound -Action Block" in r and "-LocalUser 'D:(A;;CC;;;IU)'" in r for r in rules)
    assert {r.split("-RemotePort ")[1].split()[0] for r in rules} == {"53", "853"}
    assert all("Gio Xanh" in r for r in rules)  # ai mở tường lửa cũng thấy luật của ai
    first_rule = next(i for i, c in enumerate(real) if "New-NetFirewallRule" in c[-1])
    assert all("SilentlyContinue" in c[-1] for c in real[first_rule - 3:first_rule])  # cài lại không trùng luật
    removed = [c[-1] for c in service.uninstall_commands() if "Remove-NetFirewallRule" in c[-1]]
    assert {r.split("'")[1] for r in removed} == {name for name, *_ in service.FIREWALL_RULES}
