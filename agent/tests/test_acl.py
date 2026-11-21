"""Lát 4 (đề F5.7): thư mục dữ liệu cho cả máy, chỉ SYSTEM và Administrators ghi được; tài khoản thường không đọc được agent.db.

Phiên chạy test thường là một token không nâng quyền, nên nó đóng đúng vai "tài khoản thường của trẻ": kiểm được thật là không ghi được."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from ogk_agent import acl, cli, config

windows = pytest.mark.skipif(sys.platform != "win32", reason="Chỉ chạy trên Windows")


def _sddl(path: Path) -> str:
    return subprocess.run(
        ["powershell", "-NoProfile", "-Command", f"(Get-Acl -LiteralPath '{path}').Sddl"], capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture
def folder(tmp_path: Path):
    target = tmp_path / "OGK-Agent"
    target.mkdir()
    (target / "agent.db").write_text("token-may-tre")
    (target / "local_api.json").write_text('{"port": 1}')
    yield target
    acl.reset(target)  # chủ thư mục luôn đổi lại được quyền, kể cả khi đã tự khóa mình ở ngoài
    shutil.rmtree(target)


@windows
def test_only_system_and_administrators_get_in_and_users_can_only_list(folder: Path) -> None:
    acl.lock_down(folder)
    sddl = _sddl(folder)
    assert "D:PAI" in sddl  # P: không còn kế thừa quyền từ thư mục cha
    assert "(A;OICI;FA;;;SY)" in sddl and "(A;OICI;FA;;;BA)" in sddl  # toàn quyền, kế thừa xuống mọi tệp
    assert "(A;;0x1200a9;;;BU)" in sddl  # Users: chỉ đọc và xem danh sách thư mục, không kế thừa xuống tệp
    if not acl.is_admin():
        with pytest.raises(PermissionError):
            (folder / "moi.txt").write_text("trẻ thử ghi")
        with pytest.raises(PermissionError):
            (folder / "agent.db").read_text()  # token của máy: tài khoản thường không đọc được


@windows
def test_the_tray_can_still_read_the_local_port_file(folder: Path) -> None:
    acl.lock_down(folder)
    acl.let_users_read(folder / "local_api.json")
    assert (folder / "local_api.json").read_text() == '{"port": 1}'
    if not acl.is_admin():
        with pytest.raises(PermissionError):
            (folder / "agent.db").read_text()


def test_setup_folder_needs_an_administrator_window(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    monkeypatch.setattr(acl, "is_admin", lambda: False)
    assert cli._setup_folder(tmp_path / "OGK-Agent") == 1
    assert "quản trị" in capsys.readouterr().out
    assert not (tmp_path / "OGK-Agent").exists()

    locked: list[Path] = []
    monkeypatch.setattr(acl, "is_admin", lambda: True)
    monkeypatch.setattr(acl, "lock_down", locked.append)
    assert cli._setup_folder(tmp_path / "OGK-Agent") == 0
    assert locked == [tmp_path / "OGK-Agent"]


def test_the_agent_and_tray_use_the_machine_wide_folder_once_it_exists(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "SYSTEM_DATA_DIR", tmp_path / "ProgramData" / "OGK-Agent")
    assert config.default_data_dir() == config.user_data_dir()
    (tmp_path / "ProgramData" / "OGK-Agent").mkdir(parents=True)
    assert config.default_data_dir() == tmp_path / "ProgramData" / "OGK-Agent"


async def test_the_local_port_file_is_opened_to_users_only_for_a_machine_wide_install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, store, clock) -> None:  # noqa: ANN001
    from ogk_agent.actions import LogOnlyActions
    from ogk_agent.agent import Agent
    from ogk_agent.config import AgentConfig
    from ogk_agent.local_api import INFO_FILE, LocalApi
    from ogk_agent.sensors.pushed import PushedSensor

    shared: list[Path] = []
    monkeypatch.setattr(acl, "let_users_read", shared.append)
    agent = Agent(AgentConfig(data_dir=tmp_path), store, None, PushedSensor(), LogOnlyActions(), clock)
    for share in (False, True):
        api = LocalApi(agent, tmp_path, share_with_users=share)
        await api.start()
        await api.stop()
    assert shared == [tmp_path / INFO_FILE]


# ---- tài khoản của trẻ không được là quản trị viên (đề F5.7, C5) --------------------------------------------------


def test_account_names_are_matched_without_the_machine_name_or_case() -> None:
    admins = ["Administrator", "Bo Me"]
    assert acl.is_administrator(r"MAY-NHA\bo me", admins)
    assert not acl.is_administrator("be-an", admins)


@windows
def test_the_real_administrators_group_can_be_read_without_admin_rights() -> None:
    admins = acl.administrators()
    assert admins and all(isinstance(name, str) and name for name in admins)
    assert isinstance(acl.current_account_is_administrator(), bool)


def test_installing_warns_when_the_childs_account_is_an_administrator(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    monkeypatch.setattr(acl, "administrators", lambda: ["Administrator", "Be An"])
    cli._warn_child_account("be an")
    out = capsys.readouterr().out
    assert "CẢNH BÁO" in out and "Người dùng tiêu chuẩn" in out  # chỉ hướng dẫn, không tự đổi quyền
    cli._warn_child_account("be-minh")
    assert "không phải quản trị viên" in capsys.readouterr().out
    cli._warn_child_account(None)
    assert "Administrator, Be An" in capsys.readouterr().out


def test_check_account_tells_the_child_account_apart(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    monkeypatch.setattr(acl, "current_account_is_administrator", lambda: True)
    assert cli._check_account() == 1 and "quản trị viên" in capsys.readouterr().out
    monkeypatch.setattr(acl, "current_account_is_administrator", lambda: False)
    assert cli._check_account() == 0
