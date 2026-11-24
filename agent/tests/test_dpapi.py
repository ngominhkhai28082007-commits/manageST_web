"""Đề F5.5: bí mật trong sổ tay (token của máy, khóa kiểm chữ ký chính sách) được mã hóa bằng DPAPI, khóa do Windows giữ."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

from ogk_agent import dpapi
from ogk_agent.store import SECRET_PREFIX, LocalStore

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="DPAPI chỉ có trên Windows")


def _raw(path: Path, key: str) -> str:
    with sqlite3.connect(path) as db:
        return db.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()[0]


def test_the_token_and_policy_key_never_reach_the_file_in_clear(tmp_path: Path) -> None:
    store = LocalStore(tmp_path / "agent.db")
    store.save_credentials("http://server", "dev1", "ogk_bi_mat_cua_may")
    store.save_policy_key(b"khoa-ky-chinh-sach-32-byte-dai!!")
    assert store.credentials().token == "ogk_bi_mat_cua_may"
    assert store.policy_key() == b"khoa-ky-chinh-sach-32-byte-dai!!"
    store.close()
    for key in ("token", "policy_key"):
        assert _raw(tmp_path / "agent.db", key).startswith(SECRET_PREFIX)
    assert b"ogk_bi_mat_cua_may" not in (tmp_path / "agent.db").read_bytes()


def test_an_old_notebook_with_a_plain_token_is_encrypted_on_first_read(tmp_path: Path) -> None:
    store = LocalStore(tmp_path / "agent.db")
    store._set("server_url", "http://server")
    store._set("device_id", "dev1")
    store._set("token", "ogk_token_cu")  # bản trước 21/11/2026 lưu chữ thường
    assert store.credentials().token == "ogk_token_cu"
    store.close()
    assert _raw(tmp_path / "agent.db", "token").startswith(SECRET_PREFIX)


def test_a_notebook_sealed_elsewhere_cannot_be_opened_here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Giả "máy khác" bằng chuỗi riêng khác: DPAPI từ chối, agent coi như chưa ghép nối chứ không dùng nhầm."""
    store = LocalStore(tmp_path / "agent.db")
    monkeypatch.setattr(dpapi, "ENTROPY", b"chuong-trinh-khac")
    store.save_credentials("http://server", "dev1", "ogk_token")
    monkeypatch.setattr(dpapi, "ENTROPY", b"GioXanh/OGK-Agent/v1")
    assert store.credentials() is None
    store.close()
