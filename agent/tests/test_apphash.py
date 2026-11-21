"""Dấu vân tay tệp chương trình (đề F2.1)."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

from ogk_agent import apphash
from ogk_agent.apphash import FileHasher


def test_a_renamed_copy_has_the_same_fingerprint(tmp_path: Path) -> None:
    game = tmp_path / "game.exe"
    game.write_bytes(b"MZ tro choi A" * 1000)
    disguised = tmp_path / "notepad.exe"
    disguised.write_bytes(game.read_bytes())
    hasher = FileHasher()
    assert hasher.digest(str(game)) == hasher.digest(str(disguised)) == hashlib.sha256(game.read_bytes()).hexdigest()


def test_an_updated_program_is_hashed_again(tmp_path: Path) -> None:
    exe = tmp_path / "app.exe"
    exe.write_bytes(b"ban 1")
    hasher = FileHasher()
    first = hasher.digest(str(exe))
    exe.write_bytes(b"ban 2 dai hon")
    os.utime(exe, ns=(exe.stat().st_atime_ns, exe.stat().st_mtime_ns + 1_000_000))
    assert hasher.digest(str(exe)) not in (None, first)


def test_missing_or_huge_files_are_not_hashed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    hasher = FileHasher()
    assert hasher.digest(str(tmp_path / "khong-co.exe")) is None
    big = tmp_path / "big.exe"
    big.write_bytes(b"x" * 100)
    monkeypatch.setattr(apphash, "MAX_BYTES", 10)
    assert hasher.digest(str(big)) is None


NOTEPAD = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "notepad.exe"


@pytest.mark.skipif(not NOTEPAD.exists(), reason="Máy này không có notepad.exe")
def test_the_real_notepad_copied_to_game_exe_is_still_notepad(tmp_path: Path) -> None:
    """Đúng câu chữ của đề F2.1: đổi tên notepad.exe thành game.exe vẫn nhận đúng."""
    renamed = tmp_path / "game.exe"
    renamed.write_bytes(NOTEPAD.read_bytes())
    hasher = FileHasher()
    assert hasher.digest(str(renamed)) == hasher.digest(str(NOTEPAD)) is not None
