"""Dòng lệnh: trẻ gỡ được app bất cứ lúc nào, và không lệnh nào để lại dấu vết khi không cần."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from ogk_agent import cli
from ogk_agent.api import ServerClient
from ogk_agent.config import AgentConfig
from ogk_agent.store import LocalStore


def paired(tmp_path: Path) -> AgentConfig:
    config = AgentConfig(data_dir=tmp_path)
    store = LocalStore(config.db_path)
    store.save_credentials("http://server", "dev1", "ogk_tok")
    store.add_usage("2026-10-22", "chrome", 120)
    store.close()
    return config


def use_server(monkeypatch: pytest.MonkeyPatch, handler) -> list[str]:  # noqa: ANN001
    calls: list[str] = []

    def fake(base_url: str, token: str | None = None, **_kwargs: object) -> ServerClient:
        def recording(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/enroll/refresh":
                return httpx.Response(200, json={"accessToken": "ogka_acc", "expiresIn": 900})  # xin token truy cập (E2)
            calls.append(f"{request.method} {request.url.path}")
            return handler(request)

        return ServerClient(base_url, token, transport=httpx.MockTransport(recording))

    monkeypatch.setattr(cli, "ServerClient", fake)
    return calls


def leftovers(config: AgentConfig) -> list[str]:
    return sorted(p.name for p in config.data_dir.glob("*")) if config.data_dir.exists() else []


async def test_uninstall_tells_the_server_and_leaves_nothing_behind(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = paired(tmp_path)
    calls = use_server(monkeypatch, lambda r: httpx.Response(204))
    assert await cli._uninstall(config) == 0
    assert calls == ["POST /devices/self/uninstall"]
    assert leftovers(config) == []


async def test_a_dead_network_never_stops_the_child_from_uninstalling(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    config = paired(tmp_path)

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("không có mạng", request=request)

    use_server(monkeypatch, down)
    assert await cli._uninstall(config) == 0
    assert leftovers(config) == []
    assert "Vẫn gỡ khỏi máy này" in capsys.readouterr().out


async def test_uninstall_after_the_device_was_already_revoked_still_works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = paired(tmp_path)
    store = LocalStore(config.db_path)
    store.stop_managing()
    store.close()
    calls = use_server(monkeypatch, lambda r: httpx.Response(403, json={"detail": "đã thu hồi"}))
    assert await cli._uninstall(config) == 0
    assert calls == []  # máy đã thu hồi thì khỏi báo lại
    assert leftovers(config) == []


async def test_uninstall_on_a_machine_that_was_never_paired_creates_nothing(tmp_path: Path) -> None:
    config = AgentConfig(data_dir=tmp_path / "chua-ghep-noi")
    assert await cli._uninstall(config) == 0
    assert leftovers(config) == []


def test_status_never_creates_files(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    config = AgentConfig(data_dir=tmp_path / "chua-ghep-noi")
    assert cli._status(config) == 0
    assert "chưa ghép nối" in capsys.readouterr().out
    assert leftovers(config) == []


def test_status_reports_a_paired_machine(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    assert cli._status(paired(tmp_path)) == 0
    out = capsys.readouterr().out
    assert "đang được quản lý" in out and "http://server" in out
    assert "ogk_tok" not in out  # không bao giờ in token ra màn hình


def test_run_samples_often_enough_to_lock_within_5_seconds(tmp_path: Path) -> None:
    """Đề F1.2: hết khung cho phép thì khóa trong 5 giây. Chu kỳ lấy mẫu mặc định không được dài hơn 5 giây."""
    args = cli.build_parser().parse_args(["--data-dir", str(tmp_path), "run"])
    config = cli._config(args)
    assert config.sample_seconds == AgentConfig(data_dir=tmp_path).sample_seconds == 5.0
    assert config.sample_seconds <= 5


def test_real_blocking_is_off_unless_asked_for(tmp_path: Path) -> None:
    """Chặn thật chỉ bật khi chạy `run --enforce`: lỗi lúc phát triển không được đóng nhầm ứng dụng trên máy thật."""
    parser = cli.build_parser()
    assert parser.parse_args(["--data-dir", str(tmp_path), "run"]).enforce is False
    assert parser.parse_args(["--data-dir", str(tmp_path), "run", "--enforce"]).enforce is True
